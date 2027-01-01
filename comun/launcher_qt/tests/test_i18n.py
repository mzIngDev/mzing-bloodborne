# SPDX-License-Identifier: GPL-2.0-or-later
"""Every language has every text, with its placeholders, on both systems."""
import json
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(ROOT / 'linux' / 'launcher')]
import bbport_i18n  # noqa: E402
from mzing_qt import i18n, options as O  # noqa: E402
from mzing_qt.i18n import TABLES  # noqa: E402


class LanguagesTest(unittest.TestCase):
    def test_offered_on_both_systems(self):
        choices = next(o for group in O.SETUP for o in group.options if getattr(o, 'key', '') == 'ui_language').choices
        for system in ('linux', 'windows'):
            offered = {code.split('_')[0] for code, _name in choices[system] if code}
            self.assertEqual(offered, {'en', *TABLES}, system)

    def test_same_texts_in_every_language(self):
        for language, table in TABLES.items():
            self.assertEqual(set(table), set(TABLES['es']), language)
            self.assertTrue(all(table.values()), language)

    def test_schema_is_translated(self):
        texts = set()
        for specs in [*O.PAGES.values(), O.COOP]:
            for spec in specs:
                texts |= {spec.title, spec.description}
                for option in spec.options:
                    helps = option.help.values() if isinstance(option.help, dict) else [option.help]
                    texts |= {option.label, *helps}
        coop = json.loads((ROOT / 'linux' / 'scripts' / 'bbsc_options.json').read_text(encoding='utf-8'))
        for option in coop['settings']:
            texts |= {option.get('name', ''), option.get('description', ''), option.get('section', '')}
        self.assertEqual({t for t in texts if t} - set(TABLES['es']), set())

    def test_placeholders_kept(self):
        for language, table in TABLES.items():
            for english, text in table.items():
                self.assertEqual(english.count('{}'), len(re.findall(r'\{\d?\}', text)), (language, english))
                text.format(*['x'] * english.count('{}')) if '{}' in english else None

    def test_linux_port_messages(self):
        """A language without a table in the Linux port gets the shared one, never the Russian key."""
        try:
            i18n.setup(SimpleNamespace(app={'ui_language': 'ja'}, platform='linux'))
            self.assertEqual(bbport_i18n.language(), 'ja')
            self.assertEqual(bbport_i18n.tr('Не удалось запустить: {}'), TABLES['ja']["Couldn't start: {}"])
        finally:
            i18n.setup(SimpleNamespace(app={'ui_language': 'en'}, platform='linux'))


if __name__ == '__main__':
    unittest.main()
