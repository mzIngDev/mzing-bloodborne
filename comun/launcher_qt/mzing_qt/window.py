# SPDX-License-Identifier: GPL-2.0-or-later
"""The shared launcher's window: the Linux launcher's layout (sections in a sidebar, each page
beside it, Play in the head) with pages built from options.py."""
import subprocess
import time
from pathlib import Path
import threading
import webbrowser

from shiboken6 import isValid

from PySide6.QtCore import QEvent, QObject, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QPlainTextEdit, QPushButton,
                               QScrollArea, QSizePolicy, QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget)

from . import options as O
from .i18n import tr
from .widgets import C, Alert, Combo, Content, Group, Row, Stepper, Switch, Toast, symbolic

SECTIONS = [('graphics', 'Graphics', 'video-display'), ('controls', 'Controls', 'input-gaming'),
            ('multiplayer', 'Multiplayer', 'system-users'), ('saves', 'Saves', 'document-save'),
            ('mods', 'Mods', 'application-x-addon'),
            ('trophies', 'Trophies', 'starred'), None, ('setup', 'Setup', 'folder'),
            ('advanced', 'Advanced', 'preferences-other'), ('help', 'Help', 'help-browser'),
            ('log', 'Log', 'utilities-terminal'),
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
    ui_2k = Signal(str)  # '' or the error
    ended = Signal(int)
    front = Signal()  # another start asked for this window
    call = Signal(object)  # a callback, run on the window's thread


class Window(QWidget):
    def __init__(self, backend):
        super().__init__()
        self.backend = backend
        self.switches = {}  # key: Switch, for options that turn one another off
        self.combos = {}    # key: Combo, for a choice a tool makes (FSR 4.1.1 built: the upscaler)
        self.tools = None   # the port's tools (Linux: linux_tools), once the Log exists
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
        self.play = QPushButton(tr('Play'))
        self.play.setObjectName('play')
        self.play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play.setEnabled(backend.game_found())
        head.addWidget(self.play)
        cl.addLayout(head)
        self.stack = QStackedWidget()
        cl.addWidget(self.stack, 1)
        lay.addWidget(self.content, 1)
        self.toast = Toast(self.content)

        if backend.platform == 'linux':  # before the pages: some of their rows are its own
            from .linux_tools import LinuxTools
            self.tools = LinuxTools(self)
        else:
            from .windows_tools import WindowsTools
            self.tools = WindowsTools(self)
        self.pages = {}
        for name in [n for n in self.names if n]:
            self.pages[name] = self.build_page(name)
            self.stack.addWidget(self.pages[name])
        self.process = None
        self.play.clicked.connect(self.play_clicked)
        self.nav.currentRowChanged.connect(self.show_row)
        self.nav.setCurrentRow(0)

        self.relay = Relay()
        self.relay.offer.connect(self.offer_update)
        self.relay.front.connect(self.to_front)
        self.relay.progress.connect(lambda text: self.toast.show_text(text, 30))
        self.relay.installed.connect(self.update_installed)
        self.relay.line.connect(self.log.appendPlainText)
        if backend.platform == 'windows':
            self.relay.line.connect(self.tools.pc.notice_line)  # the problems the game names, told once it closed
        self.relay.ended.connect(self.game_ended)
        self.relay.ui_2k.connect(self.ui_2k_done)
        self.relay.call.connect(lambda function: function())
        if backend.app.get('check_updates', True):
            QTimer.singleShot(1500, self.check_update)
        QTimer.singleShot(400, self.whats_new)

    def whats_new(self):
        """Once after an update: what changed, from the release's notes on GitHub. A first start only remembers
        the version (seen_version, as the Windows launcher keeps it)."""
        version = self.backend.version()
        seen = self.backend.get('app', 'seen_version')
        if seen == version:
            return
        try:
            self.backend.set('app', 'seen_version', version)
        except OSError:
            return
        if not seen:
            return
        self.show_news(version.split(' ')[0], tr('mzing {} is installed').format(version))  # its release: no build/beta

    def show_news(self, version, title, page=None, buttons=()):
        """A version's changes in the window itself, read from its release on GitHub while it is open. `buttons`:
        [(key, text)] beside OK; returns the key pressed (None: OK or closed)."""
        from PySide6.QtWidgets import QDialog, QTextBrowser
        page = page or f'{self.REPOSITORY}/releases/tag/{self.backend.platform}-v{version}'
        chosen = [None]
        dialog = QDialog(self)
        dialog.setObjectName('alert')
        dialog.setWindowTitle('Bloodborne')
        dialog.resize(620, 480)
        lay = QVBoxLayout(dialog)
        lay.setContentsMargins(26, 24, 26, 22)
        head = QLabel(title)
        head.setObjectName('alertTitle')
        f = head.font()
        f.setPointSizeF(f.pointSizeF() * 1.25)
        head.setFont(f)
        lay.addWidget(head)
        notes = QTextBrowser()
        notes.setOpenExternalLinks(True)
        notes.setPlainText(tr('Reading what changed…'))
        lay.addWidget(notes, 1)
        row = QHBoxLayout()
        github = QPushButton(tr('On GitHub'))
        github.setObjectName('pill')
        github.clicked.connect(lambda: webbrowser.open(page))
        row.addWidget(github)
        row.addStretch(1)
        for key, text in buttons:
            button = QPushButton(tr(text))
            button.setObjectName('pill')
            button.clicked.connect(lambda _c=False, key=key: (chosen.__setitem__(0, key), dialog.accept()))
            row.addWidget(button)
        ok = QPushButton(tr('OK'))
        ok.setObjectName('play')
        ok.setDefault(True)
        ok.clicked.connect(dialog.accept)
        row.addWidget(ok)
        lay.addLayout(row)

        def work():
            try:
                text, failed = self.backend.release_notes(version), False
            except Exception as error:  # offline, GitHub's limit, a release not published yet
                text, failed = str(error), True
            self.relay.call.emit(lambda: shown(text, failed))

        def shown(text, failed):
            if not isValid(notes):
                return
            if failed:
                notes.setPlainText(tr('What changed could not be read ({}). It is on GitHub.').format(text))
            else:
                notes.setMarkdown(text)
        threading.Thread(target=work, daemon=True).start()
        dialog.exec()
        return chosen[0]

    # ---- about ----------------------------------------------------------------------------------
    REPOSITORY = 'https://github.com/mzIngDev/mzing-bloodborne'

    def about_page(self):
        port = 'Linux' if self.backend.platform == 'linux' else 'Windows'
        head = Group(f'mzing {self.backend.version()}', tr('The native {} port of Bloodborne, for your own '
                     'copy of the game. No game files are included. Not affiliated with Sony Interactive '
                     'Entertainment or FromSoftware.').format(port))
        links = Group('Links')
        news = QPushButton(tr('Show'))
        news.setObjectName('pill')
        news.setCursor(Qt.CursorShape.PointingHandCursor)
        news.clicked.connect(lambda: self.show_news(self.backend.version().split(' ')[0], tr("What's new in this "
                                                                                           'version')))
        links.add(Row("What's new in this version", '', news))
        for title, help, url in (('mzing on GitHub', 'The code, the issues and the releases', self.REPOSITORY),
                                 ('Downloads', 'Every version, with what changed', self.REPOSITORY + '/releases'),
                                 ('Credits and licences', 'The projects mzing builds on',
                                  self.REPOSITORY + '#readme')):
            button = QPushButton(tr('Open'))
            button.setObjectName('pill')
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _c=False, url=url: webbrowser.open(url))
            links.add(Row(title, help, button))
        check = QPushButton(tr('Check now'))
        check.setObjectName('pill')
        check.setCursor(Qt.CursorShape.PointingHandCursor)
        check.clicked.connect(lambda: self.check_update(manual=True))
        links.add(Row('Updates', 'Ask GitHub for a newer version', check))
        return self.page([head, links])

    # ---- Mz UI 2K -------------------------------------------------------------------------------
    def ui_2k_switched(self, switch, on):
        if not on or self.backend.ui_2k_ready():
            self.backend.set('ini', 'ui_2k', '1' if on else '0')
            return
        switch.setEnabled(False)

        def progress(done, total):
            self.relay.progress.emit(tr('Mz UI 2K: downloading… {} %').format(done * 100 // total) if total else
                                     tr('Mz UI 2K: downloading… {} MB').format(done >> 20))

        def work():
            try:
                self.backend.install_ui_2k(progress)
                error = ''
            except Exception as failure:  # a broken reply is no OSError either: the switch comes back off
                error = str(getattr(failure, 'reason', None) or failure)
            self.relay.ui_2k.emit(error)

        self.ui_2k_switch = switch
        threading.Thread(target=work, daemon=True).start()

    def ui_2k_done(self, error):
        switch = self.ui_2k_switch
        switch.setEnabled(True)
        if error:
            switch.blockSignals(True)
            switch.setChecked(False)
            switch.blockSignals(False)
            switch.set_knob(0.0)
            self.toast.show_text(tr('Mz UI 2K could not be downloaded: {}').format(error), 8)
            return
        self.backend.set('ini', 'ui_2k', '1')
        self.toast.show_text('Mz UI 2K is ready: it applies when the game starts', 6)

    # ---- mods -----------------------------------------------------------------------------------
    def show_mods(self):
        """Your mods, read again on each visit (folders come and go while the launcher is open)."""
        lay = self.mod_group_holder.layout()
        while lay.count():
            item = lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        try:
            listed, bad = self.backend.mod_list()
        except (OSError, ValueError) as error:
            listed, bad = [], [('mods.json', str(error))]
        folder = self.backend.mods_dir()
        group = Group('Your mods', tr('{} in {}').format(len(listed), folder) if listed else
                      tr('None yet: put each mod in its own folder in {}').format(folder))
        open_button = QPushButton(tr('Open folder'))
        open_button.setObjectName('pill')
        open_button.setCursor(Qt.CursorShape.PointingHandCursor)
        open_button.clicked.connect(lambda: self.open_folder(folder))
        group.add(Row('Mods folder', 'Add or remove mods there; this list follows', open_button))
        for index, (name, on) in enumerate(listed):
            switch = Switch(on)
            switch.toggled.connect(lambda v, name=name: self.mod_switched(name, v))
            holder = QWidget()
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(0, 0, 0, 0)
            for text, tip, move, can in (('↑', 'Load earlier', -1, index > 0),
                                         ('↓', 'Load later', 1, index < len(listed) - 1)):
                button = QPushButton(text)
                button.setObjectName('round')
                button.setToolTip(tr(tip))
                button.setAccessibleName(f'{tr(tip)}: {name}')
                button.setEnabled(can)
                button.clicked.connect(lambda _c=False, name=name, move=move: self.mod_moved(name, move))
                hl.addWidget(button)
            hl.addWidget(switch)
            group.add(Row(name, tr('Loaded over the ones above') if index else '', holder))
        for name, problem in bad:
            group.add(Row(name, tr('Not a mod: {}').format(tr(self.MOD_PROBLEMS.get(problem, problem))), None))
        lay.addWidget(group)
        lay.addWidget(self.patch_group())

    def mod_moved(self, name, move):
        try:
            self.backend.set_mod(name, move=move)
        except OSError as error:
            self.toast.show_text(tr('Not saved: {}').format(error), 6)
        QTimer.singleShot(0, self.show_mods)  # not from inside the row being replaced

    def patch_group(self):
        """Third-party XML patches (shadPS4's format) of the patches folder, each with its switch."""
        folder = self.backend.patches_dir()
        try:
            listed = self.backend.patch_list()
        except (OSError, ValueError) as error:
            listed = []
            print(f'Launcher: patches: {error}')
        group = Group('Third-party patches', 'shadPS4-format XML patches for version 01.09 from the patches '
                                             'folder. Applies when the game starts.')
        open_button = QPushButton(tr('Open folder'))
        open_button.setObjectName('pill')
        open_button.setCursor(Qt.CursorShape.PointingHandCursor)
        open_button.clicked.connect(lambda: self.open_folder(folder))
        group.add(Row('Patches folder', str(folder) if listed else f"{folder} — {tr('No patches')}", open_button))
        for key, meta, default, on in listed:
            switch = Switch(on)
            switch.toggled.connect(lambda v, key=key, default=default: self.patch_switched(key, v, default))
            about = key.split('/', 1)[0] + (' · ' + tr('Author: {}').format(meta.get('Author'))
                                            if meta.get('Author') else '')
            row = Row(meta.get('Name') or key, about, switch)
            if meta.get('Note'):
                row.setToolTip(meta.get('Note').replace('\\n', '\n'))
            group.add(row)
        return group

    def patch_switched(self, key, on, default):
        try:
            self.backend.set_patch(key, on, default)
        except (OSError, ValueError) as error:
            self.toast.show_text(tr('Not saved: {}').format(error), 6)

    # mods.problem's reasons (Linux's codes; Windows already writes these texts).
    MOD_PROBLEMS = {'empty': 'empty', 'archive': 'still an archive: extract it here',
                    'several': 'several folders: put each mod in its own folder in Mods (each with dvdroot_ps4, '
                               'or folders like chr, parts, map)',
                    'no-game-files': 'no game files: expected dvdroot_ps4, or folders like chr, parts, map'}

    def mod_switched(self, name, on):
        try:
            self.backend.set_mod(name, on)
        except (OSError, ValueError) as error:
            self.toast.show_text(tr('Not saved: {}').format(error), 6)

    def open_folder(self, folder):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    # ---- trophies -------------------------------------------------------------------------------
    GRADE_NAMES = {'P': 'Platinum', 'G': 'Gold', 'S': 'Silver', 'B': 'Bronze'}
    GRADE_COLOURS = {'P': '#b9c4d6', 'G': '#c2a878', 'S': '#a9adb3', 'B': '#b07a4f'}

    def show_trophies(self):
        """Each visit reads the list again (the game adds to it while it runs)."""
        lay = self.trophy_holder.layout()
        while lay.count():
            item = lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        try:
            listed = self.backend.trophy_list()
        except (OSError, ValueError) as error:
            listed, problem = [], str(error)
        else:
            problem = 'Choose the game folder in Setup' if not listed else ''
        if problem:
            lay.addWidget(Group('Trophies', problem))
            lay.addStretch(1)
            return
        earned = sum(1 for t in listed if t['earned'])
        summary = Group('Trophies', tr('{} of {} earned ({}%). They are kept when the game unlocks them, and '
                                       'shown in the game').format(earned, len(listed), earned * 100 // len(listed)))
        lay.addWidget(summary)
        if self.backend.platform == 'windows':  # a new PC or Windows: the old installation's trophies
            summary.add(self.option_row(O.Action('Bring achievements from another installation', 'From an older port '
                                                 'folder, the drive of your old PC or shadPS4: added to yours, none '
                                                 'removed.', [('import_trophies', 'Look for them')], O.WINDOWS)))
        lay.addSpacing(18)
        cards = Group('List')
        for t in listed:
            secret = t['hidden'] and not t['earned']
            title = 'Hidden trophy' if secret else t['name']
            detail = 'Its name shows once you earn it' if secret else t['detail']
            if secret:
                title, detail = tr(title), tr(detail)
            if t['earned']:
                detail += time.strftime('  ·  %Y-%m-%d', time.localtime(t['earned']))
            grade = QLabel(tr(self.GRADE_NAMES.get(t['grade'], '')))
            grade.setStyleSheet(f"color: {self.GRADE_COLOURS.get(t['grade'], C['fg'])};")
            row = Row(title, detail, grade)
            icon = QLabel()
            pixmap = QPixmap()
            if t['icon'] and pixmap.loadFromData(t['icon']):
                pixmap = pixmap.scaled(44, 44, Qt.AspectRatioMode.KeepAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
                if not t['earned']:
                    pixmap = self.dimmed(pixmap)
                icon.setPixmap(pixmap)
            icon.setFixedSize(44, 44)
            row.layout().insertWidget(0, icon)
            if not t['earned']:
                row.title.setStyleSheet('color: rgba(217, 212, 202, 0.6);')
            cards.add(row)
        lay.addWidget(cards)
        lay.addStretch(1)

    @staticmethod
    def dimmed(pixmap):
        """A trophy not earned yet: its art faded."""
        faded = QPixmap(pixmap.size())
        faded.fill(Qt.GlobalColor.transparent)
        p = QPainter(faded)
        p.setOpacity(0.3)
        p.drawPixmap(0, 0, pixmap)
        p.end()
        return faded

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
        export = QPushButton(tr('Export log…'))
        export.setObjectName('pill')
        export.setCursor(Qt.CursorShape.PointingHandCursor)
        export.clicked.connect(self.export_log)
        lay.addWidget(export, 0, Qt.AlignmentFlag.AlignRight)
        return holder

    def export_log(self):
        """The Log into a file (to send with a report)."""
        path, _filter = QFileDialog.getSaveFileName(self, tr('Export log'), str(Path.home() / time.strftime(
            'mzing-%Y%m%d_%H%M%S.log')), 'Log (*.log *.txt)')
        if not path:
            return
        try:
            Path(path).write_text(self.log.toPlainText() + '\n', encoding='utf-8')
        except OSError as error:
            self.toast.show_text(tr('Could not save the log: {}').format(error), 6)
            return
        self.toast.show_text(tr('Log saved: {}').format(path), 6)

    def play_clicked(self):
        """Play. Linux, as the GTK launcher: an online account filled in with Play online off is asked about
        (someone who plays offline on purpose can say not to ask again, until Play online is turned on)."""
        app = self.backend.app
        if self.backend.platform == 'linux' and not app.get('online') and app.get('ask_online_off', True) and \
                str(app.get('online_npid') or '').strip():
            from PySide6.QtWidgets import QCheckBox
            alert = Alert(self, 'Bloodborne', 'An online account is filled in, but “Play online” is off',
                          [('cancel', 'Cancel', False), ('offline', 'Play offline', False), ('online', 'Play online', True)])
            again = QCheckBox(tr("Don't ask again"))
            alert.layout().insertWidget(alert.layout().count() - 1, again, 0, Qt.AlignmentFlag.AlignCenter)
            alert.exec()
            if alert.choice in (None, 'cancel'):
                return
            switch = getattr(self, 'online_switch', None)
            if switch is not None:
                switch.blockSignals(True)
                switch.setChecked(alert.choice == 'online')
                switch.blockSignals(False)
            if alert.choice == 'online':
                app['ask_online_off'] = True
            elif again.isChecked():
                app['ask_online_off'] = False
            self.store_app('online', alert.choice == 'online')  # saves ask_online_off with it
        if self.backend.platform == 'windows':
            # The Tk launcher's checks before PLAY: a card the port cannot use, too little memory, mixed files.
            pc = self.tools.pc
            ready = pc.preflight()
            pc.save()  # gpu_warned
            if not ready:
                return
        self.start_game()

    def start_game(self, coop=False):
        """Play: the port's --play (Play together: --play-coop) in a child process, its output in Log."""
        if self.process is not None:
            return
        self.log.clear()
        try:
            self.process = subprocess.Popen(self.backend.play_command(coop), stdout=subprocess.PIPE,
                                            stderr=subprocess.STDOUT, text=True, errors='replace', bufsize=1)
        except OSError as error:
            self.toast.show_text(tr('Could not start: {}').format(error), 6)
            return
        self.play.setEnabled(False)
        self.play.setText(tr('Running'))
        self.nav.setCurrentRow(self.names.index('log'))
        process = self.process
        on_play = self.backend.get('app', 'on_play') if self.backend.platform == 'windows' else 'stay'
        if on_play == 'minimize':
            self.showMinimized()
        elif on_play == 'close':  # the game goes on (its output: last_run.log)
            QTimer.singleShot(1000, QApplication.instance().quit)

        def read():
            for line in process.stdout:
                self.relay.line.emit(line.rstrip('\n'))
        # The end is the game's exit, not its output's: a helper it leaves running can keep the pipe open.
        threading.Thread(target=read, daemon=True).start()
        threading.Thread(target=lambda: self.relay.ended.emit(process.wait()), daemon=True).start()

    def changeEvent(self, event):
        """Minimized with "Minimize to the system tray" on (Windows): off the task bar, an icon by the clock."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and self.isMinimized() and \
                self.backend.platform == 'windows' and self.backend.get('app', 'minimize_to_tray') and \
                QSystemTrayIcon.isSystemTrayAvailable():
            QTimer.singleShot(0, self.to_tray)

    def to_tray(self):
        if getattr(self, 'tray', None) is None:
            self.tray = QSystemTrayIcon(self.windowIcon(), self)
            self.tray.setToolTip('Bloodborne')
            menu = QMenu(self)
            menu.addAction(tr('Open'), self.to_front)
            menu.addAction(tr('Quit'), QApplication.instance().quit)
            self.tray.setContextMenu(menu)
            self.tray.activated.connect(lambda reason: self.to_front()
                                        if reason != QSystemTrayIcon.ActivationReason.Context else None)
        self.tray.show()
        self.hide()

    def to_front(self):
        if getattr(self, 'tray', None) is not None:
            self.tray.hide()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def game_ended(self, code):
        self.process = None
        self.play.setText(tr('Play'))
        self.play.setEnabled(self.backend.game_found())
        if self.backend.platform == 'windows' and self.backend.get('app', 'reopen_after_game'):
            self.to_front()
        if code:
            self.toast.show_text(tr('The game ended with an error ({}): see Log').format(code), 6)
        if self.backend.platform == 'windows':
            QTimer.singleShot(300, lambda: self.tools.pc.after_exit(code))  # the cause its log names, with the fix

    # ---- updates --------------------------------------------------------------------------------
    def check_update(self, manual=False):
        def work():
            try:
                offer = self.backend.update_offer()
            except Exception as error:  # offline, GitHub's limit, a broken reply: the next start asks again
                if manual:
                    self.relay.progress.emit(tr('Could not check for updates: {}').format(error))
                return
            if offer:
                self.relay.offer.emit(offer)
            elif manual:
                self.relay.progress.emit(tr('You have the latest version ({})').format(self.backend.version()))
        threading.Thread(target=work, daemon=True).start()

    def offer_update(self, offer):
        """The pop-up: a newer version, with Update (or Download, where the launcher cannot put it in
        place itself) and Later."""
        install = self.backend.can_install(offer)
        alert = Alert(self, tr('Version {} is available').format(offer['version']), 'Saves and settings are kept.',
                      [('news', "What's new", False), ('later', 'Later', False),
                       ('update', 'Update' if install else 'Download', True)])
        alert.exec()
        choice = alert.choice
        if choice == 'news':  # what changed, here; Update from there too
            choice = self.show_news(offer['version'], tr('Version {} is available').format(offer['version']),
                                    offer['page'], [('update', 'Update' if install else 'Download')])
        if choice == 'update' and install:
            self.install_update(offer)
        elif choice == 'update':
            webbrowser.open(offer['page'])

    def install_update(self, offer):
        def progress(done, total):
            self.relay.progress.emit(tr('Downloading… {} %').format(done * 100 // total) if total else
                                     tr('Downloading… {} MB').format(done >> 20))

        if self.process and self.process.poll() is None:  # its files are the ones the update replaces
            self.toast.show_text('Close the game before updating.', 6)
            return

        def work():
            try:
                restart = self.backend.install(offer, progress, self.relay.progress.emit)
                self.relay.installed.emit(self.RESTART if restart else '')
            except Exception as failure:  # a broken reply is no OSError either: the launcher stays usable
                self.relay.installed.emit(str(getattr(failure, 'reason', None) or failure) or type(failure).__name__)
        threading.Thread(target=work, daemon=True).start()

    RESTART = '\0restart'  # update_installed: the installer waits for this window to close

    def update_installed(self, error):
        if error == self.RESTART:
            QApplication.instance().quit()
            return
        self.toast.show_text(tr('Could not update: {}').format(error) if error else
                             'Updated: the new version opens next time', 6)

    # ---- the sidebar ----------------------------------------------------------------------------
    def build_page(self, name):
        groups = O.PAGES.get(name)
        if name == 'log':
            return self.log_page()
        if name == 'about':
            return self.scrolled(self.about_page())
        if name == 'multiplayer':
            from .multiplayer import MultiplayerPage
            body = MultiplayerPage(self)
            coop = self.schema_page(O.COOP)  # local co-op (Linux), host rules (Windows): under the online groups
            body.coop_page = coop  # the groups below are its children: kept with the page
            for group in coop.findChildren(Group, options=Qt.FindChildOption.FindDirectChildrenOnly):
                body.layout().insertWidget(body.layout().count() - 1, group)
            return self.scrolled(body)
        if name == 'mods':
            body = self.schema_page(O.MODS)
            self.mod_group_holder = QWidget()
            QVBoxLayout(self.mod_group_holder).setContentsMargins(0, 0, 0, 0)
            body.layout().insertWidget(body.layout().count() - 1, self.mod_group_holder)
            return self.scrolled(body)
        if name == 'saves':
            from .windows_saves import SavesPage
            self.saves_page = SavesPage(self.tools.pc)
            return self.scrolled(self.saves_page.body)
        if name == 'help':
            from .windows_help import HelpPage
            self.help_page = HelpPage(self.tools)
            return self.scrolled(self.help_page.body)
        if name == 'trophies':
            self.trophy_holder = QWidget()
            self.trophy_holder.setObjectName('scrollBody')
            QVBoxLayout(self.trophy_holder).setContentsMargins(0, 0, 0, 0)
            return self.scrolled(self.trophy_holder)
        return self.scrolled(self.schema_page(groups) if groups else self.placeholder(name))

    def rebuild_page(self, name):
        """A page made again from the settings as they are now (where it is, and as far down as it was)."""
        old = self.pages[name]
        shown = self.stack.currentWidget() is old
        bar = getattr(old, 'verticalScrollBar', None)
        scroll = bar().value() if bar else 0
        new = self.build_page(name)
        self.stack.insertWidget(self.stack.indexOf(old), new)
        self.stack.removeWidget(old)
        old.deleteLater()
        self.pages[name] = new
        if shown:
            self.stack.setCurrentWidget(new)
            if bar:
                new.verticalScrollBar().setValue(scroll)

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
            if entry and entry[0] in ('saves', 'help') and self.backend.platform != 'windows':
                continue  # Linux: Export and Import saves on Setup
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
            item = QListWidgetItem(QIcon(symbolic(icon, C['fg'])), tr(text))
            item.setSizeHint(QSize(0, 36))
            self.nav.addItem(item)
            self.names.append(name)
        sl.addWidget(self.nav, 1)
        return side

    def show_row(self, row):
        name = self.names[row]
        if name:
            if name == 'trophies':
                self.show_trophies()
            elif name == 'mods':
                self.show_mods()
            elif name == 'saves':
                self.saves_page.shown()
            elif name == 'help':
                self.help_page.shown()
            self.stack.setCurrentWidget(self.pages[name])
            self.page_title.setText(tr(next(e[1] for e in SECTIONS if e and e[0] == name)))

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
        if getattr(o, 'kind', '') == 'tool':  # a row of the port's own tools (Linux: linux_tools.py)
            return self.tools.ROWS[key](self.tools, o) if self.tools is not None else None
        if isinstance(o, O.Action):
            buttons = o.buttons.get(platform, []) if isinstance(o.buttons, dict) else o.buttons
            holder = QWidget()
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(0, 0, 0, 0)
            for name, text in buttons:
                b = QPushButton(tr(text))
                b.setObjectName('pill')
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda _c=False, name=name: self.act(name))
                hl.addWidget(b)
            return Row(o.label, o.help.get(platform, '') if isinstance(o.help, dict) else o.help, holder)
        store = o.store_for(platform)
        current = self.backend.get(store, key)
        if o.kind == 'switch':
            on = current in (o.on, True, '1', 1)
            control = Switch(on)
            self.switches[key] = control
            if key == 'ui_2k':  # its textures come first
                control.toggled.connect(lambda v, control=control: self.ui_2k_switched(control, v))
            else:
                control.toggled.connect(lambda v, o=o, key=key: self.switched(o, key, v))
        elif o.kind == 'combo':
            choices = o.choices_for(platform) or []
            if isinstance(choices, str):  # found on this PC (monitors, GPUs, controllers)
                try:
                    choices = self.backend.listed(choices, current)
                except (OSError, ValueError, AttributeError) as error:
                    print(f'Launcher: no {choices} list ({error})')
                    choices = [(current or '', str(current) if current else tr('Auto'))]
            control = Combo(choices, str(current) if store == 'ini' else current)
            self.combos[key] = control
            control.changed.connect(lambda v, o=o, key=key, control=control: self.combo_chosen(o, key, v, control))
        elif o.kind == 'text':
            control = QLineEdit(str(current or ''))
            control.setObjectName('field')
            control.setMinimumWidth(240)
            control.setPlaceholderText(o.placeholder)
            control.editingFinished.connect(lambda o=o, key=key, control=control:
                                            self.store(o, key, control.text().strip()))
        elif o.kind == 'folder':
            row = Row(o.label, str(current or '') or o.help, None)
            button = QPushButton(tr('Choose…'))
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

    def switched(self, o, key, on):
        self.store(o, key, o.on if on else o.off)
        other = self.switches.get(o.turns_off)
        if on and other is not None and isValid(other) and other.isChecked():  # isValid: Graphics was rebuilt
            other.setChecked(False)  # its own handler saves it

    def combo_chosen(self, o, key, value, control):
        self.store(o, key, value)
        if key == 'gamepad':  # its name, shown while it is not connected
            text = dict(control.choices).get(value, '')
            self.store(o, 'gamepad_name', '' if not value else text.removesuffix(' ' + tr('(not connected)')))

    def choose_folder(self, o, key, row):
        start = str(self.backend.get('app', key) or '')
        chosen = QFileDialog.getExistingDirectory(self, o.label, start)
        if chosen:
            self.store(o, key, chosen)
            row.subtitle.setText(chosen)
            self.play.setEnabled(self.process is None and self.backend.game_found())

    def act(self, name):
        if self.tools is not None and name in self.tools.ACTIONS:
            self.tools.ACTIONS[name](self.tools)
            return
        if name == 'respec':
            from .respec import open_respec
            open_respec(self)
            return
        if name == 'classic':
            command, env = self.backend.classic_command()
            try:
                subprocess.Popen(command, env=env)
            except OSError as error:
                self.toast.show_text(tr('Could not start: {}').format(error), 6)
                return
            QApplication.instance().quit()
            return
        if name.startswith('shortcut_'):
            desktop = name == 'shortcut_desktop'
            try:
                path = self.backend.create_shortcut(desktop)
            except OSError as error:
                self.toast.show_text(tr('Could not create the shortcut: {}').format(error), 6)
                return
            print(f'Launcher: shortcut written to {path}')
            self.toast.show_text('Shortcut created on the desktop' if desktop else
                                 'Bloodborne added to the applications menu', 5)

    @staticmethod
    def spin_value(o, shown):
        factor, offset = o.scale
        stored = shown * factor + offset
        text = f'{stored:.{o.digits}f}' if o.digits else str(int(round(stored)))
        return text if o.store == 'ini' else (stored if o.digits else int(round(stored)))

    def settings_changed(self):
        """Settings were changed for the player (Windows: the settings for this PC): Graphics shows them again."""
        QTimer.singleShot(0, lambda: self.rebuild_page('graphics'))  # not from inside a row of the page replaced

    def store_app(self, key, value):
        try:
            self.backend.set('app', key, value)
        except OSError as error:
            self.toast.show_text(tr('Not saved: {}').format(error), 6)

    def store(self, o, key, value):
        try:
            self.backend.set(o.store_for(self.backend.platform), key, value)
        except OSError as error:
            self.toast.show_text(tr('Not saved: {}').format(error), 6)
