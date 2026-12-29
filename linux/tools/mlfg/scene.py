#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""A moving scene whose middle frames are known, for mlfg_bench --input / --dump.

    scene.py make <picture> <dir> <render WxH> <output WxH> [frames]
    scene.py check <picture> <dir> <render WxH> <output WxH> [frames]

With "hard" after the frames, things also move that the motion vectors and the depth say nothing of,
as a game's particles, fog and shadows do: bright specks, a drifting translucent cloud and a shadow.

The picture pans and a piece of it, nearer, moves the other way. "check" compares each output<F>.bin
with the real frame F - 0.5 (PSNR, dB) beside the plain average of its neighbours, and exits 1 if
the generated one is not at least 6 dB (hard: 2 dB) better.
"""
import sys

import numpy as np
from PIL import Image

PAN, OBJECT = (24, 6), (-30, 12)  # output pixels a frame
SPECK = np.array([255, 190, 90])


def sample(source, x, y):
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    at = lambda j, i: source[j % source.shape[0], i % source.shape[1]]
    return ((at(y0, x0) * (1 - fx) + at(y0, x0 + 1) * fx) * (1 - fy)
            + (at(y0 + 1, x0) * (1 - fx) + at(y0 + 1, x0 + 1) * fx) * fy)


def specks(rng, out, t):
    """Centre and radius of each."""
    return [(px * out[0] + vx * t, py * out[1] + vy * t, radius)
            for px, py, vx, vy, radius in rng.uniform([0, 0, -40, -30, 2], [1, 1, 40, 30, 6], (150, 5))]


def unannounced(color, x, y, out, t, lit):
    """The specks (if lit), cloud and shadow of the hard scene over `color`."""
    rng = np.random.default_rng(7)
    shadow = np.clip(1 - np.hypot(x - out[0] * 0.25 - 28 * t, (y - out[1] * 0.7) * 2) / (out[0] * 0.12), 0, 1)
    color = color * (1 - 0.6 * np.minimum(shadow * 3, 1))[..., None]
    cloud = sum(np.exp(-(((x - cx * out[0] + 22 * t) / (w * out[0])) ** 2 + ((y - cy * out[1] - 5 * t) / (w * out[0])) ** 2))
                for cx, cy, w in rng.uniform([0.1, 0.2, 0.02], [0.9, 0.8, 0.07], (12, 3)))
    color = color + (200 - color) * (0.5 * np.minimum(cloud, 1))[..., None]
    for cx, cy, radius in specks(rng, out, t) if lit else ():
        x0, y0 = int(max(cx - 9, 0)), int(max(cy - 9, 0))
        box = np.s_[y0:max(int(cy) + 10, 0), x0:max(int(cx) + 10, 0)]
        light = np.clip(radius - np.hypot(x[box] - cx, y[box] - cy), 0, 1)[..., None]
        color[box] += (SPECK - color[box]) * light
    return color


def scene(source, width, height, out, t, hard=False, lit=True):
    """Colour and the object's mask at time t, at width x height pixels of an `out`-sized view."""
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    x, y = (x + 0.5) * out[0] / width - 0.5, (y + 0.5) * out[1] / height - 0.5
    cx, cy = out[0] * 0.6 + OBJECT[0] * t, out[1] * 0.45 + OBJECT[1] * t
    mask = ((x - cx) / (out[0] * 0.1)) ** 2 + ((y - cy) / (out[1] * 0.2)) ** 2 < 1
    back = sample(source, x + PAN[0] * t, y + PAN[1] * t)
    front = 255 - sample(source, x - OBJECT[0] * t + 700, y - OBJECT[1] * t + 300)
    color = np.where(mask[..., None], front, back)
    return unannounced(color, x, y, out, t, lit) if hard else color, mask


def count_specks(made, dark, out, t):
    """How the generated frame has the specks that are alone: where they are, elsewhere (or double), or missing.
    `dark` is the real frame without them."""
    rng = np.random.default_rng(7)
    rng.uniform([0.1, 0.2, 0.02], [0.9, 0.8, 0.07], (12, 3))  # the clouds come first
    towards = SPECK - dark
    light = np.clip(((made - dark) * towards).sum(2) / np.maximum((towards ** 2).sum(2), 1), 0, 1)
    light[np.linalg.norm(towards, axis=2) < 60] = 0
    light[light < 0.15] = 0
    all_of_them, counts = specks(rng, out, t), dict.fromkeys(('in place', 'elsewhere', 'missing'), 0)
    y, x = np.mgrid[-40:41, -40:41]
    for cx, cy, radius in all_of_them:
        cx0, cy0 = round(cx), round(cy)
        if not (60 <= cx0 < out[0] - 60 and 60 <= cy0 < out[1] - 60):
            continue
        if sum(np.hypot(cx - a, cy - b) < 80 for a, b, _ in all_of_them) > 1:
            continue
        near = np.s_[cy0 - 40:cy0 + 41, cx0 - 40:cx0 + 41]
        here = np.hypot(x, y) <= radius
        if np.linalg.norm(towards[near], axis=2)[here].min() < 60:
            continue
        area = here.sum()
        if light[near][here].sum() > 0.6 * area:
            counts['in place'] += 1
        elif light[near].sum() > 0.25 * area:
            counts['elsewhere'] += 1
        else:
            counts['missing'] += 1
    return ', '.join(f'{v} {k}' for k, v in counts.items())


def psnr(a, b):
    return 10 * np.log10(255 ** 2 / np.mean((a.astype(np.float32) - b) ** 2))


def main():
    if len(sys.argv) < 6:
        sys.exit(__doc__)
    mode, picture, folder = sys.argv[1:4]
    (rw, rh), out = (tuple(map(int, a.split('x'))) for a in sys.argv[4:6])
    frames = int(sys.argv[6]) if len(sys.argv) > 6 else 5
    source = np.asarray(Image.open(picture).convert('RGB').resize(out), np.float32)
    hard = 'hard' in sys.argv[7:]
    good = True
    for f in range(frames):
        color, _ = scene(source, *out, out, f, hard)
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
            real, _ = scene(source, *out, out, f - 0.5, hard)
            before, _ = scene(source, *out, out, f - 1, hard)
            ours, average = psnr(made, real), psnr((before + color) / 2, real)
            print(f'frame {f - 0.5}: generated {ours:.2f} dB, average {average:.2f} dB')
            if hard:
                dark, _ = scene(source, *out, out, f - 0.5, hard, lit=False)
                print(f'specks: {count_specks(made, dark, out, f - 0.5)} (the real frame: {count_specks(real, dark, out, f - 0.5)})')
            good &= ours > average + (2 if hard else 6)
            Image.fromarray(made).save(f'{folder}/output{f}.png')
    sys.exit(0 if good else 1)


if __name__ == '__main__':
    main()
