# SPDX-License-Identifier: GPL-2.0-or-later
"""Game files that end too early (a copy or an unpack that stopped, a full disk): the game loads forever at the
place that needs one, without a message. Only files shorter than the clean game's are opened, and what counts is
the length their own header states: a mod's smaller file is whole and no problem."""
import struct
from pathlib import Path


def is_cut(path, size):
    """Whether the file of `size` bytes ends before its own contents do (.dcx, and .bdt by its .bhd)."""
    path = Path(path)
    if path.suffix == '.dcx':
        with open(path, 'rb') as stream:
            head = stream.read(0x4C)
        if size < 0x4C:
            return True
        return head[:4] == b'DCX\0' and head[0x18:0x1C] == b'DCS\0' and \
            size < 0x4C + struct.unpack_from('>I', head, 0x20)[0]
    if path.name.endswith('bdt'):
        try:
            head = path.with_name(path.name[:-3] + 'bhd').read_bytes()
        except OSError:
            return False
        if head[:4] != b'BHF4' or struct.unpack_from('<q', head, 0x20)[0] != 36:
            return False
        entries = [struct.unpack_from('<q8xI', head, 0x40 + 36 * i + 8) for i in range(struct.unpack_from('<i', head, 0x0C)[0])]
        return size < max((offset + packed for packed, offset in entries), default=0)
    return size == 0


def cut_files(game, clean=None):
    """The game folder's cut-off files, by the clean game's list ({path: (size, checksum)}; scripts/game_files.py)."""
    if clean is None:
        try:
            import game_files
            clean = game_files.read_list()
        except (ImportError, OSError):
            return []
    found = []
    for name, (full, _digest) in clean.items():
        try:
            size = (Path(game) / name).stat().st_size
            if size < full and is_cut(Path(game) / name, size):
                found.append(name)
        except (OSError, struct.error):
            pass  # not there (an edition without The Old Hunters) or not readable: not this check's
    return sorted(found)


def folder_key(game):
    """Changes when the game was unpacked again: the check is not repeated for a folder found whole."""
    try:
        return '|'.join([str(game)] + [str((Path(game) / name).stat().st_mtime_ns) for name in ('eboot.bin', 'dvdroot_ps4')])
    except OSError:
        return ''
