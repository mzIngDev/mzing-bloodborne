#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 bbport contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""The game's settings screen with a page of nine rows for the port's own pages, for this launch.

    option_pages.py <game> --out <dir>

menu/optionsetting.gfx has pages of six value rows at most. The Windows port adds a copy of the
Controls page with nine (windows/scripts/pc_menu.py, pc_pages) and makes the System menu's list
taller (quit_menu.py, taller_list): the same edits here, on the player's own file. The package holds
those scripts beside this one; a checkout has them in windows/scripts. The renderer library opens
the page (gpu/shim/bbport_game_menu.cpp, BB_MENU_PAGE=1 from run.sh).

Prints the layer folder for mods.py --ui-mods (run.sh), or nothing when the game's file is not as
expected (the port's pages then keep six rows). Made once per game file.
"""
import argparse
import hashlib
import os
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOWS = HERE.parent.parent / 'windows' / 'scripts'
if not (HERE / 'pc_menu.py').is_file():
    sys.path.append(str(WINDOWS))
sys.path.insert(0, str(HERE))
import pc_menu  # noqa: E402
import quit_menu  # noqa: E402
from gestures_menu import game_file  # noqa: E402

TITLE = 113020       # the Controls page's title text: the port answers it with the open page's name
SYSTEM_ROWS = 9      # the System menu in the world: the game's five, the port's three pages and exit


def edited(data):
    """optionsetting.gfx with the port's page and the taller System menu."""
    data = pc_menu.pc_pages(data, titles=[TITLE]) or data
    while (taller := quit_menu.taller_list(data, rows_wanted=SYSTEM_ROWS)) is not None:
        data = taller
    return data


def layer(game, out):
    """<out>/pages-<key>/dvdroot_ps4/menu/optionsetting.gfx, made once per game file and scripts."""
    base = game_file(game, 'optionsetting.gfx')
    stat = base.stat()
    digest = hashlib.sha256(f'{base}\0{stat.st_size}\0{stat.st_mtime_ns}\0'.encode())
    for module in (__file__, pc_menu.__file__, quit_menu.__file__):
        digest.update(Path(module).read_bytes())
    folder = Path(out) / f'pages-{digest.hexdigest()[:16]}'
    target = folder / 'dvdroot_ps4' / 'menu' / base.name
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + '.part')
        partial.write_bytes(edited(base.read_bytes()))
        os.replace(partial, target)
    # Older results (another game folder, other scripts) are dropped.
    for entry in Path(out).iterdir():
        if entry.name.startswith('pages-') and entry != folder:
            shutil.rmtree(entry, ignore_errors=True)
    return folder


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        args.out.mkdir(parents=True, exist_ok=True)
        print(layer(args.game, args.out))
    except (OSError, ValueError, KeyError, IndexError, StopIteration, struct.error) as error:
        print(f"Menu pages: {error!r}; the port's pages keep six rows", file=sys.stderr)
        print('')


if __name__ == '__main__':
    main()
