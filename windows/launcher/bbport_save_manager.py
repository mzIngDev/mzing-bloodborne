# SPDX-License-Identifier: GPL-2.0-or-later
"""The save manager without a window: which saves are shown, the ones of other versions found and imported, the
backups made, put back, copied and deleted; the same questions and the backup before every change (bbport_saves).

Both ports' launchers use it: Windows' (bbport_setup.SetupMixin) and the shared launcher's on Linux
(mzing_qt/linux_pc.py; the AppImage brings this file and what it imports). bind() gives it the launcher's
translation."""
from pathlib import Path

import bbport_character as character
import bbport_saves as saves

translate = None  # the launcher's _(), set by bind()


def bind(function):
    global translate
    translate = function


def _(*texts):
    return translate(*texts)


def saves_by_bbsc(save):
    """A copy Seamless co-op (BBSC) made in its bbsc/save-backups before it changed a character: its own
    characters, with its items in them."""
    return '/bbsc/save-backups/' in Path(save.folder).as_posix().lower()


class SaveManager:
    """What a launcher gives it: var(key, store), normal_user_dir(), plays_seamless(), game_running(), messagebox and
    filedialog (tkinter's calls), ui_calls.put, refresh_status(), refresh_saves(), and scan_saves(), bring_trophies()
    and to_recycle_bin() where the port's own differ."""

    SEAMLESS_SAVES = True  # Seamless co-op keeps characters of its own (a switch on the Saves page)

    def scan_saves(self, game, **options):
        """The saves of other versions on this PC (bbport_saves.scan)."""
        raise NotImplementedError

    def bring_trophies(self, save, user):
        """The achievements that come along with an imported save: how many are new here."""
        return 0

    def to_recycle_bin(self, path):
        return saves.to_recycle_bin(path)

    def save_user_dir(self):
        """The saves the next start plays: Seamless co-op's own while it is chosen (L.saves_user_dir)."""
        return self.normal_user_dir() / saves.COOP_SAVES if self.plays_seamless() else self.normal_user_dir()

    def save_target(self):
        return saves.target_dir(self.save_user_dir(), self.var('game_dir', 'app').get())

    def shows_seamless(self):
        """The Saves page shows Seamless co-op's characters: as its switch is set (both kinds stay reachable
        there), else as the next start plays."""
        view = getattr(self, 'saves_view', None)
        return view.get() == 'seamless' if view is not None else self.plays_seamless()

    def shown_user_dir(self):
        """The saves the Saves page shows and works on (backups, imports): its switch's kind."""
        return self.normal_user_dir() / saves.COOP_SAVES if self.shows_seamless() else self.normal_user_dir()

    def shown_target(self):
        return saves.target_dir(self.shown_user_dir(), self.var('game_dir', 'app').get())

    def find_saves(self, on_done, seamless=None):
        """Searches this PC for saves in a helper thread (it walks folders), then calls on_done(sets)
        in the Tk thread; one search at a time, its result kept for the next card. `seamless`: for Seamless
        co-op's characters (the Saves page's switch), else for what the next start plays."""
        import threading
        self.save_waiters = getattr(self, 'save_waiters', []) + [on_done]
        if getattr(self, 'save_searching', False):
            return
        self.save_searching = True
        seamless = self.plays_seamless() if seamless is None else seamless
        game = self.var('game_dir', 'app').get()
        user = self.normal_user_dir() / saves.COOP_SAVES if seamless else self.normal_user_dir()
        mine = saves.target_dir(user, game)
        # Seamless co-op is offered the normal characters to copy in (never the other way: BBSC changes the
        # items of the characters it plays).
        normal = saves.target_dir(self.normal_user_dir(), game) if seamless else None

        def work():
            try:
                found = self.scan_saves(game, exclude=[mine], seamless=seamless,
                                        extra=[(_('Your normal characters'), normal)] if normal else ())
            except Exception:  # a search must never take the launcher down
                found = []

            def done():
                self.save_searching, self.save_found, self.save_found_seamless = False, found, seamless
                waiters, self.save_waiters = self.save_waiters, []
                for waiter in waiters:
                    waiter(found)
            self.ui_calls.put(done)
        threading.Thread(target=work, daemon=True).start()

    def describe_save(self, save):
        count = len(save.slots)
        if not count:
            return _('no characters')
        names = ', '.join(save.names)
        text = _('1 character') if count == 1 else _('{} characters').format(count)
        return f'{text}: {names}' if names else text

    def choose_save_folder(self):
        """[SaveSet] in a folder the player picks (a backup, a PS4 export), or None."""
        chosen = self.filedialog.askdirectory(title=_('Choose the folder with the saves'),
                                              initialdir=str(Path.home()))
        if not chosen:
            return None
        found, encrypted = saves.find_in(chosen)
        found = [s for s in (saves.SaveSet(saves.label_for(f), f) for f in found)]
        usable = [s for s in found if s.complete]
        if not usable:
            text = (_('These are a PS4\'s own encrypted backups (sdimg_…); they cannot be used. Export the save with '
                      'Apollo Save Tool on the PS4 instead.') if encrypted and not found else
                    _('No complete Bloodborne save in {} or its subfolders: it needs userdata0010 and at least one '
                      'character (userdata0000 to userdata0009).').format(chosen))
            self.messagebox.showerror('Bloodborne', text)
            return None
        return sorted(usable, key=lambda s: -s.modified)

    def import_save(self, save, refresh, shown=False):
        """`shown`: into the kind the Saves page shows (its switch), else into what the next start plays."""
        if self.game_running():
            self.messagebox.showinfo('Bloodborne', _('Close the game first; it writes its saves while it runs.'))
            return
        user, here = (self.shown_user_dir(), self.shown_target()) if shown else (self.save_user_dir(),
                                                                                 self.save_target())
        if saves.from_seamless(save.folder) and user.name != saves.COOP_SAVES:
            # Checked where the saves are written, whichever card or chosen folder offered it (the setup guide
            # offered BBSC's copies for the normal saves, 2026-11-02).
            self.messagebox.showerror('Bloodborne', _("These are Seamless co-op's characters, with its own items in "
                                                      "them: they can only go into Seamless co-op's characters "
                                                      '(Saves page, Seamless co-op characters).'))
            return
        mine = saves.SaveSet('', here) if saves.is_save_folder(here) else None
        question = _('Import the saves from {} ({}, last played {})?').format(
            save.source, self.describe_save(save), save.when())
        if mine:
            question += '\n\n' + _('They replace this port\'s saves ({}). Those are packed into {} first, so '
                                   'nothing is lost.').format(self.describe_save(mine), user / 'save_backups')
        if not self.messagebox.askyesno('Bloodborne', question):
            return
        try:
            archive = saves.import_set(save, user, self.var('game_dir', 'app').get())
        except OSError as error:
            self.messagebox.showerror('Bloodborne', _('Could not import the saves: {}').format(error))
            return
        came = self.bring_trophies(save, user)
        done = _('Saves imported. Your characters are in the game\'s Load Game menu.')
        if came:
            done += '\n\n' + _('Your achievements from there came along: {} new here.').format(came)
        if archive:
            done += '\n\n' + _('Your previous saves: {}').format(archive)
        self.messagebox.showinfo('Bloodborne', done)
        self.save_found = None
        self.refresh_status()
        self.refresh_saves()
        refresh()

    def saves_mode_text(self):
        """Which characters the page shows, and which ones Play starts with (they can differ: the switch only
        looks; Online play chooses)."""
        if getattr(self, 'saves_view', None) is None:
            return ''
        shown, played = self.shows_seamless(), self.plays_seamless()
        if shown and played:
            return _('Play starts with these characters: Seamless co-op is chosen on Online play. Your normal '
                     'characters stay apart and untouched.')
        if shown:
            return _("These are Seamless co-op's own characters. Play starts with your normal ones: Seamless co-op "
                     'is not chosen on Online play.')
        if played:
            return _("These are your normal characters, untouched by Seamless co-op. Play starts with Seamless "
                     "co-op's characters: it is chosen on Online play.")
        return _('Play starts with these characters.')

    BACKUPS_SHOWN = 6

    def backup_title(self, item):
        """What a backup is: the player's name for it, else why it was made (and from what)."""
        if item.label:
            return item.label
        words = _(saves.REASONS[item.reason])
        return f'{words}: {item.detail}' if item.detail else words

    def backup_now(self):
        if self.game_running():
            self.messagebox.showinfo('Bloodborne', _('Close the game first; it writes its saves while it runs.'))
            return
        try:
            made = saves.backup(self.shown_user_dir(), self.var('game_dir', 'app').get(), reason='manual')
        except OSError as error:
            self.messagebox.showerror('Bloodborne', _('Could not back up the saves: {}').format(error))
            return
        if not made:
            self.messagebox.showinfo('Bloodborne', _('There is no save to back up yet.'))
            return
        if getattr(self, 'backups_state', None) is not None:
            self.backups_state['rename'] = made  # name it right away (or keep the name it has)
        self.refresh_saves()

    def restore_backup(self, item):
        if self.game_running():
            self.messagebox.showinfo('Bloodborne', _('Close the game first; it writes its saves while it runs.'))
            return
        here = self.shown_target()
        mine = saves.SaveSet('', here) if saves.is_save_folder(here) else None
        question = _('Put this backup back?') + '\n\n' + self.backup_title(item) + '\n' + '  ·  '.join(
            [saves.date_text(item.created), ', '.join(item.names) or _('no characters')])
        if len(item.names) > 1:
            question += '\n\n' + _('Every character in this backup goes back to this state.')
        if mine:
            question += '\n\n' + _('Your current saves ({}) are backed up first ("{}"), so nothing is lost.').format(
                self.describe_save(mine), _(saves.REASONS['restore']))
        if not self.messagebox.askyesno('Bloodborne', question):
            return
        try:
            saves.restore(item.path, self.shown_user_dir(), self.var('game_dir', 'app').get())
        except OSError as error:
            self.messagebox.showerror('Bloodborne', _('Could not put the backup back: {}').format(error))
            return
        self.messagebox.showinfo('Bloodborne', _('Backup put back. Your characters are in the game\'s Load Game menu.'))
        self.refresh_status()
        self.refresh_saves()

    def restore_character(self, item, slot, then, words):
        """One character back to its state in a backup; the other characters stay."""
        if self.game_running():
            self.messagebox.showinfo('Bloodborne', _('Close the game first; it writes its saves while it runs.'))
            return
        question = '\n'.join([
            _('Put {} back to this state?').format(then.name), '',
            saves.date_text(item.created) + '  ·  ' + self.backup_title(item),
            f'{words.word(character.LEVEL_TEXT)} {then.level}  ·  ' + _('Bosses') + f' {len(then.bosses)}/'
            f'{len(character.BOSSES)}', '',
            _('Only this character changes; your other characters stay as they are. Its current state is backed '
              'up first ("{}"), so nothing is lost.').format(_(saves.REASONS['restore']))])
        if not self.messagebox.askyesno('Bloodborne', question):
            return
        try:
            saves.restore_character(item.path, slot, self.shown_user_dir(), self.var('game_dir', 'app').get())
        except OSError as error:
            self.messagebox.showerror('Bloodborne', _('This character cannot be put back on its own ({}). Restore the '
                                                      'whole backup under Backups instead.').format(error))
            return
        self.messagebox.showinfo('Bloodborne', _('{} is back at this state.').format(then.name))
        self.refresh_status()
        self.refresh_saves()

    def add_backup_file(self):
        chosen = self.filedialog.askopenfilename(title=_('Choose a backup (zip)'), initialdir=str(Path.home()),
                                                 filetypes=[(_('Backups'), '*.zip')])
        if not chosen:
            return
        try:
            saves.add_backup_file(chosen, self.shown_user_dir())
        except OSError as error:
            self.messagebox.showerror('Bloodborne', _('This file is no Bloodborne save backup: {}').format(error))
            return
        self.refresh_saves()

    def copy_backup(self, item):
        target = self.filedialog.asksaveasfilename(title=_('Copy the backup to…'), initialfile=item.path.name,
                                                   defaultextension='.zip', filetypes=[(_('Backups'), '*.zip')])
        if not target:
            return
        import shutil
        try:
            shutil.copy2(item.path, target)
        except OSError as error:
            self.messagebox.showerror('Bloodborne', _('Could not copy the backup: {}').format(error))

    def delete_backup(self, item):
        if not self.messagebox.askyesno('Bloodborne', _('Delete this backup? It goes to the Recycle Bin.') + '\n\n' +
                                        self.backup_title(item) + '  ·  ' + saves.date_text(item.created)):
            return
        if not self.to_recycle_bin(item.path):
            self.messagebox.showerror('Bloodborne', _('Could not move the backup to the Recycle Bin.'))
        else:
            saves.drop_outside(item.path)  # its copy outside the port folder (R86) goes with it
        self.refresh_saves()
