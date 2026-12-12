# SPDX-License-Identifier: GPL-2.0-or-later
"""--play's copies of the saves: before the game, after it (also when it is stopped), none unasked."""
from paths import ROOT
import os
from pathlib import Path
import signal
import sys
import tempfile
import time
import unittest
from unittest import mock

from test_launcher_settings import launcher
sys.path.append(str(ROOT.parent / "windows/launcher"))
import bbport_saves as saves  # noqa: E402


class PlayBackupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        (self.folder / "game").mkdir()
        (self.folder / "game/eboot.bin").write_bytes(b"")
        self.save = saves.target_dir(self.folder / "user")
        self.save.mkdir(parents=True)
        (self.save / "userdata0000").write_bytes(b"before")
        (self.save / "userdata0010").write_bytes(b"profile")
        for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            self.addCleanup(signal.signal, number, signal.getsignal(number))

    def play(self, script, **settings):
        (self.folder / "run.sh").write_text(script)
        values = dict(launcher.DEFAULTS, game_dir=str(self.folder / "game"), user_dir=str(self.folder / "user"),
                      **settings)
        ran = mock.Mock(side_effect=SystemExit(0))
        with mock.patch.multiple(launcher, PORT_DIR=self.folder, load_settings=lambda: values, migrate_ini=mock.Mock(),
                                 game_environment=lambda _s: {"PATH": "/usr/bin:/bin"}), \
                mock.patch.object(launcher.os, "chdir"), mock.patch.object(launcher.os, "execvpe", ran), \
                mock.patch("builtins.print"):
            try:
                return launcher.play()
            except SystemExit:
                return "exec"

    def reasons(self):
        return sorted(b.reason for b in saves.backups(self.folder / "user"))

    def test_nothing_unasked(self):
        self.assertEqual(self.play(""), "exec")
        self.assertEqual(self.reasons(), [])

    def test_before_the_game(self):
        self.assertEqual(self.play("", saves_auto_backup=True), "exec")
        self.assertEqual(self.reasons(), ["auto"])

    def test_after_the_game_with_its_code(self):
        script = f"sleep 1.1; echo -n after > '{self.save}/userdata0000'; exit 9"
        self.assertEqual(self.play(script, saves_auto_backup=True, exit_backup=True), 9)
        self.assertEqual(self.reasons(), ["auto", "exit"])

    def test_stopping_stops_the_game_and_still_copies(self):
        script = "trap 'exit 5' TERM; kill -TERM $PPID; sleep 20 & wait; kill $!"
        self.assertEqual(self.play(script, exit_backup=True), 5)
        self.assertEqual(self.reasons(), ["exit"])

    def test_only_the_newest_of_each_kind_stay(self):
        for number in range(4):
            saves.backup(self.folder / "user", reason="manual" if number == 0 else "exit")
        (self.save / "userdata0000").write_bytes(b"played")
        later = time.time() + 30
        os.utime(self.save / "userdata0000", (later, later))
        launcher.backup_saves(dict(launcher.DEFAULTS, user_dir=str(self.folder / "user"), saves_auto_backup_keep=2),
                              "exit")
        self.assertEqual(self.reasons(), ["exit", "exit", "manual"])

    def test_a_failed_copy_never_stops_the_start(self):
        with mock.patch.object(saves, "auto_backup", side_effect=OSError("full")):
            self.assertEqual(self.play("", saves_auto_backup=True), "exec")


if __name__ == "__main__":
    unittest.main()
