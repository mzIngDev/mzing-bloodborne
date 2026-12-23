# SPDX-License-Identifier: GPL-2.0-or-later
"""Install from PKG: the installer's folders become the settings, also with accents, and its exit code is told."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mzing_qt import pkg  # noqa: E402

INSTALLER = ("import sys; sys.stdout.reconfigure(encoding='utf-8'); a = sys.argv\n"
             "print('Install: ready')\nprint('GAME_DIR=' + a[a.index('--dest') + 1] + '/CUSA03173')\nsys.exit({})")


class PkgTest(unittest.TestCase):
    def install(self, code, extractor='pkgextract'):
        window, done = mock.MagicMock(process=None, names=['log']), []
        window.relay.call.emit = done.append
        tools = SimpleNamespace(window=window, backend=mock.Mock())
        with mock.patch.object(pkg.QFileDialog, 'getOpenFileNames', return_value=(['a.pkg'], '')), \
                mock.patch.object(pkg.QFileDialog, 'getExistingDirectory', return_value='/tmp/ñandú'), \
                mock.patch.object(pkg, 'Alert') as alert, \
                mock.patch.object(pkg.threading, 'Thread', side_effect=lambda target, daemon: mock.Mock(start=target)):
            pkg.install_pkg(tools, [sys.executable, '-c', INSTALLER.format(code)], extractor)
        for finish in done:
            finish()
        return tools, alert

    def test_installed(self):
        for code, said in ((0, 'Game installed: /tmp/ñandú/CUSA03173'), (3, 'Installed, but'), (1, 'Could not')):
            tools, _alert = self.install(code)
            tools.backend.set.assert_called_once_with('app', 'game_dir', '/tmp/ñandú/CUSA03173')
            self.assertIn(said, tools.window.toast.show_text.call_args.args[0])
            self.assertIsNone(tools.pkg_process)

    def test_without_pkgextract(self):
        tools, alert = self.install(0, None)
        alert.assert_called_once()
        tools.backend.set.assert_not_called()


if __name__ == '__main__':
    unittest.main()
