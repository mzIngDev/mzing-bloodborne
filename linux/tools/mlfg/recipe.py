#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""A recording of AMD's ML frame generation (tools/fsr4cap's trace.txt) as native Vulkan passes.

    recipe.py <capture dir> <out dir> [--matrices]

Writes shaders/*.spv, the weights, the constants and recipe.txt, which mlfg_bench reads. Without
--matrices the cooperative matrices are lowered (lower_matrices.py). DXIL_SPIRV: the converter.
"""
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import lower_matrices

FLAGS = ['--enable-shader-i8-dot', '--ssbo-uav', '--ssbo-srv', '--class-bindings', '--use-reflection-names',
         '--mixed-float-dot-product']
RESOURCE = re.compile(r'RESOURCE (r\d+) dim=(\d) (\d+)x(\d+)x\d+ mips=\d+ format=(\d+)')


def run(*command, **more):
    return subprocess.run(command, check=True, capture_output=True, text=True, **more).stdout


def convert(name, capture, out, matrices):
    """The shader as SPIR-V; its bindings: {number: 'buffer' | 'uniform' | 'sampler' | 'image' | 'image64'}."""
    spv = out / 'shaders' / f'{name}.spv'
    base = [os.environ['DXIL_SPIRV'], str(capture / f'cs_{name}.dxil'), *FLAGS, '--output', str(spv)]
    if matrices:
        run(*base, '--full-wmma', '1', '0')
        text = run('spirv-dis', '--no-header', str(spv))
    else:
        run(*base, env={**os.environ, 'DXIL_SPIRV_CONFIG': 'wmma_rdna3_workaround'})
        text = run('spirv-dis', '--no-header', str(spv))
        if 'CooperativeMatrixKHR' in text:
            text = lower_matrices.lower(text)
            run('spirv-as', '--target-env', 'vulkan1.3', '-', '-o', str(spv), input=text)
    # lower_matrices.py's vec4 at any word overlaps its neighbours, which the layout rules do not allow.
    run('spirv-val', '--skip-block-layout', '--target-env', 'vulkan1.3', str(spv))
    defs = {m[1]: m[2].split() for m in re.finditer(r'(%\S+) = (Op.*)', text)}
    bindings = {}
    for variable, number in re.findall(r'OpDecorate (%\S+) Binding (\d+)', text):
        pointee = defs[defs[defs[variable][1]][2]]
        if pointee[0] == 'OpTypeImage':
            kind = 'image64' if pointee[1] in ('%ulong', '%long') else 'image'
        else:
            kind = {'OpTypeSampler': 'sampler'}.get(pointee[0], 'uniform' if 64 <= int(number) < 96 else 'buffer')
        bindings[int(number)] = kind
    return bindings, 'SubgroupLocalInvocationId' in text or 'CooperativeMatrix' in text


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    capture, out = Path(sys.argv[1]), Path(sys.argv[2])
    (out / 'shaders').mkdir(parents=True, exist_ok=True)
    lines = (capture / 'trace.txt').read_text().splitlines()

    recipe, roots, root, passes, current = [], {}, None, [], None
    names = {m[1]: m[2] for m in (re.match(r'NAME (r\d+) (\w+)', l) for l in lines) if m}
    table = None
    for line in lines:
        if not line.startswith(' '):
            current = root = None
        if m := RESOURCE.match(line):
            recipe.append(f'image {m[1]} {m[3]} {m[4]} {m[5]} {names.get(m[1], "-")}' if m[2] == '3'
                          else f'buffer {m[1]} {m[3]}')
        elif line.startswith('ROOTSIG'):
            root = roots.setdefault(line.split()[2], {})
        elif root is not None and (m := re.match(r'  param (\d+): (.*)', line)):
            root[int(m[1])] = [(k, int(n), int(r)) for k, n, r in
                               re.findall(r'(SRV|UAV|CBV)(?: x(\d+))? reg (\d+) space 0', m[2].replace('CBV reg', 'CBV x1 reg'))]
        elif m := re.match(r'MARK (.*)', line):
            passes.append(('mark', m[1].replace(' ', '')))
        elif m := re.match(r'DISPATCH #\d+ cs=(\w+) root=(\w+) groups=(\d+),(\d+),(\d+)', line):
            current = {'shader': m[1], 'groups': m.groups()[2:], 'found': {}, 'root': roots[m[2]]}
            passes.append(('pass', current))
        elif current is not None and (m := re.match(r'  param (\d+): (.*)', line)):
            table = current['root'][int(m[1])]
            if c := re.match(r'CBV .*data=(\S+)', m[2]):
                current['found'][64 + table[0][2]] = c[1]
        elif current is not None and (m := re.match(r'    \[(\d+)\] (SRV|UAV) (r\d+) ', line)):
            index = int(m[1])
            for kind, count, register in table:  # one range per table
                if kind == m[2] and index < count:
                    current['found'][register + index + (32 if kind == 'UAV' else 0)] = m[3]
        elif m := re.match(r'COPYTEXTURE (r\d+) \(type 0\) <- (r\d+) \(type 0\)', line):
            passes.append(('copy', m[1], m[2]))
        elif m := re.match(r'CLEARUAVUINT (r\d+) 0 0 ', line):  # two channels: the other two values are noise
            passes.append(('clear', m[1]))
        elif m := re.match(r'COPYBUFFER (r\d+)\+0 <- .* data=(\S+)', line):
            recipe.append(f'data {m[1]} {m[2]}')
            shutil.copy(capture / m[2], out / m[2])
        elif m := re.match(r'COPYTEXTURE (r\d+) \(type 0\) <- .*footprint offset 0 .* data=(\S+)', line):
            recipe.append(f'data {m[1]} {m[2]}')
            shutil.copy(capture / m[2], out / m[2])

    # lower_matrices.py reads a zero here.
    for name in {p[1]['found'][65] for p in passes if p[0] == 'pass' and 65 in p[1]['found']}:
        assert (capture / name).read_bytes()[lower_matrices.OPAQUE_ZERO * 16 + 12:][:4] == bytes(4), name
    shaders = sorted({p[1]['shader'] for p in passes if p[0] == 'pass'})
    with ThreadPoolExecutor() as pool:
        converted = dict(zip(shaders, pool.map(
            lambda s: convert(s, capture, out, '--matrices' in sys.argv), shaders)))
    for name in shaders:
        bindings, subgroup = converted[name]
        recipe.append(f'shader {name} {int(subgroup)} {len(bindings)} '
                      + ' '.join(f'{n} {k}' for n, k in sorted(bindings.items())))
    for p in passes:
        if p[0] != 'pass':
            recipe.append(' '.join(p))
            continue
        bindings, d = converted[p[1]['shader']][0], p[1]
        found = [(n, d['found'].get(n, '-')) for n, k in sorted(bindings.items()) if k != 'sampler']
        for n, name in found:
            if name.startswith('data_') and not (out / name).exists():
                shutil.copy(capture / name, out / name)
        recipe.append(f"pass {d['shader']} {' '.join(d['groups'])} {len(found)} " + ' '.join(f'{n} {r}' for n, r in found))
    (out / 'recipe.txt').write_text('\n'.join(recipe) + '\n')
    print(f'{len(shaders)} shaders, {sum(p[0] == "pass" for p in passes)} passes')


if __name__ == '__main__':
    main()
