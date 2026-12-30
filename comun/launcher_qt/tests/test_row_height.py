# SPDX-License-Identifier: GPL-2.0-or-later
"""A row's description is whole, also beside a row that asks for more width than the page has."""
import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication, QLabel, QLayout, QVBoxLayout, QWidget  # noqa: E402

from mzing_qt.widgets import Group, Row  # noqa: E402


class RowHeight(unittest.TestCase):
    def test_wrapped_text_is_whole(self):
        app = QApplication.instance() or QApplication([])
        wide = QLabel('x')
        wide.setMinimumWidth(500)
        page, group = QWidget(), Group('Group')
        box = QVBoxLayout(page)
        box.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        box.addWidget(group)
        box.addStretch(1)
        rows = [Row('A title', 'word ' * n) for n in (5, 40, 90)]
        for row in [*rows, Row('Wide', '', wide)]:
            group.add(row)
        page.resize(500, 900)
        page.show()
        app.processEvents()
        for row in rows:
            self.assertGreaterEqual(row.subtitle.height(), row.subtitle.heightForWidth(row.subtitle.width()))


if __name__ == '__main__':
    unittest.main()
