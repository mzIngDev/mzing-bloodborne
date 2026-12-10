"""Makes mzing's icon (the blood moon of the launcher's art, round, on a dark rounded tile) as .ico
and .png from launcher/assets/background.jpg. Needs Pillow.
usage: make_icon.py launcher/bloodborne.ico launcher/bloodborne.png [linux/launcher/bloodborne.png (256 px)]"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ART = Path(__file__).resolve().parents[2] / 'launcher' / 'assets' / 'background.jpg'
MOON = (0.33, 0.04, 0.69, 0.68)  # the moon and the hunter, as fractions of the art
SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)  # what Windows asks for at 100-200 % scaling
TILE = (13, 16, 20, 255)  # the launcher's background


def icon(size):
    """The tile drawn four times as large and scaled down (smooth corners), the moon on it: a
    little larger at the smallest sizes, where every pixel counts, and sharpened there."""
    big = size * 4
    tile = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(tile).rounded_rectangle((0, 0, big - 1, big - 1), radius=round(big * 0.2), fill=TILE)
    tile = tile.resize((size, size), Image.LANCZOS)
    art = Image.open(ART).convert('RGBA')
    w, h = art.size
    side = round((MOON[2] - MOON[0]) * w)
    left, top = round(MOON[0] * w), round(MOON[1] * h)
    box = round(size * (0.86 if size <= 24 else 0.8))
    emblem = art.crop((left, top, left + side, top + side)).resize((box, box), Image.LANCZOS)
    round_mask = Image.new('L', (box * 4, box * 4), 0)
    ImageDraw.Draw(round_mask).ellipse((0, 0, box * 4 - 1, box * 4 - 1), fill=255)
    emblem.putalpha(round_mask.resize((box, box), Image.LANCZOS))
    if size <= 32:
        emblem = emblem.filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=1))
    tile.alpha_composite(emblem, ((size - emblem.width) // 2, (size - emblem.height) // 2))
    return tile


images = [icon(size) for size in SIZES]
images[-1].save(sys.argv[1], sizes=[(s, s) for s in SIZES], append_images=images[:-1])
icon(128).save(sys.argv[2])
if len(sys.argv) > 3:  # the Linux port's icon: the same, larger for the applications menu
    icon(256).save(sys.argv[3])
