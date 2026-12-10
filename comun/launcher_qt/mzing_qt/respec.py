# SPDX-License-Identifier: GPL-2.0-or-later
"""Respec (Windows): a character's six attributes placed anew, as the Tk launcher's dialog (bbport_respec):
the same points, the saves from before kept in the backups."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from . import i18n
from .i18n import tr
from .widgets import Alert, Combo, Stepper


def open_respec(window):
    port, backend = window.backend.port, window.backend
    respec, saves = port.respec, port.saves
    title = 'Respec'

    def say(body, parent=window):
        Alert(parent, title, body, [('ok', 'OK', True)]).exec()
    if window.process is not None or port.game_underway():
        say('Close the game first: it would save over the change.')
        return
    user = Path(backend.get('app', 'user_dir') or port.DATA_DIR / 'user')
    found = [(folder, slot, who) for folder in respec.save_folders(user)
             for listed in [saves.slots_in_use(folder)]  # not the ones deleted in the game
             for slot, who in respec.characters(folder) if saves.SLOTS[slot] in listed]
    if not found:
        say(tr('No characters found in {}.').format(user))
        return
    game = backend.get('app', 'game_dir') or ''
    words = port.character.names(game, '9' if i18n.LANG == 'ko' else backend.get('app', 'language') or '1')
    dialog = QDialog(window)
    dialog.setObjectName('alert')
    dialog.setWindowTitle(tr(title))
    lay = QVBoxLayout(dialog)
    lay.setContentsMargins(24, 22, 24, 20)
    labels = [tr('Slot {}: {} (level {})').format(slot + 1, who['name'] or '—', who['level']) for _f, slot, who in found]
    chosen = Combo(list(enumerate(labels)), 0)
    lay.addWidget(chosen)
    grid = QGridLayout()
    steppers = {}
    for row, a in enumerate(respec.ATTRIBUTES):
        grid.addWidget(QLabel(words.attribute(a)), row, 0)
        steppers[a] = Stepper(respec.FLOORS[a], respec.FLOORS[a], respec.MAX, 1, 0)
        grid.addWidget(steppers[a], row, 1)
    lay.addLayout(grid)
    left = QLabel()
    left.setObjectName('rowSub')
    lay.addWidget(left)
    buttons = QHBoxLayout()
    buttons.addStretch(1)
    reset, apply = QPushButton(tr('Reset')), QPushButton(tr('Apply'))
    apply.setObjectName('play')
    buttons.addWidget(reset)
    buttons.addWidget(apply)
    lay.addLayout(buttons)

    def current():
        return found[chosen.value]

    def values():
        return {a: int(round(steppers[a].value)) for a in respec.ATTRIBUTES}

    def points(*_a):
        remaining = sum(current()[2]['attributes'].values()) - sum(values().values())
        left.setText(tr('Points to place: {}').format(remaining) if remaining >= 0
                     else tr('{} points too many').format(-remaining))
        apply.setEnabled(remaining == 0)

    def load(*_a):
        for a in respec.ATTRIBUTES:
            steppers[a].set(current()[2]['attributes'][a])
        points()

    def save():
        folder, slot, who = current()
        new = values()
        try:
            respec.check(who['attributes'], new)
            # The saves from before in the backups (restorable there) when the backups cover this folder; else
            # respec keeps a copy beside them.
            made = saves.backup(user, game, reason='respec', detail=who.get('name', '')) \
                if saves.target_dir(user, game).resolve() == Path(folder).resolve() else None
            backup = respec.respec(folder, slot, new, copy=made is None)
        except (ValueError, OSError) as error:
            say(str(error), dialog)
            return
        who['attributes'] = new
        say(tr('Done. A copy of the saves from before is in {}.').format(made or backup.parent), dialog)
        dialog.accept()
    chosen.changed.connect(load)
    for stepper in steppers.values():
        stepper.changed.connect(points)
    reset.clicked.connect(load)
    apply.clicked.connect(save)
    load()
    dialog.exec()
