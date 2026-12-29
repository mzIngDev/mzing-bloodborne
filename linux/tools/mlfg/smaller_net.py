#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""ML frame generation with the network at a smaller size than the frames.

    smaller_net.py <recipe dir at the network's size> <out dir> <frame WxH>

The network only makes flows and blending weights at a quarter and an eighth of its frames' size; its
last pass warps the frames with them. So the passes run on a reduced copy of the frames, and the
last one, its weights' scale changed, on the frames themselves. Both sides of the network's size should
be multiples of 64: otherwise its layers halve unevenly
and more passes must wait for others (schedule.py). 1024x576 is the cleanest.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

FINAL = 'c7cf20f1dc516990'  # AMD's last pass (ML frame generation 4.0.2)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    width, height = map(int, sys.argv[3].split('x'))
    shutil.copytree(source, out, dirs_exist_ok=True)
    lines = (source / 'recipe.txt').read_text().splitlines()
    roles = {l.split()[5]: l.split() for l in lines if l.startswith('image')}
    color, small_output = roles['color'][1], roles['output'][1]
    net = [int(v) for v in roles['color'][2:4]]
    previous = next(l.split()[1] for l in lines if re.match(rf'copy \S+ {color}$', l))

    spv = str(out / 'shaders' / f'{FINAL}.spv')
    version = Path(spv).read_bytes()[4:8]  # as it was: from 1.4 on the interface lists more
    text = subprocess.run(['spirv-dis', '--no-header', spv], check=True, capture_output=True, text=True).stdout
    assert len(re.findall(r'OpFMul %float %\w+ %float_0_25\b', text)) == 2 == len(re.findall(r'= .*%float_0_25\b', text))
    # The first product is x's, the second y's: the sizes' shapes may differ a little.
    text = text.replace('%float_0_25 = OpConstant %float 0.25', f'%net_x = OpConstant %float {0.25 * net[0] / width!r}\n'
                        f'%net_y = OpConstant %float {0.25 * net[1] / height!r}')
    text = re.sub(r'%float_0_25\b', '%net_x', text, count=1)
    text = re.sub(r'%float_0_25\b', '%net_y', text, count=1)
    subprocess.run(['spirv-as', '--target-env', f'spv{version[2]}.{version[1]}', '-', '-o', spv], input=text, text=True, check=True)

    result = []
    for line in lines:
        w = line.split()
        if w[0] == 'image' and w[5] in ('color', 'output'):
            result += [f'image {w[1]} {w[2]} {w[3]} {w[4]} -', f'image full_{w[5]} {width} {height} {w[4]} {w[5]}']
            if w[5] == 'color':
                result.append(f'image full_previous {width} {height} {w[4]} -')
        elif w[0] == 'pass' and w[1] == FINAL:
            names = {previous: 'full_previous', color: 'full_color', small_output: 'full_output'}
            bound = [names.get(x, x) for x in w[6:]]
            result.append(' '.join([*w[:2], str((width + 7) // 8), str((height + 7) // 8), *w[4:6], *bound]))
        else:
            result.append(line)
            if line.startswith('mark frame'):
                result.append(f'blit {color} full_color')
            elif w[:3] == ['copy', previous, color]:
                result.append('copy full_previous full_color')
    (out / 'recipe.txt').write_text('\n'.join(result) + '\n')


if __name__ == '__main__':
    main()
