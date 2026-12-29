# SPDX-License-Identifier: GPL-2.0-or-later
"""Settings for your PC on Linux: the hardware found as Linux tells it, and the recommendation in this port's
settings. The rating and the deciding are the Windows port's (bbport_hardware, bbport_profile): the package has
both files beside mzing_launcher.py, a checkout in windows/launcher."""
import re
import subprocess
import sys
import threading
import types
from pathlib import Path

from PySide6.QtCore import QFile
from PySide6.QtGui import QGuiApplication

from . import options as O
from .backend import REPO
from .i18n import tr

sys.path.append(str(REPO / 'windows' / 'launcher'))  # last: only for the files this port does not have
import bbport_hardware as hardware  # noqa: E402
import bbport_character as character  # noqa: E402
import bbport_profile  # noqa: E402
import bbport_save_manager  # noqa: E402
import bbport_saves as saves  # noqa: E402
from .pc_page import FileDialog, MessageBox, PcPage  # noqa: E402

# bbport_hardware's texts that are about Windows or its port, as they are here.
TEXTS = {
    '{} GB is below the minimum of 16 GB: the game may close right after PLAY (code 3).':
        '{} GB is below the minimum of 16 GB: the game may run out of memory.',
    '{} GB meets the minimum (32 GB recommended). Keep the page file on "System managed".':
        '{} GB meets the minimum (32 GB recommended).',
    'Not supported: the port needs AVX, BMI1, MOVBE and LZCNT (Intel 4th gen or newer, or any Ryzen).':
        'Not supported: the port needs AVX, BMI1 and LZCNT (Intel 4th gen or newer, or any Ryzen).',
    'New hardware detected. Your own graphics settings were kept; the ones for it are on Picture & performance.':
        'New hardware detected. Your own graphics settings were kept; the ones for it are on Graphics.',
}
bbport_profile.bind(lambda *texts: tr(TEXTS.get(texts[0], texts[0])))
bbport_save_manager.bind(lambda *texts: tr(texts[0]))
character.TRANSLATE = tr

# What the game's start requires (src/probe.c check_cpu), as /proc/cpuinfo names it.
CPU_FLAGS = {'avx', 'bmi1', 'abm', 'popcnt', 'sse4_2'}
MEMORY_SIZES = (4, 6, 8, 12, 16, 20, 24, 32, 40, 48, 64, 96, 128, 192, 256)
# Integrated graphics Mesa names only "AMD Radeon Graphics (RADV <chip>)": the chip's card on the strong
# processors (the first) and on the others, told apart by the processor's name.
CHIPS = [(r'REMBRANDT', r'Ryzen [79]', '680M', '660M'), (r'PHOENIX|GFX1103_R1', r'Ryzen [79]', '780M', '760M'),
         (r'GFX1150|STRIX1', r'\bHX\b', '890M', '880M'), (r'RAVEN|RENOIR|PICASSO', '', 'Vega 8', ''),
         (r'RAPHAEL', '', 'Graphics 2 CU', ''), (r'VANGOGH', '', 'Graphics Steam Deck', '')]


def gpu_line(line, processor):
    """bb-gpu-capabilities' 'Name, integrated or other, 10960 MiB' with the name the hardware list knows."""
    name = line.split(',')[0]
    if 'integrated' not in line or hardware.match_gpu(name):
        return line
    for chip, strong, card, other in CHIPS:
        if re.search(rf'\(RADV ({chip})', name):
            card = card if re.search(strong, processor) else other
            return f'AMD Radeon {card}{line[len(name):]}'
    return line


def cpu_from_info(text):
    """The processor of /proc/cpuinfo: its name's entry, and whether the port runs on it from its instructions."""
    info = dict(re.findall(r'^(model name|flags)\s*:\s*(.*)$', text, re.M))
    cpu = hardware.cpu_from_name(' '.join(info.get('model name', '').split()))
    if info.get('flags'):
        runs = CPU_FLAGS <= set(info['flags'].split())
        if runs and cpu.support != 'ok' and cpu.family != 'FX':  # an old name (Xeon) on a newer processor
            cpu.score = cpu.score or None
        cpu.support = 'ok' if runs else 'none'
    return cpu


def memory_from_info(text):
    """Installed GB from /proc/meminfo, which leaves out what the firmware and integrated graphics keep."""
    found = re.search(r'^MemTotal:\s*(\d+) kB', text, re.M)
    total = int(found.group(1)) / 1024 ** 2 if found else 0
    return next((size for size in MEMORY_SIZES if total <= size), round(total))


class Var:
    """A setting as bbport_profile reads and writes it: switches as bool, the rest as text."""

    def __init__(self, backend, key, store, flag):
        self.backend, self.key, self.store, self.flag = backend, key, store, flag

    def get(self):
        value = self.backend.get(self.store, self.key)
        return value in (True, '1') if self.flag else str(value if value is not None else '')

    def set(self, value):
        if self.store == 'ini':
            value = ('1' if value else '0') if self.flag else str(value)
        elif isinstance(self.backend.defaults('app').get(self.key), int) and not self.flag:
            value = int(value)
        self.backend.set(self.store, self.key, value)


class LinuxPc(PcPage, bbport_profile.ProfileMixin, bbport_save_manager.SaveManager):
    SEAMLESS_SAVES = False  # here Seamless co-op plays the same characters
    APP_KEYS = ('fps_mode', 'fps_limit')
    KEYS = ('output_res', 'upscaler', 'preset', 'sharpen', 'fps_mode', 'fps_limit', 'effect_ssao',
            'effect_dynamic_shadows', 'effect_ssr', 'model_lod', 'object_motion', 'frame_generation')

    def __init__(self, tools):
        self.window, self.backend, self.port, self.later = tools.window, tools.backend, tools.port, tools.later
        self.user_dir = self.normal_user_dir = tools.user_dir
        self.game_running, self.ui_calls = tools.game_running, types.SimpleNamespace(put=tools.later)
        self.messagebox, self.filedialog = MessageBox(self.window), FileDialog(self.window)
        self.saves_views = []  # redraws of the Saves page (refresh_saves)
        self.app = self.backend.app
        self.ini_new = self.backend.new_install
        self.tk = types.SimpleNamespace(TclError=RuntimeError)  # a view whose Qt widgets are gone
        self.options = {o.key_for('linux'): o for spec in O.GRAPHICS for o in spec.options if isinstance(o, O.Option)}
        self.displays = []
        self.init_hardware()

    # ---- what bbport_profile asks of a launcher ------------------------------------------------
    def var(self, key, store):
        option = self.options.get(key)
        flag = option.kind == 'switch' if option else isinstance(self.backend.defaults(store).get(key), bool)
        return Var(self.backend, key, store, flag)

    def setting_names(self):
        names = {}
        for key in self.KEYS:
            option = self.options[key]
            names[key] = (tr(option.label), 'flag' if option.kind == 'switch' else option.choices_for('linux') or [])
        return names

    def show_value(self, key, value):
        kind = self.setting_names()[key][1]
        if kind == 'flag':
            return tr('Yes') if value else tr('No')
        if key == 'frame_generation' and value == 'off':
            return tr('Off')
        return tr(dict(kind).get(str(value), str(value)))

    def display_size(self):
        """The size of the monitor the game opens on: the chosen one, else the desktop's main one."""
        chosen = str(self.backend.get('app', 'display') or '')
        found = re.search(r'\((\d+)x(\d+)\)', next((label for value, label in self.displays if value == chosen), ''))
        if chosen and found:
            return int(found.group(1)), int(found.group(2))
        screen = QGuiApplication.primaryScreen()
        ratio = screen.devicePixelRatio()
        return round(screen.size().width() * ratio), round(screen.size().height() * ratio)

    def output_now(self):
        output = super().output_now()
        return '{}x{}'.format(*self.display_size()) if output == 'auto' else output

    def current_settings(self):
        now = super().current_settings()
        return {**now, 'frame_gen': now['frame_generation']}  # the name profile() looks at

    def refresh_status(self):
        self.save()
        self.window.settings_changed()

    def tell(self, text):
        self.window.toast.show_text(text, 10)

    def save(self):
        try:
            self.port.save_settings(self.app)
        except OSError as error:
            self.tell(tr('Not saved: {}').format(error))

    # ---- the Saves page (bbport_save_manager, saves_page) ----------------------------------------
    def plays_seamless(self):
        return False

    def scan_saves(self, game, **options):
        # savedata-backups: the folders the earlier versions copied the saves into
        return saves.scan('', game, roots=[self.user_dir() / 'savedata-backups'], **options)

    def game_names(self):
        app = self.backend.app
        return character.names(Path(app.get('game_dir') or '').expanduser(),
                               app.get('language') or str(self.port.system_game_language()))

    def to_recycle_bin(self, path):
        return QFile(str(path)).moveToTrash()

    def open_path(self, path):
        self.window.open_folder(Path(path))

    def show_backup(self, item):
        self.open_path(item.path.parent)

    # ---- the recommendation in this port's settings ----------------------------------------------
    def port_entries(self, entries):
        now, out = self.current_settings(), []
        width, height = self.display_size()
        preset = next((value for _store, key, value, _why in entries if key == 'preset'), now['preset'])
        for store, key, value, why in entries:
            if key == 'output_res' and value != now[key] and (
                    height <= 800 or value == list(hardware.outputs(width, height).values())[-1]):
                value = 'auto'  # the monitor's own size (also 16:10 ones, the Steam Deck's)
            elif key == 'upscaler' and value == 'dlss' and not self.dlss_ready():
                value, why = 'fsr3', "FSR 3.1: DLSS needs NVIDIA's driver and its library (chosen below)."
            elif key == 'upscaler' and value == 'fsr4' and not self.port.fsr411_problem(
                    self.port.fsr411_dir(), self.output_now(), int(preset)):
                value = 'fsr411'  # the package's, or built from the player's DLL
            elif key == 'frame_cap':
                mode = next(entry[2] for entry in entries if entry[1] == 'fps_mode')
                rate = min(120, max((round(s.refreshRate()) for s in QGuiApplication.screens()), default=60))
                if mode != 'uncap' or 0 < int(now['fps_limit']) <= rate:
                    continue
                key, value, why = 'fps_limit', rate, ("The display's refresh rate, at most 120 (the game's timing "
                                                      'breaks above).')
            elif key == 'anti_aliasing':
                continue  # this port's anti-aliasing follows the upscaler by itself (auto)
            elif key == 'frame_gen':
                key = 'frame_generation'
            out.append((store, key, value, why))
        return out

    def dlss_ready(self):
        """NVIDIA's own driver (Mesa's NVK has no DLSS), the bridge and NVIDIA's library."""
        folder, find = self.port.dlss_dir(), self.port.ngx_libraries
        return 'NVK' not in self.gpu_line and (folder / 'libbbport_dlss.so').is_file() and bool(
            find(self.user_dir() / 'dlss') or find(folder))

    # ---- detection -----------------------------------------------------------------------------
    def start(self):
        threading.Thread(target=self.detect, daemon=True).start()

    def detect(self):
        """In a thread: the graphics card the game uses (bb-gpu-capabilities), the monitors, the processor and the
        memory; then the rating on the window's thread."""
        def read(path):
            try:
                return Path(path).read_text(encoding='utf-8', errors='replace')
            except OSError:
                return ''
        try:
            self.cpu, self.ram = cpu_from_info(read('/proc/cpuinfo')), memory_from_info(read('/proc/meminfo'))
            self.displays = self.port.connected_displays()
            self.gpu_line = gpu_line(self.port.graphics_card(self.app), self.cpu.name)
        except (OSError, ValueError, subprocess.SubprocessError) as error:  # a guide: never stops the launcher
            print(f'Launcher: the hardware check stopped ({error})', file=sys.stderr)
        self.later(self.hardware_ready)

    def hardware_ready(self):
        super().hardware_ready()
        self.save()
