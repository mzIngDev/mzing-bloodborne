# SPDX-License-Identifier: GPL-2.0-or-later
"""A release's notes in the launcher: the changes, each language's under its heading."""
import unittest

from mzing_qt.backend import changes_only


class ReleaseNotes(unittest.TestCase):
    def test_each_language_under_its_heading(self):
        body = ('mzing 1\r\n\r\n## English\r\n\r\n**Picture**\r\n- New: a\r\n- New: b\r\n\r\nDownload it.\r\n\r\n'
                '## Español\r\n\r\n- Nuevo: a\r\n  sigue\r\n\r\nSHA')
        self.assertEqual(changes_only(body),
                         '## English\n\n- New: a\n- New: b\n\n## Español\n\n- Nuevo: a\n  sigue')

    def test_older_notes(self):
        self.assertEqual(changes_only('x\n- one\n- two\n\ny'), '- one\n- two')
        self.assertEqual(changes_only('no list'), 'no list')


if __name__ == '__main__':
    unittest.main()
