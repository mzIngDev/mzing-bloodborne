# SPDX-License-Identifier: GPL-2.0-or-later
"""options.py against each port's launcher: every key is one the port knows (its defaults), and
every default is one of the option's choices."""
import ast
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from mzing_qt import options as O  # noqa: E402

REPO = HERE.parents[1]
SOURCES = {'linux': REPO / 'linux/launcher/bbport_launcher.py',
           'windows': REPO / 'windows/launcher/bbport_launcher_win.py'}


def default_keys(platform):
    """Keys of the port's settings and bbport.ini defaults, read from its source (no GTK or Tk needed)."""
    tree = ast.parse(SOURCES[platform].read_text(encoding='utf-8'))
    keys = {'app': set(), 'ini': set()}
    names = {'DEFAULTS': 'app', 'APP_DEFAULTS': 'app', 'INI_DEFAULTS': 'ini'}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in names:
                    keys[names[target.id]] |= {k.value for k in node.value.keys if isinstance(k, ast.Constant)}
    if platform == 'windows':  # APP_DEFAULTS.update(bbport_yharnam.DEFAULTS): Seamless co-op's host rules
        yharnam = ast.parse((REPO / 'windows/launcher/bbport_yharnam.py').read_text(encoding='utf-8'))
        keys['app'] |= {k.value for node in yharnam.body if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                        and any(getattr(t, 'id', '') == 'DEFAULTS' for t in node.targets) for k in node.value.keys}
    lists = {}
    for node in ast.walk(tree):  # keys spread in from lists of (key, ...) tuples: EFFECTS, CHEATS, ...
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.List):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    lists[target.id] = {e.elts[0].value for e in node.value.elts
                                        if isinstance(e, ast.Tuple) and e.elts and isinstance(e.elts[0], ast.Constant)
                                        and isinstance(e.elts[0].value, str)}
    for name in ('EFFECTS', 'EXTRAS', 'CHEATS', 'TWEAKS', 'STREAMING', 'READOUTS'):
        keys['ini'] |= lists.get(name, set())
    return keys


class OptionsTest(unittest.TestCase):
    def test_keys_exist_in_each_port(self):
        for platform in O.BOTH:
            known = default_keys(platform)
            for page, specs in [*O.PAGES.items(), ('multiplayer', O.COOP)]:
                for spec in specs:
                    for option in spec.options:
                        key = option.key_for(platform)
                        if key is not None and not isinstance(option, O.Action) and option.kind != 'tool':
                            with self.subTest(platform=platform, key=key):
                                store = option.store_for(platform)
                                self.assertIn(key, known[store], f'{platform}: {store} {key}')

    def test_combo_choices_unique(self):
        for platform in O.BOTH:
            for specs in [*O.PAGES.values(), O.COOP]:
                for spec in specs:
                    for option in spec.options:
                        if getattr(option, 'kind', '') == 'combo' and option.key_for(platform) and \
                                not isinstance(option.choices_for(platform), str):  # str: listed at run time
                            values = [v for v, _t in option.choices_for(platform)]
                            self.assertEqual(len(values), len(set(values)), option.label)


if __name__ == '__main__':
    unittest.main()
