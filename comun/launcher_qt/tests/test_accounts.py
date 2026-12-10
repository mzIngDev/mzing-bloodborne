# SPDX-License-Identifier: GPL-2.0-or-later
"""Linux: each server keeps its own account, and the game signs in with the chosen one's."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]

SCRIPT = '''
import json, sys
sys.path.insert(0, sys.argv[1])
from mzing_qt.backend import Backend
b = Backend()
assert b.server_kind() == 'mz'                      # unset: Mz Server, as the GTK launcher shows it
b.set_account('mz', 'hunter_mz', 'a')
b.set_server_kind('seamlesshunt')
assert b.account('seamlesshunt') == ('', '')
b.set_account('seamlesshunt', 'hunter_sh', 'b')
b.set_server_kind('mz')
import online
saved = json.load(open(sys.argv[2]))
print(json.dumps([online.server_kind(saved), online.account(saved, online.server_kind(saved)),
                  b.account('seamlesshunt')]))
'''


class AccountsTest(unittest.TestCase):
    def test_each_server_keeps_its_account(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, 'BB_DATA_DIR': folder, 'BB_LAUNCHER_CONFIG': folder,
                   'BB_CONFIG': str(Path(folder) / 'bbport.ini')}
            done = subprocess.run([sys.executable, '-c', SCRIPT, str(HERE), str(Path(folder) / 'settings.json')],
                                  env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(json.loads(done.stdout.strip().splitlines()[-1]),
                             ['mz', ['hunter_mz', 'a'], ['hunter_sh', 'b']])


if __name__ == '__main__':
    unittest.main()
