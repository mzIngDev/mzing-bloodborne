#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""A game's own frames as a test of frame generation: every other one is left out and generated.

    game_scene.py make <dump> <dir> <render WxH> <first-last>...
    game_scene.py check <dump> <dir of the outputs> <first-last>...

<dump> holds frames recorded in a row, at a fixed step (fNNN_hudless / _motion / _depth, seq.txt); each
range is a scene. "make" writes mlfg_bench's inputs from each scene's even frames and cameras.txt
(MLFG_CAMERAS). With STEP=4 in the environment one frame of every four is given instead of two (30 to
60 FPS from frames recorded at 120), and the middle one is compared. "check" compares each generated frame with the real one that was left out.
"""
import glob
import multiprocessing
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np


FORK = multiprocessing.get_context("fork")
STEP = int(os.environ.get('STEP', 2))


def load(dump, n, name, dtype, channels):
    path = glob.glob(f'{dump}/f{n:03d}_{name}_*.raw')[0]
    w, h = map(int, path.rsplit('_', 2)[1].split('x'))
    data = np.fromfile(path, dtype)
    return data.reshape(h, w, channels) if channels > 1 else data.reshape(h, w)


def color(dump, n):
    return load(dump, n, 'hudless', np.uint8, 4)[..., [2, 1, 0, 3]]


def frames(ranges):
    """(captured frame, first of its scene) for each input."""
    out = []
    for r in ranges:
        a, b = map(int, r.split('-'))
        out += [(n, n == a) for n in range(a, b + 1, STEP)]
    return out


def write_input(job):
    dump, folder, (w, h), f, n, first = job
    color(dump, n).tofile(f'{folder}/color{f}.bin')
    motion = load(dump, n, 'motion', np.float16, 2).astype(np.float32)
    depth = load(dump, n, 'depth', np.float32, 1)
    height, width = depth.shape
    if not first:
        # As far back as the last input: this frame's motion and then the ones before, where it came from.
        y, x = np.mgrid[0:height, 0:width]
        for back in range(1, STEP):
            px = np.clip(np.rint(x + motion[..., 0]), 0, width - 1).astype(int)
            py = np.clip(np.rint(y + motion[..., 1]), 0, height - 1).astype(int)
            motion = motion + load(dump, n - back, 'motion', np.float16, 2)[py, px]
    rows = ((np.arange(h) + 0.5) * height / h).astype(int)[:, None]
    columns = ((np.arange(w) + 0.5) * width / w).astype(int)[None]
    (motion[rows, columns] * [w / width, h / height]).astype(np.float16).tofile(f'{folder}/motion{f}.bin')
    depth[rows, columns].tofile(f'{folder}/depth{f}.bin')


def ssim(a, b):
    """Of the luma, in 8x8 blocks."""
    h, w = (s // 8 * 8 for s in a.shape[:2])
    a, b = ((c[:h, :w] @ np.float32([0.299, 0.587, 0.114])).reshape(h // 8, 8, w // 8, 8) for c in (a, b))
    over = (1, 3)
    ma, mb = a.mean(over), b.mean(over)
    covariance = (a * b).mean(over) - ma * mb
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return ((2 * ma * mb + c1) * (2 * covariance + c2) / ((ma ** 2 + mb ** 2 + c1) * (a.var(over) + b.var(over) + c2))).mean()


def measure(job):
    dump, folder, f, n = job
    real = color(dump, n - STEP // 2)[..., :3].astype(np.float32)
    made = np.fromfile(f'{folder}/output{f}.bin', np.uint8).reshape(real.shape[0], real.shape[1], 4)[..., :3].astype(np.float32)
    a, b = (color(dump, m)[..., :3].astype(np.float32) for m in (n - STEP, n))
    error = ((made - real) ** 2).mean(2)
    # Where the frames around differ from the real one: what moves or changes, still parts left out.
    moving = np.maximum(np.abs(a - real).max(2), np.abs(b - real).max(2)) > 12
    # The worst blocks, which the eye finds first.
    h, w = (s // 16 * 16 for s in error.shape)
    blocks = np.sort(error[:h, :w].reshape(h // 16, 16, w // 16, 16).mean((1, 3)).ravel())
    return error.mean(), error[moving].mean() if moving.any() else 0, blocks[-len(blocks) // 100:].mean(), ssim(made, real)


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    mode, dump, folder = sys.argv[1:4]
    Path(folder).mkdir(parents=True, exist_ok=True)
    if mode == 'make':
        size, inputs = tuple(map(int, sys.argv[4].split('x'))), frames(sys.argv[5:])
        lines = [l.split() for l in Path(dump, 'seq.txt').read_text().splitlines()]
        with open(f'{folder}/cameras.txt', 'w') as out:
            for n, first in inputs:
                s = lines[n]
                at = s.index('jitter')
                rw, rh = map(float, s[s.index('render') + 1:][:2])
                jitter = float(s[at + 1]) / rw, float(s[at + 2]) / rh
                out.write(' '.join(map(str, [int(first), *jitter, s[at + 4], s[at + 6], *s[at + 7:at + 19]])) + '\n')
        with ProcessPoolExecutor(8, FORK) as pool:
            list(pool.map(write_input, [(dump, folder, size, f, n, first) for f, (n, first) in enumerate(inputs)]))
        print(len(inputs), 'inputs')
        return
    f = 0
    for r in sys.argv[4:]:
        inputs = frames([r])
        with ProcessPoolExecutor(8, FORK) as pool:
            result = np.array(list(pool.map(measure, [(dump, folder, f + i, n) for i, (n, first) in enumerate(inputs) if not first])))
        f += len(inputs)
        db = 10 * np.log10(255 ** 2 / np.maximum(result[:, :3].mean(0), 1e-3))
        print(f'{r}: whole {db[0]:.2f} dB, what moves {db[1]:.2f} dB, worst 1% {db[2]:.2f} dB, SSIM {result[:, 3].mean():.4f}')


if __name__ == '__main__':
    main()
