#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""Cooperative matrices out of a SPIR-V compute shader, for GPUs without them (RDNA2 and older).

    lower_matrices.py <in.spv> <out.spv>

Made for what dxil-spirv writes for AMD's ML frame generation: 16x16 matrices of subgroup scope,
FP8 already emulated in FP16 (DXIL_SPIRV_CONFIG=wmma_rdna3_workaround). The result needs subgroups
of 32, 16-bit storage, FP16, VK_VALVE_shader_mixed_float_dot_product and VK_AMD_shader_ballot
(RADV has both from RDNA2 on).

A matrix becomes an array of this invocation's share of it, 8 elements. With s the invocation's number
in the subgroup, lane = s % 16, half = s / 16 and part = (half ^ lane / 8) * 8:
  use A (left):   half of row `lane`:                [k] -> (lane, part + k)
  use B (right):  half of one of the half's columns: [k] -> (part + k, half * 8 + lane % 8)
  accumulator:    row `lane` in the half's columns:  [c] -> (lane, half * 8 + c)
A product is 8 sums of 8 two-element dot products: 4 of this invocation's part of the row with the
same part of the columns, which the 8 lanes around hold (RDNA takes them inside the instruction,
DPP8), and 4 of the other part, which s ^ 16 holds of the row and s ^ 8 of the column. So every
element is read from memory once. The shaders only go through elements by
OpCooperativeMatrixLengthKHR, each on its own, so any share of a matrix does.

The driver must not merge what two products take of the same matrix: the 64 values would stay in
registers between them, and they do not fit. So every load's address, and a matrix used again, is
first "changed" with a zero that the driver cannot see (after the constants' data in the
CsTensorSizes block, vec4 OPAQUE_ZERO) times a number of its own. (Volatile loads would do for the
addresses, but they skip the GPU's first cache.)
"""
import re
import subprocess
import sys

LENGTH = {0: 8, 1: 8, 2: 8}  # by the matrix's use: A, B, accumulator
OPAQUE_ZERO = 91  # the block's last vec4
SIZE = {'float': 4, 'half': 2, 'uchar': 1}


def split(line):
    m = re.match(r'\s*(?:(%\S+) = )?(Op\w+)\s*(.*)', line)
    return (m[1], m[2], m[3].split()) if m else (None, '', [])


def lower(text):
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith(';')]
    defs = {}
    for line in lines:
        result, op, args = split(line)
        if result:
            defs[result] = (op, args)

    def constant(name):
        op, args = defs[name]
        assert op == 'OpConstant', name
        return int(args[1])

    matrices = {}  # type -> (component, use)
    for name, (op, args) in defs.items():
        if op == 'OpTypeCooperativeMatrixKHR':
            assert constant(args[2]) == constant(args[3]) == 16 and constant(args[1]) == 3
            matrices[name] = (args[0][1:], constant(args[4]))
    if not matrices:
        return text

    fresh = iter(range(1, 1 << 30))
    new = lambda prefix='x': f'%lm_{prefix}{next(fresh)}'
    early, globals_, functions, annotations, helpers = [], [], [], [], {}
    numbers = {}

    def number(value):
        if value not in numbers:
            numbers[value] = f'%lm_u{value}'
            globals_.append(f'%lm_u{value} = OpConstant %uint {value}')
        return numbers[value]

    # The variables that matrices are read from and written to, seen as arrays of the component.
    views, retyped = {}, {}

    def view(buffer, component):
        """(pointer type, variable or None for the original, bytes of one of its elements)."""
        pointer_type = defs[buffer][1][0]
        storage, pointee = defs[pointer_type][1]
        if storage == 'Workgroup':
            if component == 'float':
                return '%_ptr_Workgroup_uint', buffer, 4
            assert component == 'half'
            retyped[buffer] = pointee
            return '%lm_ptr_wg_half', buffer, 2
        if (buffer, component) not in views:
            name = f'%lm_{buffer[1:]}_{component}'
            # shortcut: v4uint from any word on is an array whose elements overlap (stride 4), against
            # SPIR-V's layout rules; RADV takes it. Another driver would need buffer device addresses.
            size = SIZE.get(component, 4)
            if component == 'uchar':
                views[buffer, component] = ('%_ptr_StorageBuffer_uchar', buffer, 1)
                return views[buffer, component]
            annotations.extend([
                f'OpDecorate {name}_a ArrayStride {size}', f'OpMemberDecorate {name}_s 0 Offset 0',
                f'OpDecorate {name}_s Block', f'OpDecorate {name} Aliased'])
            for line in lines:
                _, op, args = split(line)
                if op == 'OpDecorate' and args[0] == buffer and args[1] in ('DescriptorSet', 'Binding', 'NonWritable'):
                    annotations.append(' '.join(['OpDecorate', name, *args[1:]]))
            globals_.extend([
                f'{name}_a = OpTypeRuntimeArray %{component}', f'{name}_s = OpTypeStruct {name}_a',
                f'{name}_p = OpTypePointer StorageBuffer {name}_s',
                f'{name}_e = OpTypePointer StorageBuffer %{component}',
                f'{name} = OpVariable {name}_p StorageBuffer'])
            views[buffer, component] = (f'{name}_e', name, size)
        return views[buffer, component]

    def function(key, result, parameters, body):
        """The helper `key`, made once: body(emit, parameter names) returns the value's name."""
        if key not in helpers:
            name = new('f')
            signature = (result, *parameters)
            if signature not in helpers:
                helpers[signature] = new('ft')
                globals_.append(' '.join([f'{helpers[signature]} = OpTypeFunction', result, *parameters]))
            names = [new('p') for _ in parameters]
            out = [f'{name} = OpFunction {result} None {helpers[signature]}']
            out += [f'{n} = OpFunctionParameter {t}' for n, t in zip(names, parameters)]
            out.append(f'{new("l")} = OpLabel')

            def emit(op, type_, *args):
                n = new()
                out.append(' '.join([f'{n} = {op} {type_}', *args]))
                return n
            value = body(emit, names, out)
            out += [f'OpReturnValue {value}' if value else 'OpReturn', 'OpFunctionEnd']
            functions.extend(out)
            helpers[key] = name
        return helpers[key]

    def place(emit):
        """The lane, the half's first column and the first element of the part."""
        s = emit('OpLoad', '%uint', '%lm_SubgroupInvocation')
        first = emit('OpBitwiseAnd', '%uint', emit('OpShiftRightLogical', '%uint', s, number(1)), number(8))
        part = emit('OpBitwiseAnd', '%uint', emit('OpBitwiseXor', '%uint', first, s), number(8))
        return emit('OpBitwiseAnd', '%uint', s, number(15)), first, part

    def element(emit, pointer, variable, size, base, stride, layout, row, column, width):
        """The pointer to (row, column) of a matrix at byte `base`."""
        major, minor = (row, column) if layout == 0 else (column, row)
        at = emit('OpIAdd', '%uint', base, emit('OpIMul', '%uint', major, stride))
        at = emit('OpIAdd', '%uint', at, emit('OpIMul', '%uint', minor, number(width)))
        if size > 1:
            at = emit('OpShiftRightLogical', '%uint', at, number(size // 2))
        workgroup = 'ptr_wg' in pointer or 'Workgroup' in pointer
        return emit('OpAccessChain', pointer, variable, *([] if workgroup else [number(0)]), at)

    def words(emit, variable, at, type_, component):
        """The 8 elements that follow byte `at` of a storage buffer, by 16-byte loads."""
        vector = f'v{2 * SIZE[component]}uint'
        name = f'%lm_{variable[1:]}_{vector}'
        if (variable, vector) not in views:
            view(variable, vector)
        at = emit('OpShiftRightLogical', '%uint', at, number(2))
        count = 2 * SIZE[component]  # words
        p = emit('OpAccessChain', f'{name}_e', name, number(0), at)
        loaded = emit('OpLoad', '%v4uint' if count == 4 else '%v2uint', p, 'NonPrivatePointer')
        per_word = 4 // SIZE[component]
        elements = []
        for i in range(count):
            vector = emit('OpBitcast', f'%v{per_word}{component}', emit('OpCompositeExtract', '%uint', loaded, str(i)))
            elements += [emit('OpCompositeExtract', f'%{component}', vector, str(e)) for e in range(per_word)]
        return emit('OpCompositeConstruct', type_, *elements)

    def coordinates(emit, use):
        lane, first, part = place(emit)
        if use == 2:
            return [(lane, emit('OpIAdd', '%uint', first, number(c))) for c in range(8)]
        inner = [emit('OpIAdd', '%uint', part, number(k)) for k in range(8)]
        if use == 0:
            return [(lane, k) for k in inner]
        column = emit('OpIAdd', '%uint', first, emit('OpBitwiseAnd', '%uint', lane, number(7)))
        return [(k, column) for k in inner]

    def memory(pointer):
        """(variable, name of its byte offset, instructions for it, bytes per pointer element)."""
        op, args = defs[pointer]
        assert op in ('OpAccessChain', 'OpInBoundsAccessChain'), pointer
        storage, pointee = defs[args[0]][1]
        return args[1], args[-1], SIZE['float' if pointee == '%uint' else pointee[1:]]

    def value_type(name):
        op, args = defs[name]
        return args[0]

    uses = {}
    for line in lines:
        for a in split(line)[2]:
            uses[a] = uses.get(a, 0) + 1
    copies, main, block = 0, False, next(r for r, (o, a) in defs.items() if o == 'OpVariable' and r == '%CsTensorSizes')
    out, entry = [], None
    for line in lines:
        result, op, args = split(line)
        if op == 'OpTypeCooperativeMatrixKHR':
            component, use = matrices[result]
            count = f'%lm_n{LENGTH[use]}'
            if not any(l.startswith(count + ' ') for l in out):
                out.append(f'{count} = OpConstant %uint {LENGTH[use]}')
            out.append(f'{result} = OpTypeArray %{component} {count}')
        elif op == 'OpCapability' and args[0] in ('CooperativeMatrixKHR',):
            out += ['OpCapability StorageBuffer16BitAccess', 'OpCapability DotProductFloat16AccFloat32VALVE']
        elif op == 'OpExtension' and 'cooperative_matrix' in args[0]:
            out += ['OpExtension "SPV_VALVE_mixed_float_dot_product"', 'OpExtension "SPV_AMD_shader_ballot"']
        elif op == 'OpMemoryModel':
            out += ['%lm_ballot = OpExtInstImport "SPV_AMD_shader_ballot"', line]
        elif op == 'OpEntryPoint':
            entry = len(out)
            out.append(line)
        elif op == 'OpConstantComposite' and args[0] in matrices:
            out.append(' '.join([f'{result} = OpConstantComposite {args[0]}',
                                 *[args[1]] * LENGTH[matrices[args[0]][1]]]))
        elif op == 'OpCooperativeMatrixLengthKHR':
            out.append(f'{result} = OpCopyObject %uint {number(LENGTH[matrices[args[1]][1]])}')
        elif op in ('OpFConvert', 'OpFAdd', 'OpMatrixTimesScalar') and args[0] in matrices:
            component, use = matrices[args[0]]
            parts = []
            for i in range(LENGTH[use]):
                given = []
                for a in args[1:]:
                    t = value_type(a)
                    if t in matrices:
                        given.append(new())
                        out.append(f'{given[-1]} = OpCompositeExtract %{matrices[t][0]} {a} {i}')
                    else:
                        given.append(a)
                parts.append(new())
                scalar = 'OpFMul' if op == 'OpMatrixTimesScalar' else op
                out.append(' '.join([f'{parts[-1]} = {scalar} %{component}', *given]))
            out.append(' '.join([f'{result} = OpCompositeConstruct {args[0]}', *parts]))
        elif op in ('OpCooperativeMatrixLoadKHR', 'OpCooperativeMatrixStoreKHR'):
            load = op.startswith('OpCooperativeMatrixLoad')
            type_ = args[0] if load else value_type(args[1])
            pointer = args[1] if load else args[0]
            component, use = matrices[type_]
            layout, stride = constant(args[2]), args[3]
            variable, offset, unit = memory(pointer)
            storage = defs[defs[variable][1][0]][1][0] == 'StorageBuffer'
            if load and storage and use == layout and use < 2:
                chain, seen, size = None, None, 0
            else:
                chain, seen, size = view(variable, component)

            def body(emit, names, code):
                base, step = names[0], names[1]
                if unit > 1:
                    base, step = (emit('OpIMul', '%uint', n, number(unit)) for n in (base, step))
                raw = '%uint' if chain and chain == '%_ptr_Workgroup_uint' else f'%{component}'
                operands = [] if not storage else ['NonPrivatePointer']
                if load and storage and use == layout and use < 2:
                    row, column = coordinates(emit, use)[0]
                    major, minor = (row, column) if use == 0 else (column, row)
                    at = emit('OpIAdd', '%uint', base, emit('OpIMul', '%uint', major, step))
                    at = emit('OpIAdd', '%uint', at, emit('OpIMul', '%uint', minor, number(SIZE[component])))
                    return words(emit, variable, at, type_, component)
                if load:
                    values = []
                    for row, column in coordinates(emit, use):
                        p = element(emit, chain, seen, size, base, step, layout, row, column, SIZE[component])
                        v = emit('OpLoad', raw, p, *operands)
                        values.append(v if raw != '%uint' else emit('OpBitcast', '%float', v))
                    return emit('OpCompositeConstruct', type_, *values)
                for i, (row, column) in enumerate(coordinates(emit, use)):
                    v = emit('OpCompositeExtract', f'%{component}', names[2], str(i))
                    p = element(emit, chain, seen, size, base, step, layout, row, column, SIZE[component])
                    if raw == '%uint':
                        v = emit('OpBitcast', '%uint', v)
                    code.append(' '.join(['OpStore', p, v, *operands]))
                return None

            key = (load, type_, variable, layout, unit)
            if load:
                if storage and use == layout and use < 2:
                    copies += 1
                    out += [f'{result}_z = OpIMul %uint %lm_hidden {number(copies)}',
                            f'{result}_o = OpIAdd %uint {offset} {result}_z']
                    offset = f'{result}_o'
                out.append(f'{result} = OpFunctionCall {type_} '
                           f'{function(key, type_, ["%uint", "%uint"], body)} {offset} {stride}')
            else:
                out.append(f'{new()} = OpFunctionCall %void '
                           f'{function(key, "%void", ["%uint", "%uint", type_], body)} {offset} {stride} {args[1]}')
        elif op == 'OpCooperativeMatrixMulAddKHR':
            assert len(args) == 4, 'matrix operands'
            types = [value_type(a) for a in args[1:]]
            assert [matrices[t][1] for t in types] == [0, 1, 2] and types[2] == args[0]
            assert [matrices[t][0] for t in types] == ['half', 'half', 'float']

            source = defs.get(args[2], ('',))[0]
            again = uses[args[2]] > 1 or source not in ('OpCooperativeMatrixLoadKHR', 'OpFunctionCall')
            if again:
                copies += 1
                hidden = new('h')
                out.append(f'{hidden} = OpIMul %uint %lm_hidden {number(copies)}')

            def body(emit, names, code):
                def pairs(matrix):
                    return [emit('OpCompositeConstruct', '%v2half', *[
                        emit('OpCompositeExtract', '%half', matrix, str(2 * p + e)) for e in (0, 1)]) for p in range(4)]
                left = pairs(names[0])
                right = [emit('OpBitcast', '%uint', v) for v in pairs(names[1])]
                if again:
                    right = [emit('OpBitwiseOr', '%uint', v, names[3]) for v in right]

                def swizzle(value, mask):
                    return emit('OpExtInst', '%uint', '%lm_ballot', 'SwizzleInvocationsMaskedAMD', value, mask)
                left += [emit('OpBitcast', '%v2half', swizzle(emit('OpBitcast', '%uint', v), '%lm_other16')) for v in left]
                right += [swizzle(v, '%lm_other8') for v in right]
                sums = []
                for c in range(8):
                    total = emit('OpCompositeExtract', '%float', names[2], str(c))
                    for p in range(8):
                        shared = emit('OpBitcast', '%v2half', swizzle(right[p], f'%lm_share{c}'))
                        total = emit('OpFDot2MixAcc32VALVE', '%float', shared, left[p], total)
                    sums.append(total)
                return emit('OpCompositeConstruct', types[2], *sums)

            out.append(' '.join([f'{result} = OpFunctionCall {args[0]}',
                                 function(('mul', again, *types), args[0], [*types, *['%uint'] * again], body), *args[1:],
                                 *([hidden] if again else [])]))
        else:
            out.append(line)
            main = main or (op == 'OpFunction' and result == '%main')
            if main and op == 'OpBranch' or op == 'OpBranchConditional' and main:
                main = None  # the first block of main, after its variables
                out[-1:] = [f'%lm_hidden_p = OpAccessChain %_ptr_Uniform_v4float {block} {number(0)} {number(OPAQUE_ZERO)}',
                            '%lm_hidden_v = OpLoad %v4float %lm_hidden_p',
                            '%lm_hidden_f = OpCompositeExtract %float %lm_hidden_v 3',
                            '%lm_hidden = OpBitcast %uint %lm_hidden_f', line]

    # A workgroup array that only passes matrices of halves: an array of halves (two invocations
    # would write the two halves of one word), its pointers gone with the matrix instructions.
    if retyped:
        globals_[:0] = ['%lm_ptr_wg_half = OpTypePointer Workgroup %half']
    dead = set()
    for name, array in retyped.items():
        assert constant(defs[array][1][1])
        chains = [r for r, (o, a) in defs.items() if o.endswith('AccessChain') and a[1] == name]
        dead.update(chains)
        # The whole array is 8 KB, which limits the groups the GPU runs at once; each subgroup uses 1 KB.
        words = 256 * int(re.search(r'LocalSize 32 1 (\d+)', text)[1])
        assert words <= constant(defs[array][1][1])
        at = next(i for i, l in enumerate(out) if l.strip().startswith(f'{name} = OpVariable'))
        n = name[1:]
        out[at] = '\n'.join([f'%lm_{n}_n = OpConstant %uint {2 * words}', f'%lm_{n}_a = OpTypeArray %half %lm_{n}_n',
                             f'%lm_{n}_p = OpTypePointer Workgroup %lm_{n}_a',
                             f'{name} = OpVariable %lm_{n}_p Workgroup'])
    used = {a for l in out for a in split(l)[2]}
    assert not dead & used, dead & used
    out = [l for l in out if split(l)[0] not in dead]

    if '%_ptr_Input_uint' not in defs:
        globals_[:0] = ['%_ptr_Input_uint = OpTypePointer Input %uint']
    for name, type_ in (('%v4uint', '%uint 4'), ('%v2uint', '%uint 2'), ('%v4uchar', '%uchar 4'), ('%_ptr_Uniform_v4float', None)):
        if name not in defs and type_:
            early.append(f'{name} = OpTypeVector {type_}')
        assert name in defs or type_, name
    vector = next((r for r, (o, a) in defs.items() if o == 'OpTypeVector' and a == ['%uint', '3']), None)
    if vector is None:
        vector = '%lm_v3uint'
        globals_.append('%lm_v3uint = OpTypeVector %uint 3')
    if '%v2half' not in defs:
        early.append('%v2half = OpTypeVector %half 2')
    shares = [f'%lm_share{i} = OpConstantComposite {vector} {number(24)} {number(i)} {number(0)}' for i in range(8)]
    shares += [f'%lm_other{n} = OpConstantComposite {vector} {number(31)} {number(0)} {number(n)}' for n in (8, 16)]
    globals_.extend(shares)
    globals_.append('%lm_SubgroupInvocation = OpVariable %_ptr_Input_uint Input')
    annotations.append('OpDecorate %lm_SubgroupInvocation BuiltIn SubgroupLocalInvocationId')
    extra = ' '.join(['%lm_SubgroupInvocation', *[v[1] for (b, _), v in views.items() if v[1] != b]])
    aliased = {b for (b, _), v in views.items() if v[1] != b}
    out[entry] += ' ' + extra
    result = []
    declared, decorated = False, False
    if not any('OpCapability GroupNonUniform' == ' '.join(l.split()) for l in out):
        result.append('OpCapability GroupNonUniform')
    for line in out:
        name, op, args = split(line)
        if op == 'OpDecorate' and args[0] in aliased and args[1] == 'Restrict':
            line = f'OpDecorate {args[0]} Aliased'
        if not decorated and op.startswith('OpType'):
            result += annotations
            decorated = True
        if not declared and op == 'OpFunction':
            result += early + globals_
            declared = True
        result.append(line)
    return '\n'.join(result + functions) + '\n'


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    text = subprocess.run(['spirv-dis', '--no-header', sys.argv[1]], check=True, capture_output=True, text=True).stdout
    subprocess.run(['spirv-as', '--target-env', 'vulkan1.3', '-', '-o', sys.argv[2]], input=lower(text), text=True, check=True)


if __name__ == '__main__':
    main()
