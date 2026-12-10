# SPDX-License-Identifier: GPL-2.0-or-later
"""What's new: shown once at the first start in a new version, never at the very first start nor twice."""
import unittest
from types import SimpleNamespace

from mzing_qt.window import Window


class Settings:
    def __init__(self, version, seen):
        self.app, self._version = {'seen_version': seen}, version

    def version(self):
        return self._version

    def get(self, store, key):
        return self.app.get(key)

    def set(self, store, key, value):
        self.app[key] = value


def start(version, seen):
    shown = []
    window = SimpleNamespace(backend=Settings(version, seen), show_news=lambda *a, **k: shown.append(a[0]))
    Window.whats_new(window)
    return shown, window.backend.app['seen_version']


class WhatsNew(unittest.TestCase):
    def test_after_an_update(self):
        self.assertEqual(start('0.1.4', '0.1.3'), (['0.1.4'], '0.1.4'))

    def test_a_port_update_and_a_build(self):
        self.assertEqual(start('0.1.4-windows.1', '0.1.4')[0], ['0.1.4-windows.1'])
        self.assertEqual(start('0.1.4 (build abc)', '0.1.3 (build xyz)')[0], ['0.1.4'])

    def test_once(self):
        self.assertEqual(start('0.1.4', '0.1.4'), ([], '0.1.4'))

    def test_first_start_only_remembers(self):
        self.assertEqual(start('0.1.4', ''), ([], '0.1.4'))


if __name__ == '__main__':
    unittest.main()
