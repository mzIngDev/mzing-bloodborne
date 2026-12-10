"""The corrected English and Spanish game texts (scripts/game_texts.py), from the Linux fork's
tests/test_bbsc_kit_texts.py (bloodborne-linux-mejoras)."""
from paths import ROOT
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(ROOT / 'scripts'))
import fromsoft_files as fs  # noqa: E402
import game_texts  # noqa: E402


def fmg(strings):
    template = bytearray(0x28)
    template[0x08] = 1  # header flags, kept by write_fmg
    return fs.write_fmg(bytes(template), strings)


def archive_of(files):
    """A .msgbnd.dcx: a DFLT DCX holding a BND4 of {id: bytes}."""
    count = len(files)
    bnd = bytearray(0x40 + 0x24 * count)
    bnd[:4] = b'BND4'
    struct.pack_into('<I', bnd, 0x0C, count)
    struct.pack_into('<Q', bnd, 0x20, 0x24)
    for i, (file_id, body) in enumerate(sorted(files.items())):
        bnd += b'\0' * (-len(bnd) % 16)
        struct.pack_into('<QQII', bnd, 0x40 + i * 0x24 + 0x08, len(body), len(body), len(bnd), file_id)
        bnd += body
    header = bytearray(0x4C)
    header[:4] = b'DCX\0'
    header[0x28:0x2C] = b'DFLT'
    return fs.pack_dcx(bytes(header), bytes(bnd))


def strings_of(archive):
    bnd = fs.unpack_dcx(archive)
    return {file_id: fs.read_fmg(bnd[offset:offset + length])
            for _, offset, length, file_id in fs.bnd4_files(bnd)}


def item_archive(names, helps, captions):
    return archive_of({10: fmg(names), 20: fmg(helps), 24: fmg(captions), 11: fmg({1: 'other'})})


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


class GameTextTests(unittest.TestCase):
    def test_latin_spanish_loses_its_english_names(self):
        cases = {'Cathedral Ward': 'Distrito de la Catedral',
                 'mujer de la noche de \nCathedral Ward.': 'mujer de la noche del \nDistrito de la Catedral.',
                 'hasta Cathedral Ward': 'hasta el Distrito de la Catedral',
                 'del Byrgenwerth College': 'de la Universidad de Byrgenwerth',
                 'Los Vilebloods': 'Los Sangrevil', 'Saif': 'Saif'}
        for text, fixed in cases.items():
            self.assertEqual(game_texts.latin_text(text), fixed)

    def test_latin_spanish_texts_replaced_by_entry(self):
        archive = item_archive({4320: 'Un tercio de Cordón umbilical'}, {}, {4321: 'luna', 4322: None, 1: 'igual'})
        texts = strings_of(game_texts.latin_texts(archive))
        self.assertEqual(texts[10], {4320: 'Tercer cordón umbilical'})
        self.assertIn('Oedon', texts[24][4321])
        self.assertIsNone(texts[24].get(4322))  # empty in the game: left empty
        self.assertEqual(texts[24][1], 'igual')

    def test_english_and_spain_spanish_texts_replaced_by_entry(self):
        with tempfile.TemporaryDirectory() as temp:
            game, out = Path(temp) / 'game', Path(temp) / 'out'
            for language in ('engus', 'enggb', 'spaes', 'frafr'):
                write(game / 'dvdroot_ps4' / 'msg' / language / 'item.msgbnd.dcx',
                      item_archive({4021: 'x', 4022: None, 1: 'kept'}, {}, {}))
            self.assertEqual(game_texts.write_layer(game, out), 3)  # French has no corrections
            for language, name in (('engus', 'Star Dial'), ('enggb', 'Star Dial'), ('spaes', 'Dial estelar')):
                texts = strings_of((out / f'dvdroot_ps4/msg/{language}/item.msgbnd.dcx').read_bytes())
                self.assertEqual((texts[10][4021], texts[10].get(4022), texts[10][1]), (name, None, 'kept'))

    def test_builds_on_the_last_source_layer_with_the_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game, out = root / 'game', root / 'out'
            quit_text, rebirth = root / 'quit_text', root / 'rebirth'
            name = 'dvdroot_ps4/msg/spaar/item.msgbnd.dcx'
            write(game / name, item_archive({1: 'Old Yharnam'}, {}, {}))
            write(quit_text / name, item_archive({1: 'Old Yharnam', 2: 'Quit'}, {}, {}))
            # rebirth has no item texts: quit_text's are the ones to build on
            rebirth.mkdir()
            self.assertEqual(game_texts.write_layer(game, out, [quit_text, rebirth]), 1)
            texts = strings_of((out / name).read_bytes())
            self.assertEqual(texts[10], {1: 'Viejo Yharnam', 2: 'Quit'})

    def test_nothing_to_correct_writes_nothing(self):
        with tempfile.TemporaryDirectory() as temp:
            game, out = Path(temp) / 'game', Path(temp) / 'out'
            write(game / 'dvdroot_ps4/msg/frafr/item.msgbnd.dcx', item_archive({1: 'Vieux Yharnam'}, {}, {}))
            self.assertEqual(game_texts.write_layer(game, out), 0)
            self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main()
