from paths import ROOT  # noqa: F401  (puts scripts/ on the path)
import struct
import tempfile
import unittest
from pathlib import Path

import bbsc_kit_texts as kit
import fromsoft_files as fs


def fmg(strings):
    template = bytearray(0x28)
    template[0x08] = 1  # header flags, kept by write_fmg
    return fs.write_fmg(bytes(template), strings)


def menu_archive(files):
    """menu.msgbnd.dcx: a DFLT DCX holding a BND4 of {id: bytes}."""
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
    return menu_archive({10: fmg(names), 20: fmg(helps), 24: fmg(captions), 11: fmg({1: 'other'})})


class KitTextTests(unittest.TestCase):
    def test_fills_only_the_empty_kit_slots(self):
        archive = item_archive({200: 'Beckoning Bell', 4016: None, 4121: 'A mod named it'},
                               {200: 'Use Insight', 4016: None}, {200: 'Great old bell'})
        out = strings_of(kit.item_texts(archive, 'spaes'))
        self.assertEqual(out[10][200], 'Beckoning Bell')
        self.assertEqual(out[10][4016], 'Hunt Bell')
        self.assertEqual(out[10][4121], 'A mod named it')  # not empty: kept
        self.assertEqual(out[10][4313], 'Duel Bell')
        self.assertEqual(out[20][200], 'Use Insight')
        self.assertTrue(out[20][4016].startswith('Requiere BBSC'))
        self.assertTrue(out[24][11251].startswith('A blank of silent powder'))
        self.assertEqual(out[11], {1: 'other'})

    def test_help_is_one_line(self):
        self.assertTrue(all('\n' not in line for line in kit.OFF_HELP.values()))

    def test_other_languages_get_the_english_help(self):
        out = strings_of(kit.item_texts(item_archive({}, {}, {}), 'korkr'))
        self.assertTrue(out[20][4016].startswith('Needs BBSC on'))

    def test_nothing_to_fill_writes_nothing(self):
        full = {goods: 'x' for goods in kit.KIT}
        self.assertIsNone(kit.item_texts(item_archive(full, full, full), 'engus'))

    def test_layer_holds_each_language_s_item_texts(self):
        with tempfile.TemporaryDirectory() as temp:
            game = Path(temp) / 'game'
            folder = game / 'dvdroot_ps4' / 'msg' / 'engus'
            folder.mkdir(parents=True)
            (folder / 'item.msgbnd.dcx').write_bytes(item_archive({}, {}, {}))
            out = Path(temp) / 'out' / 'bbsc-kit'
            out.parent.mkdir()
            kit.write_layer(game, out)
            self.assertTrue((out / 'dvdroot_ps4/msg/engus/item.msgbnd.dcx').is_file())

    def test_latin_spanish_loses_its_english_names(self):
        cases = {'Cathedral Ward': 'Distrito de la Catedral',
                 'mujer de la noche de \nCathedral Ward.': 'mujer de la noche del \nDistrito de la Catedral.',
                 'hasta Cathedral Ward': 'hasta el Distrito de la Catedral',
                 'del Byrgenwerth College': 'de la Universidad de Byrgenwerth',
                 'Los Vilebloods': 'Los Sangrevil', 'Saif': 'Saif'}
        for text, fixed in cases.items():
            self.assertEqual(kit.latin_text(text), fixed)

    def test_latin_spanish_texts_replaced_by_entry(self):
        archive = item_archive({4320: 'Un tercio de Cordón umbilical'}, {}, {4321: 'luna', 4322: None, 1: 'igual'})
        texts = strings_of(kit.latin_texts(archive))
        self.assertEqual(texts[10], {4320: 'Tercer cordón umbilical'})
        self.assertIn('Oedon', texts[24][4321])
        self.assertIsNone(texts[24].get(4322))  # empty in the game: left empty
        self.assertEqual(texts[24][1], 'igual')

    def test_english_and_spain_spanish_texts_replaced_by_entry(self):
        with tempfile.TemporaryDirectory() as temp:
            game, out = Path(temp) / 'game', Path(temp) / 'out'
            for language in ('engus', 'enggb', 'spaes', 'frafr'):
                folder = game / 'dvdroot_ps4' / 'msg' / language
                folder.mkdir(parents=True)
                (folder / 'item.msgbnd.dcx').write_bytes(item_archive({4021: 'x', 4022: None, 1: 'kept'}, {}, {}))
            self.assertEqual(kit.write_layer(game, out, bbsc=True), 3)
            for language, name in (('engus', 'Star Dial'), ('enggb', 'Star Dial'), ('spaes', 'Dial estelar')):
                texts = strings_of((out / f'dvdroot_ps4/msg/{language}/item.msgbnd.dcx').read_bytes())
                self.assertEqual((texts[10][4021], texts[10].get(4022), texts[10][1]), (name, None, 'kept'))

    def test_with_bbsc_only_latin_spanish_is_in_the_layer(self):
        with tempfile.TemporaryDirectory() as temp:
            game, out = Path(temp) / 'game', Path(temp) / 'out'
            for language in ('engus', 'spaar'):
                folder = game / 'dvdroot_ps4' / 'msg' / language
                folder.mkdir(parents=True)
                (folder / 'item.msgbnd.dcx').write_bytes(item_archive({1: 'Old Yharnam'}, {}, {}))
            self.assertEqual(kit.write_layer(game, out, bbsc=True), 1)
            texts = strings_of((out / 'dvdroot_ps4/msg/spaar/item.msgbnd.dcx').read_bytes())
            self.assertEqual(texts[10], {1: 'Viejo Yharnam'})


if __name__ == '__main__':
    unittest.main()
