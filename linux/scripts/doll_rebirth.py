#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Rebirth at the Doll (bbport.ini rebirth=1) on Linux: the Windows port's rebirth.py does the work,
the Doll's talk scripts and texts as a layer under the mods, the game's hooks (patches.py) and
../windows/src/runtime_rebirth.c behind them. The package holds its scripts beside this one; a
checkout has them in windows/scripts.

    doll_rebirth.py <game> --out <dir> --weapons <file> [--source <layer>]

Prints the layer folder for mods.py --ui-mods (run.sh), or nothing when it could not be made (the
game then starts without Rebirth).
"""
import argparse
import contextlib
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOWS = HERE.parent.parent / 'windows' / 'scripts'


def load():
    """(rebirth, quit_menu). This folder's modules stay first for everyone else."""
    path = list(sys.path)
    sys.path[:0] = [str(HERE), str(WINDOWS)]
    try:
        import quit_menu
        import rebirth
    finally:
        sys.path[:] = path
    return rebirth, quit_menu


def code_writes(image_bytes, segments):
    """The eboot patches; ValueError when it is not the 01.09 code."""
    rebirth, quit_menu = load()
    rebirth.check_original(image_bytes)
    quit_menu.check_segments(segments)
    return rebirth.code_writes()


def write_layer(game, out, weapons, source=None):
    from prepare import sfo
    version = sfo((Path(game) / 'sce_sys' / 'param.sfo').read_bytes()).get('APP_VER')
    if version not in (None, '01.09'):
        raise ValueError(f'it needs game version 01.09, this is {version}')
    rebirth, _ = load()
    rebirth.write_layer(game, out, source)
    path = list(sys.path)
    sys.path[:0] = [str(HERE)]  # weapons() takes fov.py's bnd4_name
    try:
        rebirth.write_weapons(game, weapons)
    except (OSError, ValueError) as error:
        raise ValueError(f"the weapons' requirements could not be read ({error})") from error
    finally:
        sys.path[:] = path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--weapons', type=Path, required=True)
    parser.add_argument('--source', type=Path, help='a layer whose menu texts to build on')
    args = parser.parse_args()
    shutil.rmtree(args.out, ignore_errors=True)
    try:
        with contextlib.redirect_stdout(sys.stderr):
            write_layer(args.game, args.out, args.weapons, args.source)
    except (ImportError, OSError, ValueError) as error:
        shutil.rmtree(args.out, ignore_errors=True)
        print(f'Rebirth: {error}; the game starts without it', file=sys.stderr)
        return
    print(args.out.resolve())


if __name__ == '__main__':
    main()
