# SPDX-License-Identifier: GPL-2.0-or-later
"""The controller options taken from the Linux port reach the game: the dead zone and the light bar as variables,
the camera and stick ones in bbport.ini."""
from paths import ROOT
import sys
import unittest

sys.path.insert(0, str(ROOT / 'launcher'))
import bbport_launcher_win as launcher  # noqa: E402


class PadOptionsTests(unittest.TestCase):
    def pad(self, **changes):
        env = launcher.game_environment({**launcher.APP_DEFAULTS, **changes})
        return {key: env.get(key) for key in ('BB_PAD_DEADZONE', 'BB_PAD_LIGHTBAR')}

    def test_defaults_change_nothing(self):
        self.assertEqual(self.pad(), {'BB_PAD_DEADZONE': None, 'BB_PAD_LIGHTBAR': None})

    def test_dead_zone_and_light_bar(self):
        self.assertEqual(self.pad(pad_deadzone=10, pad_lightbar=True, pad_lightbar_colour='#12ab9f'),
                         {'BB_PAD_DEADZONE': '13', 'BB_PAD_LIGHTBAR': '12ab9f'})
        self.assertEqual(self.pad(pad_deadzone='99', pad_lightbar=True, pad_lightbar_colour='red'),
                         {'BB_PAD_DEADZONE': '64', 'BB_PAD_LIGHTBAR': None})

    def test_camera_speed_typed_by_hand(self):
        self.assertEqual(launcher.ini_repairs({'camera_speed_x': '0,5', 'camera_speed_y': '9'}),
                         {'camera_speed_x': '0.50', 'camera_speed_y': '2.00'})
        self.assertEqual(launcher.ini_repairs({'camera_speed_x': '1.00', 'camera_speed_y': '0.25'}), {})


if __name__ == '__main__':
    unittest.main()
