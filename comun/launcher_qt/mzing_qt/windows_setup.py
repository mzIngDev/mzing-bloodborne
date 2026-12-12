# SPDX-License-Identifier: GPL-2.0-or-later
"""The Windows port's settings for this PC in the shared launcher: the hardware check, the goal (smooth, balanced,
quiet), the settings for this PC with Apply and Undo, and their automatic adjustment when the hardware changes.

The deciding stays the Tk launcher's own: its SetupMixin (bbport_setup: recommended, apply_profile, auto_settings,
goal_entries ...) and its detect_gpu run here on a stand-in for its window, whose `var` reads and writes the shared
launcher's settings. Only the drawing (pc_page) is new, so both launchers change a player's settings the same way."""
import threading
import types
from pathlib import Path

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFileDialog

from .i18n import tr
from .pc_page import PcPage
from .widgets import Alert

import bbport_display as display  # noqa: E402 (the port's folder is on the path once Backend exists)
import bbport_help
import bbport_setup


class Var:
    """A Tk variable's get/set over the shared launcher's settings, typed as the Tk launcher's var() types them."""

    def __init__(self, setup, key, store):
        self.setup, self.key, self.store = setup, key, store

    def get(self):
        port, value = self.setup.port, self.setup.backend.get(self.store, self.key)
        if self.store == 'ini':
            if self.key in port.INI_FLAGS:
                return str(value) == '1'
            return float(value or 0.5) if self.key == 'sharpness' else str(value)
        return bool(value) if isinstance(port.APP_DEFAULTS.get(self.key), bool) else str(value)

    def set(self, value):
        if self.store == 'ini':
            value = self.setup.port.Launcher.ini_text(self.key, value)
        self.setup.backend.set(self.store, self.key, value)


class Status:
    """The Tk window's status line: here a toast."""

    def __init__(self, window):
        self.window = window

    def configure(self, text='', **_colours):
        if text:
            self.window.toast.show_text(text, 10)


class MessageBox:
    """tkinter.messagebox's calls the mixin makes, as the shared launcher's alerts."""

    def __init__(self, window):
        self.window = window

    def ask(self, text, buttons):
        alert = Alert(self.window, 'Bloodborne', text, buttons)
        alert.exec()
        return alert.choice

    def showinfo(self, _title, text, **_options):
        self.ask(text, [('ok', 'OK', True)])

    showerror = showwarning = showinfo

    def askyesno(self, _title, text, **_options):
        return self.ask(text, [('no', 'No', False), ('yes', 'Yes', True)]) == 'yes'

    def askokcancel(self, _title, text, **_options):
        return self.ask(text, [('cancel', 'Cancel', False), ('ok', 'OK', True)]) == 'ok'


class FileDialog:
    """tkinter.filedialog's calls the mixin makes, as Qt's file dialogs."""

    def __init__(self, window):
        self.window = window

    @staticmethod
    def filters(filetypes):
        return ';;'.join(f'{name} ({pattern})' for name, pattern in filetypes or [])

    def askdirectory(self, title='', initialdir=''):
        return QFileDialog.getExistingDirectory(self.window, title, str(initialdir or ''))

    def askopenfilename(self, title='', initialdir='', filetypes=None):
        return QFileDialog.getOpenFileName(self.window, title, str(initialdir or ''), self.filters(filetypes))[0]

    def asksaveasfilename(self, title='', initialfile='', defaultextension='', filetypes=None):
        chosen = QFileDialog.getSaveFileName(self.window, title, str(initialfile or ''), self.filters(filetypes))[0]
        return chosen + defaultextension if chosen and defaultextension and '.' not in Path(chosen).name else chosen


class Clipboard:
    """The Tk root's clipboard calls the mixins make."""

    def clipboard_clear(self):
        QGuiApplication.clipboard().clear()

    def clipboard_append(self, text):
        QGuiApplication.clipboard().setText(QGuiApplication.clipboard().text() + text)


class PlayButton:
    """The Tk Play button's configure(state=) for a game test: the shared launcher's Play."""

    def __init__(self, window):
        self.window = window

    def configure(self, state='normal', **_options):
        self.window.play.setEnabled(state != 'disabled')


class PcSetup(PcPage, bbport_setup.SetupMixin, bbport_help.HelpMixin):
    def __init__(self, tools):
        self.window, self.backend, self.port = tools.window, tools.backend, tools.port
        self.app = self.backend.app  # the same dict: what the mixin writes into it is saved by save()
        self.tk = types.SimpleNamespace(TclError=RuntimeError)  # a view whose Qt widgets are gone
        self.status = Status(self.window)
        self.ui_calls = types.SimpleNamespace(put=tools.later)
        self.ini_new = self.backend.ini_new
        self.fsr411_support = self.fg401_support = None
        self.messagebox, self.filedialog = MessageBox(self.window), FileDialog(self.window)
        self.root = Clipboard()  # the Tk window: its clipboard (and the message boxes' parent)
        self.help_results = []  # the Tk launcher's Help check (a report has them)
        self.play_button = PlayButton(self.window)
        self.saves_views = []  # redraws of the Saves page (refresh_saves)
        self.init_hardware()

    # ---- what the mixin and the port's detect_gpu use of the Tk window ----------------------------------------
    def var(self, key, store):
        return Var(self, key, store)

    def game_monitor_size(self):
        monitor = display.monitor(self.backend.get('app', 'game_monitor'))
        if monitor:
            return monitor.size
        screen = QGuiApplication.primaryScreen()
        ratio = screen.devicePixelRatio()
        return round(screen.size().width() * ratio), round(screen.size().height() * ratio)

    def refresh_status(self):
        self.save()
        self.window.settings_changed()
        window = self.window
        window.play.setEnabled(window.process is None and not self.test_running() and self.backend.game_found())

    def append(self, text):
        self.window.log.appendPlainText(text.rstrip())

    def refresh_fsr411(self):
        pass

    @property
    def process(self):
        return self.window.process

    @property
    def tracker(self):
        """The achievements of the saves the next start plays (import_save brings them along)."""
        import bbport_trophies
        user = self.normal_user_dir()
        if getattr(self, '_tracker', None) is None or self._tracker.user_dir != user:
            self._tracker = bbport_trophies.Tracker(user)
        return self._tracker

    def trophies_changed(self, *_args, **_kwargs):
        pass  # the Trophies page reads them again when it is shown

    def update_installing(self):
        return False  # the shared launcher closes for an update at once (install_update)

    def open_topic(self, key):
        """That problem's steps, with the buttons that do them."""
        title, why, steps = bbport_help.TOPICS[key]
        actions = [(method, bbport_setup._(text), False) for text, method in bbport_help.TOPIC_ACTIONS.get(key, [])]
        body = bbport_setup._(why) + '\n\n' + '\n'.join(
            f'{n}.  {bbport_help.step_text(step)}' for n, step in enumerate(steps, 1))
        choice = self.ask(bbport_setup._(title), body, [*actions, ('ok', 'OK', True)])
        page = {'choose_game_page': 'setup', 'open_backups': 'saves', 'open_online_page': 'multiplayer',
                'check_game_files': 'advanced'}.get(choice)
        if page:
            self.window.nav.setCurrentRow(self.window.names.index(page))
        elif choice == 'open_controller_test':
            self.window.tools.input().pad_test()
        elif choice not in (None, 'ok'):
            getattr(self, choice)()

    def ask(self, title, body, buttons):
        alert = Alert(self.window, title, body, buttons)
        alert.exec()
        return alert.choice

    def notice_line(self, line):
        """A line of the game's output that names a problem to tell of once it closed (after_exit)."""
        notices = self.__dict__.setdefault('game_notices', [])
        notices += [topic for text, topic in bbport_help.GAME_NOTICES if text in line and topic not in notices]

    def help_check(self):
        pass  # the Tk launcher's Help page

    def clear_cache(self):
        self.port.Launcher.clear_cache(self)

    def collect(self):
        pass  # the shared launcher saves every change at once

    def seamless_saves_said(self):
        return self.port.Launcher.seamless_saves_said(self)

    def add_to_steam(self, seamless=False):
        self.port.Launcher.add_to_steam(self, seamless)

    def seamless_shortcut(self):
        self.port.Launcher.seamless_shortcut(self)

    def open_path(self, path, key=None):
        self.port.Launcher.open_path(self, path, key)

    def refresh_saves(self, only_if_changed=False):
        for view in list(self.saves_views):
            try:
                view()
            except RuntimeError:  # its widgets are gone
                self.saves_views.remove(view)

    refresh_motion = refresh_fg401 = refresh_fsr411

    def save(self):
        """What the mixin wrote straight into the settings (auto_applied, auto_undo, auto_hw ...)."""
        try:
            self.port.write_settings(self.app)
        except OSError as error:
            self.window.toast.show_text(tr('Not saved: {}').format(error), 6)

    # ---- start ---------------------------------------------------------------------------------
    def start(self):
        """The hardware check in a thread, as the Tk launcher's start (bb-gpu-capabilities, the processor, the
        memory); then the rating and, on new hardware, the automatic settings (hardware_ready)."""
        threading.Thread(target=self.port.Launcher.detect_gpu, args=(self,), daemon=True).start()

    def detect_hardware(self):
        """The Tk launcher's: the card (bb-gpu-capabilities), the Vulkan check, FSR 4.1 and frame generation support,
        the firewall, the processor and the memory, onto this stand-in."""
        self.port.Launcher.detect_hardware(self)

    def hardware_ready(self):
        super().hardware_ready()
        self.save()
