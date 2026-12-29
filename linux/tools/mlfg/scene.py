#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""A moving scene whose middle frames are known, for mlfg_bench --input / --dump.

    scene.py make <picture> <dir> <render WxH> <output WxH> [frames]
    scene.py check <picture> <dir> <render WxH> <output WxH> [frames]

The picture pans and a piece of it, nearer, moves the other way. "check" compares each output<F>.bin
with the real frame F - 0.5 (PSNR, dB) beside the plain average of its neighbours, and exits 1 if
the generated one is not at least 6 dB better.
"""
import sys

import numpy as np
from PIL import Image

PAN, OBJECT = (24, 6), (-30, 12)  # output pixels a frame


def sample(source, x, y):
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    at = lambda j, i: source[j % source.shape[0], i % source.shape[1]]
    return ((at(y0, x0) * (1 - fx) + at(y0, x0 + 1) * fx) * (1 - fy)
            + (at(y0 + 1, x0) * (1 - fx) + at(y0 + 1, x0 + 1) * fx) * fy)


def scene(source, width, height, out, t):
    """Colour and the object's mask at time t, at width x height pixels of an `out`-sized view."""
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    x, y = (x + 0.5) * out[0] / width - 0.5, (y + 0.5) * out[1] / height - 0.5
    cx, cy = out[0] * 0.6 + OBJECT[0] * t, out[1] * 0.45 + OBJECT[1] * t
    mask = ((x - cx) / (out[0] * 0.1)) ** 2 + ((y - cy) / (out[1] * 0.2)) ** 2 < 1
    back = sample(source, x + PAN[0] * t, y + PAN[1] * t)
    front = 255 - sample(source, x - OBJECT[0] * t + 700, y - OBJECT[1] * t + 300)
    return np.where(mask[..., None], front, back), mask


def psnr(a, b):
    return 10 * np.log10(255 ** 2 / np.mean((a.astype(np.float32) - b) ** 2))


def main():
    if len(sys.argv) < 6:
        sys.exit(__doc__)
    mode, picture, folder = sys.argv[1:4]
    (rw, rh), out = (tuple(map(int, a.split('x'))) for a in sys.argv[4:6])
    frames = int(sys.argv[6]) if len(sys.argv) > 6 else 5
    source = np.asarray(Image.open(picture).convert('RGB').resize(out), np.float32)
    good = True
    for f in range(frames):
        color, _ = scene(source, *out, out, f)
        if mode == 'make':
            rgba = np.full((out[1], out[0], 4), 255, np.uint8)
            rgba[..., :3] = color.round()
            rgba.tofile(f'{folder}/color{f}.bin')
            _, mask = scene(source, rw, rh, out, f)
            np.where(mask, 0.9, 0.995).astype(np.float32).tofile(f'{folder}/depth{f}.bin')
            motion = np.where(mask[..., None], [-OBJECT[0], -OBJECT[1]], PAN) * [rw / out[0], rh / out[1]]
            motion.astype(np.float16).tofile(f'{folder}/motion{f}.bin')
        elif f >= 2:
            made = np.fromfile(f'{folder}/output{f}.bin', np.uint8).reshape(out[1], out[0], 4)[..., :3]
            real, _ = scene(source, *out, out, f - 0.5)
            before, _ = scene(source, *out, out, f - 1)
            ours, average = psnr(made, real), psnr((before + color) / 2, real)
            print(f'frame {f - 0.5}: generated {ours:.2f} dB, average {average:.2f} dB')
            good &= ours > average + 6
            Image.fromarray(made).save(f'{folder}/output{f}.png')
    sys.exit(0 if good else 1)


if __name__ == '__main__':
    main()
