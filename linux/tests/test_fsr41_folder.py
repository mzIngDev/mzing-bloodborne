# SPDX-FileCopyrightText: Copyright 2026 mzing contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""The FSR 4.1.x models folder run.sh gives the game: the package's, or the player's with FP8."""
from paths import ROOT
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

RUN = (ROOT / 'run.sh').read_text()
START = RUN.index('if [[ -z ${BB_FSR411_DIR:-} && -d $data/fsr4_411 ]]')
RULE = RUN[START:RUN.index('\nfi\n', START) + 4]


class Fsr41Folder(unittest.TestCase):
    def chosen(self, *folders):
        with tempfile.TemporaryDirectory() as tmp:
            for folder in ('port', 'data', *folders):
                (Path(tmp) / folder).mkdir(parents=True, exist_ok=True)
            env = {key: value for key, value in os.environ.items() if key != 'BB_FSR411_DIR'}
            shell = 'set -euo pipefail; data=$PWD/../data\n' + RULE + 'echo "${BB_FSR411_DIR:-}"'
            out = subprocess.run(['bash', '-c', shell], cwd=f'{tmp}/port', env=env, text=True,
                                 capture_output=True, check=True).stdout.strip()
            return 'data' if out else 'port'

    def test_folder(self):
        port, data = 'port/fsr4_411/navi2', 'data/fsr4_411/navi2'
        self.assertEqual(self.chosen(port), 'port')
        self.assertEqual(self.chosen(data), 'data')
        self.assertEqual(self.chosen(port, data), 'port')
        self.assertEqual(self.chosen(port, 'data/fsr4_411/fp8'), 'data')
        self.assertEqual(self.chosen('port/fsr4_411/fp8', 'data/fsr4_411/fp8'), 'port')


if __name__ == '__main__':
    unittest.main()
