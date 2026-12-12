"""The update downloads the game's package, not whichever .zip a release lists first
(launcher/bbport_launcher_win.py game_zip, latest_release, installable_releases)."""
from paths import ROOT
import io
import json
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(ROOT / 'launcher'))
sys.path.insert(0, str(ROOT / 'scripts'))
import bbport_launcher_win as L  # noqa: E402

GAME = {'name': 'Bloodborne-Windows.zip', 'browser_download_url': 'https://example.invalid/game.zip'}
SOURCE = {'name': 'fsr4vk-v0.4.3-amdfix-src.zip', 'browser_download_url': 'https://example.invalid/src.zip'}


def answer(data):
    response = io.BytesIO(json.dumps(data).encode())
    response.__enter__ = lambda self=response: self
    response.__exit__ = lambda *a: None
    return response


class GameZipTests(unittest.TestCase):
    def test_the_game_zip_whatever_was_uploaded_first(self):
        # 1.9.3 and 1.9.4 carry the FSR 4 source archive beside the game: uploaded first, the old
        # rule (the first .zip) downloaded it and the update stopped.
        for assets in ([GAME, SOURCE], [SOURCE, GAME]):
            self.assertEqual(L.game_zip({'assets': assets}), GAME['browser_download_url'])

    def test_a_differently_named_package_beside_a_source_archive(self):
        package = {'name': 'Bloodborne-Windows-1.9.5.zip', 'browser_download_url': 'https://example.invalid/p.zip'}
        self.assertEqual(L.game_zip({'assets': [SOURCE, package]}), package['browser_download_url'])

    def test_no_guess_between_two_packages_or_a_source_archive_alone(self):
        other = {'name': 'Something.zip', 'browser_download_url': 'https://example.invalid/s.zip'}
        third = {'name': 'Else.zip', 'browser_download_url': 'https://example.invalid/e.zip'}
        self.assertIsNone(L.game_zip({'assets': [other, third]}))
        self.assertIsNone(L.game_zip({'assets': [SOURCE]}))
        self.assertIsNone(L.game_zip({'assets': []}))

    def test_latest_release_offers_the_game_zip(self):
        release = {'tag_name': 'windows-v1.9.5', 'html_url': 'https://example.invalid/r', 'assets': [SOURCE, GAME]}
        older = {'tag_name': 'windows-v1.9.4', 'html_url': 'https://example.invalid/o', 'assets': [GAME]}
        linux = {'tag_name': 'linux-v0.70-linux.12', 'html_url': 'https://example.invalid/l', 'assets': [GAME]}
        with mock.patch.object(L.bbport_tls, 'urlopen', return_value=answer([linux, older, release])):
            self.assertEqual(L.latest_release(), ('1.9.5', GAME['browser_download_url'], 'https://example.invalid/r'))

    def test_tags_with_and_without_the_old_prefix(self):
        def version(tag, **flags):
            return L.release_version({'tag_name': tag, **flags})
        self.assertEqual(version('0.1.6-windows.1'), '0.1.6-windows.1')
        self.assertEqual(version('windows-v0.1.5-windows.1'), '0.1.5-windows.1')
        self.assertEqual(version('windows-v0.1.4'), '0.1.4')
        for tag in ('0.1.6-linux.1', 'linux-v0.1.4', '0.1.6', '0.1.6-windows.1-beta.1', ''):
            self.assertIsNone(version(tag), tag)
        self.assertIsNone(version('0.1.6-windows.1', draft=True))
        self.assertIsNone(version('0.1.6-windows.1', prerelease=True))
        self.assertGreater(L.version_tuple('0.1.6-windows.1'), L.version_tuple('0.1.5-windows.2'))

    def test_other_versions_list_the_game_zips(self):
        releases = [{'tag_name': 'windows-v1.9.5', 'html_url': 'a', 'assets': [SOURCE, GAME]},
                    {'tag_name': 'windows-v1.9.4', 'html_url': 'b', 'assets': [GAME, SOURCE]}]
        with mock.patch.object(L.bbport_tls, 'urlopen', return_value=answer(releases)):
            found = L.installable_releases()
        self.assertEqual([(v, u) for v, u, _p in found],
                         [('1.9.5', GAME['browser_download_url']), ('1.9.4', GAME['browser_download_url'])])


if __name__ == '__main__':
    unittest.main()
