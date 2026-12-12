# SPDX-License-Identifier: GPL-2.0-or-later
"""The card chosen by its name (settings.json gpu) goes to the game as its index in Vulkan's order (BB_GPU_ID)."""
from paths import ROOT
import os
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(ROOT / 'launcher'))
import bbport_launcher_win as launcher  # noqa: E402

GPUS = ('0\t0x8086\tintegrated\tIntel(R) UHD Graphics 630\t0\n'
        '1\t0x10de\tdiscrete\tNVIDIA GeForce RTX 4060 Laptop GPU\t1\n')


class GpuChoiceTests(unittest.TestCase):
    def index(self, name, output=GPUS):
        done = subprocess.CompletedProcess([], 0, stdout=output, stderr='')
        env = {k: v for k, v in os.environ.items() if k != 'BB_GPU_ID'}
        with mock.patch.object(launcher.subprocess, 'run', return_value=done), \
                mock.patch.dict(os.environ, env, clear=True):
            return launcher.chosen_gpu({'gpu': name})

    def test_by_name(self):
        self.assertEqual(self.index('Intel(R) UHD Graphics 630'), {'BB_GPU_ID': '0'})

    def test_left_to_the_port(self):
        self.assertEqual(self.index(''), {})
        self.assertEqual(self.index('A card that is gone'), {})
        self.assertEqual(self.index('Intel(R) UHD Graphics 630', 'GPU scene scaling: an older tool'), {})


if __name__ == '__main__':
    unittest.main()
