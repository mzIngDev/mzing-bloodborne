# SPDX-License-Identifier: GPL-2.0-or-later
"""Settings for your PC, drawn on the Graphics page of both ports: the rating, the goal, what differs from the
recommendation, Apply, Undo and the automatic switch. What is decided is bbport_profile's."""
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .i18n import tr
from .widgets import Alert, Combo, Row, Switch

import bbport_profile  # noqa: E402 (Windows: the port's folder; Linux: linux_pc finds it)

PART_TITLES = {'gpu': 'Graphics card', 'cpu': 'Processor', 'ram': 'Memory'}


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


class PcPage:
    """Over a bbport_profile.ProfileMixin with window and backend."""

    def apply(self, entries):
        self.apply_profile(entries)
        self.refresh_status()

    def undo(self):
        self.undo_profile()
        self.refresh_status()

    def show_goal(self):
        pass

    def refresh_saves(self, only_if_changed=False):
        for view in list(self.saves_views):
            try:
                view()
            except RuntimeError:  # its widgets are gone
                self.saves_views.remove(view)

    def group(self):
        """Settings for your PC: the rating, the goal, what differs from the settings for this PC, Apply, Undo and
        the automatic switch. Redrawn when the rating or the settings change."""
        holder = QWidget()
        lay = QVBoxLayout(holder)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        def clear():
            while lay.count():
                item = lay.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()

        def draw():
            holder.objectName()  # raises RuntimeError once the page was rebuilt: the mixin drops this view
            clear()
            rows = []
            r = self.rating
            gpu, manual, name = self.detected_gpu()
            if not r:
                rows.append(Row(bbport_profile.gpu_unknown(name) if self.hw_ready and not gpu else
                                tr('Checking your PC…'), '', self.card_picker() if self.hw_ready else None))
            else:
                part = gpu.label + ('  ' + bbport_profile._('(chosen by hand)') if manual else '')
                expected = self.expected()
                rows.append(Row(f'{r.tier_label}: {part}', r.summary + ('\n' + expected[0] if expected else ''), None))
                for res, _level, label, settings in r.rows:  # the expected frame rates per resolution
                    rows.append(Row(f'{res}  ·  {label}', settings or '—', None))
                parts = {'gpu': gpu.label,  # its label has the memory already
                         'cpu': self.cpu.name or bbport_profile._('Unknown processor'), 'ram': f'{self.ram} GB'}
                for state, key, text in sorted(r.checks, key=lambda c: ('gpu', 'cpu', 'ram').index(c[1])):
                    mark = {'ok': '✓', 'warn': '!', 'bad': '✗'}.get(state, '·')
                    rows.append(Row(f'{mark}  {tr(PART_TITLES[key])}: {parts[key]}', text,
                                    None))
                rows.append(Row(bbport_profile._('Wrong graphics card?'), '', self.card_picker()))
                goal = Combo([(g, self.goal_name(g)) for g in ('smooth', 'balanced', 'quiet')],
                             str(self.backend.get('app', 'goal')))
                goal.changed.connect(self.set_goal)
                note = self.GOAL_TEXTS.get(self.backend.get('app', 'goal'), self.GOAL_TEXTS['smooth'])[1]
                rows.append(Row(bbport_profile._('Goal'), bbport_profile._(note), goal))
                chosen = self.recommended()
                if chosen:
                    entries = chosen[2]
                    diff = self.differences()
                    state = (bbport_profile._('All settings match the recommendation.') if not diff else
                             bbport_profile._('1 setting differs from the recommendation.') if len(diff) == 1 else
                             bbport_profile._('{} settings differ from the recommendation.').format(len(diff)))
                    names = self.setting_names()
                    for key, now, value, why in diff:
                        rows.append(Row(names[key][0], f'{self.show_value(key, now)}  ›  {self.show_value(key, value)}'
                                                       f'\n{bbport_profile._(why)}', None))
                    buttons = QWidget()
                    bl = QHBoxLayout(buttons)
                    bl.setContentsMargins(0, 0, 0, 0)
                    apply = QPushButton(bbport_profile._('Apply the settings for my PC'))
                    apply.setObjectName('pill')
                    apply.setEnabled(bool(diff))
                    apply.clicked.connect(lambda: self.apply(entries))
                    bl.addWidget(apply)
                    if self.app.get('auto_undo'):
                        undo = QPushButton(bbport_profile._('Undo'))
                        undo.setObjectName('pill')
                        undo.clicked.connect(self.undo)
                        bl.addWidget(undo)
                    rows += [Row(state), Row('', '', buttons)]  # apart: the button is long in some languages
                auto = Switch(bool(self.backend.get('app', 'auto_graphics')))
                auto.toggled.connect(lambda on: self.window.store_app('auto_graphics', on))
                rows.append(Row(bbport_profile._('Adjust them automatically when the hardware changes'), '', auto))
            for index, row in enumerate(rows):
                if index:
                    sep = QWidget()
                    sep.setObjectName('sep')
                    sep.setFixedHeight(1)
                    lay.addWidget(sep)
                lay.addWidget(row)
        draw()
        self.rating_views.append(draw)
        return holder

    def card_picker(self):
        """The card list, for a card the detection did not find or got wrong (gpu_override)."""
        picker = Combo(self.gpu_choices(), str(self.backend.get('app', 'gpu_override') or ''))

        def chosen(value):
            self.backend.set('app', 'gpu_override', value)
            self.update_rating()
        picker.changed.connect(chosen)
        return picker
