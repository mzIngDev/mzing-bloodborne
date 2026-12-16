#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 bbport contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""The gestures menu without the motion-control icons, for this launch: Dommo's "Stripped down
gesture menu" (Nexus Mods, Bloodborne mod 30), as the edits of assets/menu_prompts/gesturetop.json
on the player's own menu/gesturetop.gfx.

    gestures_menu.py <game> --out <dir> [--on 0|1] [--over <another mod's gesturetop.gfx>]

--over (Mz UI 2K has its own gesturetop.gfx): the edits go into that file instead, part by part
(merge); the layer must then come after that mod's.

Prints the layer folder for mods.py --ui-mods (run.sh), or nothing when it is off or the game's
file is not the one the edits were made for (the game then keeps its own menu). Made once per
game file; the button prompts themselves are drawn live by the port (bbport_button_prompts).
"""
import argparse
import hashlib
import json
import os
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATCH = ROOT / 'assets' / 'menu_prompts' / 'gesturetop.json'


def apply_gestures(original, patch_path=PATCH):
    """The game's gesturetop.gfx with the edits of gesturetop.json."""
    patch = json.loads(Path(patch_path).read_text())
    if hashlib.sha256(original).hexdigest() != patch['original_sha256']:
        raise ValueError('menu/gesturetop.gfx is not the one the gestures patch was made for')
    out, at = bytearray(), 0
    for offset, length, data in patch['edits']:
        out += original[at:offset] + bytes.fromhex(data)
        at = offset + length
    out += original[at:]
    if hashlib.sha256(out).hexdigest() != patch['result_sha256']:
        raise ValueError('gestures patch gave an unexpected result')
    return bytes(out)


def gfx_tags(data):
    """(header, [each tag's bytes]) of a GFX file (an SWF with the signature GFX, uncompressed)."""
    bits = data[8] >> 3
    at = 8 + (5 + 4 * bits + 7) // 8 + 4  # RECT, frame rate, frame count
    header, tags = data[:at], []
    while at < len(data):
        code_length, = struct.unpack_from('<H', data, at)
        length, body = code_length & 63, at + 2
        if length == 63:
            length, = struct.unpack_from('<I', data, body)
            body += 4
        if body + length > len(data):
            raise ValueError('gesturetop.gfx is cut short')
        tags.append(data[at:body + length])
        at = body + length
    return header, tags


def merge(original, ours, theirs):
    """`theirs` (another mod of the same file) with the tags `ours` changed: each tag from whichever
    changed it. Both changing the same tag, or different tag lists, is refused."""
    _head, base = gfx_tags(original)
    _head, mine = gfx_tags(ours)
    header, other = gfx_tags(theirs)
    if not len(base) == len(mine) == len(other):
        raise ValueError("the other mod's gesturetop.gfx is laid out differently")
    tags = []
    for b, m, o in zip(base, mine, other):
        if m != b and o != b and m != o:
            raise ValueError("the other mod's gesturetop.gfx changes the same parts")
        tags.append(m if m != b else o)
    body = b''.join(tags)
    return header[:4] + struct.pack('<I', len(header) + len(body)) + header[8:] + body


def game_file(game, relative):
    """A file under the game's dvdroot_ps4/menu, whatever the case of its name."""
    folder = Path(game) / 'dvdroot_ps4'
    for part in ('menu', relative):
        match = [p for p in folder.iterdir() if p.name.casefold() == part] if folder.is_dir() else []
        if not match:
            raise FileNotFoundError(f'{relative} not found in the game')
        folder = match[0]
    return folder


def layer(game, out, over=None):
    """<out>/gestures-<key>/dvdroot_ps4/menu/gesturetop.gfx, made once per game file, patch and
    `over` (another mod's gesturetop.gfx the edits are merged into)."""
    base = game_file(game, 'gesturetop.gfx')
    digest = hashlib.sha256()
    for path in (Path(__file__), PATCH):
        digest.update(path.read_bytes())
    for path in (base, over) if over else (base,):
        stat = Path(path).stat()
        digest.update(f'{path}\0{stat.st_size}\0{stat.st_mtime_ns}\0'.encode())
    key = digest.hexdigest()[:16]
    folder = Path(out) / f'gestures-{key}'
    target = folder / 'dvdroot_ps4' / 'menu' / base.name
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + '.part')
        original = base.read_bytes()
        data = apply_gestures(original)
        partial.write_bytes(merge(original, data, Path(over).read_bytes()) if over else data)
        os.replace(partial, target)
    # Older results (another game folder, another patch) are dropped.
    for entry in Path(out).iterdir():
        if entry.name.startswith('gestures-') and entry != folder:
            shutil.rmtree(entry, ignore_errors=True)
    return folder


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--on', choices=('0', '1'), default='0')
    parser.add_argument('--over', type=Path, help="another mod's gesturetop.gfx (Mz UI 2K)")
    args = parser.parse_args(argv)
    if args.on != '1':
        print('')
        return
    try:
        args.out.mkdir(parents=True, exist_ok=True)
        over = args.over if args.over and args.over.is_file() else None
        print(layer(args.game, args.out, over))
    except (OSError, ValueError, KeyError) as error:
        print(f'Gestures menu: {error}; the game keeps its own', file=sys.stderr)
        print('')


if __name__ == '__main__':
    main()
