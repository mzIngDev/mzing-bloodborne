from paths import ROOT
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(ROOT / 'scripts'))
import crash_guards  # noqa: E402
import doll_rebirth  # noqa: E402
import patches  # noqa: E402

GAME = Path(os.environ.get('BB_GAME_DIR', ROOT.parent / 'CUSA03173'))
ELF = ROOT / 'out/eboot.elf'


def sfo(version):
    """A param.sfo with APP_VER alone."""
    key, value = b'APP_VER\0', version.encode() + b'\0'
    data_at = 20 + 16 + len(key)
    return (struct.pack('<4sIIII', b'\0PSF', 0x101, 36, data_at, 1) +
            struct.pack('<HHIII', 0, 0x204, len(value), len(value), 0) + key + value)


class DollRebirthTests(unittest.TestCase):
    def test_its_code_and_the_crash_guards_do_not_overlap(self):
        rebirth, _ = doll_rebirth.load()
        spans = sorted((at, at + len(data)) for at, data in rebirth.code_writes() + crash_guards.code_writes())
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, start)

    def test_loading_it_leaves_the_module_path_alone(self):
        before = list(sys.path)
        doll_rebirth.load()
        self.assertEqual(sys.path, before)

    def test_another_code_is_refused(self):
        with self.assertRaises(ValueError):
            doll_rebirth.code_writes(lambda start, end: bytes(end - start), [])

    def test_another_game_version_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            system = Path(temp) / 'sce_sys'
            system.mkdir()
            (system / 'param.sfo').write_bytes(sfo('01.00'))
            with self.assertRaisesRegex(ValueError, '01.00'):
                doll_rebirth.write_layer(temp, Path(temp) / 'out', Path(temp) / 'weapons')

    @unittest.skipUnless(ELF.is_file(), 'needs a run of the game (out/eboot.elf)')
    def test_the_games_code(self):
        elf = ELF.read_bytes()
        self.assertTrue(doll_rebirth.code_writes(lambda start, end: patches.eboot_bytes(elf, start, end),
                                                 patches.eboot_segments(elf)))

    @unittest.skipUnless((GAME / 'eboot.bin').is_file(), 'needs the game (BB_GAME_DIR)')
    def test_the_layer(self):
        with tempfile.TemporaryDirectory() as temp:
            out, weapons = Path(temp) / 'layer', Path(temp) / 'weapons'
            doll_rebirth.write_layer(GAME, out, weapons)
            self.assertTrue((out / 'dvdroot_ps4/script/talk/m21_00_00_00.talkesdbnd.dcx').is_file())
            self.assertGreater(len(weapons.read_text().splitlines()), 500)


if __name__ == '__main__':
    unittest.main()
