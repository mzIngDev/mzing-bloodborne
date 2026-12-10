# SPDX-License-Identifier: GPL-2.0-or-later
"""The Windows port's tools in the shared launcher: FSR 4's files and fsr4vk, downloaded as the Tk
launcher's buttons do (its fsr4_missing / FSR4_BASE and fetch_fsr4vk)."""
import threading

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QPushButton

from .i18n import tr
from .widgets import Alert, Row


class Signals(QObject):
    done = Signal(object)  # a callback, run on the window's thread


class WindowsTools:
    def __init__(self, window):
        self.window, self.backend, self.port = window, window.backend, window.backend.port
        self.signals = Signals()
        self.signals.done.connect(lambda finish: finish())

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

        def download(progress, finish):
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
        return self.download_row(o, status, download)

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

    # ---- controls (windows_input.py: input.ini) -------------------------------------------------
    def input(self):
        if getattr(self, '_input', None) is None:
            from .windows_input import WindowsInput
            self._input = WindowsInput(self)
        return self._input

    ROWS = {'fsr4_assets': fsr4_row, 'fsr4vk': fsr4vk_row,
            'play_with': lambda self, o: self.input().play_with_row(o),
            'ds3_layout': lambda self, o: self.input().layout_row(o),
            'key_bindings': lambda self, o: self.input().editor_row(o),
            'pad_bindings': lambda self, o: self.input().editor_row(o),
            **{f'mouse_{key}': lambda self, o: self.input().mouse_row(o)
               for key in ('enabled', 'stick', 'camera', 'camera_sensitivity', 'speed', 'speed_offset',
                           'sensitivity_y', 'invert_x', 'invert_y')}}
    ACTIONS = {}
