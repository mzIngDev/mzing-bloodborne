# SPDX-License-Identifier: GPL-2.0-or-later
"""The shared launcher's window: the Linux launcher's layout (sections in a sidebar, each page
beside it, Play in the head) with pages built from options.py."""
import subprocess
import threading
import webbrowser

from PySide6.QtCore import QObject, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QFileDialog, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton,
                               QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from . import options as O
from .widgets import C, Alert, Combo, Content, Group, Row, Stepper, Switch, Toast, symbolic

SECTIONS = [('graphics', 'Graphics', 'video-display'), ('controls', 'Controls', 'input-gaming'),
            ('multiplayer', 'Multiplayer', 'system-users'), ('mods', 'Mods', 'application-x-addon'),
            ('trophies', 'Trophies', 'starred'), None, ('setup', 'Setup', 'folder'),
            ('advanced', 'Advanced', 'preferences-other'), ('log', 'Log', 'utilities-terminal'),
            ('about', 'About', 'help-about')]


def art_path(backend):
    """The page art: the port's launcher/assets/background.jpg."""
    from .backend import port_launcher_dir
    return port_launcher_dir(backend.platform) / 'assets' / 'background.jpg'


class Relay(QObject):
    """Brings a helper thread's results to the window's thread."""
    offer = Signal(object)
    progress = Signal(str)
    installed = Signal(str)  # '' or the error
    line = Signal(str)
    ended = Signal(int)


class Window(QWidget):
    def __init__(self, backend):
        super().__init__()
        self.backend = backend
        self.setObjectName('window')
        self.setWindowTitle('Bloodborne')
        self.setWindowIcon(QIcon(str(art_path(backend).parent.parent / 'bloodborne.png')))
        self.resize(1000, 840)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self.build_sidebar())

        self.content = Content(art_path(backend))
        cl = QVBoxLayout(self.content)
        cl.setContentsMargins(0, 12, 14, 0)
        head = QHBoxLayout()
        head.addStretch(1)
        self.page_title = QLabel()
        self.page_title.setObjectName('pageTitle')
        head.addWidget(self.page_title)
        head.addStretch(1)
        self.play = QPushButton('Play')
        self.play.setObjectName('play')
        self.play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play.setEnabled(backend.game_found())
        head.addWidget(self.play)
        cl.addLayout(head)
        self.stack = QStackedWidget()
        cl.addWidget(self.stack, 1)
        lay.addWidget(self.content, 1)
        self.toast = Toast(self.content)

        self.pages = {}
        for name in [n for n in self.names if n]:
            groups = O.PAGES.get(name)
            if name == 'log':
                self.pages[name] = self.log_page()
            else:
                body = self.schema_page(groups) if groups else self.placeholder(name)
                self.pages[name] = self.scrolled(body)
            self.stack.addWidget(self.pages[name])
        self.process = None
        self.play.clicked.connect(self.start_game)
        self.nav.currentRowChanged.connect(self.show_row)
        self.nav.setCurrentRow(0)

        self.relay = Relay()
        self.relay.offer.connect(self.offer_update)
        self.relay.progress.connect(lambda text: self.toast.show_text(text, 30))
        self.relay.installed.connect(self.update_installed)
        self.relay.line.connect(self.log.appendPlainText)
        self.relay.ended.connect(self.game_ended)
        if backend.app.get('check_updates', True):
            QTimer.singleShot(1500, self.check_update)

    # ---- the game -------------------------------------------------------------------------------
    def log_page(self):
        self.log = QPlainTextEdit()
        self.log.setObjectName('log')
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(5000)  # as the Linux launcher's MAX_LOG_LINES
        holder = QWidget()
        lay = QVBoxLayout(holder)
        lay.setContentsMargins(26, 18, 26, 26)
        lay.addWidget(self.log)
        return holder

    def start_game(self):
        """Play: the port's --play in a child process, its output in Log."""
        if self.process is not None:
            return
        self.log.clear()
        try:
            self.process = subprocess.Popen(self.backend.play_command(), stdout=subprocess.PIPE,
                                            stderr=subprocess.STDOUT, text=True, errors='replace', bufsize=1)
        except OSError as error:
            self.toast.show_text(f'Could not start: {error}', 6)
            return
        self.play.setEnabled(False)
        self.play.setText('Running')
        self.nav.setCurrentRow(self.names.index('log'))
        process = self.process

        def read():
            for line in process.stdout:
                self.relay.line.emit(line.rstrip('\n'))
            self.relay.ended.emit(process.wait())
        threading.Thread(target=read, daemon=True).start()

    def game_ended(self, code):
        self.process = None
        self.play.setText('Play')
        self.play.setEnabled(self.backend.game_found())
        if code:
            self.toast.show_text(f'The game ended with an error ({code}): see Log', 6)

    # ---- updates --------------------------------------------------------------------------------
    def check_update(self):
        def work():
            try:
                offer = self.backend.update_offer()
            except Exception:  # offline, GitHub's limit, a broken reply: the next start asks again
                return
            if offer:
                self.relay.offer.emit(offer)
        threading.Thread(target=work, daemon=True).start()

    def offer_update(self, offer):
        """The pop-up: a newer version, with Update (or Download, where the launcher cannot put it in
        place itself) and Later."""
        install = self.backend.can_install(offer)
        alert = Alert(self, f'Version {offer["version"]} is available', 'Saves and settings are kept.',
                      [('news', "What's new", False), ('later', 'Later', False),
                       ('update', 'Update' if install else 'Download', True)])
        alert.exec()
        if alert.choice == 'update' and install:
            self.install_update(offer)
        elif alert.choice in ('update', 'news'):
            webbrowser.open(offer['page'])

    def install_update(self, offer):
        def progress(done, total):
            self.relay.progress.emit(f'Downloading… {done * 100 // total} %' if total else
                                     f'Downloading… {done >> 20} MB')

        def work():
            try:
                self.backend.install(offer, progress)
                self.relay.installed.emit('')
            except OSError as failure:
                self.relay.installed.emit(str(getattr(failure, 'reason', None) or failure))
        threading.Thread(target=work, daemon=True).start()

    def update_installed(self, error):
        self.toast.show_text(f'Could not update: {error}' if error else
                             'Updated: the new version opens next time', 6)

    # ---- the sidebar ----------------------------------------------------------------------------
    def build_sidebar(self):
        side = QFrame()
        side.setObjectName('sidebar')
        side.setFixedWidth(262)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 12, 0, 12)
        title = QLabel('Bloodborne')
        title.setObjectName('sidebarTitle')
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFixedHeight(34)
        sl.addWidget(title)
        sl.addSpacing(6)
        self.nav = QListWidget()
        self.nav.setObjectName('nav')
        self.nav.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.nav.setIconSize(QSize(16, 16))
        self.names = []
        for entry in SECTIONS:
            if entry is None:  # the line between the game's sections and the launcher's
                sep = QListWidgetItem()
                sep.setFlags(Qt.ItemFlag.NoItemFlags)
                sep.setSizeHint(QSize(0, 18))
                self.nav.addItem(sep)
                line = QFrame()
                line.setObjectName('sep')
                holder = QWidget()
                hl = QVBoxLayout(holder)
                hl.setContentsMargins(14, 8, 14, 8)
                hl.addWidget(line)
                self.nav.setItemWidget(sep, holder)
                self.names.append(None)
                continue
            name, text, icon = entry
            item = QListWidgetItem(QIcon(symbolic(icon, C['fg'])), text)
            item.setSizeHint(QSize(0, 36))
            self.nav.addItem(item)
            self.names.append(name)
        sl.addWidget(self.nav, 1)
        return side

    def show_row(self, row):
        name = self.names[row]
        if name:
            self.stack.setCurrentWidget(self.pages[name])
            self.page_title.setText(next(e[1] for e in SECTIONS if e and e[0] == name))

    # ---- pages ----------------------------------------------------------------------------------
    def scrolled(self, body):
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.viewport().setAutoFillBackground(False)
        outer = QWidget()
        outer.setObjectName('scrollBody')
        ol = QHBoxLayout(outer)
        ol.setContentsMargins(26, 18, 26, 26)
        ol.addStretch(1)
        body.setMaximumWidth(640)
        body.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        ol.addWidget(body, 30)
        ol.addStretch(1)
        area.setWidget(outer)
        return area

    def page(self, groups):
        w = QWidget()
        w.setObjectName('scrollBody')
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(30)
        for g in groups:
            lay.addWidget(g)
        lay.addStretch(1)
        return w

    def placeholder(self, name):
        return self.page([Group(name.title(), 'This section is still in the old launcher.')])

    def schema_page(self, specs):
        groups = []
        for spec in specs:
            rows = [r for r in (self.option_row(o) for o in spec.options) if r is not None]
            if rows:
                g = Group(spec.title, spec.description)
                for r in rows:
                    g.add(r)
                groups.append(g)
        return self.page(groups)

    def option_row(self, o):
        """The row of one option on this port, wired to its stored value; None when the port lacks it."""
        platform = self.backend.platform
        key = o.key_for(platform)
        if key is None:
            return None
        if isinstance(o, O.Action):
            buttons = o.buttons.get(platform, []) if isinstance(o.buttons, dict) else o.buttons
            holder = QWidget()
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(0, 0, 0, 0)
            for name, text in buttons:
                b = QPushButton(text)
                b.setObjectName('pill')
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda _c=False, name=name: self.act(name))
                hl.addWidget(b)
            return Row(o.label, o.help, holder)
        store = o.store_for(platform)
        current = self.backend.get(store, key)
        if o.kind == 'switch':
            on = current in (o.on, True, '1', 1)
            control = Switch(on)
            control.toggled.connect(lambda v, o=o, key=key: self.store(o, key, o.on if v else o.off))
        elif o.kind == 'combo':
            choices = o.choices_for(platform) or []
            control = Combo(choices, str(current) if store == 'ini' else current)
            control.changed.connect(lambda v, o=o, key=key: self.store(o, key, v))
        elif o.kind == 'folder':
            row = Row(o.label, str(current or '') or o.help, None)
            button = QPushButton('Choose…')
            button.setObjectName('pill')
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _c=False, o=o, key=key, row=row: self.choose_folder(o, key, row))
            row.layout().addWidget(button, 0, Qt.AlignmentFlag.AlignVCenter)
            return row
        else:
            factor, offset = o.scale
            try:
                shown = (float(str(current).replace(',', '.')) - offset) / factor
            except ValueError:
                shown = o.low
            control = Stepper(shown, o.low, o.high, o.step, o.digits)
            control.changed.connect(lambda v, o=o, key=key: self.store(o, key, self.spin_value(o, v)))
        return Row(o.label, o.help, control)

    def choose_folder(self, o, key, row):
        start = str(self.backend.get('app', key) or '')
        chosen = QFileDialog.getExistingDirectory(self, o.label, start)
        if chosen:
            self.store(o, key, chosen)
            row.subtitle.setText(chosen)
            self.play.setEnabled(self.process is None and self.backend.game_found())

    def act(self, name):
        if name.startswith('shortcut_'):
            desktop = name == 'shortcut_desktop'
            try:
                path = self.backend.create_shortcut(desktop)
            except OSError as error:
                self.toast.show_text(f'Could not create the shortcut: {error}', 6)
                return
            print(f'Launcher: shortcut written to {path}')
            self.toast.show_text('Shortcut created on the desktop' if desktop else
                                 'Bloodborne added to the applications menu', 5)

    @staticmethod
    def spin_value(o, shown):
        factor, offset = o.scale
        stored = shown * factor + offset
        text = f'{stored:.{o.digits}f}' if o.digits else str(int(round(stored)))
        return text if o.store == 'ini' else stored

    def store(self, o, key, value):
        try:
            self.backend.set(o.store_for(self.backend.platform), key, value)
        except OSError as error:
            self.toast.show_text(f'Not saved: {error}', 6)
