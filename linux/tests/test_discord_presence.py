# SPDX-FileCopyrightText: Copyright 2026 bbport contributors
# SPDX-License-Identifier: GPL-2.0-or-later
from paths import ROOT  # noqa: F401
import tempfile
import unittest
from pathlib import Path

import discord_presence as presence


class AreaTests(unittest.TestCase):
    def test_areas_by_map(self):
        self.assertEqual(presence.area_name('m24_01'), 'Central Yharnam')
        self.assertEqual(presence.area_name('M21_00\n'), "Hunter's Dream")
        self.assertEqual(presence.area_name('m29_10'), presence.CHALICE_DUNGEON)
        self.assertIsNone(presence.area_name('m99_99'))
        self.assertIsNone(presence.area_name(None))

    def test_every_map_folder_of_the_game_has_a_name(self):
        # The game's map folders (dvdroot_ps4/map/mXX_YY_00_00), test maps and m29 aside.
        maps = ['m21_00', 'm21_01', 'm22_00', 'm23_00', 'm24_00', 'm24_01', 'm24_02', 'm25_00',
                'm26_00', 'm27_00', 'm28_00', 'm32_00', 'm33_00', 'm34_00', 'm35_00', 'm36_00']
        self.assertEqual(sorted(presence.AREAS), maps)


class StateTests(unittest.TestCase):
    def test_area_partners_boss_and_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(presence.read_state(tmp), (None, [], -1, None))
            (Path(tmp) / 'area').write_text('m24_01\n')
            (Path(tmp) / 'coop').write_text('Hunter\n\nFriend_2\n')
            (Path(tmp) / 'game').write_text('boss 209000\nstats 54 12 25 9 40\n')
            self.assertEqual(presence.read_state(tmp),
                             ('m24_01', ['Hunter', 'Friend_2'], 209000, (54, 12, 25, 9, 40)))
            (Path(tmp) / 'game').write_text('boss -1\nstats garbage\n')
            self.assertEqual(presence.read_state(tmp)[2:], (-1, None))
        self.assertEqual(presence.read_state(None), (None, [], -1, None))


class BuildTests(unittest.TestCase):
    def test_builds_as_bbsc_names_them(self):
        self.assertEqual(presence.build_name((10, 10, 10, 10, 10)), '')
        self.assertEqual(presence.build_name((60, 30, 12, 9, 10)), 'Strength build')
        self.assertEqual(presence.build_name((60, 25, 27, 9, 10)), 'Quality build')
        self.assertEqual(presence.build_name((60, 9, 10, 9, 40)), 'Arcane build')
        self.assertEqual(presence.build_name((60, 9, 30, 9, 28)), 'Skill/Arcane build')
        self.assertEqual(presence.build_name((60, 9, 30, 30, 9)), 'Skill/Bloodtinge build')  # tie: Skill first

    def test_names_file_gives_the_game_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'names.txt'
            path.write_text('p 2410 Yharnam central\nb 209000 Bestia sedienta de sangre\nl Nivel\n'
                            'w arcane Arcano\nw build Build de %s\nw coop Cooperativo\nw build %d bad\n',
                            encoding='utf-8')
            names = presence.read_names(path)
        self.assertEqual(presence.build_name((60, 9, 10, 9, 40), names['w']), 'Build de Arcano')
        value = presence.activity(100, 'm24_01', ['Amigo'], 209000, (60, 9, 10, 9, 40), names, boss_start=150)
        self.assertEqual(value['details'], 'Bestia sedienta de sangre')
        self.assertEqual(value['state'], 'Build de Arcano \u2022 Nivel 60 \u2022 Cooperativo 2')
        self.assertEqual(value['timestamps']['start'], 150)  # the fight's time
        self.assertEqual(value['assets']['large_text'], 'Yharnam central')


class ActivityTests(unittest.TestCase):
    def test_before_an_area(self):
        value = presence.activity(100)
        self.assertNotIn('details', value)
        self.assertNotIn('state', value)
        self.assertEqual(value['assets'], {'large_image': 'bloodborne', 'large_text': 'Bloodborne'})

    def test_the_repository_button_is_always_there(self):
        for value in (presence.activity(100), presence.activity(100, 'm21_00', [], -1, None, show_stats=False)):
            self.assertEqual(value['buttons'], [{'label': 'mzing \u00b7 GitHub',
                                                 'url': 'https://github.com/mzIngDev/mzing-bloodborne'}])

    def test_area_build_and_level(self):
        value = presence.activity(100, 'm21_00', [], -1, (20, 9, 16, 9, 9))
        self.assertEqual((value['details'], value['state']), ("Hunter's Dream", 'Skill build \u2022 Level 20'))
        self.assertEqual(presence.activity(100, 'm21_00', [], -1, (20, 9, 16, 9, 9), show_stats=False).get('state'),
                         None)

    def test_unknown_boss_shows_the_area(self):
        self.assertEqual(presence.activity(100, 'm24_01', [], 999)['details'], 'Central Yharnam')

    def test_mzing_application(self):
        self.assertEqual(presence.CLIENT_ID, '1580399019534852158')

if __name__ == '__main__':
    unittest.main()
