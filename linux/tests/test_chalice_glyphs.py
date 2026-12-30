# SPDX-License-Identifier: GPL-2.0-or-later
"""The game server's glyph searches: its own dungeons, the catalog, then the other server."""
import base64
import contextlib
import io
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'bbsc_gameserver'))
import bbsc_gameserver as server  # noqa: E402
import chalice_glyphs as glyphs  # noqa: E402

CATALOG = ROOT.parent / 'windows' / 'data' / 'local_chalice' / 'catalog.bin'
KNOWN = '83ss4pyq'
FORM5 = server.FIXED_CHALICES[7][3]  # Loran, level 4


class Glyphs(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(server, 'STORE', server.OnlineStore(str(self.dir / 'data.json'))))
        self.enterContext(mock.patch.object(server, 'GLYPH_CATALOG', {}))
        self.enterContext(mock.patch.object(server, 'GLYPH_UPSTREAM', None))

    def search(self, word, **body):
        return server.channel_word_search(json.dumps({'SearchWord': word, **body}))

    def upstream(self, **config):
        path = self.dir / 'up.json'
        path.write_text(json.dumps({'enabled': True, 'url': 'https://x.invalid', 'token': 't', 'account': 'a',
                                    **config}))
        server.GLYPH_UPSTREAM = glyphs.Upstream(path)
        self.calls = []

        def post(where, body):
            self.calls.append((where, body))
            if where == '/basic_utils/login':
                return {'SessionId': 's', 'UserId': 7}
            if body['SearchWord'] == 'aaaaaaa2':
                return {'ChannelList': [{'DiscernmentWord': 'aaaaaaa2', 'FormData': FORM5, 'SubFeatureFlag': 3,
                                         'CreateUserId': 99, 'ChannelId': 5, 'CreateCharaName': 'someone'}]}
            return {'ChannelList': []}
        server.GLYPH_UPSTREAM._post = post

    def test_fixed_dungeons_agree_with_the_map_id(self):
        for kind, level, _bit, form in server.FIXED_CHALICES:
            self.assertEqual(glyphs.dungeon(form), (kind, level))
        for bad in (None, '', 'zz', 'AAAA', FORM5[:-8], 5):
            self.assertIsNone(glyphs.dungeon(bad))

    def test_maps_the_game_has(self):
        def form(key, variant):
            raw = bytearray(base64.b64decode(FORM5))
            raw[9], raw[10] = variant, key
            return base64.b64encode(raw).decode()
        self.assertEqual(glyphs.dungeon(form(1, 10)), (2, 4))  # an unused boss's room; the chalice stays Loran 4
        self.assertEqual(glyphs.dungeon(form(53, 21)), (2, 4))
        self.assertIsNone(glyphs.dungeon(form(50, 40)))
        self.assertIsNone(glyphs.dungeon(form(6, 0)))

    def test_off_by_default(self):
        self.assertEqual(self.search(KNOWN)['ChannelList'], [])
        self.assertEqual(server.STORE.data['channels'], {})

    @unittest.skipUnless(CATALOG.is_file(), 'the Windows port is not here')
    def test_catalog(self):
        server.GLYPH_CATALOG = glyphs.load_catalog(CATALOG)
        self.assertEqual(len(server.GLYPH_CATALOG), 2351)
        first = self.search(KNOWN.upper())
        self.assertEqual((first['DiscernmentWord'], first['HolyGrailTypeId'], first['RitualLevel']), (KNOWN, 0, 1))
        self.assertEqual(self.search(KNOWN)['ChannelId'], first['ChannelId'])
        self.assertEqual(len(server.STORE.data['channels']), 1)
        again = server.channel_get_details(json.dumps({'ChannelIdList': [first['ChannelId']]}))
        self.assertEqual(again['ChannelList'][0]['FormData'], first['FormData'])
        self.assertNotIn('_source', first)

    def test_other_server_once_without_the_player(self):
        self.upstream()
        found = self.search('aaaaaaa2', UserId=1234, CharaId=5, SessionId='player')
        self.assertEqual((found['HolyGrailTypeId'], found['RitualLevel'], found['SubFeatureFlag']), (2, 4, 256))
        self.assertEqual(found['CreateUserId'], 0)
        self.assertNotEqual(found['ChannelId'], 5)
        self.assertNotIn('someone', json.dumps(server.STORE.data))
        self.assertEqual(self.calls[1], ('/channel/word_search', {'SearchWord': 'aaaaaaa2', 'SessionId': 's',
                                                                  'UserId': 7}))
        self.search('aaaaaaa2')
        self.assertEqual(len(self.calls), 2)
        self.search('bbbbbbb2')
        self.search('bbbbbbb2')   # a miss is remembered
        self.search('not a glyph')
        self.assertEqual(len(self.calls), 3)

    def test_other_server_down_or_limited(self):
        self.upstream()
        calls = mock.Mock(side_effect=OSError('down'))
        server.GLYPH_UPSTREAM._post = calls
        self.assertEqual(self.search('aaaaaaa2')['ChannelList'], [])
        self.search('ccccccc2')
        self.assertEqual(calls.call_count, 1)
        self.upstream()
        with mock.patch.object(glyphs, 'PER_HOUR', 1):
            self.search('bbbbbbb2')
            self.search('ccccccc2')
        self.assertEqual(len(self.calls), 2)

    def test_slow_copy(self):
        self.upstream(sync_hours=24)
        seen = []

        def post(where, body, timeout=0):
            seen.append(body)
            if where == '/basic_utils/login':
                return {'SessionId': 's', 'UserId': 7}
            return {'ChannelList': [
                {'DiscernmentWord': 'aaaaaaa2', 'FormData': FORM5, 'SubFeatureFlag': 64},
                {'DiscernmentWord': 'bad', 'FormData': FORM5},
                {'DiscernmentWord': '83ss4pyq', 'FormData': FORM5}]}
        server.GLYPH_UPSTREAM._post = post
        server.GLYPH_CATALOG = {'83ss4pyq': FORM5}
        self.assertEqual(server.glyph_sync_step(), 24 * 3600)
        self.assertGreater(server.glyph_sync_step(), 23 * 3600)  # waits; asks nothing
        self.assertEqual(len(seen), 2)
        self.assertEqual(set(seen[1]), {'MessageId', 'FixedOrGeneralList', 'GetCount', 'SessionId', 'UserId'})
        state = server.STORE.data['glyph_sync']
        self.assertEqual([c['DiscernmentWord'] for c in server.STORE.data['channels'].values()], ['aaaaaaa2'])
        self.assertEqual(self.search('aaaaaaa2')['SubFeatureFlag'], 256)
        server._add_outside('ppqz5ah27', {'FormData': FORM5}, 'test')
        self.assertEqual(self.search('ppqz5ah2')['DiscernmentWord'], 'ppqz5ah2')
        self.assertEqual(self.search('ppqz5ah2')['ChannelId'], self.search('ppqz5ah27')['ChannelId'])
        state['last'] = 0
        later = glyphs.time.monotonic() + glyphs.SESSION_SECONDS + 1
        with mock.patch.object(glyphs.time, 'monotonic', return_value=later):
            server.glyph_sync_step()
        self.assertEqual([len(b) for b in seen[2:]], [1, len(seen[1])])  # a new login, then the search
        state['last'] = 0
        server.GLYPH_UPSTREAM._post = mock.Mock(side_effect=OSError('down'))
        self.assertEqual(server.glyph_sync_step(), 24 * 3600)  # tries again later
        self.assertEqual(len(server.STORE.data['channels']), 2)

    def test_a_long_list_is_read_whole(self):
        self.upstream()
        page = {'ChannelList': [{'DiscernmentWord': 'aaaaaaa2', 'FormData': FORM5, 'Other': 'x' * 400}] * 2000}
        del server.GLYPH_UPSTREAM._post
        with mock.patch.object(glyphs.urllib.request, 'urlopen',
                               return_value=io.BytesIO(json.dumps(page).encode())):
            self.assertEqual(server.GLYPH_UPSTREAM._post('/channel/search', {}), page)

    def test_glyph_file(self):
        path = self.dir / 'glyphs.jsonl'
        path.write_text(''.join(json.dumps(r) + '\n' for r in (
            {'glyph': 'aaaaaaa2', 'FormData': FORM5, 'SubFeatureFlag': 19}, {'glyph': 'ppqz5ah27', 'FormData': FORM5},
            {'glyph': 'bad', 'FormData': FORM5}, {'glyph': 'ccccccc2', 'FormData': 'zz'})))
        with mock.patch.object(server, 'GLYPH_FILE', glyphs.load_glyphs(path)):
            self.assertEqual(sorted(server.GLYPH_FILE), ['aaaaaaa2', 'ppqz5ah2', 'ppqz5ah27'])
            found = self.search('AAAAAAA2')
            self.assertEqual((found['DiscernmentWord'], found['SubFeatureFlag']), ('aaaaaaa2', 256))
            self.assertEqual(self.search('ppqz5ah2')['DiscernmentWord'], 'ppqz5ah2')
            self.assertEqual(self.search('ccccccc2')['ChannelList'], [])

    @staticmethod
    def made(chalice, *features, key=50, variant=0, name=b''):
        pairs = [n for f in features for n in (1, f)] + [0xFFFFFFFF] * (18 - 2 * len(features))
        raw = struct.pack('<22I', 5, 0x8C, 0x1D << 24 | key << 16 | variant << 8 | 7, chalice, *pairs)
        return base64.b64encode((raw + name).ljust(140, b'\0')).decode()

    def test_false_depth_and_broken_chalices(self):
        false_depth = self.made(6100, 11, 21, 73, key=50)  # Pthumeru root, level 1, on a level 5 map
        self.assertEqual(glyphs.dungeon(false_depth), (0, 1))
        self.assertEqual(glyphs.requirements(false_depth), [19, 0, 1])
        kept = glyphs.keep({'FormData': false_depth, 'HolyGrailTypeId': 11, 'RitualLevel': 5, 'SubFeatureFlag': 0,
                            'FixedOrGeneral': 1})
        self.assertEqual(kept, {'FormData': false_depth, 'HolyGrailTypeId': 0, 'RitualLevel': 1,
                                'SubFeatureFlag': 19, 'FixedOrGeneral': 1})
        self.assertEqual(glyphs.dungeon(self.made(6500, key=31, variant=20)), (0, 5))  # another area's map
        # Chalice 0 leaves the altar dead: the map's own root chalice, Pthumeru's for the developers' rooms.
        for key, chalice in ((50, 6500), (52, 6520), (53, 6530), (1, 6100)):
            fixed = glyphs.keep({'FormData': self.made(0, 11, key=key, variant=1)})
            self.assertEqual(fixed['FormData'], self.made(chalice, 11, key=key, variant=1))
            self.assertTrue(server.unlocked({}, fixed))  # and asks for nothing
            self.assertEqual({**fixed, **glyphs.keep(fixed)}, fixed)
        for chalice in (7000, 6400):
            self.assertIsNone(glyphs.dungeon(self.made(chalice)))
        self.assertEqual(glyphs.without_names(self.made(6100, 11, name=b'someone')), self.made(6100, 11))

    def test_requirements(self):
        flags = lambda *f: {'UnlockedFlagList': [{'UnlockedFlag': n} for n in f]}
        for _kind, _level, bit, form in server.FIXED_CHALICES:
            self.assertEqual(glyphs.requirements(form), [0, bit, 0])
        root = {'FormData': self.made(6500, 11, 40)}
        self.assertTrue(server.unlocked(flags(5, 0, 1 << 28), root))
        for short in (flags(1, 0, 1 << 28), flags(5, 1 << 28, 0), flags(5), {}, {'UnlockedFlagList': 'x'}):
            self.assertFalse(server.unlocked(short, root))
        self.assertTrue(server.unlocked({}, {'FormData': self.made(6809)}))  # a chalice nobody can own
        sent = {'FormData': root['FormData'], 'UnlockFlagList': [{'UnlockFlag': 0}, {'UnlockFlag': 0}, {'UnlockFlag': 1}]}
        self.assertTrue(server.unlocked(flags(0, 0, 1), sent))  # what the creator's game said
        server.GLYPH_CATALOG = {'83ss4pyq': FORM5}
        self.assertEqual(self.search('83ss4pyq', **flags(0, 0, 0))['DiscernmentWord'], '83ss4pyq')  # off
        with mock.patch.object(server, 'CHALICE_REQUIREMENTS', True):
            self.assertNotIn('DiscernmentWord', self.search('83ss4pyq'))
            self.assertEqual(self.search('83ss4pyq', **flags(0, 1 << 23, 0))['DiscernmentWord'], '83ss4pyq')

    def test_kept_dungeons_follow_the_file(self):
        server._add_outside('aaaaaaa2', {'FormData': self.made(7000), 'HolyGrailTypeId': 11}, 'glyph file')
        server._add_outside('bbbbbbb2', {'FormData': self.made(7000)}, 'glyph file')
        server.STORE.data['channels']['1'] = mine = {'DiscernmentWord': 'aaaaaaa2', 'FormData': 'mine'}
        fixed = glyphs.keep({'FormData': self.made(6500)})
        with mock.patch.object(server, 'GLYPH_FILE', {'aaaaaaa2': fixed}):
            self.assertEqual((server.refresh_outside(), server.refresh_outside()), (2, 0))
        left = list(server.STORE.data['channels'].values())
        self.assertEqual([c['FormData'] for c in left], [fixed['FormData'], 'mine'])
        self.assertEqual((left[0]['HolyGrailTypeId'], left[1]), (0, mine))

    def test_configuration(self):
        self.upstream(enabled=False)
        self.search('aaaaaaa2')
        self.assertEqual(self.calls, [])
        for bad in ({'url': 'http://x.invalid'}, {'token': ''}, {'account': ''}):
            with self.assertRaises(ValueError):
                self.upstream(**bad)


if __name__ == '__main__':
    unittest.main()
