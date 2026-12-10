#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright 2026 bbport contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""Discord Rich Presence while the game runs, as the Windows port's (src/runtime_discord.c there):
"Playing Bloodborne", the boss during a boss fight or else the area, then the build, the level and
the hunters in a co-op session, with the time since the game (or the fight) started. run.sh starts
it next to the game (BB_DISCORD=0 turns it off; BB_DISCORD_STATS=0 leaves build and level out); it
ends with the game.

The game writes what the helper shows into BB_PRESENCE_DIR (--presence-dir): `area`, the map of
the player's area (src/runtime_file.c), `game`, the boss bar's name id and the hunter's level and
attributes (src/runtime_presence.c), and `coop`, the online IDs of the players connected with this
one, one per line (the online module). The names are the game's own text in its language
(scripts/discord_names.py, --names).

Discord's local IPC: a Unix socket discord-ipc-N in the runtime directory (also inside the
Flatpak, Snap and Vesktop sandboxes' directories). Frames are a little-endian op code and length,
then JSON: a handshake (op 0) with the application id, then SET_ACTIVITY commands (op 1).
Without Discord running the helper keeps looking for it and does nothing else.
"""
import argparse
import json
import os
from pathlib import Path
import socket
import struct
import time
import uuid

# mzing's "Bloodborne" application on Discord's developer portal (comun/README.md), the same as
# the Windows port's; its icon is the art asset "bloodborne".
CLIENT_ID = '1580399019534852158'
# The build line's words when no names file gives them (scripts/discord_names.py WORDS).
WORDS = {'strength': 'Strength', 'skill': 'Skill', 'bloodtinge': 'Bloodtinge', 'arcane': 'Arcane',
         'quality': 'Quality', 'build': '%s build', 'coop': 'Co-op'}
HANDSHAKE, FRAME, CLOSE = 0, 1, 2
# The areas by map (map/mapstudio/mXX_YY_...): the names of Smithbox's Bloodborne map aliases
# (github.com/vawser/Smithbox, MIT). The Chalice Dungeons (m29) are one name.
AREAS = {
    'm21_00': "Hunter's Dream",
    'm21_01': 'Abandoned Old Workshop',
    'm22_00': 'Hemwick Charnel Lane',
    'm23_00': 'Old Yharnam',
    'm24_00': 'Cathedral Ward',
    'm24_01': 'Central Yharnam',
    'm24_02': 'Upper Cathedral Ward',
    'm25_00': 'Forsaken Castle Cainhurst',
    'm26_00': 'Nightmare of Mensis',
    'm27_00': 'Forbidden Woods',
    'm28_00': "Yahar'gul, Unseen Village",
    'm32_00': 'Byrgenwerth',
    'm33_00': 'Nightmare Frontier',
    'm34_00': "Hunter's Nightmare",
    'm35_00': 'Research Hall',
    'm36_00': 'Fishing Hamlet',
}
CHALICE_DUNGEON = 'Chalice Dungeon'
# Where Discord clients put their socket, relative to the runtime/temporary directory.
SUBDIRS = ('', 'app/com.discordapp.Discord', 'app/com.discordapp.DiscordCanary',
           'app/dev.vencord.Vesktop', '.flatpak/com.discordapp.Discord/xdg-run',
           '.flatpak/dev.vencord.Vesktop/xdg-run', 'snap.discord', 'snap.discord-canary')


def socket_paths(env=os.environ):
    bases = [env.get(name) for name in ('XDG_RUNTIME_DIR', 'TMPDIR', 'TMP', 'TEMP')] + ['/tmp']
    for base in dict.fromkeys(b for b in bases if b):
        for sub in SUBDIRS:
            for n in range(10):
                yield Path(base) / sub / f'discord-ipc-{n}'


def frame(op, payload):
    data = json.dumps(payload).encode()
    return struct.pack('<II', op, len(data)) + data


def read_frame(sock):
    header = b''
    while len(header) < 8:
        chunk = sock.recv(8 - len(header))
        if not chunk:
            raise ConnectionError('Discord closed the connection')
        header += chunk
    op, length = struct.unpack('<II', header)
    body = b''
    while len(body) < length:
        chunk = sock.recv(length - len(body))
        if not chunk:
            raise ConnectionError('Discord closed the connection')
        body += chunk
    return op, json.loads(body or b'{}')


def connect(client_id, env=os.environ):
    """A connected, handshaken socket to the first Discord client found, or None."""
    for path in socket_paths(env):
        if not path.is_socket():
            continue
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(5)
        try:
            sock.connect(str(path))
            sock.sendall(frame(HANDSHAKE, {'v': 1, 'client_id': client_id}))
            op, reply = read_frame(sock)
            if op == FRAME and reply.get('evt') == 'READY':
                return sock
        except (OSError, ValueError, ConnectionError):
            pass
        sock.close()
    return None


def area_name(map_id):
    """The area of a map ("m24_01"), or None for an unknown one."""
    map_id = (map_id or '').strip().lower()
    if map_id.startswith('m29_'):
        return CHALICE_DUNGEON
    return AREAS.get(map_id)


def read_names(path):
    """{'p': {id: place}, 'b': {id: boss}, 'l': 'Level', 'w': {key: word}} from discord_names.py's file."""
    names = {'p': {}, 'b': {}, 'l': 'Level', 'w': dict(WORDS)}
    try:
        lines = Path(path).read_text(encoding='utf-8').splitlines() if path else []
    except OSError:
        lines = []
    for line in lines:
        kind, _, rest = line.partition(' ')
        if kind == 'l' and rest:
            names['l'] = rest
        elif kind in ('p', 'b', 'w'):
            key, _, text = rest.partition(' ')
            if not text:
                continue
            if kind == 'w':
                if key == 'build' and text.count('%') != 1 or key == 'build' and '%s' not in text:
                    continue
                names['w'][key] = text
            elif key.lstrip('-').isdigit():
                names[kind][int(key)] = text
    return names


def read_state(directory):
    """(map, co-op partners, boss id or -1, (level, strength, skill, bloodtinge, arcane) or None)
    from the game's presence directory."""
    if directory is None:
        return None, [], -1, None
    directory = Path(directory)
    try:
        area = (directory / 'area').read_text(encoding='utf-8').strip() or None
    except OSError:
        area = None
    try:
        lines = (directory / 'coop').read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        lines = []
    boss, stats = -1, None
    try:
        for line in (directory / 'game').read_text(encoding='utf-8').splitlines():
            kind, *values = line.split()
            if kind == 'boss' and len(values) == 1 and values[0].lstrip('-').isdigit():
                boss = int(values[0])
            elif kind == 'stats' and len(values) == 5 and all(v.isdigit() for v in values):
                stats = tuple(int(v) for v in values)
    except OSError:
        pass
    return area, [line.strip() for line in lines if line.strip()], boss, stats


def build_name(stats, words=WORDS):
    """BBSC's build (bloodborne_re.cpp BbscBuildName), as the Windows port's: the highest of
    Strength, Skill, Bloodtinge and Arcane from 15; Strength and Skill both on top = Quality; a
    second within 3 = "A/B". '' before any reaches 15."""
    _level, strength, skill, bloodtinge, arcane = stats
    ranked = sorted([(strength, 'strength'), (skill, 'skill'), (bloodtinge, 'bloodtinge'), (arcane, 'arcane')],
                    key=lambda item: -item[0])  # stable: on a tie the earlier attribute stays first
    top = ranked[0][0]
    if top < 15:
        return ''
    near = lambda value: value >= 15 and value >= top - 3  # noqa: E731
    if near(strength) and near(skill):
        what = words['quality']
    elif near(ranked[1][0]):
        what = f"{words[ranked[0][1]]}/{words[ranked[1][1]]}"
    else:
        what = words[ranked[0][1]]
    return words['build'].replace('%s', what)


def place_name(map_id, names):
    """The area in the game's language (names file), else English (AREAS)."""
    map_id = (map_id or '').strip().lower()
    if len(map_id) == 6 and map_id[1:3].isdigit() and map_id[4:6].isdigit():
        area, block = int(map_id[1:3]), int(map_id[4:6])
        name = names['p'].get(area * 100 + block * 10) or names['p'].get(area * 100)
        if name:
            return name
    return area_name(map_id)


# Always on the status: the repository (Discord shows buttons to the others, not on your own profile).
BUTTONS = [{'label': 'mzing \u00b7 GitHub', 'url': 'https://github.com/mzIngDev/mzing-bloodborne'}]


def activity(start, area=None, partners=(), boss=-1, stats=None, names=None, show_stats=True, boss_start=None):
    """The boss (in a fight) or the area first; then build, level and the co-op session's hunters."""
    names = names or read_names(None)
    place = place_name(area, names) if area else None
    fighting = boss != -1 and area is not None
    details = (names['b'].get(boss) or place) if fighting else place
    parts = []
    if show_stats and stats and area:
        build = build_name(stats, names['w'])
        parts += [build] if build else []
        parts.append(f"{names['l']} {stats[0]}")
    if partners and area:
        parts.append(f"{names['w']['coop']} {len(partners) + 1}")
    value = {
        'timestamps': {'start': boss_start if fighting and boss_start else start},
        'assets': {'large_image': 'bloodborne', 'large_text': place if fighting and place else 'Bloodborne'},
        'buttons': BUTTONS,
    }
    if details:
        value['details'] = details
    if parts:
        value['state'] = ' \u2022 '.join(parts)
    return value


def set_activity(sock, pid, value):
    sock.sendall(frame(FRAME, {'cmd': 'SET_ACTIVITY', 'args': {'pid': pid, 'activity': value},
                               'nonce': str(uuid.uuid4())}))
    op, reply = read_frame(sock)
    if reply.get('evt') == 'ERROR':
        raise ConnectionError(reply.get('data', {}).get('message', 'SET_ACTIVITY failed'))


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--pid', type=int, required=True, help='the game process: ends with it')
    parser.add_argument('--online', action='store_true', help='(kept for run.sh; the co-op file tells)')
    parser.add_argument('--presence-dir', help="the game's area, boss, stats and co-op partners")
    parser.add_argument('--names', help="discord_names.py's file: the game's own names")
    parser.add_argument('--no-stats', action='store_true', help='leave build and level out')
    parser.add_argument('--retry', type=float, default=15.0, help='seconds between attempts')
    a = parser.parse_args()
    start = int(time.time())
    names = read_names(a.names)
    sock = None
    shown = None
    last_boss, boss_start = -1, None
    while alive(a.pid):
        area, partners, boss, stats = read_state(a.presence_dir)
        if boss != last_boss:
            last_boss, boss_start = boss, int(time.time())
        value = activity(start, area, partners, boss, stats, names, not a.no_stats, boss_start)
        if sock is None:
            sock = connect(CLIENT_ID)
            shown = None
        if sock is not None and value != shown:
            # Discord takes a few updates a minute; the area changes at loading screens only.
            try:
                set_activity(sock, a.pid, value)
                if shown is None:
                    print('Discord: Rich Presence on', flush=True)
                shown = value
            except (OSError, ConnectionError, ValueError) as error:
                print(f'Discord: {error}', flush=True)
                sock.close()
                sock = None
        elif sock is not None:
            # Discord closed or restarted: connect again on the next round.
            try:
                sock.settimeout(0)
                if sock.recv(1, socket.MSG_PEEK) == b'':
                    raise ConnectionError
            except BlockingIOError:
                pass
            except (OSError, ConnectionError):
                sock.close()
                sock = None
            if sock is not None:
                sock.settimeout(5)
        time.sleep(a.retry if sock is None else 2.0)
    if sock is not None:
        sock.close()


if __name__ == '__main__':
    main()
