# SPDX-License-Identifier: GPL-2.0-or-later
"""Windows: the shared launcher installs an update with the port's own download and installer."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mzing_qt.backend import Backend  # noqa: E402


def fake_port(folder, problem):
    calls = []
    return calls, SimpleNamespace(
        FROZEN=True, ASSET_DIGESTS={'u': 'abc'}, _=lambda text: text,
        download_update=lambda version, url, say, digest: calls.append(('download', version, url, digest)) or
        ('installer.exe', folder, folder / 'new'),
        launch_installer=lambda *args: calls.append(('launch',) + args) or 'process',
        updater=SimpleNamespace(wait_for_installer=lambda process: problem))


class WindowsUpdateTest(unittest.TestCase):
    def backend(self, port):
        backend = Backend.__new__(Backend)
        backend.platform, backend.port = 'windows', port
        return backend

    def test_installer_started_closes_the_window(self):
        with tempfile.TemporaryDirectory() as temp:
            calls, port = fake_port(Path(temp), None)
            backend = self.backend(port)
            self.assertTrue(backend.can_install({'download': 'u'}))
            self.assertTrue(backend.install({'version': '0.2.0', 'download': 'u'}, None, lambda text: None))
            self.assertEqual(calls[0], ('download', '0.2.0', 'u', 'abc'))
            self.assertEqual(calls[1][0], 'launch')

    def test_installer_that_did_not_start_leaves_no_download(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / 'attempt'
            folder.mkdir()
            _, port = fake_port(folder, 'no mutex')
            with self.assertRaises(OSError):
                self.backend(port).install({'version': '0.2.0', 'download': 'u'}, None, lambda text: None)
            self.assertFalse(folder.exists())

    def test_other_versions(self):
        with mock.patch.dict(sys.modules, bbport_help=mock.Mock(), bbport_setup=mock.Mock()):  # they need Tk
            from mzing_qt import windows_tools
        found = [('0.1.10-windows.1', 'a', 'pa'), ('0.1.9-windows.1', 'b', 'pb')]
        tools = windows_tools.WindowsTools.__new__(windows_tools.WindowsTools)
        tools.port = SimpleNamespace(FROZEN=True, VERSION='0.1.10-windows.1', version_tuple=lambda t: t)
        tools.backend, tools.window = self.backend(tools.port), mock.Mock()
        with mock.patch.object(windows_tools.QInputDialog, 'getItem', return_value=('0.1.9-windows.1', True)) as ask:
            tools.choose_version(found)
            self.assertEqual(ask.call_args.args[3], ['0.1.9-windows.1'])  # not the installed one
            tools.window.install_update.assert_called_once_with(
                {'version': '0.1.9-windows.1', 'download': 'b', 'page': 'pb'})
            ask.return_value = ('0.1.9-windows.1', False)  # cancelled
            tools.choose_version(found)
        tools.window.install_update.assert_called_once()

    def test_own_output_size_stays_in_the_list(self):
        backend = self.backend(None)
        self.assertEqual(backend.listed('outputs', '2400x1080')[-1], ('2400x1080', '2400 × 1080'))
        self.assertNotIn('2400x1080', dict(backend.listed('outputs', '1920x1080')))

    def test_source_tree_does_not_install(self):
        _, port = fake_port(Path('.'), None)
        port.FROZEN = False
        self.assertFalse(self.backend(port).can_install({'download': 'u'}))


if __name__ == '__main__':
    unittest.main()
