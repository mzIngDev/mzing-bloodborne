"""A game view's path that got lost must never clear another folder. In the PC's code page a path with letters it does
not have came back empty from mods.py, run.py took the current folder (the port's, with the saves) for the view, and
the clean-up emptied it."""
from paths import ROOT
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(ROOT / 'scripts'))
import mods  # noqa: E402

spec = importlib.util.spec_from_file_location('bbport_run_view_safe', ROOT / 'run.py')
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)


class GameViewKeptSafeTests(unittest.TestCase):
    def test_only_a_game_view_is_removed(self):
        with tempfile.TemporaryDirectory() as folder:
            port, view = Path(folder) / 'port', Path(folder) / 'mod-game-abcd1234'
            for made in (port, view):
                made.mkdir()
                (made / 'save').write_text('x')
            here = os.getcwd()
            os.chdir(port)
            try:
                for lost in (Path(''), Path('.'), port):
                    with self.assertRaises(OSError):  # run.py's clean-up passes over an OSError
                        mods.remove_overlay(lost)
            finally:
                os.chdir(here)
            self.assertTrue((port / 'save').is_file())
            mods.remove_overlay(view)
            self.assertFalse(view.exists())

    def test_a_script_hands_over_a_path_with_any_letters(self):
        path = 'C:/Игра/Łódź/血/mod-game-abcd1234'
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / 'say.py'
            script.write_text(f'print({path!r})\n', encoding='utf-8')
            with mock.patch.dict(os.environ, {'PYTHONIOENCODING': 'cp1252'}), \
                    mock.patch.object(run, 'no_console', return_value=0):  # a western Windows
                self.assertEqual(run.run_script(script, capture=True).strip(), path)


if __name__ == '__main__':
    unittest.main()
