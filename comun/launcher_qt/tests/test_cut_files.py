"""Cut-off game files are found by their own headers; whole files of another size (mods) are not."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mzing_qt import cut_files as C  # noqa: E402


def dcx(packed):
    head = bytearray(0x4C)
    head[:4], head[0x18:0x1C] = b'DCX\0', b'DCS\0'
    struct.pack_into('>II', head, 0x1C, packed * 2, packed)
    return bytes(head) + b'x' * packed


def bhd(entries):
    body = b''.join(struct.pack('<iiqqIII', 0x40, -1, packed, packed, offset, 0, 0) for offset, packed in entries)
    head = bytearray(0x40)
    head[:4] = b'BHF4'
    struct.pack_into('<i', head, 0x0C, len(entries))
    struct.pack_into('<q', head, 0x20, 36)
    return bytes(head) + body


class CutFiles(unittest.TestCase):
    def test_found_and_not(self):
        with tempfile.TemporaryDirectory() as d:
            files = {'whole.dcx': dcx(100), 'cut.dcx': dcx(100)[:90], 'empty.dcx': b'', 'mod.dcx': dcx(40),
                     'a.tpfbhd': bhd([(0, 50), (50, 50)]), 'a.tpfbdt': b'x' * 99,
                     'b.tpfbhd': bhd([(0, 30)]), 'b.tpfbdt': b'x' * 30, 'empty.fsb': b'', 'short.fsb': b'x'}
            for name, data in files.items():
                (Path(d) / name).write_bytes(data)
            clean = {name: (1000, '') for name in files} | {'dlc.dcx': (5, ''), 'whole.dcx': (0x4C + 100, '')}
            self.assertEqual(C.cut_files(d, clean), ['a.tpfbdt', 'cut.dcx', 'empty.dcx', 'empty.fsb'])

    def test_key_follows_the_folder(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(C.folder_key(d), '')
            (Path(d) / 'eboot.bin').write_bytes(b'x')
            (Path(d) / 'dvdroot_ps4').mkdir()
            self.assertTrue(C.folder_key(d))


if __name__ == '__main__':
    unittest.main()
