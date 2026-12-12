# SPDX-License-Identifier: GPL-2.0-or-later
"""The settings for this PC on Linux: the hardware read from Linux, the recommendation in this port's settings, and
that only a new installation gets them by itself."""
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
for name in ('BB_LAUNCHER_CONFIG', 'BB_DATA_DIR'):  # never the player's own settings
    os.environ[name] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mzing_qt import linux_pc  # noqa: E402
from mzing_qt.backend import Backend  # noqa: E402

RX7800 = 'AMD Radeon RX 7800 XT (RADV NAVI32), discrete, 16368 MiB'
RTX4070 = 'NVIDIA GeForce RTX 4070, discrete, 12282 MiB'
DECK = 'AMD Custom GPU 0405 (RADV VANGOGH), integrated or other, 8192 MiB'
FLAGS = 'flags\t\t: fpu avx bmi1 abm popcnt sse4_2\n'
RYZEN = 'model name\t: AMD Ryzen 7 5800X 8-Core Processor\n' + FLAGS


class DetectionTest(unittest.TestCase):
    def test_integrated_radeon_named_by_its_chip(self):
        line = 'AMD Radeon Graphics (RADV REMBRANDT), integrated or other, 10960 MiB'
        self.assertEqual(linux_pc.gpu_line(line, 'AMD Ryzen 7 7735U'), 'AMD Radeon 680M, integrated or other, 10960 MiB')
        self.assertIn('660M', linux_pc.gpu_line(line, 'AMD Ryzen 5 7535U'))
        self.assertIn('Steam Deck', linux_pc.gpu_line(DECK, 'AMD Custom APU 0405'))
        self.assertEqual(linux_pc.gpu_line(RX7800, ''), RX7800)
        for unknown in ('', 'AMD Radeon Graphics (RADV GFX1299), integrated or other, 1 MiB'):
            self.assertEqual(linux_pc.gpu_line(unknown, ''), unknown)

    def test_every_chip_is_in_the_list(self):
        for _chip, _strong, *cards in linux_pc.CHIPS:
            for card in filter(None, cards):
                self.assertIsNotNone(linux_pc.hardware.match_gpu(f'AMD Radeon {card}'), card)

    def test_processor(self):
        self.assertEqual(linux_pc.cpu_from_info(RYZEN).support, 'ok')
        self.assertEqual(linux_pc.cpu_from_info(RYZEN.replace(' avx', '')).support, 'none')
        xeon = linux_pc.cpu_from_info('model name : Intel(R) Xeon(R) CPU E5-2680 v4 @ 2.40GHz\n' + FLAGS)
        self.assertEqual((xeon.support, xeon.score), ('ok', None))
        fx = linux_pc.cpu_from_info('model name : AMD FX(tm)-8350 Eight-Core Processor\n' + FLAGS)
        self.assertEqual((fx.support, fx.score), ('ok', 0))  # runs here, but slowly
        linux_pc.cpu_from_info('')

    def test_memory_is_the_installed_one(self):
        for kb, gb in ((31572212, 32), (15234567, 16), (14100000, 16), (8000000, 8), (0, 4)):
            self.assertEqual(linux_pc.memory_from_info(f'MemTotal:  {kb} kB\n'), gb)


class SettingsTest(unittest.TestCase):
    def pc(self, line, display=(2560, 1440), settings=None, ram=32):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(__import__('shutil').rmtree, folder)
        backend = Backend('linux')
        files = mock.patch.multiple(backend.port, CONFIG_DIR=folder, CONFIG_FILE=folder / 'settings.json',
                                    DATA_DIR=folder, dlss_dir=lambda: folder, fsr411_dir=lambda: folder)
        files.start()
        self.addCleanup(files.stop)
        config = mock.patch.dict(os.environ, {'BB_CONFIG': str(folder / 'bbport.ini')})
        config.start()
        self.addCleanup(config.stop)
        if settings is not None:
            (folder / 'settings.json').write_text(json.dumps(settings), encoding='utf-8')
        backend = Backend('linux')
        self.said = []
        window = types.SimpleNamespace(settings_changed=lambda: None, toast=types.SimpleNamespace(
            show_text=lambda text, _seconds: self.said.append(text)))
        pc = linux_pc.LinuxPc(types.SimpleNamespace(window=window, backend=backend, port=backend.port, later=None,
                                                    game_running=lambda: False,
                                                    user_dir=lambda: folder))
        pc.display_size = lambda: display
        pc.gpu_line, pc.cpu, pc.ram = line, linux_pc.cpu_from_info(RYZEN), ram
        screens = mock.patch.object(linux_pc.QGuiApplication, 'screens',
                                    lambda: [types.SimpleNamespace(refreshRate=lambda: 143.9)])
        screens.start()
        self.addCleanup(screens.stop)
        pc.hardware_ready()
        self.folder = folder
        return pc

    def wanted(self, pc):
        return {key: value for _store, key, value, _why in pc.recommended()[2]}

    def test_an_existing_installation_is_left_alone(self):
        pc = self.pc(RX7800, settings={'fps_limit': 480})
        self.assertEqual(pc.backend.get('app', 'fps_limit'), 480)
        self.assertFalse((self.folder / 'bbport.ini').exists())
        self.assertEqual(self.said, [])
        self.assertTrue(pc.differences())

    def test_a_new_installation_gets_its_settings(self):
        pc = self.pc(RX7800)
        self.assertEqual(pc.differences(), [])
        self.assertEqual(len(self.said), 1)
        self.assertEqual(pc.backend.get('app', 'fps_limit'), 120)  # never above: the game's timing breaks
        self.assertIsInstance(pc.backend.get('app', 'fps_limit'), int)
        self.assertEqual(pc.backend.get('ini', 'output_res'), 'auto')
        self.assertEqual(pc.backend.get('ini', 'upscaler'), 'fsr4')
        self.assertIn(pc.backend.get('ini', 'object_motion'), ('0', '1'))

    def test_apply_and_undo(self):
        pc = self.pc(RX7800, settings={'fps_limit': 480, 'fps_mode': '30'})
        before = pc.current_settings()
        pc.apply(pc.recommended()[2])
        self.assertEqual(pc.differences(), [])
        pc.undo()
        self.assertEqual(pc.current_settings(), before)

    def test_a_goal_changes_the_settings(self):
        pc = self.pc(RX7800, settings={})
        pc.set_goal('quiet')
        self.assertEqual(pc.backend.get('app', 'fps_mode'), '60')
        self.assertEqual(json.loads((self.folder / 'settings.json').read_text())['goal'], 'quiet')

    def test_dlss_only_with_nvidias_library(self):
        pc = self.pc(RTX4070, settings={})
        self.assertEqual(self.wanted(pc)['upscaler'], 'fsr3')
        for name in ('libbbport_dlss.so', 'libnvidia-ngx-dlss.so.310.4.0'):
            (self.folder / name).touch()
        self.assertEqual(self.wanted(pc)['upscaler'], 'dlss')
        pc.gpu_line = 'NVIDIA GeForce RTX 4070 (NVK AD104), discrete, 12282 MiB'
        self.assertEqual(self.wanted(pc)['upscaler'], 'fsr3')

    def test_output(self):
        deck = self.pc(linux_pc.gpu_line(DECK, ''), (1280, 800), {}, ram=16)
        self.assertEqual(self.wanted(deck)['output_res'], 'auto')
        slow = self.pc('AMD Radeon RX 6600 (RADV NAVI23), discrete, 8176 MiB', (3840, 2160), {})
        self.assertRegex(self.wanted(slow)['output_res'], r'^\d+x(1080|1440)$')
        same = self.pc(RX7800, settings={})
        same.backend.set('ini', 'output_res', '2560x1440')  # the monitor's size, by hand: not a difference
        self.assertNotIn('output_res', [key for key, *_rest in same.differences()])

    def test_every_setting_is_shown(self):
        for line in (RX7800, RTX4070, DECK, 'NVIDIA GeForce GTX 1650, discrete, 4096 MiB'):
            pc = self.pc(linux_pc.gpu_line(line, ''), settings={})
            for goal in linux_pc.hardware.GOALS:
                pc.var('goal', 'app').set(goal)
                for key, now, value, _why in pc.differences():
                    self.assertIn(key, pc.setting_names())
                    pc.show_value(key, now), pc.show_value(key, value)


    def test_saves_page(self):
        """Back up, put one back, and what the page shows, on made-up saves."""
        from PySide6.QtWidgets import QApplication, QLabel
        from mzing_qt.saves_page import SavesPage
        app = QApplication.instance() or QApplication([])
        pc = self.pc(RX7800, settings={})
        pc.messagebox = types.SimpleNamespace(showinfo=lambda *_a: None, askyesno=lambda *_a: True)
        pc.ui_calls.put = lambda function: None
        here = pc.shown_target()
        here.mkdir(parents=True)
        (here / 'userdata0000').write_bytes(b'first')
        (here / 'userdata0010').write_bytes(b'profile')
        page = SavesPage(pc)
        pc.backup_now()
        item, = linux_pc.saves.backups(self.folder)
        (here / 'userdata0000').write_bytes(b'second')
        pc.restore_backup(item)
        self.assertEqual((here / 'userdata0000').read_bytes(), b'first')
        self.assertEqual({b.reason for b in linux_pc.saves.backups(self.folder)}, {'manual', 'restore'})
        texts = [label.text() for label in page.body.findChildren(QLabel)]
        self.assertTrue([t for t in texts if t.startswith('Before a restore')], texts)
        app.processEvents()


if __name__ == '__main__':
    unittest.main()
