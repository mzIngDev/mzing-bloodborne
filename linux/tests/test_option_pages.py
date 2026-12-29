# SPDX-FileCopyrightText: Copyright 2026 bbport contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""scripts/option_pages.py: the settings screen's page of nine rows, on the player's own file."""
from paths import ROOT
import os
import tempfile
import unittest
from pathlib import Path

import option_pages

GAME = Path(os.environ.get('BB_GAME_DIR', ROOT.parent / 'CUSA03173'))


class OptionPagesTests(unittest.TestCase):
    def test_another_file_is_refused(self):
        with self.assertRaises(Exception):
            option_pages.edited(b'GFX\x0b' + bytes(64))

    @unittest.skipUnless((GAME / 'eboot.bin').is_file(), 'needs the game (BB_GAME_DIR)')
    def test_the_layer(self):
        with tempfile.TemporaryDirectory() as temp:
            made = option_pages.layer(GAME, temp) / 'dvdroot_ps4/menu/optionsetting.gfx'
            data = made.read_bytes()
            self.assertIn(b'PcSettings\0', data)
            self.assertIn(b'Item_8_0\0', data)
            self.assertEqual(int.from_bytes(data[4:8], 'little'), len(data))
            self.assertEqual(option_pages.edited(data), data)  # made once: nothing more to add


if __name__ == '__main__':
    unittest.main()
