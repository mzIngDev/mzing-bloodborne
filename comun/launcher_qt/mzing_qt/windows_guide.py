# SPDX-License-Identifier: GPL-2.0-or-later
"""The Windows port's first start in the shared launcher: the Tk launcher's setup guide (bbport_setup.SetupGuide) in
five steps: welcome, the game and the PC checked, picture and controls, characters and online play, ready. What each
step checks and sets is the Tk launcher's own (game_checks, bbport_help.run_checks, the settings for this PC from
windows_setup's stand-in); its texts are the port's, in the launcher's language."""
import subprocess
import threading
import webbrowser
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QButtonGroup, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel,
                               QLineEdit, QPushButton, QRadioButton, QScrollArea, QVBoxLayout, QWidget)

from .i18n import tr
from .widgets import Combo, Group, Row, Switch

import bbport_hardware as hardware  # noqa: E402 (the port's folder is on the path once Backend exists)
import bbport_help
import bbport_setup



def _(*texts):
    """The port's texts in the launcher's language; the shared launcher's own (i18n_es) where the port has none."""
    text = bbport_setup._(*texts)
    return tr(texts[0]) if text == texts[0] else text
STEPS = bbport_setup.STEPS


def maybe_open(tools):
    """At start, as the Tk launcher's maybe_open_setup: the guide for a new installation. One set up before the guide
    existed (saved settings and a game folder) counts as set up; one restarted by its language change does not."""
    pc, port = tools.pc, tools.port
    if pc.var('setup_done', 'app').get():
        return
    if not pc.app.get('setup_resume') and port.CONFIG_FILE.exists() and \
            port.game_info(pc.var('game_dir', 'app').get()):
        pc.var('setup_done', 'app').set(True)
        return
    Guide(tools).exec()


def label(text, name='', wrap=True):
    widget = QLabel(text)
    widget.setWordWrap(wrap)
    if name:
        widget.setObjectName(name)
    return widget


def pill(text, action, accent=False):
    button = QPushButton(text)
    button.setObjectName('play' if accent else 'pill')
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(lambda _c=False: action())
    return button


def holder(*widgets, stretch=True):
    box = QWidget()
    lay = QHBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    for widget in widgets:
        lay.addWidget(widget)
    if stretch:
        lay.addStretch(1)
    return box


STATE_MARK = {'ok': '✓', 'warn': '!', 'bad': '✗', 'info': '·'}


class Guide(QDialog):
    ORIGINS = bbport_setup.SetupGuide.ORIGINS

    def __init__(self, tools):
        window = tools.window
        super().__init__(window)
        self.tools, self.main, self.pc, self.port = tools, window, tools.pc, tools.port
        self.setObjectName('window')
        self.setWindowTitle('Bloodborne')
        self.resize(window.size())
        self.choice, self.closed, self.game_ok, self.check_token = None, False, False, 0
        self.fsr4_download, self.frame_gen = True, False
        self.fullscreen_offered = self.online_offered = False
        self.first = not self.pc.var('setup_done', 'app').get()
        resume = self.pc.app.pop('setup_resume', None) or {}  # after the launcher's language changed (restart)
        self.origin = resume.get('origin') or 'new'

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        rail = QFrame()
        rail.setObjectName('sidebar')
        rail.setFixedWidth(262)
        rl = QVBoxLayout(rail)
        rl.setContentsMargins(24, 30, 24, 22)
        mark = label('mzing', 'sidebarTitle', wrap=False)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rl.addWidget(mark)
        rl.addSpacing(18)
        for text, name in ((_('FIRST AWAKENING'), 'groupTitle'), (_('Setup'), 'pageTitle')):
            line = label(text, name, wrap=False)
            line.setAlignment(Qt.AlignmentFlag.AlignCenter)
            rl.addWidget(line)
        rl.addSpacing(18)
        self.step_labels = []
        for number, (_key, title, sub) in enumerate(STEPS):
            line = label(f'{bbport_setup.NUMERALS[number]}   {_(title)}\n      {_(sub)}')
            rl.addWidget(line)
            rl.addSpacing(8)
            self.step_labels.append(line)
        rl.addStretch(1)
        skip = QPushButton(_('Skip: I set everything up myself'))
        skip.setFlat(True)
        skip.setObjectName('rowSub')
        skip.setCursor(Qt.CursorShape.PointingHandCursor)
        skip.clicked.connect(lambda: self.finish(play=False, skipped=True))
        rl.addWidget(skip)
        lay.addWidget(rail)

        right = QWidget()
        right.setObjectName('scrollBody')
        cl = QVBoxLayout(right)
        cl.setContentsMargins(40, 26, 30, 18)
        self.title = label('', 'pageTitle')
        self.subtitle = label('', 'groupDesc')
        cl.addWidget(self.title)
        cl.addWidget(self.subtitle)
        cl.addSpacing(10)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.Shape.NoFrame)
        cl.addWidget(self.area, 1)
        bar = QHBoxLayout()
        self.counter = label('', 'rowSub', wrap=False)
        bar.addWidget(self.counter)
        bar.addStretch(1)
        self.back_button = pill(_('Back', 'Назад'), self.back)
        self.next_button = pill('', self.next, accent=True)
        bar.addWidget(self.back_button)
        bar.addWidget(self.next_button)
        cl.addLayout(bar)
        lay.addWidget(right, 1)
        self.show_step(min(int(resume.get('step') or 0), len(STEPS) - 1))

    # ---- frame ---------------------------------------------------------------------------------
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.back()  # the guide closes only by Skip or its last step
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not isinstance(self.focusWidget(), QLineEdit):
            self.next()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        if not self.closed:  # the window's close button: as Skip
            self.finish(play=False, skipped=True)
        super().closeEvent(event)

    def show_step(self, step):
        self.step = step
        body = QWidget()
        body.setObjectName('scrollBody')
        self.body = QVBoxLayout(body)
        self.body.setContentsMargins(0, 0, 10, 0)
        self.body.setSpacing(22)
        key = STEPS[step][0]
        titles = bbport_setup.SetupGuide.titles.fget(self)  # a property there
        self.title.setText(titles[key][0])
        self.subtitle.setText(titles[key][1])
        getattr(self, 'step_' + key)()
        self.body.addStretch(1)
        old = self.area.takeWidget()
        if old is not None:
            old.deleteLater()
        self.area.setWidget(body)
        self.counter.setText(_('Step {} of {}').format(step + 1, len(STEPS)))
        self.back_button.setEnabled(bool(step))
        self.next_button.setText(_('PLAY', 'ИГРАТЬ') if key == 'ready' else _('Next', 'Далее') + '   ›')
        for number, line in enumerate(self.step_labels):
            line.setObjectName('groupTitle' if number == step else 'rowSub')
            line.setStyleSheet('')  # the new object name's style
        self.update_next()

    def update_next(self):
        self.next_button.setEnabled(self.game_ok if STEPS[self.step][0] == 'check' else True)

    def next(self):
        if self.closed or not self.next_button.isEnabled():
            return
        key = STEPS[self.step][0]
        if key == 'picture':
            self.apply_graphics()
        if key == 'ready':
            self.finish(play=True)
        else:
            self.show_step(self.step + 1)

    def back(self):
        if not self.closed and self.step:
            self.show_step(self.step - 1)

    def finish(self, play, skipped=False):
        """As the Tk guide's finish: set up, the news of this version seen, the hardware remembered when nothing was
        applied for it; FSR 4's files when it was ticked; then the game, from the last step."""
        if self.closed:
            return
        pc, backend = self.pc, self.main.backend
        self.closed = True
        pc.var('setup_done', 'app').set(True)
        pc.app['seen_version'] = backend.version()  # a new installation needs no news
        if pc.rating and not pc.app.get('auto_hw'):  # skipped: the hardware as it is now, nothing changed
            pc.remember_hardware(hardware.signature(pc.gpu_line, pc.cpu, pc.ram))
        pc.save()
        self.accept()
        window = self.main
        for name in ('graphics', 'controls', 'multiplayer', 'setup'):  # what the guide set, shown as it is now
            if name in window.pages:
                window.rebuild_page(name)
        window.play.setEnabled(window.process is None and backend.game_found())
        if not skipped and self.fsr4_download and pc.var('upscaler', 'ini').get() == 'fsr4' and \
                self.port.fsr4_missing():
            window.toast.show_text(_('Downloading the FSR 4 files…'), 30)
            self.tools.download_fsr4(lambda note: self.tools.later(lambda: window.toast.show_text(note, 30)),
                                     lambda error=None: self.tools.later(
                                         lambda: window.toast.show_text(error or _('FSR 4 is ready.'), 8)))
        if play and self.port.game_info(pc.var('game_dir', 'app').get()):
            window.play_clicked()

    # ---- pieces --------------------------------------------------------------------------------
    def group(self, title, rows=(), description=''):
        g = Group(title, description)
        for row in rows:
            g.add(row)
        self.body.addWidget(g)
        return g

    def state_row(self, state, text):
        return Row(f'{STATE_MARK.get(state, "·")}  {text}')

    # ---- I: welcome ----------------------------------------------------------------------------
    def step_welcome(self):
        pc = self.pc
        self.body.addWidget(label(_('The guide checks your game and your PC, sets the picture for your hardware and '
                                    'brings your character along.')))
        before = pc.var('ui_language', 'app').get()
        languages = Combo([(code, names[0]) for code, names in self.port.UI_LANGUAGES], before)
        restart = pill(_('Apply (restarts the launcher)'), self.restart)
        restart.setVisible(False)

        def chosen(code):
            pc.var('ui_language', 'app').set(code)
            restart.setVisible(code != before)
        languages.changed.connect(chosen)
        self.group(_('Launcher language', 'Язык лаунчера'), [Row('', '', holder(languages, restart))])
        self.group(_('Only with your own copy of the game'), [Row('', _(
            "The port does not come with the game, and we can't give out game files or help anyone find them. Asking "
            'for them or sharing them breaks rule 2 of the community Discord and can get you banned.'))])
        origins = QWidget()
        ol = QVBoxLayout(origins)
        ol.setContentsMargins(0, 0, 0, 0)
        buttons = QButtonGroup(origins)
        for value, text in self.ORIGINS:
            radio = QRadioButton(_(text))
            radio.setChecked(value == self.origin)
            radio.toggled.connect(lambda on, value=value: on and setattr(self, 'origin', value))
            buttons.addButton(radio)
            ol.addWidget(radio)
        self.group(_('Where do you come from?'), [Row('', _('Coming from another version, your characters are found '
                                                           'in step IV.'), origins)])
        self.group(_('What you need'), [
            self.state_row('ok', _('Your own Bloodborne game files (any edition) with the 1.09 update.')),
            self.state_row('ok', _('Windows 10 or 11 (64-bit) and a graphics card with Vulkan 1.3 and at least 4 GB '
                                   'of video memory.'))])

    def restart(self):
        """The launcher again in the language chosen; the guide comes back on this step."""
        self.pc.app['setup_resume'] = {'step': self.step, 'origin': self.origin}
        self.pc.save()
        command, env = self.main.backend.restart_command()
        try:
            subprocess.Popen(command, env=env, cwd=str(self.port.PORT_DIR))
        except OSError as error:
            self.pc.messagebox.showerror('Bloodborne', str(error))
            return
        self.closed = True
        QApplication.instance().quit()

    # ---- II: the game and the PC ---------------------------------------------------------------
    def step_check(self):
        pc, port = self.pc, self.port
        var = pc.var('game_dir', 'app')
        note = ''
        if not port.game_info(var.get()):
            found = bbport_setup.find_game()
            if found:
                var.set(found)
                note = _('Found automatically: {}').format(found)
        field = QLineEdit(var.get())
        field.setMinimumWidth(360)
        found_note = label(note, 'rowSub')

        def typed():
            if field.text().strip() != var.get():
                var.set(field.text().strip())
                self.refresh_checks()
        field.editingFinished.connect(typed)

        def browse():
            chosen = QFileDialog.getExistingDirectory(self, _('Choose the folder with eboot.bin'),
                                                      var.get() or str(port.PORT_DIR))
            if not chosen:
                return
            folder = Path(chosen)
            if not (folder / 'eboot.bin').is_file():
                inside = bbport_setup.find_game(chosen)
                if inside and Path(inside).parent == folder:
                    folder = Path(inside)
                    found_note.setText(_('Used the subfolder {} (it has eboot.bin).').format(folder.name))
            var.set(str(folder))
            field.setText(str(folder))
            self.refresh_checks()
        self.group(_('Game folder'), [Row('', _('Your game folder: the one with eboot.bin, sce_module, sce_sys and '
                                                'dvdroot_ps4 directly inside.'),
                                          holder(field, pill(_('Browse…', 'Обзор…'), browse), stretch=False))])
        self.body.addWidget(found_note)
        self.checks = self.group(_('Your game'))
        self.pc_group = self.group(_('Your PC'))
        self.group(_('How to prepare the game folder (once)'), [Row(f'{bbport_setup.NUMERALS[n]}.  {text}') for n, text in
                   enumerate((_('Put the base game and the 1.09 update into two new, empty folders.'),
                              _('Copy everything from the update folder into the base game folder and choose "Replace '
                                'the files in the destination".'),
                              _('Check the result: eboot.bin (about 89 MB), sce_module, sce_sys and dvdroot_ps4 (about '
                                '29 GB) are directly inside. The Old Hunters is already part of the GOTY edition.')))])
        self.refresh_checks()
        self.draw_pc()
        pc.rating_views.append(self.draw_pc)

    def fill(self, group, rows):
        lay = group.rows
        while lay.count():
            item = lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        group.card.hide()
        for row in rows:
            group.add(row)

    def refresh_checks(self):
        """The game folder's checks (the Help page's), each problem with its steps; Next waits for what would stop
        the game for sure."""
        pc, port = self.pc, self.port
        game = pc.var('game_dir', 'app').get()
        rows, ok = bbport_setup.game_checks(game)
        self.game_ok = False
        self.update_next()
        if not ok:
            self.fill(self.checks, [self.state_row(state, text) for state, text in rows])
            return
        self.fill(self.checks, [self.state_row('info', _('Checking the game files…'))])
        self.check_token += 1
        token = self.check_token
        args = (game, pc.var('mods_dir', 'app').get() or str(port.DATA_DIR / 'mods'), port.PORT_DIR,
                pc.var('output_res', 'ini').get(), pc.app.get('eboot_check') or {})

        def work():
            try:
                result = bbport_help.run_checks(*args)
            except Exception as error:  # a check must never stop the guide
                result = ([('warn', None, _('The check stopped: {}').format(error))], None)
            self.tools.later(lambda: self.checked(token, *result))
        threading.Thread(target=work, daemon=True).start()

    def checked(self, token, results, eboot):
        if self.closed or token != self.check_token:
            return
        pc = self.pc
        if eboot:
            pc.app['eboot_check'] = eboot
            pc.save()
        rows, _ok = bbport_setup.game_checks(pc.var('game_dir', 'app').get())
        shown = [self.state_row(state, text) for state, text in rows[:2]]  # eboot.bin found, the edition
        blocking = False
        for state, topic, text in results:
            steps = ''
            if state != 'ok' and topic:
                _title, _why, how = bbport_help.TOPICS[topic]
                steps = '\n'.join(f'{n}.  {_(step)}' for n, step in enumerate(how, 1))
            row = Row(f'{STATE_MARK.get(state, "·")}  {text}', steps,
                      pill(_('Check again'), self.refresh_checks) if steps else None)
            shown.append(row)
            blocking = blocking or (state == 'bad' and topic in ('eboot_truncated', 'eboot_unreadable', 'update_only',
                                                                 'empty_files', 'eboot_modified'))
        if blocking:
            shown.append(Row('', _('Next is possible once the game files are right: without that the game would not '
                                   'start or would crash.')))
        self.game_ok = not blocking
        try:
            self.fill(self.checks, shown)
        except RuntimeError:
            return  # another step is shown
        self.update_next()

    def draw_pc(self):
        pc = self.pc
        group = self.pc_group  # RuntimeError once another step is shown: the mixin drops this view
        group.objectName()
        r = pc.rating
        if not r:
            gpu, _manual, name = pc.detected_gpu()
            rows = ([Row(bbport_setup.gpu_unknown(name), '', pc.card_picker())] if pc.hw_ready and not gpu else
                    [self.state_row('info', _('Checking your PC…'))])
        else:
            state = 'bad' if r.tier == 0 else 'warn' if r.tier == 1 else 'ok'
            rows = [self.state_row(state, f'{r.tier_label}: {r.summary}')]
            rows += [self.state_row(part_state, text) for part_state, _part, text in r.checks if part_state != 'ok']
            if r.tier == 0:
                rows.append(self.state_row('bad', _('This PC does not meet the requirements. You can still go on, but '
                                                    'the game will probably not run.')))
        self.fill(group, rows)

    # ---- III: picture and controls -------------------------------------------------------------
    def step_picture(self):
        pc, port = self.pc, self.port
        if not self.fullscreen_offered and self.first:
            self.fullscreen_offered = True
            pc.var('fullscreen', 'app').set(True)
        goal = Combo([(g, port.Launcher.goal_name(pc, g)) for g in ('smooth', 'balanced', 'quiet')],
                     pc.var('goal', 'app').get())
        goal_row = Row('', '', goal)

        def goal_note():
            texts = port.Launcher.GOAL_TEXTS
            goal_row.subtitle.setText(_(texts.get(pc.var('goal', 'app').get(), texts['smooth'])[1]))
            goal_row.subtitle.setVisible(True)
        goal.changed.connect(lambda value: (pc.set_goal(value), goal_note()))  # applied at once, as the Tk guide
        goal_note()
        self.group(_('Your goal'), [goal_row])
        r = pc.rating
        width, height = pc.display_size()
        if r:
            available = hardware.outputs(width, height)
            recommended = hardware.recommended_class(r, available)
            if self.choice not in available:
                self.choice = recommended
            choices = []
            for res in hardware.RESOLUTIONS:
                if res in available:
                    level = r.levels[res]
                    text = f'{res} · {available[res].replace("x", " × ")} · {_(hardware.LEVELS[level])}'
                    settings = hardware.settings_text(r.gpu, level, res, _)
                    choices.append((res, text + (f' · {settings}' if settings else '') +
                                    (f'  ({_("RECOMMENDED")})' if res == recommended else '')))
            picker = Combo(choices, self.choice)
            picker.changed.connect(lambda value: setattr(self, 'choice', value))
            self.group(_('Resolution'), [Row('', _('Your display: {} × {}. Recommended for your PC: {}.').format(
                width, height, recommended), picker)])
        else:
            self.body.addWidget(label(_('Your graphics card is not rated yet (see the previous step), so your current '
                                        'graphics settings stay as they are.')))
        rows = []
        fullscreen = Switch(bool(pc.var('fullscreen', 'app').get()))
        fullscreen.toggled.connect(lambda on: pc.var('fullscreen', 'app').set(on))
        rows.append(Row(_('Fullscreen (recommended)'), '', fullscreen))
        if r and r.frame_gen:
            name = 'DLSS' if r.frame_gen == 'dlss' else 'FSR 3.1'
            frame_gen = Switch(self.frame_gen)
            frame_gen.toggled.connect(lambda on: setattr(self, 'frame_gen', on))
            rows.append(Row(_('{} frame generation: higher frame rates, a little more input latency').format(name), '',
                            frame_gen))
        if r and hardware.upscaler_name(r.gpu) == 'FSR 4' and port.fsr4_missing():
            fsr4 = Switch(self.fsr4_download)
            fsr4.toggled.connect(lambda on: setattr(self, 'fsr4_download', on))
            rows.append(Row(_('Download the FSR 4 files now (about 30 MB)'), '', fsr4))
        self.group(_('Options'), rows)
        devices = QWidget()
        dl = QVBoxLayout(devices)
        dl.setContentsMargins(0, 0, 0, 0)
        group = QButtonGroup(devices)
        for value, text in (('controller', _('A controller (PlayStation, Xbox, Switch)')),
                            ('keyboard', _('Keyboard and mouse: the Dark Souls III layout with the mouse camera'))):
            radio = QRadioButton(text)
            radio.setChecked(pc.var('play_with', 'app').get() == value)
            radio.toggled.connect(lambda on, value=value: on and self.tools.input().set_play_with(value))
            group.addButton(radio)
            dl.addWidget(radio)
        self.group(_('What do you play with?'), [Row('', _('The game shows the buttons of whatever you use; the keys '
                                                         'can be changed on the Controls page.'), devices)])

    def apply_graphics(self):
        """The settings for this PC at the chosen resolution, and frame generation when it was ticked."""
        pc, r = self.pc, self.pc.rating
        if not r or not self.choice:
            return
        _res, _output, entries = pc.recommended(self.choice)
        if self.frame_gen and r.frame_gen:
            entries = [e for e in entries if e[1] != 'frame_gen'] + [('ini', 'frame_gen', r.frame_gen, '')]
        pc.apply_profile(entries, remember_undo=not self.first)  # repeated: Undo on Graphics
        pc.save()

    # ---- IV: characters and online play --------------------------------------------------------
    def step_carry(self):
        from .windows_saves import SavesPage
        pc, backend = self.pc, self.main.backend
        found = SavesPage(pc, parts=('other',))
        found.other.group.setVisible(self.origin != 'new')  # a new player sees it only when something is found
        found.on_found = lambda sets: sets and found.other.group.setVisible(True)
        self.body.addWidget(found.body)
        found.shown()
        if not self.online_offered and self.first:  # on by default (Mz Server), once
            self.online_offered = True
            pc.var('online', 'app').set(True)
            pc.var('online_pool', 'app').set('supermedo')
        online = Switch(bool(pc.var('online', 'app').get()))
        online.toggled.connect(lambda on: pc.var('online', 'app').set(on))
        rows = [Row(_('Play online: messages, bloodstains, summons and co-op'), '', online)]
        kind = pc.var('online_pool', 'app').get()
        if kind in ('supermedo', 'seamless'):
            npid, password = backend.account(kind)
            name, secret = QLineEdit(npid), QLineEdit(password)
            secret.setEchoMode(QLineEdit.EchoMode.Password)
            status = Row('', '')

            def show():
                signed = name.text().strip() and secret.text()
                status.title.setText(_('Signed in as {}').format(name.text().strip()) if signed else
                                     _('Not signed in yet'))

            def typed():
                if (name.text().strip(), secret.text()) != backend.account(kind):
                    backend.set_account(kind, name.text().strip(), secret.text())
                show()
            for field in (name, secret):
                field.editingFinished.connect(typed)
            rows += [Row('', _('With Mz Server: one free account. Sign in with your Online ID and password, or make one '
                               'on bbregister.mzing.dev.'),
                         pill(_('Create'), lambda: webbrowser.open(backend.MZ_REGISTER_URL))),
                     Row(_('Online ID'), '', name), Row(_('Password'), '', secret), status]
            show()
        rows.append(Row('', _('A shadNet server instead, and every option: the Online play page. Offline needs '
                              'nothing: untick it.')))
        self.group(_('Play with others'), rows)

    # ---- V: ready ------------------------------------------------------------------------------
    def step_ready(self):
        pc, port = self.pc, self.port

        def get(key, store):
            return pc.var(key, store).get()
        info = port.game_info(get('game_dir', 'app'))
        upscaler = _(dict(port.UPSCALERS).get(get('upscaler', 'ini'), ('?',))[0].split(' (')[0])
        preset = dict(port.PRESETS).get(get('preset', 'ini'), ('',))[0].split(' (')[0]
        fps = dict(port.FPS_MODES).get(get('fps_mode', 'app'), ('?',))
        account = self.main.backend.account(get('online_pool', 'app'))[0] if get('online_pool', 'app') in (
            'supermedo', 'seamless') else ''
        online = (_('On, signed in as {}').format(account) if get('online', 'app') and account else
                  _('On, sign-in still missing') if get('online', 'app') else _('Off'))
        rows = [Row(_('Game'), _('{} · version {}').format(get('game_dir', 'app'), info[1]) if info else _('not set')),
                Row(_('Picture'), '  ·  '.join([port.Launcher.goal_name(pc, get('goal', 'app')),
                                                get('output_res', 'ini').replace('x', ' × '),
                                                upscaler + (f' {preset}' if get('upscaler', 'ini') not in ('off', 'taa')
                                                            else ''),
                                                _(*fps), _('Fullscreen', 'Полный экран') if get('fullscreen', 'app')
                                                else _('Window')])),
                Row(_('Online'), online)]
        expected = pc.expectation()
        if expected:
            rows.append(Row(_('Expected'), bbport_setup.after_colon(expected[0])))
        self.group(_('Your setup'), rows)

        def shortcut():
            try:
                self.main.backend.create_shortcut(True)
            except OSError as error:
                pc.messagebox.showerror('Bloodborne', str(error))
                return
            pc.messagebox.showinfo('Bloodborne', _('Shortcut created on the desktop.', 'Ярлык создан на рабочем столе.'))
        self.group(_('Extras', 'Дополнительно'), [Row('', '', holder(
            pill(_('Desktop shortcut', 'Ярлык на рабочем столе'), shortcut), pill(_('Add to Steam'), pc.add_to_steam)))])
        self.group('', [self.state_row('info', text) for text in (
            _('The first start takes longer and the first minutes can stutter while the shader cache is built. That '
              'is normal.'),
            _("In the game, Insert (keyboard) or L3 + R3 (controller) opens the port's menu."),
            _('Next time, Play Bloodborne.exe starts the game straight away with these settings.'))])
