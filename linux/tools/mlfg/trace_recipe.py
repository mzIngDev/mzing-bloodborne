#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""A recipe whose passes note which dwords of the scratch buffer they read and write.

    trace_recipe.py <recipe dir> <out dir>

For mlfg_bench --trace, whose list schedule.py turns into which passes must wait for which.
"""
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HALF = 1 << 19  # words of bits for the reads, then as many for the writes: up to 64 MB of buffer
SCRATCH, TRACE = 32, 99


def instrument(path):
    version = path.read_bytes()[4:8]
    lines = subprocess.run(['spirv-dis', '--no-header', '--raw-id', str(path)], check=True,
                           capture_output=True, text=True).stdout.splitlines()
    ops = [re.match(r'\s*(?:(%\w+) = )?(Op\w+) ?(.*)', l).groups() for l in lines]
    ops = [(i, op, args.split()) for i, op, args in ops]
    types = {i: (op, a) for i, op, a in ops if i and op.startswith('OpType')}
    consts = {i: int(a[1]) for i, op, a in ops if op == 'OpConstant' and re.fullmatch(r'\d+', a[1])}
    stride = {a[0]: int(a[2]) for _, op, a in ops if op == 'OpDecorate' and a[1] == 'ArrayStride'}
    scratch = {a[0] for _, op, a in ops if op == 'OpDecorate' and a[1:] == ['Binding', str(SCRATCH)]}
    variables = {i: a[0] for i, op, a in ops if op == 'OpVariable' and i in scratch and a[1] == 'StorageBuffer'}
    if not variables:
        return False
    uint = next(i for i, (op, a) in types.items() if op == 'OpTypeInt' and a == ['32', '0'])

    # Queue family scope: a device's needs one more capability under the Vulkan memory model.
    scope = 5 if any(op == 'OpMemoryModel' and a[1] == 'Vulkan' for _, op, a in ops) else 1

    def size(t):
        op, a = types[t]
        if op in ('OpTypeInt', 'OpTypeFloat'):
            return int(a[0]) // 8
        assert op == 'OpTypeVector', (path.name, op)
        return size(a[0]) * int(a[1])

    new, count = [], [0]

    def add(op, *args, result=True):
        count[0] += 1
        name = f'%tr{count[0]}'
        new.append(f'{name} = {op} {" ".join(args)}' if result else f'{op} {" ".join(args)}')
        return name

    known = {}

    def const(v):
        return known.setdefault(v, f'%trc{v}')

    pointers, out = {}, []
    for line, (result, op, a) in zip(lines, ops):
        assert not (op in ('OpCopyMemory', 'OpFunctionCall', 'OpPhi', 'OpSelect') and set(a) & set(pointers)), path.name
        if op in ('OpAccessChain', 'OpInBoundsAccessChain') and a[1] in variables:
            t = types[types[variables[a[1]]][1][1]][1][consts[a[2]]]  # the struct's member
            offset = None
            for index in a[3:]:
                kind, ta = types[t]
                step = stride[t] if kind in ('OpTypeRuntimeArray', 'OpTypeArray') else size(ta[0])
                new = []
                if types[next(x[2][0] for x in ops if x[0] == index)] != ('OpTypeInt', ['32', '0']):
                    index = add('OpBitcast', uint, index)
                part = add('OpIMul', uint, index, const(step))
                offset = part if offset is None else add('OpIAdd', uint, offset, part)
                out += new
                t = ta[0]
            pointers[result] = (offset, size(t))
        elif op in ('OpLoad', 'OpStore') or op.startswith('OpAtomic'):
            p = a[0] if op in ('OpStore', 'OpAtomicStore') else a[1]
            assert p not in variables
            if p in pointers:
                offset, width = pointers[p]
                new = []
                for half in {'OpLoad': [0], 'OpStore': [HALF]}.get(op, [0, HALF]):
                    for d in range(0, max(width, 4), 4):
                        at = add('OpIAdd', uint, offset, const(d))
                        word = add('OpBitwiseAnd', uint, add('OpShiftRightLogical', uint, at, const(7)), const(HALF - 1))
                        word = add('OpIAdd', uint, word, const(half))
                        bit = add('OpBitwiseAnd', uint, add('OpShiftRightLogical', uint, at, const(2)), const(31))
                        bit = add('OpShiftLeftLogical', uint, const(1), bit)
                        where = add('OpAccessChain', '%trptr', '%trace', const(0), word)
                        add('OpAtomicOr', uint, where, const(scope), const(0), bit)
                out += new
        out.append(line)
    text = '\n'.join(out)
    first = next(l for l, (_, op, _) in zip(lines, ops) if op == 'OpFunction')
    kinds = ['%trarr = OpTypeRuntimeArray ' + uint, '%trstruct = OpTypeStruct %trarr',
             '%trvarptr = OpTypePointer StorageBuffer %trstruct', '%trace = OpVariable %trvarptr StorageBuffer']
    pointer = next((i for i, (op, a) in types.items() if op == 'OpTypePointer' and a == ['StorageBuffer', uint]), None)
    if pointer:
        text = text.replace('%trptr', pointer)
    else:
        kinds.insert(0, f'%trptr = OpTypePointer StorageBuffer {uint}')
    kinds += [f'{n} = OpConstant {uint} {v}' for v, n in known.items()]
    text = text.replace(first, '\n'.join(kinds) + '\n' + first, 1)
    decorate = next(l for l, (_, op, _) in zip(lines, ops) if op in ('OpDecorate', 'OpMemberDecorate'))
    text = text.replace(decorate, 'OpDecorate %trarr ArrayStride 4\nOpMemberDecorate %trstruct 0 Offset 0\n'
                        f'OpDecorate %trstruct Block\nOpDecorate %trace DescriptorSet 0\nOpDecorate %trace Binding {TRACE}\n'
                        + decorate, 1)
    if version[1] >= 4:
        text = re.sub(r'(OpEntryPoint .*)', r'\1 %trace', text, count=1)
    subprocess.run(['spirv-as', '--target-env', f'spv{version[2]}.{version[1]}', '-', '-o', str(path)],
                   input=text, text=True, check=True)
    subprocess.run(['spirv-val', '--target-env', 'vulkan1.3', '--skip-block-layout', str(path)], check=True)
    return True


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    shutil.copytree(source, out, dirs_exist_ok=True)
    files = sorted((out / 'shaders').glob('*.spv'))
    with ThreadPoolExecutor() as pool:
        traced = {f.stem for f, done in zip(files, pool.map(instrument, files)) if done}
    lines = [f'buffer trace {HALF * 8}']
    for line in (source / 'recipe.txt').read_text().splitlines():
        w = line.split()
        if w[0] == 'shader' and w[1] in traced:
            w[3] = str(int(w[3]) + 1)
            line = ' '.join(w + [str(TRACE), 'buffer'])
        elif w[0] == 'pass' and w[1] in traced:
            w[5] = str(int(w[5]) + 1)
            line = ' '.join(w + [str(TRACE), 'trace'])
        lines.append(line)
    (out / 'recipe.txt').write_text('\n'.join(lines) + '\n')
    print(len(traced), 'of', len(files), 'shaders traced')


if __name__ == '__main__':
    main()
