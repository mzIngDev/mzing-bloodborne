# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""Glyph searches this server's own dungeons do not answer: a catalog file, then another server.

The catalog is the Windows port's (windows/data/local_chalice/catalog.bin, LCCAT005; credits in
windows/docs/LOCAL_CHALICE.md). The other server (The Hunter's Dream) is asked only with a
configuration file, which holds the account its operators agreed to:

    {"enabled": true, "url": "https://host:port", "token": "...", "account": "...", "sync_hours": 24}

sync_hours > 0 also copies the dungeons that server lists: one search every sync_hours, without
filters.

Both are off unless bbsc_gameserver.py gets --glyph-catalog / --glyph-upstream.
"""
import base64
import binascii
import collections
import json
import re
import struct
import threading
import time
import urllib.request

GLYPH = re.compile(r"[0-9a-z]{4,9}")  # the game makes 8; other servers also have shorter ones and 9
RECORD = 164        # glyph[8], channel u64, FormData v4 (31 u32), then the port's descriptions
FORM_AT, FORM_SIZE = 16, 124
TIMEOUT = 4         # seconds: the game is waiting for the search
REPLY_LIMIT = 4 * 1024 * 1024  # a dungeon is about 550 bytes
LIST_COUNT = 5000   # dungeons asked for in one search of the copy
LIST_TIMEOUT = 30   # nobody waits for it
PER_HOUR = 60       # searches passed on, for everyone together
MISS_SECONDS = 3600
SESSION_SECONDS = 600  # that server's sessions end quietly: later searches answer empty, no error
DOWN_SECONDS = 300  # after a failure nobody waits for that server for a while
# What a dungeon keeps of the other server's answer; ids, names and dates are not copied.
FIELDS = ("FormDataVersion", "FixedOrGeneral")


# Map key (level * 10 + type) -> variants with a map in the game's files; another one would crash the game.
# Keys 0-9 are the developers' rooms: unused bosses and test dungeons, which some known glyphs lead to.
MAPS = {0: {0, 1}, 1: {0, 1, 2, 10, 11, 12, 13, 19, 20, 21, 22, 23, 24, 25, 26, 50, 51, 99}, 2: set(range(6)),
        3: {0, 10, 20, 30}, 4: {0}, 5: {0, 10}, 9: {0},
        10: {0, 90}, 20: {0, 90}, 21: {0, 90}, 30: {0, 20, 90}, 31: {0, 20, 90}, 40: {10, 11, 90}, 42: {0, 1, 90},
        50: {0, 1, 20, 21, 90}, 52: {0, 1, 20, 21, 90}, 53: {0, 1, 20, 21, 90}}

# The game's chalices (HolygrailExParam): row -> (level, type, number of its "ritual done" mark or None).
CHALICES = {
    0: (0, 0, None),
    6109: (1, 0, 64), 6209: (2, 0, 71), 6219: (2, 1, 72), 6309: (3, 0, 78), 6319: (3, 1, 79),
    6409: (4, 0, 85), 6429: (4, 2, 87), 6509: (5, 0, 92), 6529: (5, 2, 94), 6539: (5, 3, 95),
    6100: (1, 0, 128), 6200: (2, 0, 135), 6210: (2, 1, 136), 6300: (3, 0, 142), 6302: (3, 0, 142),
    6310: (3, 1, 143), 6312: (3, 1, 143), 6401: (4, 0, 149), 6420: (4, 2, 151), 6500: (5, 0, 156),
    6502: (5, 0, 156), 6520: (5, 2, 158), 6522: (5, 2, 158), 6530: (5, 3, 159), 6532: (5, 3, 159),
    6601: (6, 0, None), 6621: (6, 2, None), 6629: (6, 2, None), 6631: (6, 3, None), 6639: (6, 3, None),
    6701: (7, 0, None), 6702: (7, 0, None), 6703: (7, 0, None), 6721: (7, 2, None), 6722: (7, 2, None),
    6723: (7, 2, None), 6731: (7, 3, None), 6732: (7, 3, None), 6733: (7, 3, None), 6809: (8, 0, None),
    6900: (1, 0, None), 6901: (1, 0, None)}
# Dungeon features with a mark (DungeonFeatureParam): Fetid, Rotted, Sinister Bell, Cursed; 45 is the fixed dungeons'.
RITES = {11: 0, **dict.fromkeys(range(20, 30), 1), 40: 2, 73: 4, 45: 8}
NAMES_AT = 22 * 4  # FormData from here on: the creator's account and character names


def dungeon(form_data):
    """(HolyGrailTypeId, RitualLevel) of a FormData, None when the game cannot open it.

    Both are the chalice's, as the game itself uploads them, never the map's: the community makes "false
    depth" dungeons on purpose, a low chalice with a deeper map or another area's.
    """
    try:
        raw = base64.b64decode(form_data, validate=True)
        version, size, where, chalice = struct.unpack_from("<4I", raw)
    except (binascii.Error, struct.error, TypeError, ValueError):
        return None
    key, variant = where >> 16 & 0xFF, where >> 8 & 0xFF
    if (version, size, len(raw)) not in ((4, 0x7C, 124), (5, 0x8C, 140)):
        return None
    if where >> 24 != 0x1D or variant not in MAPS.get(key, ()) or chalice not in CHALICES:
        return None
    level, kind, _mark = CHALICES[chalice]
    return kind, level


def _rites(form_data):
    """One bit per rite of the dungeon: its SubFeatureFlag."""
    features = struct.unpack_from("<18I", base64.b64decode(form_data), 16)[1::2]
    return sum({1 << RITES[feature] for feature in features if feature in RITES})


def requirements(form_data):
    """[rites, chalice, root chalice]: the marks a player needs, as the game's own UnlockFlagList (0x1A9A7E0)."""
    need = [_rites(form_data) & ~(1 << RITES[45]), 0, 0]  # the old lists of the fixed dungeons do not have it
    mark = CHALICES[struct.unpack_from("<I", base64.b64decode(form_data), 12)[0]][2]
    if mark is not None:
        need[mark // 64] |= 1 << mark % 64
    return need


def without_names(form_data):
    raw = base64.b64decode(form_data)
    return base64.b64encode(raw[:NAMES_AT].ljust(len(raw), b"\0")).decode("ascii")


def load_catalog(path):
    """{glyph: FormData in base64}"""
    with open(path, "rb") as handle:
        data = handle.read()
    count, = struct.unpack_from("<I", data, 8)
    if data[:8] != b"LCCAT005" or len(data) < 12 + count * RECORD:
        raise ValueError("not a glyph catalog: {}".format(path))
    found = {}
    for at in range(12, 12 + count * RECORD, RECORD):
        form = base64.b64encode(data[at + FORM_AT:at + FORM_AT + FORM_SIZE]).decode("ascii")
        if dungeon(form):
            found[data[at:at + 8].decode("ascii")] = form
    return found


def load_glyphs(path):
    """{glyph: fields} of a glyphs.jsonl: one {"glyph", "FormData", ...} per line. A 9-letter glyph is also
    found by its first 8, all the game's glyph box takes."""
    found = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            word = str(row.get("glyph")).lower()
            if GLYPH.fullmatch(word) and dungeon(row.get("FormData")):
                found[word] = keep(row)
    for word in [w for w in found if len(w) == 9]:
        found.setdefault(word[:8], found[word])
    return found


def with_chalice(form_data):
    """The same dungeon with a chalice: one with chalice 0 (cut bosses, test rooms) leaves the altar dead until
    the game restarts. It gets the root chalice of its map's level and type, the developers' rooms Pthumeru's."""
    raw = bytearray(base64.b64decode(form_data))
    where, chalice = struct.unpack_from("<2I", raw, 8)
    if chalice == 0:
        key = where >> 16 & 0xFF
        mark = 128 + 7 * (key // 10 - 1) + key % 10 if key >= 10 else 128
        chalice = min(row for row, (_level, _kind, number) in CHALICES.items() if number == mark)
        struct.pack_into("<I", raw, 12, chalice)
    return base64.b64encode(raw).decode("ascii")


def keep(row):
    """A dungeon's fields: chalice and rites from its FormData, not from what the row says of them."""
    form_data = with_chalice(row["FormData"])
    kind, level = dungeon(form_data)
    kept = {key: row[key] for key in FIELDS if type(row.get(key)) is int}
    kept.update(HolyGrailTypeId=kind, RitualLevel=level, SubFeatureFlag=_rites(form_data), FormData=form_data)
    if struct.unpack_from("<I", base64.b64decode(row["FormData"]), 12)[0] == 0:
        kept["UnlockFlagList"] = [{"UnlockFlag": 0}] * 3  # came without a chalice: asks for none
    return kept


class Upstream:
    """Asks another game server for one glyph, as a game signed in there would."""

    def __init__(self, path):
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle)
        self.enabled = config.get("enabled") is True
        self.url = str(config.get("url") or "").rstrip("/")
        self.token = str(config.get("token") or "")
        self.account = str(config.get("account") or "")
        hours = config.get("sync_hours") or 0
        self.sync_hours = float(hours) if type(hours) in (int, float) and hours >= 1 else 0.0
        if self.enabled and not (self.url.startswith("https://") and self.token and self.account):
            raise ValueError("the glyph server needs an https url, a token and an account")
        self.lock = threading.Lock()
        self.session = None
        self.down_until = 0.0
        self.misses = {}
        self.asked = collections.deque()

    def _post(self, path, body, timeout=TIMEOUT):
        request = urllib.request.Request(
            self.url + path, json.dumps(body).encode("utf-8"),
            {"Content-Type": "application/json", "User-Agent": "mzing-glyphs/1",
             "X-BB-Token": self.token})
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            answer = json.loads(reply.read(REPLY_LIMIT))
        if not isinstance(answer, dict):
            raise ValueError("unexpected answer")
        return answer

    def _search(self, word, body):
        self._login()
        # The game's own request, without the player: this server's session and no character.
        ask = {key: value for key, value in body.items()
               if key not in ("UserId", "CharaId", "SessionId", "PlatformAccountId")}
        answer = self._post("/channel/word_search", {**ask, **self.session})
        rows = answer.get("ChannelList")
        rows = [answer] + (rows if isinstance(rows, list) else [])
        for row in rows:
            if isinstance(row, dict) and str(row.get("DiscernmentWord")).lower() == word \
                    and dungeon(row.get("FormData")):
                return row
        return None

    def _login(self):
        if self.session is None or time.monotonic() - self.session_time > SESSION_SECONDS:
            answer = self._post("/basic_utils/login", {"PlatformAccountId": self.account})
            self.session = {"SessionId": answer["SessionId"], "UserId": answer["UserId"]}
            self.session_time = time.monotonic()

    def listed(self):
        """[(glyph, fields)] of every dungeon that server lists. Raises on failure."""
        with self.lock:
            try:
                self._login()
                answer = self._post("/channel/search", {
                    "MessageId": "ChannelSearchRequest", "FixedOrGeneralList": [{"FixedOrGeneral": 1}],
                    "GetCount": LIST_COUNT, **self.session}, LIST_TIMEOUT)
            except Exception:
                self.session = None
                raise
        found = []
        for row in answer.get("ChannelList") or []:
            word = str(row.get("DiscernmentWord") if isinstance(row, dict) else "").lower()
            if GLYPH.fullmatch(word) and dungeon(row.get("FormData")):
                found.append((word, keep({**row, "FormData": without_names(row["FormData"])})))
        return found

    def find(self, word, body):
        """The dungeon's fields, or None. Never raises; waits for nobody else's search."""
        if not self.enabled or not self.lock.acquire(blocking=False):
            return None
        try:
            now = time.monotonic()
            while self.asked and now - self.asked[0] > 3600:
                self.asked.popleft()
            self.misses = {w: t for w, t in self.misses.items() if t > now}
            if now < self.down_until or word in self.misses or len(self.asked) >= PER_HOUR:
                return None
            self.asked.append(now)
            try:
                row = self._search(word, body)
            except Exception as error:  # whatever that server answers, this one keeps serving
                self.session, self.down_until = None, now + DOWN_SECONDS
                print("      chalice: the other server failed ({}), not asked for {} s".format(
                    type(error).__name__, DOWN_SECONDS), flush=True)
                return None
            if row is None:
                self.misses[word] = now + MISS_SECONDS
                return None
            return keep({**row, "FormData": without_names(row["FormData"])})
        finally:
            self.lock.release()
