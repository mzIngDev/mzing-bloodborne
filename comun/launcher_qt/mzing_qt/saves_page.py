# SPDX-License-Identifier: GPL-2.0-or-later
"""The Saves page of both ports: the characters (and what they were in each backup), the saves found from other
versions with Import, and the backups with Restore, Rename, Copy to, Show in folder and Delete. What each does is
bbport_save_manager's (on windows_setup's or linux_pc's stand-in) and bbport_saves': the same questions, backups
first, nothing lost."""
import types

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QInputDialog, QMenu, QPushButton, QToolButton, QVBoxLayout, QWidget

from .i18n import tr
from .widgets import Combo, Group, Row

import bbport_character as character  # noqa: E402 (Windows: the port's folder; Linux: linux_pc finds it)
import bbport_save_manager as manager
import bbport_saves as saves


def _(*texts):
    """The port's texts in the launcher's language; the shared launcher's own (i18n_es) where the port has none."""
    text = manager._(*texts)
    return tr(texts[0]) if text == texts[0] else text


def pill(text, action, accent=False):
    button = QPushButton(text)
    button.setObjectName('play' if accent else 'pill')
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(lambda _c=False: action())
    return button


def buttons_row(*buttons):
    holder = QWidget()
    lay = QHBoxLayout(holder)
    lay.setContentsMargins(0, 0, 0, 0)
    for button in buttons:
        lay.addWidget(button)
    return holder


class Section:
    """A group whose rows are drawn anew by draw(add)."""

    def __init__(self, title, description=''):
        self.group = Group(title, description)

    def fill(self, rows):
        lay = self.group.rows
        while lay.count():
            item = lay.takeAt(0)
            if item.widget():
                item.widget().hide()  # a new row is drawn before the old one is gone
                item.widget().deleteLater()
        self.group.card.hide()
        for row in rows:
            self.group.add(row)


class SavesPage:
    def __init__(self, pc, parts=('characters', 'other', 'backups'), on_found=None):
        """`parts`: the groups shown (the setup guide: only the saves of other versions); on_found(saves) after
        each search."""
        self.pc, self.parts, self.on_found = pc, parts, on_found
        self.view = 'seamless' if pc.plays_seamless() else 'normal'
        pc.saves_view = types.SimpleNamespace(get=lambda: self.view)
        self.opened = {}  # slot: its earlier states shown
        self.found = None  # the saves found from other versions (None: searching)
        self.searched_for = None
        self.show_all_backups = False
        self.body = QWidget()
        self.body.setObjectName('scrollBody')
        lay = QVBoxLayout(self.body)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(30)
        self.characters = Section('Your characters')
        self.other = Section('From other versions')
        self.backups = Section('Backups')
        for name in parts:
            lay.addWidget(getattr(self, name).group)
        lay.addStretch(1)
        pc.saves_views.append(self.draw)

    def shown(self):
        """The page was opened: drawn, and the search for other versions' saves started (it walks folders)."""
        self.draw()
        if self.searched_for != self.view:
            self.search()

    # ---- drawing -------------------------------------------------------------------------------
    def draw(self):
        self.body.objectName()  # RuntimeError once the page is gone: refresh_saves drops this view
        for name in self.parts:
            getattr(self, 'draw_' + name)()

    def draw_characters(self):
        pc = self.pc
        rows = []
        if pc.SEAMLESS_SAVES:
            view = Combo([('normal', _('Your normal characters')), ('seamless', _("Seamless co-op's characters"))],
                         self.view)
            view.changed.connect(self.switch_view)
            rows.append(Row(_('Characters'), pc.saves_mode_text(), view))
        here = pc.shown_target()
        mine = saves.SaveSet('', here) if saves.is_save_folder(here) else None
        if not mine or not mine.slots:
            rows.append(Row(_('No characters yet. The game makes them, or bring yours from another version (below).')))
        else:
            words = pc.game_names()
            items = [b for b in saves.backups(pc.shown_user_dir()) if b.ok]
            for slot in mine.slots:
                rows += self.character_rows(here / slot, words, items)
            rows.append(Row('', _('In the game, {} loads the character you played last; {} on the title screen lists '
                                  'all of them.').format(words.word(character.CONTINUE_TEXT),
                                                         words.word(character.LOAD_GAME_TEXT))))
        actions = [pill(_('Open the folder'), lambda: pc.open_path(here if here.is_dir() else pc.shown_user_dir()))]
        if mine and mine.slots:
            actions.insert(0, pill(_('Back up now'), pc.backup_now))
        rows.append(Row('', '', buttons_row(*actions)))
        self.characters.fill(rows)

    def character_rows(self, path, words, items):
        """One character (name, level, play time, attributes, weapons, bosses ...) and its earlier states."""
        import datetime
        pc = self.pc
        info = character.read_file(path)
        name = info.name if info else saves.character_name(path)
        try:
            when = saves.date_text(datetime.datetime.fromtimestamp(path.stat().st_mtime))
        except OSError:
            when = '?'
        facts = [_('Slot {}').format(int(path.name[-4:]) + 1), _('saved {}').format(when)]
        title = name or _('A character without a readable name')
        if not info:
            return [Row(title, '  ·  '.join(facts) + '\n' + _('Its level, weapons and bosses cannot be read from '
                                                                   'this save.'))]
        title += f'   ·   {words.word(character.LEVEL_TEXT)} {info.level}'
        facts.insert(1, f'{words.word(character.PLAY_TIME_TEXT)} {info.played // 3600}:{info.played % 3600 // 60:02d}')
        more = [f'{words.word(character.ECHOES_TEXT)} {info.echoes}', f'{words.word(character.INSIGHT_TEXT)} '
                f'{info.insight}', _('Deaths') + f' {info.deaths}'] + ([f'NG+{info.journey}'] if info.journey else [])
        lines = ['  ·  '.join(facts),
                 '  ·  '.join(f'{words.attribute(key)} {value}' for key, value in info.attributes.items()),
                 *self.facts(info, words), '  ·  '.join(more)]
        rows = [Row(title, '\n'.join(lines))]
        slot = path.name
        states = [(item, then) for item in items
                  for then in [saves.backup_characters(item).get(slot)] if then and then.name == info.name]
        if states:
            shown = self.opened.get(slot)
            toggle = pill((_('Hide the earlier states') if shown else
                           _('Earlier states in your backups ({})').format(len(states))),
                          lambda: (self.opened.update({slot: not shown}), self.draw_characters()))
            rows.append(Row('', '', toggle))
            for item, then in states if shown else []:
                level = words.word(character.LEVEL_TEXT)
                values = '  ·  '.join([f'{level} {then.level}'] + [f'{words.attribute(k)} {v}'
                                                                    for k, v in then.attributes.items()])
                same = '  ·  ' + _('same as now') if then.summary() == info.summary() else ''
                rows.append(Row(saves.date_text(item.created) + '  ·  ' + pc.backup_title(item) + same,
                                '\n'.join([values, *self.facts(then, words)]),
                                pill(_('Restore'), lambda i=item, t=then: pc.restore_character(i, slot, t, words))))
        return rows

    @staticmethod
    def facts(info, words):
        weapons = [w for w in map(words.weapon, info.weapons) if w]
        bosses = [b for b in map(words.boss, info.bosses) if b]
        return [_('Weapons') + ': ' + ('  ·  '.join(weapons) or '–'),
                _('Bosses') + f' {len(info.bosses)}/{len(character.BOSSES)}: ' +
                ('  ·  '.join(bosses) or _('None beaten yet'))]

    def draw_other(self):
        pc = self.pc
        seamless = self.view == 'seamless'
        title = self.other.group.layout().itemAt(0).widget()
        title.setText(_('Bring characters into Seamless co-op') if seamless else _('From other versions'))
        rows = [Row('', _("Copies a save into Seamless co-op's characters: your normal characters, a copy Seamless "
                          "co-op made, or another version. Seamless co-op's characters are backed up first; the "
                          'copied save stays as it is.') if seamless else
                    _("Characters from shadPS4, Awaken's port or a PS4 export: found on this PC and copied into this "
                      "port's saves folder. Your current saves are backed up first."))]
        if self.found is None:
            rows.append(Row(_("Searching this PC for saves of shadPS4 and Awaken's port…")))
        elif not self.found:
            rows.append(Row('', _("No saves from shadPS4 or Awaken's port found on this PC. If yours are somewhere "
                                  'else (a backup, a PS4 export), choose their folder.')))
        normal = _('Your normal characters')
        for save in self.found or []:
            if not seamless and manager.saves_by_bbsc(save):
                continue  # Seamless co-op's copies (its items) never go into the normal saves
            copy_in = seamless and save.source == normal
            source = _('Safety copy by Seamless co-op') if manager.saves_by_bbsc(save) else save.source
            rows.append(Row(source, pc.describe_save(save) + '  ·  ' + _('last played {}').format(save.when()) +
                            '\n' + str(save.folder),
                            pill(_('Copy into Seamless co-op') if copy_in else _('Import'),
                                 lambda s=save: pc.import_save(s, self.search, shown=True), accent=copy_in)))
        rows.append(Row('', '', buttons_row(pill(_('Search again'), self.search),
                                            pill(_('Choose a folder…'), self.choose))))
        self.other.fill(rows)

    def draw_backups(self):
        pc = self.pc
        items = [b for b in saves.backups(pc.shown_user_dir()) if b.ok]
        rows = [] if items else [Row(_('No backups yet.'))]
        level = pc.game_names().word(character.LEVEL_TEXT)
        for item in items if self.show_all_backups else items[:pc.BACKUPS_SHOWN]:
            size = item.size / 1024
            size = f'{size / 1024:.1f} MB' if size >= 1024 else f'{max(1, round(size))} KB'
            found = saves.backup_characters(item).values()
            who = ', '.join(f'{c.name} ({level} {c.level})' for c in found) if found else ', '.join(item.names)
            more = QToolButton()
            more.setText('…')
            more.setObjectName('round')
            more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            menu = QMenu(more)
            for text, action in ((_('Rename'), lambda i=item: self.rename(i)),
                                 (_('Copy to…'), lambda i=item: pc.copy_backup(i)),
                                 (_('Show in folder'), lambda i=item: pc.show_backup(i)),
                                 (_('Delete'), lambda i=item: pc.delete_backup(i))):
                menu.addAction(text, action)
            more.setMenu(menu)
            rows.append(Row(pc.backup_title(item), '  ·  '.join([saves.date_text(item.created),
                                                                  who or _('no characters'), size]),
                            buttons_row(pill(_('Restore'), lambda i=item: pc.restore_backup(i)), more)))
        if len(items) > pc.BACKUPS_SHOWN:
            rows.append(Row('', '', pill(_('Show fewer') if self.show_all_backups else
                                         _('Show all ({})').format(len(items)), self.toggle_backups)))
        folder = saves.backup_dir(pc.shown_user_dir())
        rows.append(Row('', '', buttons_row(pill(_('Back up now'), pc.backup_now),
                                            pill(_('Add a backup file…'), pc.add_backup_file),
                                            pill(_('Open the folder'),
                                                 lambda: pc.open_path(folder) if folder.is_dir() else None))))
        self.backups.fill(rows)

    # ---- actions -------------------------------------------------------------------------------
    def switch_view(self, view):
        self.view = view
        self.draw()
        self.search()

    def search(self):
        self.found, self.searched_for = None, self.view
        self.draw_other()

        def show(found):
            self.found = found
            try:
                self.draw_other()
                if self.on_found:
                    self.on_found(found)
            except RuntimeError:
                pass  # the page is gone
        self.pc.find_saves(show, self.view == 'seamless')

    def choose(self):
        chosen = self.pc.choose_save_folder()
        if chosen:
            self.found = chosen
            self.draw_other()

    def toggle_backups(self):
        self.show_all_backups = not self.show_all_backups
        self.draw_backups()

    def rename(self, item):
        name, ok = QInputDialog.getText(self.body, _('Rename'), _('A name for this backup.'),
                                        text=item.label or self.pc.backup_title(item))
        if ok and name.strip() and name.strip() != (item.label or self.pc.backup_title(item)):
            try:
                saves.rename_backup(item.path, name.strip())
            except OSError as error:
                self.pc.messagebox.showerror('Bloodborne', _('Could not rename the backup: {}').format(error))
        self.draw_backups()
