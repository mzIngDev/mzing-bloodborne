# SPDX-License-Identifier: GPL-2.0-or-later
"""The Linux port's tools in the shared launcher: Add to Steam, Install from PKG, saves export and
import, the shader cache and Hunter's Atlas's maps. Each does what the GTK launcher's button does,
with the port's own modules (bbport_steam, save_import, bbport_cache, bbport_atlas_maps)."""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QColorDialog, QDialog, QFileDialog, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout,
                               QWidget)

from .i18n import tr
from .widgets import Alert, Combo, Row, Switch

ATLAS_STEPS = {'uv': 'Downloading uv', 'python': 'Installing Python', 'packages': "Installing the generator's libraries",
               'maps': 'Making the maps', 'names': "Names in the game's language", 'art': "The map's art",
               'install': 'Installing the maps'}
ATLAS_ERRORS = {'game': 'No eboot.bin in the game folder',
                'space': 'Not enough space in the data folder: about 900 MB are needed',
                'uv': 'Could not download uv ({}). Check the internet connection and try again',
                'python': 'Could not install Python ({}). Check the internet connection and try again',
                'packages': "Could not install the generator's libraries ({}). Check the internet connection and "
                            'try again'}


class Signals(QObject):
    line = Signal(str)
    done = Signal(object)  # the job's callback result, on the window's thread


class LinuxTools:
    def __init__(self, window):
        self.window = window
        self.backend = window.backend
        self.port = window.backend.port
        self.signals = Signals()
        self.signals.line.connect(lambda text: window.log.appendPlainText(text))  # the Log is made later
        self.signals.done.connect(lambda finish: finish())
        self.atlas = None  # the running preparation (subprocess.Popen)
        self.fsr411 = None  # the running FSR 4.1.x build

    # ---- helpers --------------------------------------------------------------------------------
    def say(self, text, seconds=6):
        self.window.toast.show_text(text, seconds)

    def alert(self, title, body):
        Alert(self.window, title, body, [('ok', 'OK', True)]).exec()

    def confirm(self, title, body, yes):
        alert = Alert(self.window, title, body, [('cancel', 'Cancel', False), ('yes', yes, True)])
        alert.exec()
        return alert.choice == 'yes'

    def game_running(self):
        return self.window.process is not None or self.port.save_import.game_running()

    def user_dir(self):
        chosen = self.backend.get('app', 'user_dir')
        return Path(chosen).expanduser() if chosen else self.port.DATA_DIR / 'user'

    def run(self, command, on_line, finished, cwd=None, new_session=False, env=None):
        """`command` in a thread: each output line to on_line (that thread) and the Log, then
        finished(returncode) on the window's thread. Returns the process."""
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, errors='replace', cwd=cwd,
                                   start_new_session=new_session, env=env)

        def work():
            for text in process.stdout:
                text = text.rstrip('\n')
                on_line(text)
                self.signals.line.emit(text)
            code = process.wait()
            self.signals.done.emit(lambda: finished(code))
        threading.Thread(target=work, daemon=True).start()
        return process

    # ---- Steam ----------------------------------------------------------------------------------
    def add_to_steam(self):
        steam_mod = self.port.bbport_steam
        steam = steam_mod.steam_folder()
        configs = steam_mod.user_configs(steam) if steam else []
        flatpak = bool(steam) and steam_mod.is_flatpak(steam)
        if not configs or not steam_mod.steam_command(flatpak):
            self.alert('Steam', 'Steam was not found (or no one has signed in to it yet)')
            return
        if flatpak and not steam_mod.flatpak_can_spawn():
            if not self.confirm('Steam (Flatpak)', "Flatpak's Steam runs its games in its sandbox, without the game "
                                "folder or the drivers: the shortcut has to start the game outside it "
                                '(flatpak-spawn --host). For that Steam needs the org.freedesktop.Flatpak permission, '
                                'with which it can start programs on your system. Give it?', 'Give the permission'):
                return
            try:
                steam_mod.allow_flatpak_spawn()
            except (OSError, subprocess.CalledProcessError) as error:
                detail = getattr(error, 'stderr', '') or str(error)
                self.alert('Steam', tr('Could not give Steam the permission: {}').format(str(detail).strip()))
                return
        if not steam_mod.steam_running():
            self.write_steam(steam, configs, restart=False)
            return
        if not self.confirm('Steam', 'Steam has to be closed while the game is added; it starts again after. '
                            'Close Steam?', 'Close Steam'):
            return
        steam_mod.shutdown_steam(flatpak)
        tries = [60]

        def poll():
            if steam_mod.steam_running():
                tries[0] -= 1
                if tries[0] == 0:
                    self.alert('Steam', 'Steam did not close. Close it yourself and try again')
                    return
                QTimer.singleShot(1000, poll)
                return
            QTimer.singleShot(1000, lambda: self.write_steam(steam, configs, restart=True))
        QTimer.singleShot(500, poll)

    def write_steam(self, steam, configs, restart):
        try:
            self.port.add_steam_shortcut(steam, configs)
        except (OSError, ValueError) as error:
            self.alert('Steam', tr('Could not add the game to Steam: {}').format(error))
            return
        if restart:
            self.port.bbport_steam.start_steam(self.port.bbport_steam.is_flatpak(steam))
        self.say('Bloodborne added to the Steam library')

    # ---- Install from PKG -----------------------------------------------------------------------
    def install_pkg(self):
        pkgs, _filter = QFileDialog.getOpenFileNames(self.window, tr('.pkg files: game, update, add-ons'),
                                                     str(Path.home()), 'PS4 .pkg (*.pkg *.PKG)')
        if not pkgs:
            return
        dest = QFileDialog.getExistingDirectory(self.window, tr('Where to install the game'), str(Path(pkgs[0]).parent))
        if not dest:
            return
        extractor = self.port.pkg_extractor()
        if not extractor:
            self.alert('PKG', 'pkgextract is missing (the AppImage has it)')
            return
        command = [sys.executable, str(self.port.PORT_DIR / 'scripts/pkg_install.py'), '--dest', dest,
                   '--extractor', extractor, *pkgs]
        found = {}

        def on_line(text):
            key, sep, value = text.partition('=')
            if sep and key in ('GAME_DIR', 'DLC_DIR'):
                found[key] = value

        def finished(code):
            if 'GAME_DIR' in found:
                self.backend.set('app', 'game_dir', found['GAME_DIR'])
                if 'DLC_DIR' in found:
                    self.backend.set('app', 'dlc_dir', found['DLC_DIR'])
                self.window.play.setEnabled(self.window.process is None and self.backend.game_found())
            if code == 0:
                self.say(tr('Game installed: {}').format(found.get('GAME_DIR', dest)), 8)
            elif code != 3:  # 3: installed, and the game check says what is missing (in the Log)
                self.say('Could not install: see Log', 8)
        self.window.nav.setCurrentRow(self.window.names.index('log'))
        self.say('Installing… (see Log)', 8)
        self.run(command, on_line, finished)

    # ---- saves ----------------------------------------------------------------------------------
    def export_saves(self):
        si = self.port.save_import
        if self.game_running():
            self.alert('Export saves', 'Close the game first')
            return
        game = self.backend.get('app', 'game_dir') or None
        if si.saves_in_use(self.user_dir(), game) is None:
            self.alert('Export saves', 'No saves yet: the game will make them here')
            return
        name = f"Bloodborne-saves-{time.strftime('%Y-%m-%d')}.zip"
        chosen, _filter = QFileDialog.getSaveFileName(self.window, tr('Export saves'), str(Path.home() / name),
                                                      'ZIP (*.zip)')
        if not chosen:
            return
        target = Path(chosen)
        if target.suffix.lower() != '.zip':
            target = target.with_name(target.name + '.zip')
        try:
            count = si.export_saves(self.user_dir(), target, game)
        except (si.SaveImportError, OSError) as error:
            self.alert('Could not export the saves', str(error))
            return
        self.window.log.appendPlainText(f'Saves exported into {target} ({count} files)')
        self.say(tr('Saves exported: {}').format(target), 8)

    def import_saves_folder(self):
        if self.game_running():
            self.alert('Import saves', 'Close the game first')
            return
        shadps4 = Path.home() / '.local/share/shadPS4'
        folder = QFileDialog.getExistingDirectory(self.window, tr('Folder with Bloodborne saves'),
                                                  str(shadps4 if shadps4.is_dir() else Path.home()))
        if folder:
            self.import_saves(Path(folder))

    def import_saves_archive(self):
        si = self.port.save_import
        if self.game_running():
            self.alert('Import saves', 'Close the game first')
            return
        chosen, _filter = QFileDialog.getOpenFileName(self.window, tr('Archive with saves (.zip)'), str(Path.home()),
                                                      'ZIP (*.zip *.ZIP)')
        if not chosen:
            return
        unpacked = Path(tempfile.mkdtemp(prefix='bbport-saves-')) / si.SAVE_DIR
        try:
            si.unpack_export(chosen, unpacked)
            self.import_saves(unpacked, shown=chosen)
        except (si.SaveImportError, OSError) as error:
            self.alert('Could not import the saves', str(error))
        finally:
            shutil.rmtree(unpacked.parent, ignore_errors=True)

    def import_saves(self, folder, shown=None):
        si = self.port.save_import
        found = si.find(folder)
        if not found:
            self.alert('Import saves', 'This is a PS4 copy on a USB drive (sdimg_*): it is encrypted with the console\'s '
                       'keys. Export the save without encryption on the PS4 (Apollo Save Tool) or with Save Wizard'
                       if si.encrypted_ps4_save(folder) else 'No Bloodborne saves in this folder (SPRJ0005, userdata)')
            return
        source, when = found[0]
        body = tr('From {} (changed {}). The current saves are copied into {} first').format(
            shown or source, time.strftime('%Y-%m-%d %H:%M', time.localtime(when)), self.user_dir() / 'savedata-backups')
        if not self.confirm('Import saves?', body, 'Import'):
            return
        if self.game_running():
            self.alert('Import saves', 'Close the game first')
            return
        try:
            target, backup = si.import_saves(source, self.user_dir(), self.backend.get('app', 'game_dir') or None)
        except (si.SaveImportError, OSError) as error:
            self.alert('Could not import the saves', str(error))
            return
        self.window.log.appendPlainText(f'Saves imported from {shown or source} into {target}'
                                        + (f'; previous saves in {backup}' if backup else ''))
        self.say('Saves imported')

    # ---- shader cache ---------------------------------------------------------------------------
    def clear_cache(self):
        if self.window.process is not None:
            self.alert('Clear the shader cache?', 'Close the game first')
            return
        if not self.confirm('Clear the shader cache?', 'The game builds its shaders again: the first minutes in '
                            'each area may stutter. Saves and settings are not touched.', 'Clear'):
            return
        try:
            self.port.bbport_cache.clear(self.user_dir())
        except OSError as error:
            self.alert('Clear the shader cache?', tr('Could not clear the cache: {}').format(error))
            return
        self.say('Shader cache cleared')

    # ---- Hunter's Atlas -------------------------------------------------------------------------
    def atlas_prepare(self):
        maps = self.port.bbport_atlas_maps
        if self.atlas is not None:  # a second press cancels it, as the GTK launcher's Cancel
            try:
                os.killpg(self.atlas.pid, signal.SIGTERM)
            except OSError:
                self.atlas.terminate()
            return
        if self.window.process is not None:
            self.alert("Map (Hunter's Atlas)", 'Close the game first')
            return
        game = Path(self.backend.get('app', 'game_dir') or '.').expanduser()
        if not (game / 'eboot.bin').is_file():
            self.alert("Map (Hunter's Atlas)", 'Choose the game folder first')
            return
        data = self.port.DATA_DIR
        body = ('The maps are made again from the game files (a few minutes). The current ones stay until the new '
                'ones are ready' if maps.maps_state(data)['ready'] else
                'The launcher downloads about 200 MB (Python and the map generator\'s libraries) and makes the maps '
                'from your game files; about 600 MB in the data folder in all. It takes a few minutes; the game '
                'cannot be started meanwhile')
        if not self.confirm('Prepare the maps?', body, 'Prepare'):
            return
        language = self.backend.get('app', 'language') or str(self.port.system_game_language())
        command = [sys.executable, str(self.port.PORT_DIR / 'launcher' / 'bbport_atlas_maps.py'), 'prepare',
                   '--data-dir', str(data), '--game-dir', str(game), '--language', language]
        outcome = {}

        def on_line(text):
            try:
                record = json.loads(text)
            except ValueError:
                return
            if isinstance(record, dict):
                if 'progress' in record:
                    step = tr(ATLAS_STEPS.get(record.get('stage'), ''))
                    self.signals.done.emit(lambda: self.say(f"{step} {record['progress']} %", 30))
                elif 'error' in record or 'done' in record:
                    outcome.update(record)

        def finished(_code):
            self.atlas = None
            self.window.play.setEnabled(self.backend.game_found())
            if outcome.get('done'):
                self.backend.set('app', 'atlas', True)
                switch = self.window.switches.get('atlas')
                if switch is not None:
                    switch.setChecked(True)
                self.say('The maps are ready')
            elif outcome.get('error') == 'cancelled':
                self.say('Map preparation cancelled; the previous maps are untouched')
            else:
                key = ATLAS_ERRORS.get(outcome.get('error'), 'Could not prepare the maps ({}). Details in the Log')
                self.alert("Map (Hunter's Atlas)", tr(key).format(outcome.get('detail') or outcome.get('error')))
        self.window.play.setEnabled(False)
        self.window.log.appendPlainText('— preparing the maps —')
        self.say(tr(ATLAS_STEPS['uv']), 30)
        self.atlas = self.run(command, on_line, finished, cwd=str(self.port.PORT_DIR), new_session=True)

    def atlas_delete(self):
        maps = self.port.bbport_atlas_maps
        if self.atlas is not None or self.window.process is not None:
            return
        data = self.port.DATA_DIR
        size = maps.maps_state(data)['bytes'] or maps.folder_bytes(data / maps.TOOLS)
        if not self.confirm('Delete the maps?', tr('The maps and their tools (about {} MB) are deleted. They can be '
                                                   'prepared again').format(size >> 20), 'Delete'):
            return
        maps.delete(data)
        self.backend.set('app', 'atlas', False)
        switch = self.window.switches.get('atlas')
        if switch is not None:
            switch.setChecked(False)
        left = [data / name for name in (maps.MAPS, maps.TOOLS) if (data / name).exists()]
        if left:
            self.alert("Map (Hunter's Atlas)", tr('Could not delete everything: the folder {} is left').format(left[0]))
        else:
            self.say('Maps deleted')

    # ---- FSR 4.1.1 / 4.1.2 from the player's AMD files --------------------------------------------
    def choose_dll(self, title):
        folder = self.backend.get('app', 'fsr411_dll_dir') or str(Path.home())
        chosen, _filter = QFileDialog.getOpenFileName(self.window, title, folder, 'DLL (*.dll *.DLL)')
        return chosen

    def fsr411_dll(self, upscaler=None, loader=None):
        """The GTK launcher's on_fsr411_dll: its fsr411_dll_check, then the build."""
        if self.fsr411 is not None:  # a second press cancels it
            self.stop_fsr411()
            return
        ptr = self.port.tr
        upscaler = upscaler or self.choose_dll(ptr("DLL апскейлера AMD (amd_fidelityfx_upscaler_dx12.dll)"))
        if not upscaler:
            return
        self.backend.app['fsr411_dll_dir'] = str(Path(upscaler).parent)
        self.window.store_app('fsr411_dll', str(upscaler))
        answer = self.port.fsr411_dll_check(upscaler, loader)
        if answer[0] == 'alert':
            self.alert(answer[1], answer[2])
        elif answer[0] == 'loader':
            self.say(answer[1], 8)
            chosen = self.choose_dll(ptr("Загрузчик FidelityFX (amd_fidelityfx_loader_dx12.dll или "
                                         "amd_fidelityfx_dx12.dll)"))
            if chosen:
                self.fsr411_dll(upscaler, chosen)
        else:
            self.start_fsr411(upscaler, answer[1])

    def fsr412_driver(self):
        """FSR 4.1.2: the driver's FSR 4 module answers through AMD's upscaler DLL (the one FSR 4.1.1 was
        built from, else chosen now)."""
        if self.fsr411 is not None:
            self.stop_fsr411()
            return
        ptr = self.port.tr
        driver, _filter = QFileDialog.getOpenFileName(
            self.window, ptr("Драйвер AMD: установщик Adrenalin (.exe) или amdxcffx64.dll"), str(Path.home()),
            'EXE, DLL (*.exe *.EXE *.dll *.DLL)')
        if not driver:
            return
        upscaler = self.backend.get('app', 'fsr411_dll') or ''
        if not (upscaler and Path(upscaler).is_file()):
            self.say(ptr("Ещё нужна DLL FSR 4.1.x: выберите amd_fidelityfx_upscaler_dx12.dll"), 8)
            upscaler = self.choose_dll(ptr("DLL апскейлера AMD (amd_fidelityfx_upscaler_dx12.dll)"))
        if upscaler:
            self.start_fsr411(driver, upscaler)

    def start_fsr411(self, first, second):
        ptr = self.port.tr
        command, env = self.port.fsr411_build_command(first, second)
        self.window.log.appendPlainText(ptr("\n— сборка FSR 4.1.1 из {} —\n").format(first))
        self.window.play.setEnabled(False)
        self.say(ptr("Подготовка…"), 30)
        cancelled = [False]
        self.fsr411_cancelled = cancelled

        def on_line(text):
            step = re.match(r'\[\s*(\d+)/(\d+)\]', text)
            if step:
                note = ptr("Запись проходов DLL под Proton: {} из {}").format(*step.groups())
            elif text.startswith('Translating'):
                note = ptr("Перевод проходов в SPIR-V…")
            else:
                return
            self.signals.done.emit(lambda: self.say(note, 60))

        def finished(code):
            self.fsr411 = None
            self.window.play.setEnabled(self.window.process is None and self.backend.game_found())
            self.window.log.appendPlainText(ptr("— сборка FSR 4.1.1 завершилась (код {}) —\n").format(code))
            if code == 0:
                self.backend.set('ini', 'upscaler', 'fsr411')
                combo = self.window.combos.get('upscaler')
                if combo is not None:
                    combo.choose('fsr411')
                self.say(ptr("FSR 4.1.1 собран и выбран"), 8)
            elif cancelled[0]:
                self.say(ptr("Сборка FSR 4.1.1 отменена"))
            else:
                message = self.port.FSR411_BUILD_ERRORS.get(code, "Сборка не удалась (код {}): подробности в журнале")
                self.alert(ptr("FSR 4.1.1 не собран"), ptr(message).format(code))
        try:
            # its own session: Proton and its helpers stop together (Cancel)
            self.fsr411 = self.run(command, on_line, finished, cwd=str(self.port.PORT_DIR), new_session=True, env=env)
        except OSError as error:
            self.window.play.setEnabled(self.backend.game_found())
            self.say(ptr("Не удалось запустить: {}").format(error), 8)

    def stop_fsr411(self):
        self.fsr411_cancelled[0] = True
        try:
            os.killpg(self.fsr411.pid, signal.SIGTERM)
        except OSError:
            self.fsr411.terminate()

    # ---- rows of their own (options.py: kind 'tool') --------------------------------------------
    def ab_swap_row(self, o):
        """Cross on the gamepad's b (east) button and circle on a (south): two bindings at once."""
        ini = self.backend.ini
        swapped = (ini.get('pad.cross') or '').casefold() == 'b' and (ini.get('pad.circle') or '').casefold() == 'a'
        switch = Switch(swapped)
        self.ab_switch = switch  # the bindings' editor turns it as pad.cross and pad.circle change

        def toggled(on):
            try:
                self.backend.ini['pad.cross'] = 'b' if on else None  # None: back to the default
                self.backend.set('ini', 'pad.circle', 'a' if on else None)
            except OSError as error:
                self.say(tr('Not saved: {}').format(error))
        switch.toggled.connect(toggled)
        return Row(o.label, o.help, switch)

    def lightbar_row(self, o):
        app = self.backend.app
        holder = QWidget()
        lay = QHBoxLayout(holder)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)
        colour = QPushButton()
        colour.setFixedSize(44, 28)
        colour.setCursor(Qt.CursorShape.PointingHandCursor)
        switch = Switch(bool(app.get('pad_lightbar')))

        def paint(value):
            colour.setStyleSheet(f'background: {value}; border-radius: 6px; border: 1px solid rgba(255,255,255,0.25);')
        current = app.get('pad_lightbar_colour') or ''
        paint(current if QColor.isValidColorName(current) else '#b00000')

        def pick():
            chosen = QColorDialog.getColor(QColor(app.get('pad_lightbar_colour') or '#b00000'), self.window,
                                           tr(o.label))
            if chosen.isValid():
                paint(chosen.name())
                self.window.store_app('pad_lightbar_colour', chosen.name())
        colour.clicked.connect(pick)
        switch.toggled.connect(lambda on: (colour.setEnabled(on), self.window.store_app('pad_lightbar', on)))
        colour.setEnabled(switch.isChecked())
        lay.addWidget(colour)
        lay.addWidget(switch)
        return Row(o.label, o.help, holder)

    FRAME_GENS = [('off', 'Off'), ('fsr3', 'FSR 3.1 (experimental)'), ('dlss2', 'DLSS 2x (NVIDIA RTX 40/50)'),
                  ('dlss3', 'DLSS 3x (NVIDIA RTX 50)'), ('dlss4', 'DLSS 4x (NVIDIA RTX 50)')]

    def frame_gen_row(self, o):
        """The GTK launcher's frame_gen_choice / frame_gen_ini: one choice, two bbport.ini keys."""
        combo = Combo(self.FRAME_GENS, self.port.frame_gen_choice(self.backend.ini))

        def chosen(value):
            try:
                for key, written in self.port.frame_gen_ini(value).items():
                    self.backend.ini[key] = written
                self.backend.set('ini', 'frame_generation', self.backend.ini['frame_generation'])
            except OSError as error:
                self.say(tr('Not saved: {}').format(error))
        combo.changed.connect(chosen)
        return Row(o.label, o.help, combo)

    def dlss_row(self, o):
        """NVIDIA's DLSS libraries (dlss_status / install_ngx_library): chosen like the FSR 4.1.1 DLL."""
        port, ptr = self.port, self.port.tr
        holder = QWidget()
        lay = QHBoxLayout(holder)
        lay.setContentsMargins(0, 0, 0, 0)
        choose, remove = QPushButton(tr('Choose file…')), QPushButton(tr('Remove'))
        for button in (choose, remove):
            button.setObjectName('pill')
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            lay.addWidget(button)
        row = Row(o.label, '', holder)

        def show():
            text, own = port.dlss_status(self.user_dir())
            row.subtitle.setText(text)
            row.subtitle.setVisible(True)
            remove.setEnabled(own)

        def chosen():
            path, _filter = QFileDialog.getOpenFileName(
                self.window, ptr("Библиотека DLSS NVIDIA (libnvidia-ngx-dlss.so.*, libnvidia-ngx-dlssg.so.*)"),
                str(Path.home()), 'libnvidia-ngx-dlss*.so.* nvngx_dlss*.dll (libnvidia-ngx-dlss*.so* *.dll *.DLL)')
            if not path:
                return
            answer = port.install_ngx_library(path, self.user_dir())
            if answer[0] == 'alert':
                self.alert(answer[1], answer[2])
            else:
                self.say(answer[1])
            show()

        def removed():
            for prefix in (port.NGX_PREFIX, port.NGX_FG_PREFIX):
                for old in port.ngx_libraries(self.user_dir() / 'dlss', prefix):
                    try:
                        old.unlink()
                    except OSError:
                        pass
            show()
        choose.clicked.connect(chosen)
        remove.clicked.connect(removed)
        show()
        return row

    # ---- key and button bindings (the GTK launcher's Assign / Add another / Reset) --------------
    def binding_default(self, kind, name):
        """An input's default binding: the keyboard's as the chosen layout has it."""
        port = self.port
        default = next(key if kind == 'key' else pad for n, _l, key, pad in port.CONTROLS if n == name)
        if kind == 'key' and self.backend.ini.get('keyboard_layout') != 'classic':
            default = port.KEY_DEFAULTS_07.get(name, default)
        return default

    def binding_text(self, kind, name):
        ptr = self.port.tr
        value = self.backend.ini.get(f'{kind}.{name}')
        if value is None:
            default = self.binding_default(kind, name)
            return ptr("{} (по умолчанию)").format(default) if default else ptr("не назначено")
        return value or ptr("не назначено")

    def set_binding(self, kind, name, value):
        """value: the binding, or None for the default."""
        try:
            self.backend.set('ini', f'{kind}.{name}', value)
        except OSError as error:
            self.say(tr('Not saved: {}').format(error))
        if kind == 'pad' and name in ('cross', 'circle') and getattr(self, 'ab_switch', None) is not None:
            ini = self.backend.ini
            self.ab_switch.blockSignals(True)
            self.ab_switch.setChecked((ini.get('pad.cross') or '').casefold() == 'b'
                                      and (ini.get('pad.circle') or '').casefold() == 'a')
            self.ab_switch.blockSignals(False)

    def read_input(self, kind, done):
        """Waits for a key or button (bb-gpu-capabilities --read-input) in a thread: done(name or None)."""
        port = self.port
        tool = port.PORT_DIR / ('bin' if port.PACKAGED else 'out') / 'bb-gpu-capabilities'

        def work():
            try:
                out = subprocess.run([str(tool), '--read-input', kind], stdin=subprocess.DEVNULL,
                                     capture_output=True, text=True, errors='replace').stdout
            except OSError as error:
                self.signals.done.emit(lambda: (self.say(port.tr("Не удалось запустить: {}").format(error)), done(None)))
                return
            words = out.strip().split(' ', 1)
            self.signals.done.emit(lambda: done(words[1] if len(words) == 2 and words[0] == kind else None))
        threading.Thread(target=work, daemon=True).start()

    def bindings(self, kind, title):
        """The bindings' editor: every input of `kind` ('key' or 'pad'), as the GTK launcher's expander."""
        port, ptr = self.port, self.port.tr
        dialog = QDialog(self.window)
        dialog.setObjectName('alert')
        dialog.setWindowTitle(title)
        dialog.resize(640, 620)
        outer = QVBoxLayout(dialog)
        area = QScrollArea()
        area.setWidgetResizable(True)
        body = QWidget()
        body.setObjectName('scrollBody')
        lay = QVBoxLayout(body)
        lay.setSpacing(6)
        busy = []  # one key or button awaited at a time
        for name, label, key_default, pad_default in port.CONTROLS:
            if (key_default if kind == 'key' else pad_default) is None:
                continue
            holder = QWidget()
            buttons = QHBoxLayout(holder)
            buttons.setContentsMargins(0, 0, 0, 0)
            row = Row(ptr(label), self.binding_text(kind, name), holder)

            def assign(row=row, name=name, add=False):
                if busy:
                    return
                busy.append(name)
                row.subtitle.setText(ptr("Нажмите клавишу или кнопку… (Esc — отмена)"))

                def got(new):
                    busy.clear()
                    if new is not None and add:
                        current = self.backend.ini.get(f'{kind}.{name}')
                        value = port.add_binding(self.binding_default(kind, name) if current is None else current, new)
                        if value is None:
                            self.say(ptr("Уже назначено, или достигнут предел ({}): сначала сбросьте")
                                     .format(port.MAX_BINDINGS), 8)
                        else:
                            self.set_binding(kind, name, value)
                    elif new is not None:
                        self.set_binding(kind, name, new)
                    row.subtitle.setText(self.binding_text(kind, name))
                self.read_input(kind, got)

            def reset(row=row, name=name):
                self.set_binding(kind, name, None)
                row.subtitle.setText(self.binding_text(kind, name))
            for text, action in ((ptr("Назначить"), assign), (ptr("Добавить ещё"), lambda _c=False, a=assign: a(add=True)),
                                 (ptr("Сбросить"), reset)):
                button = QPushButton(text)
                button.setCursor(Qt.CursorShape.PointingHandCursor)
                button.setAccessibleName(f'{text}: {ptr(label)}')  # a screen reader says which input
                button.clicked.connect(lambda _c=False, a=action: a())
                buttons.addWidget(button)
            lay.addWidget(row)
        lay.addStretch(1)
        area.setWidget(body)
        outer.addWidget(area)
        close = QPushButton(tr('Close'))
        close.setObjectName('play')
        close.clicked.connect(dialog.accept)
        outer.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        dialog.exec()

    def bindings_row(self, o):
        kind = 'key' if o.key == 'key_bindings' else 'pad'
        edit = QPushButton(tr('Edit…'))
        edit.setObjectName('pill')
        edit.setCursor(Qt.CursorShape.PointingHandCursor)
        edit.clicked.connect(lambda: self.bindings(kind, tr(o.label)))
        return Row(o.label, o.help, edit)

    # ---- local co-op (the GTK launcher's Local co-op page) ----------------------------------------
    def coop_controllers_row(self, o):
        """Each player's controller: none, the keyboard and mouse, or a connected one by device path (two of one
        model told apart by it), the saved one kept while it is not connected. With none saved, the connected
        ones in order, then the keyboard."""
        port, ptr = self.port, self.port.tr
        coop = port.bbport_coop
        connected = [(path, name) for _guid, name, _type, path in port.connected_gamepads(paths=True) if path]
        names = [name for _path, name in connected]
        choices = [('', ptr("Не выбран")), (coop.KEYBOARD, ptr("Клавиатура и мышь"))]
        choices += [(path, name if names.count(name) == 1 else f'{name} ({Path(path).name})') for path, name in connected]
        saved = list(self.backend.app.get('coop_controllers') or [])
        if not any(saved):
            saved = [path for path, _name in connected] + [coop.KEYBOARD]
        saved = (saved + [''] * coop.MAX_PLAYERS)[:coop.MAX_PLAYERS]
        holder = QWidget()
        lay = QVBoxLayout(holder)
        lay.setContentsMargins(0, 0, 0, 0)
        for player in range(coop.MAX_PLAYERS):
            own = list(choices)
            if saved[player] not in [value for value, _text in own]:
                own.append((saved[player], ptr("{} (не подключён)").format(saved[player])))
            combo = Combo(own, saved[player])

            def chosen(value, player=player):
                saved[player] = value
                self.window.store_app('coop_controllers', list(saved))
            combo.changed.connect(chosen)
            line = QHBoxLayout()
            line.addWidget(QLabel(ptr("Игрок {}").format(player + 1)))
            line.addWidget(combo, 1)
            lay.addLayout(line)
        return Row(o.label, o.help, holder)

    def coop_copy_saves(self, player):
        """Player 1's saves (the launcher's) as player `player`'s, after a backup of theirs, with no game running."""
        port, ptr = self.port, self.port.tr
        title = ptr("Скопировать сохранения игрока 1")
        if self.game_running():
            self.alert(title, ptr("Сначала закройте игру"))
            return
        game = self.backend.get('app', 'game_dir') or None
        source = port.save_import.saves_in_use(self.user_dir(), game)
        if source is None:
            self.alert(title, ptr("У игрока 1 пока нет сохранений"))
            return
        if not self.confirm(title, ptr("Сохранения игрока {} заменятся сохранениями игрока 1 (его прежние сначала "
                                       "копируются в savedata-backups)").format(player), ptr("Скопировать")):
            return
        try:
            _saves, backup = port.save_import.import_saves(
                source, port.bbport_coop.data_dir(port.DATA_DIR, player) / 'user', game)
        except (OSError, port.save_import.SaveImportError) as error:
            self.alert(title, ptr("Не удалось скопировать: {}").format(error))
            return
        done = ptr("Сохранения игрока 1 скопированы игроку {}").format(player)
        self.say(done + (ptr("; его прежние в {}").format(backup) if backup else ''), 8)

    def coop_play(self):
        port, ptr = self.port, self.port.tr
        app = self.backend.app
        problem = port.bbport_coop.problems(int(app.get('coop_players') or 2), list(app.get('coop_controllers') or []))
        if problem:
            self.alert(ptr("Локальный кооп"), ptr({
                'x11': "Окна игроков расставляются через X11, а X-сервера нет: включите XWayland "
                       "в настройках сеанса или запустите сеанс X11",
                'controller': "Выберите контроллер для каждого игрока",
                'same controller': "Один контроллер выбран у двух игроков",
                'keyboard twice': "Клавиатура и мышь могут быть только у одного игрока",
            }[problem[0]]))
            return
        if not self.backend.game_found():
            self.alert(ptr("Локальный кооп"), tr('Choose the game folder in Setup'))
            return
        self.window.start_game(coop=True)

    ROWS = {'coop_controllers': coop_controllers_row, 'key_bindings': bindings_row, 'pad_bindings': bindings_row, 'dlss_library': dlss_row, 'ab_swap': ab_swap_row, 'lightbar': lightbar_row, 'frame_generation': frame_gen_row}

    ACTIONS = {'steam': add_to_steam, 'pkg': install_pkg, 'saves_export': export_saves,
               'saves_import_folder': import_saves_folder, 'saves_import_zip': import_saves_archive,
               'cache_clear': clear_cache, 'fsr411_dll': fsr411_dll, 'fsr412_driver': fsr412_driver, 'coop_saves_2': lambda self: self.coop_copy_saves(2),
               'coop_saves_3': lambda self: self.coop_copy_saves(3), 'coop_saves_4': lambda self: self.coop_copy_saves(4),
               'coop_play': coop_play, 'atlas_prepare': atlas_prepare, 'atlas_delete': atlas_delete}
