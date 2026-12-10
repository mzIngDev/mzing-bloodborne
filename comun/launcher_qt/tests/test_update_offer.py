# SPDX-License-Identifier: GPL-2.0-or-later
"""Backend.update_offer on Linux: only a newer release is offered (GitHub is not asked)."""
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mzing_qt.backend import Backend  # noqa: E402


class UpdateOfferTest(unittest.TestCase):
    def offer(self, tag, current):
        fake = types.SimpleNamespace(
            latest_release=lambda: {'tag': tag, 'url': 'page', 'appimage': 'file'},
            is_newer=lambda t: (tuple(map(int, t.split('.'))) > tuple(map(int, current.split('.')))) if t else False)
        backend = Backend.__new__(Backend)
        backend.platform = 'linux'
        with mock.patch.dict(sys.modules, {'bbport_update': fake}):
            return backend.update_offer()

    def test_newer_is_offered(self):
        self.assertEqual(self.offer('0.1.3', '0.1.2'), {'version': '0.1.3', 'page': 'page', 'download': 'file'})

    def test_same_or_none_is_not(self):
        self.assertIsNone(self.offer('0.1.2', '0.1.2'))
        self.assertIsNone(self.offer('', '0.1.2'))


if __name__ == '__main__':
    unittest.main()
