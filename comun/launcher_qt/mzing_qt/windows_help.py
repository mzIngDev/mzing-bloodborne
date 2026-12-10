# SPDX-License-Identifier: GPL-2.0-or-later
"""The Windows port's Help page in the shared launcher: this installation checked (the game files, the graphics card,
other installations' folders), every game file against the clean 1.09 on a click, the shader cache, a report and a
summary for asking for help, and every problem with its fix. The checks and what the buttons do are the Tk launcher's
(bbport_help.HelpMixin on windows_setup's stand-in); the texts are the port's, in the launcher's language."""
import threading
import webbrowser
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .i18n import tr
from .widgets import Group, Row

import bbport_help as help_  # noqa: E402 (the port's folder is on the path once Backend exists)
import bbport_setup

MARK = {'ok': '✓', 'warn': '!', 'bad': '✗', 'info': '·'}


def _(*texts):
    """The port's texts in the launcher's language; the shared launcher's own (i18n_es) where the port has none."""
    text = bbport_setup._(*texts)
    return tr(texts[0]) if text == texts[0] else text


def pill(text, action, accent=False):
    button = QPushButton(text)
    button.setObjectName('play' if accent else 'pill')
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(lambda _c=False: action())
    return button


def holder(*widgets):
    box = QWidget()
    lay = QHBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    for widget in widgets:
        lay.addWidget(widget)
    lay.addStretch(1)
    return box


class Note:
    """A Tk label's configure(text=, fg=) for the report's note: the row's subtitle."""

    def __init__(self, row):
        self.row = row

    def configure(self, text='', **_colours):
        self.row.subtitle.setText(text)
        self.row.subtitle.setVisible(bool(text))


class Button:
    """A ttk button's state([...]) for the report's button."""

    def __init__(self, button):
        self.button = button

    def state(self, flags):
        self.button.setEnabled('disabled' not in flags)


class HelpPage:
    def __init__(self, tools):
        self.tools, self.window, self.pc = tools, tools.window, tools.pc
        self.running = self.files_running = False
        self.body = QWidget()
        self.body.setObjectName('scrollBody')
        lay = QVBoxLayout(self.body)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(30)

        self.results = Group('Check this installation', _('The problems any installation can run into, checked for '
                                                          'this PC, and how to fix each of them.'))
        lay.addWidget(self.results)
        self.check_button = pill(_('Check again'), self.check)
        self.files_row = Row(_('Check the game files'), _('Compares every file with the clean 1.09 (a few minutes).'),
                             pill(_('Check the game files'), self.check_game_files))
        tools_group = Group(_('Upkeep'))
        tools_group.add(self.files_row)
        tools_group.add(Row(_('Clear the shader cache'), _('For a black screen, or a broken picture after a driver '
                                                           'update. The next start stutters for a few minutes.'),
                            pill(_('Clear the shader cache'), self.pc.clear_cache)))
        tools_group.add(Row(_('Repeat the setup'), _('Set everything up again, step by step.'),
                            pill(_('Repeat the setup'), self.repeat_setup)))
        lay.addWidget(tools_group)

        ask = Group(_('Ask for help'))
        ask.add(Row(_('Only with your own copy of the game'), _(
            "The port does not come with the game, and we can't give out game files or help anyone find them. Asking "
            'for them or sharing them breaks rule 2 of the community Discord and can get you banned.')))
        self.report_row = Row('', _('Ask in Help & Support on forum.bbport.de: start a new topic. Save a report and '
                                    "attach it: it has the log, your settings and this PC's details (no passwords), so "
                                    'a helper sees the cause at once.'))
        ask.add(self.report_row)
        report = pill(_('Save a report'), lambda: self.pc.save_report(Button(report), Note(self.note_row)), accent=True)
        ask.add(Row('', '', holder(report, pill(_('Copy a summary'), self.copy_summary),
                                   pill(_('Open the forum'), self.pc.open_forum))))
        ask.add(Row('', '', holder(pill(_('Show the log'), lambda: self.go('log')),
                                   pill(_('Open the Discord'), lambda: webbrowser.open(help_.DISCORD)))))
        self.note_row = Row('', '')
        ask.add(self.note_row)
        lay.addWidget(ask)

        self.topics = {}
        problems = Group(_('Problems and their fixes'))
        for key in help_.TOPIC_ORDER:
            self.topics[key] = problems.add(self.topic_row(key))
        lay.addWidget(problems)
        lay.addStretch(1)
        self.fill([Row(_('Checking the game files…'))])
        self.checked_once = False

    def shown(self):
        if not self.checked_once:
            self.checked_once = True
            self.check()

    # ---- the check ---------------------------------------------------------------------------------
    def fill(self, rows):
        lay = self.results.rows
        while lay.count():
            item = lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for row in rows + [Row('', '', self.check_button)]:
            self.results.add(row)

    def check(self):
        """Help's check, as the Tk launcher's help_check and help_done."""
        if self.running:
            return
        self.running = True
        self.fill([Row(_('Checking the game files…'))])
        pc, port = self.pc, self.pc.port
        settings = {key: pc.var(key, 'app').get() for key in help_.SEPARATE_FOLDERS}
        args = (pc.var('game_dir', 'app').get(), pc.var('mods_dir', 'app').get() or str(port.DATA_DIR / 'mods'),
                port.PORT_DIR, pc.var('output_res', 'ini').get(), pc.app.get('eboot_check') or {})

        def work():
            try:
                result = help_.run_checks(*args)
                elsewhere = help_.other_installations(settings, port.PORT_DIR, port.DATA_DIR)
                result = (result[0] + [('warn', 'other_install', _('The {0} is in another installation of the port: '
                                                                   '{1}.').format(_(*name), folder))
                                       for _key, name, folder in elsewhere], result[1])
            except Exception as error:  # a check must never take the launcher down
                result = ([('warn', None, _('The check stopped: {}').format(error))], None)
            self.tools.later(lambda: self.done(*result))
        threading.Thread(target=work, daemon=True).start()

    def done(self, checks, eboot):
        pc = self.pc
        self.running = False
        if eboot:
            pc.app['eboot_check'] = eboot
            pc.save()
        gpu = pc.gpu_check()
        checks = checks + ([gpu] if gpu else [])
        if pc.runtime_problem():
            checks.append(('warn', 'vc_runtime', _("AMD's FSR 4 files could not be loaded: the Microsoft Visual C++ "
                                                   'Redistributable is missing ({}).').format(
                ', '.join(help_.missing_runtime(pc.port.PORT_DIR)))))
        pc.help_results = checks
        rows = []
        for state, topic, text in checks:
            rows.append(Row(f'{MARK.get(state, "·")}  {text}', '',
                            pill(_('How to fix'), lambda t=topic: self.open_topic(t)) if topic else None))
        try:
            self.fill(rows)
        except RuntimeError:
            pass  # the page is gone

    def check_game_files(self):
        """Every game file against the clean 1.09's checksums (scripts/game_files.py), in a thread: minutes."""
        if self.files_running:
            return
        pc = self.pc
        game = pc.var('game_dir', 'app').get()
        note = Note(self.files_row)
        if not game or not (Path(game) / 'dvdroot_ps4').is_dir():
            note.configure(text=_('No game folder chosen yet.'))
            return
        self.files_running = True
        self.files_row.suffix.setEnabled(False)
        note.configure(text=_('Checking the game files… {}%').format(0))
        shown = [-1]

        def progress(done, total):
            percent = int(done * 100 / max(1, total))
            if percent != shown[0]:
                shown[0] = percent
                self.tools.later(lambda p=percent: note.configure(text=_('Checking the game files… {}%').format(p)))

        def work():
            try:
                import game_files
                result = game_files.check(game, progress)
                game_files.write_result(result, Path(pc.app.get('user_dir') or pc.port.DATA_DIR / 'user')
                                        / 'game_files_check.txt')
                bad = result['differ'] + result['missing']
                text = (_('All {} game files are those of the clean 1.09.').format(help_.number(result['checked']))
                        if not bad else
                        _('{0} of {1} game files differ from the clean 1.09 or are missing, for example: {2}. See '
                          '"Game files are damaged" below.').format(help_.number(len(bad)),
                                                                   help_.number(result['checked']),
                                                                   ', '.join(bad[:3])))
            except Exception as error:  # a check must never take the launcher down
                text = _('The check stopped: {}').format(error)

            def finished():
                self.files_running = False
                self.files_row.suffix.setEnabled(True)
                note.configure(text=text)
            self.tools.later(finished)
        threading.Thread(target=work, daemon=True).start()

    # ---- the problems ------------------------------------------------------------------------------
    def topic_row(self, key):
        """A problem: its title and what it means; its steps (and the buttons that do them) on a click."""
        title, why, steps = help_.TOPICS[key]
        actions = holder(*[pill(_(text), lambda m=method: self.action(m))
                           for text, method in help_.TOPIC_ACTIONS.get(key, [])])
        toggle = pill(_('How to fix'), lambda: self.toggle(key))
        row = Row(_(title), _(why), holder(toggle))
        row.full = _(why) + '\n\n' + '\n'.join(f'{n}.  {help_.step_text(step)}' for n, step in enumerate(steps, 1))
        row.short, row.actions, row.open = _(why), actions, False
        row.layout().itemAt(0).layout().addWidget(actions)  # under the steps
        actions.setVisible(False)
        return row

    def toggle(self, key, show=None):
        row = self.topics[key]
        row.open = not row.open if show is None else show
        row.subtitle.setText(row.full if row.open else row.short)
        row.actions.setVisible(row.open and bool(help_.TOPIC_ACTIONS.get(key)))

    def open_topic(self, key):
        """That problem's steps open, scrolled to it."""
        if key not in self.topics:
            return
        self.toggle(key, True)
        area = self.window.pages['help']
        area.ensureWidgetVisible(self.topics[key], 0, 40)

    def action(self, method):
        """A topic's button: the Tk launcher's method, or the page that does it here."""
        if method == 'choose_game_page':
            self.go('setup')
        elif method == 'open_backups':
            self.go('saves')
        elif method == 'open_online_page':
            self.go('multiplayer')
        elif method == 'open_controller_test':
            self.tools.input().pad_test()
        elif method == 'check_game_files':
            self.check_game_files()
        else:
            getattr(self.pc, method)()

    def go(self, name):
        if name in self.window.names:
            self.window.nav.setCurrentRow(self.window.names.index(name))

    def copy_summary(self):
        self.pc.report_note = Note(self.note_row)
        self.pc.copy_diagnostics()

    def repeat_setup(self):
        from .windows_guide import Guide
        Guide(self.tools).exec()
