# SPDX-License-Identifier: GPL-2.0-or-later
"""The Windows port's tools in the shared launcher: FSR 4's files and fsr4vk, downloaded as the Tk
launcher's buttons do (its fsr4_missing / FSR4_BASE and fetch_fsr4vk)."""
import threading
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QFileDialog, QPushButton

from .i18n import tr
from .widgets import Alert, Row


class Signals(QObject):
    done = Signal(object)  # a callback, run on the window's thread


class WindowsTools:
    def __init__(self, window):
        self.window, self.backend, self.port = window, window.backend, window.backend.port
        self.signals = Signals()
        self.signals.done.connect(lambda finish: finish())
        from .windows_setup import PcSetup
        self.pc = PcSetup(self)
        self.pc.start()
        from PySide6.QtCore import QTimer
        from .windows_guide import maybe_open
        QTimer.singleShot(0, lambda: maybe_open(self))  # the first start's guide, over the window once it is up

    def later(self, function):
        self.signals.done.emit(function)

    def failed(self, title, error):
        Alert(self.window, title, tr('Download failed: {}').format(error), [('ok', 'OK', True)]).exec()

    def download_row(self, o, status, download):
        """A row whose subtitle says what is there and whose button downloads what is missing (download(progress,
        finish)); the button stays grey while it works or when nothing is missing."""
        button = QPushButton(tr('Download'))
        button.setObjectName('pill')
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        row = Row(o.label, '', button)

        def show(note=''):
            text, missing = status()
            row.subtitle.setText('\n'.join(t for t in (text, note, tr(o.help)) if t))
            row.subtitle.setVisible(True)
            button.setEnabled(missing and button.property('busy') is not True)

        def start():
            button.setProperty('busy', True)
            button.setEnabled(False)

            def finish(error=None):
                button.setProperty('busy', False)
                show()
                if error:
                    self.failed(tr(o.label), error)
            download(lambda note: self.later(lambda: show(note)), lambda error=None: self.later(lambda: finish(error)))
        button.clicked.connect(start)
        show()
        return row

    # ---- FSR 4's files (fsr4_shaders) -----------------------------------------------------------
    def fsr4_row(self, o):
        port = self.port
        folder = port.PORT_DIR / 'fsr4_shaders'

        def status():
            total, missing = len(port.fsr4_files()), len(port.fsr4_missing())
            return (tr('Installed: {} files in {}.').format(total, folder) if not missing else
                    tr('{} of {} files missing in {}.').format(missing, total, folder)), bool(missing)

        return self.download_row(o, status, self.download_fsr4)

    def download_fsr4(self, progress, finish):
        """FSR 4's missing files into fsr4_shaders, in a thread: progress('n%'), then finish(error or nothing)."""
        port = self.port
        folder = port.PORT_DIR / 'fsr4_shaders'

        def work():
            try:
                folder.mkdir(parents=True, exist_ok=True)
                names = port.fsr4_missing()
                for done, name in enumerate(names, 1):
                    part = folder / (name + '.part')
                    with port.bbport_tls.urlopen(f'{port.FSR4_BASE}/{name}', timeout=60) as response:
                        part.write_bytes(response.read())
                    part.replace(folder / name)
                    progress(f'{done * 100 // len(names)}%')
            except Exception as failure:  # a broken download too (IncompleteRead)
                finish(port.connection_error(failure, port.FSR4_BASE))
                return
            finish()
        threading.Thread(target=work, daemon=True).start()

    # ---- fsr4vk (FSR 4.1 on Vulkan) ---------------------------------------------------------------
    def fsr4vk_row(self, o):
        port = self.port
        fetch = port.fetch_fsr4vk

        def folder():
            env = port.bbport_fsr411.environment(port.PORT_DIR, self.backend.app)
            return port.bbport_fsr411.vulkan_folder(port.PORT_DIR, port.DATA_DIR, env)

        def status():
            ok = fetch.files_ok(folder())
            return (tr('Installed in {}.').format(folder()) if ok else
                    tr('Vulkan (fsr4vk): files missing or need updating.')), not ok

        def download(progress, finish):
            def work():
                try:
                    fetch.fetch(folder(), lambda done, total: progress(f'{min(100, done * 100 // max(total, 1))}%'))
                    if not fetch.files_ok(folder()):
                        raise fetch.FetchError(tr('Vulkan (fsr4vk): files missing or need updating.'))
                except Exception as failure:
                    finish(port.error_text(failure))
                    return
                finish()
            threading.Thread(target=work, daemon=True).start()
        return self.download_row(o, status, download)

    # ---- achievements from another installation (the Tk launcher's import_trophies) -------------------
    def ask(self, body):
        alert = Alert(self.window, 'Bloodborne', body, [('no', 'No', False), ('yes', 'Yes', True)])
        alert.exec()
        return alert.choice == 'yes'

    def import_trophies(self, folder=None):
        """The trophies of other installations (another port folder, shadPS4 and its forks, the Windows before, or
        a folder the player picks) added to this port's after a copy of its trophies.log (add_unlocks). The search
        walks folders: in a thread."""
        port = self.port
        if getattr(self, 'trophy_searching', False):
            return
        problem = port.missing_saves_folder({'user_dir': self.backend.get('app', 'user_dir') or ''})
        if problem:
            Alert(self.window, 'Bloodborne', problem, [('ok', 'OK', True)]).exec()
            return
        self.trophy_searching = True
        self.window.toast.show_text(tr('Looking for achievements on this PC…'), 30)
        target = Path(self.backend.get('app', 'user_dir') or port.DATA_DIR / 'user') / port.trophies.LOG_NAME
        game = self.backend.get('app', 'game_dir') or ''

        def work():
            try:
                records = (port.saves.trophy_records_in(folder, [target]) if folder else
                           port.saves.trophy_records(port.PORT_DIR, game, [target]))
                found = [(where, path, port.trophies.missing(port.trophies.read_unlocks(path), target))
                         for where, path in records]
            except Exception:  # a search must never take the launcher down
                found = []
            self.later(lambda: self.offer_trophies(found, target, folder))
        threading.Thread(target=work, daemon=True).start()

    def offer_trophies(self, found, target, folder):
        port, trophies = self.port, self.port.trophies
        self.trophy_searching = False
        self.window.toast.hide()
        have = trophies.read_log(target)
        found = [(where, path, unlocks) for where, path, unlocks in found if set(unlocks) - set(have)]
        if not found:
            text = (tr('No achievements in {} that are not here yet.').format(folder) if folder else
                    tr('No other installation on this PC has achievements that are not here yet.'))
            if self.ask(text + '\n\n' + tr('Choose a folder to look in? An old port folder, a shadPS4 folder or the '
                                            'drive of your old PC.')):
                chosen = QFileDialog.getExistingDirectory(self.window, tr('Choose the folder with the achievements'),
                                                          str(Path.home()))
                if chosen:
                    self.import_trophies(Path(chosen))
            return
        lines = '\n'.join('• ' + tr('{}: {} new here').format(where, len(set(unlocks) - set(have))) + f'\n   {path}'
                          for where, path, unlocks in found)
        if not self.ask(tr('Achievements found:\n\n{}\n\nAdd them to yours? Your trophies.log is copied first, and no '
                           'trophy is removed.').format(lines)):
            return
        union = {}
        for _where, _path, unlocks in found:
            for trophy, when in unlocks.items():
                union[trophy] = min(when, union.get(trophy, when))
        if port.missing_saves_folder({'user_dir': self.backend.get('app', 'user_dir') or ''}):  # its drive went away
            return
        try:
            if not self.backend.get('app', 'user_dir'):  # only this port's own user/ before a first start
                target.parent.mkdir(parents=True, exist_ok=True)
            added, copy = trophies.add_unlocks(union, target)
            tracker = trophies.Tracker(target.parent)  # a platinum the added ones complete, as the Tk launcher
            tracker.refresh_log()
            tracker.award_platinum()
        except OSError as error:
            Alert(self.window, 'Bloodborne', tr('Could not add the achievements: {}').format(error),
                  [('ok', 'OK', True)]).exec()
            return
        done = tr('Achievements added: {} new.').format(added)
        if copy:
            done += '\n\n' + tr('Your previous list is kept as {}.').format(copy)
        Alert(self.window, 'Bloodborne', done, [('ok', 'OK', True)]).exec()
        self.window.show_trophies()

    ACTIONS = {'import_trophies': lambda self: self.import_trophies(),
               'steam': lambda self: self.pc.add_to_steam(),
               'bug_benchmark': lambda self: self.pc.run_bug_benchmark(),
               'seamless_shortcut': lambda self: self.seamless(self.pc.seamless_shortcut),
               'seamless_steam': lambda self: self.seamless(lambda: self.pc.add_to_steam(seamless=True))}

    def seamless(self, make):
        """A Seamless co-op shortcut, once it is there (as the Tk launcher's buttons, grey without it)."""
        import bbport_yharnam
        if not bbport_yharnam.available(self.port.PORT_DIR):
            Alert(self.window, 'Seamless co-op shortcuts', 'Seamless co-op is not in this installation.',
                  [('ok', 'OK', True)]).exec()
            return
        make()

    # ---- controls (windows_input.py: input.ini) -------------------------------------------------
    def input(self):
        if getattr(self, '_input', None) is None:
            from .windows_input import WindowsInput
            self._input = WindowsInput(self)
        return self._input

    ROWS = {'fsr4_assets': fsr4_row, 'fsr4vk': fsr4vk_row,
            'play_with': lambda self, o: self.input().play_with_row(o),
            'ds3_layout': lambda self, o: self.input().layout_row(o),
            'pc_settings': lambda self, o: self.pc.group(),
            'pad_test': lambda self, o: self.input().pad_test_row(o),
            'key_bindings': lambda self, o: self.input().editor_row(o),
            'pad_bindings': lambda self, o: self.input().editor_row(o),
            **{f'mouse_{key}': lambda self, o: self.input().mouse_row(o)
               for key in ('enabled', 'stick', 'camera', 'camera_sensitivity', 'speed', 'speed_offset',
                           'sensitivity_y', 'invert_x', 'invert_y')}}
