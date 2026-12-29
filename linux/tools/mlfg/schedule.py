#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""Orders a recipe's passes so that as few as possible wait for others.

    schedule.py <recipe dir> <trace> <out dir>

<trace> is mlfg_bench --trace's list for the same recipe (trace_recipe.py). Out go the passes with no
effect: those that write nothing, or only what is never read. The rest run together unless one
touches what another writes; `wait` lines in the recipe say where to wait. What the passes touch
depends on the network's size only, so an order serves for every frame.
"""
import shutil
import sys
from pathlib import Path

import numpy as np


def touched_images(step):
    """The images a step reads and those it writes."""
    if step[0] != 'pass':
        return set(step[2:3]), {step[1]}
    names = {(int(b), n) for b, n in zip(step[6::2], step[7::2]) if n not in ('r0', 'r1') and not n.startswith('data_')}
    # A storage image may be read too.
    return {n for _, n in names}, {n for b, n in names if 32 <= b < 64}


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    source, out = Path(sys.argv[1]), Path(sys.argv[3])
    lines = (source / 'recipe.txt').read_text().splitlines()
    marks = [i for i, l in enumerate(lines) if l.startswith('mark frame')]
    frames = [[l for l in lines[a:b] if l.split()[0] in ('pass', 'copy', 'blit', 'clear')]
              for a, b in zip(marks, marks[1:] + [None])]
    steps = [l.split() for l in frames[-1]]
    # The same passes in every frame, though some images take turns.
    shape = [[s[:5] if s[0] == 'pass' else s[0] for s in map(str.split, f)] for f in frames]
    assert all(s == shape[-1] for s in shape)

    traced = [l.split() for l in Path(sys.argv[2]).read_text().splitlines()]
    size = max(int(t[3]) for t in traced)
    reads, writes = (np.zeros((len(steps), size), bool) for _ in range(2))
    for step, kind, a, b in traced:
        (reads if kind == 'R' else writes)[int(step), int(a):int(b)] = True
    # From the end: a write is of use if something reads it before it is written again. Twice, as at
    # some sizes a frame reads what the one before left.
    alive = np.zeros(size, bool)
    for _ in range(2):
        useful = []
        for n in reversed(range(len(steps))):
            if steps[n][0] != 'pass' or touched_images(steps[n])[1] or (writes[n] & alive).any():
                useful.insert(0, n)
                alive &= ~writes[n]
                alive |= reads[n]

    known = {}  # by the images' names, which take turns

    def levels(images):
        level = {}
        for n in useful:
            touched, (seen, changed) = reads[n] | writes[n], images[n]
            level[n] = 0
            for m in list(level)[:-1]:
                if level[m] >= level[n] and (
                        images[m][1] & (seen | changed) or images[m][0] & changed
                        or (writes[m] & touched).any() or (reads[m] & writes[n]).any()):
                    level[n] = level[m] + 1
        return level

    shutil.copytree(source, out, dirs_exist_ok=True)
    result = lines[:marks[0]]
    for f, frame in enumerate(frames):
        result.append(f'mark frame{f}')
        images = tuple(tuple(map(frozenset, touched_images(l.split()))) for l in frame)
        level = known[images] = known.get(images) or levels(images)
        order = sorted(useful, key=lambda n: level[n])
        for n, before in zip(order, [None] + order):
            if before is not None and level[n] != level[before]:
                result.append('wait')
            result.append(frame[n])
    used = {l.split()[1] for l in result if l.startswith('pass')}
    result = [l for l in result if not l.startswith('shader') or l.split()[1] in used]
    for f in (out / 'shaders').glob('*.spv'):
        if f.stem not in used:
            f.unlink()
    (out / 'recipe.txt').write_text('\n'.join(result) + '\n')
    print(f'{len(steps)} steps: {len(useful)} of use, {level[order[-1]] + 1} levels')


if __name__ == '__main__':
    main()
