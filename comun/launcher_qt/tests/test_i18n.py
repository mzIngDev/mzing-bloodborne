# SPDX-License-Identifier: GPL-2.0-or-later
"""Every label, help text and group of the options schema has its Spanish text."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mzing_qt import options as O  # noqa: E402
from mzing_qt.i18n_es import ES  # noqa: E402


class SpanishTest(unittest.TestCase):
    def test_schema_is_translated(self):
        missing = set()
        for specs in [*O.PAGES.values(), O.COOP]:
            for spec in specs:
                for text in (spec.title, spec.description):
                    if text and text not in ES:
                        missing.add(text)
                for option in spec.options:
                    helps = option.help.values() if isinstance(option.help, dict) else [option.help]
                    for text in (option.label, *helps):
                        if text and text not in ES:
                            missing.add(text)
        self.assertEqual(missing, set())

    def test_placeholders_kept(self):
        for english, spanish in ES.items():
            self.assertEqual(english.count('{}'), spanish.count('{}'), english)


if __name__ == '__main__':
    unittest.main()
