# SPDX-License-Identifier: GPL-2.0-or-later
"""The settings for this PC, without a window: the rating of bbport_hardware, the settings it recommends for the
player's goal, what differs from them, Apply and Undo, and the automatic adjustment to new hardware.

Both ports' launchers use it: Windows' (bbport_setup.SetupMixin) and the shared launcher's on Linux
(mzing_qt/linux_pc.py; the AppImage brings this file and bbport_hardware). bind() gives it the launcher's
translation."""
import bbport_hardware as hardware

translate = None  # the launcher's _(), set by bind()


def bind(function):
    global translate
    translate = function


def _(*texts):
    return translate(*texts)


def gpu_unknown(name):
    """The line above the card picker when the rating has no card: one Vulkan named that the list lacks, or none
    named at all (it then said "Your graphics card (?) is not in the list")."""
    if name:
        return _('Your graphics card ({}) is not in the list of the hardware check. Pick it or the closest '
                 'model:').format(name)
    return _('Your graphics card was not detected. Pick it or the closest model:')


def same_setting(a, b):
    """A setting's value against another (b) the way the launcher shows them: numbers to two
    decimals, flags on or off, the rest as text."""
    if isinstance(b, float):
        try:
            return abs(float(a) - b) < 0.005
        except (TypeError, ValueError):
            return False
    return bool(a) == b if isinstance(b, bool) else str(a) == str(b)


class ProfileMixin:
    """What a launcher gives it: var(key, store), tk.TclError, app, setting_names(), display_size(),
    refresh_status(), tell(text) and, where the port's settings are not profile()'s own, port_entries()."""

    APP_KEYS = ('fps_mode', 'frame_cap')  # kept in settings.json; the others are bbport.ini's

    def port_entries(self, entries):
        """profile()'s entries as this port has them."""
        return entries

    def expected(self):
        """('Expected: 60–120 FPS at 2560 × 1440' for the chosen output, the level); None before the rating."""
        if not self.rating:
            return None
        output = self.output_now()
        level = self.rating.levels[hardware.resolution_class(output)]
        return _('Expected: {} at {}').format(_(hardware.LEVELS[level]), output.replace('x', ' × ')), level

    def output_now(self):
        return self.var('output_res', 'ini').get()

    GOAL_TEXTS = {'smooth': ('Smooth', 'As many frames as the game allows, up to 120 FPS; the picture made for your PC.'),
                  'balanced': ('Balanced', 'A steady 60 FPS with the best picture your graphics card has room for.'),
                  'quiet': ('Quiet', '60 FPS and a little less detail: the graphics card works less, stays cooler '
                                     'and quieter (laptops).')}

    def init_hardware(self):
        self.gpu_line, self.cpu, self.ram, self.rating, self.guide = '', None, 0, None, None
        self.cpu_instructions = None  # hardware.instructions(), with the processor (detect_gpu)
        self.hw_ready = False
        self.rating_views = []  # callables redrawing what shows the rating

    def hardware_ready(self):
        """Tk thread: the detection finished (detect_gpu)."""
        self.hw_ready = True
        self.update_rating(force=True)
        self.auto_settings()

    def detected_gpu(self):
        """(table entry or None, chosen by hand, the Vulkan name). A card chosen by hand counts
        only for the maker of the card Vulkan reports (another model, the right memory size): a
        GeForce chosen on a Radeon PC (a stray click, a wheel turn over the list in 1.9.2's
        redesign) would recommend DLSS where it cannot run, so it is dropped."""
        name, _integrated, vram = hardware.parse_gpu_line(self.gpu_line) if self.gpu_line else ('', False, 0)
        found = hardware.match_gpu(name, vram) if name else None
        chosen = hardware.GPU_BY_ID.get(self.var('gpu_override', 'app').get())
        maker = hardware.vendor_of(name)
        if chosen and maker and chosen.vendor != maker:
            self.var('gpu_override', 'app').set('')
            chosen = None
        if chosen:
            return chosen, True, name
        return found, False, name

    def update_rating(self, force=False):
        """Rates the PC again and redraws what shows it, when anything it depends on changed."""
        key = (self.hw_ready, self.gpu_line, self.var('gpu_override', 'app').get(),
               self.cpu and self.cpu.name, self.ram)
        if not force and key == getattr(self, 'rating_key', None):
            return
        self.rating_key = key
        gpu = self.detected_gpu()[0]
        self.rating = hardware.assess(gpu, self.cpu, self.ram, tr=_) if gpu and self.cpu else None
        for view in list(self.rating_views):
            try:
                view()
            except self.tk.TclError:
                self.rating_views.remove(view)  # its widgets are gone

    def apply_settings(self, settings):
        for (store, key), value in settings.items():
            self.var(key, store).set(value)
        self.refresh_status()

    def current_settings(self):
        """{key: value} of what the profile covers, as set now."""
        out = {}
        for key in self.setting_names():
            store = 'app' if key in self.APP_KEYS else 'ini'
            try:
                out[key] = self.var(key, store).get()
            except self.tk.TclError:
                out[key] = None
        return out

    def recommended(self, res=None):
        """(resolution class, output, [(store, key, value, why)]) for this PC, or None before the rating.

        Sharpening the player switched on again by hand stays (FSR 4's entry for it is left out)."""
        if not self.rating:
            return None
        available = hardware.outputs(*self.display_size())
        res = res if res in available else hardware.recommended_class(self.rating, available)
        output = available.get(res, '1920x1080')
        entries = hardware.profile(self.rating, res, output, self.current_settings(),
                                   self.var('goal', 'app').get())
        entries = self.port_entries(entries)
        if self.set_by_hand('sharpen'):
            entries = [entry for entry in entries if entry[1] != 'sharpen']
        return res, output, entries

    def differences(self):
        """[(key, current, recommended, why)] where the settings differ from the recommendation."""
        chosen = self.recommended()
        if not chosen:
            return []
        now = self.current_settings()
        return [(key, now.get(key), value, why) for _store, key, value, why in chosen[2]
                if not same_setting(now.get(key), value)]

    def apply_profile(self, entries, remember_undo=True):
        if remember_undo:
            now = self.current_settings()
            self.app['auto_undo'] = {key: now.get(key) for _s, key, _v, _w in entries}
        before = self.app.get('auto_applied') or {}
        self.apply_settings({(store, key): value for store, key, value, _why in entries})
        # The settings as the profile left them: one that differs at a later start was changed by
        # hand (here or in the game's menu, which writes bbport.ini), and automatic settings keep it.
        # One of the player's own the profile left alone (sharpening switched on again with FSR 4,
        # left out by recommended) keeps its earlier record: else the next goal took it for automatic.
        applied, touched = self.current_settings(), {key for _store, key, _value, _why in entries}
        for key, value in before.items():
            if key in applied and key not in touched and not same_setting(applied[key], value):
                applied[key] = value
        self.app['auto_applied'] = applied
        self.remember_hardware(hardware.signature(self.gpu_line, self.cpu, self.ram))
        # The card the upscaler was chosen for (set_by_hand): one the player's own upscaler stayed through (a goal
        # on a laptop's processor graphics) keeps the card it was chosen on.
        if 'upscaler' in touched or not self.app.get('auto_applied_hw'):
            self.app['auto_applied_hw'] = self.app.get('auto_hw', '')
        for view in list(self.rating_views):
            try:
                view()
            except self.tk.TclError:
                self.rating_views.remove(view)

    def undo_profile(self):
        undo = self.app.get('auto_undo') or {}
        for key, value in undo.items():
            store = 'app' if key in self.APP_KEYS else 'ini'
            if value is not None:
                self.var(key, store).set(value)
        self.app['auto_undo'] = {}
        self.app['auto_applied'] = {}  # the player's own settings again, not a profile's
        self.refresh_status()
        for view in list(self.rating_views):
            try:
                view()
            except self.tk.TclError:
                self.rating_views.remove(view)

    def remember_hardware(self, signature):
        """The hardware the graphics settings are for now (auto_hw), its graphics card added to those
        this PC has shown (auto_gpus): a laptop or a PC with two cards can show either one at a
        start, and a card seen before is no new hardware (hardware.new_hardware)."""
        if not signature:
            return  # not detected this time: the hardware remembered before stays
        self.app['auto_hw'] = signature
        card = signature.split('|')[0]
        cards = [c for c in self.app.get('auto_gpus') or [] if c != card]
        self.app['auto_gpus'] = (cards + [card])[-6:]

    def own_changes(self, entries):
        """The keys of a profile's entries that the player changed since a profile was last applied (in
        the launcher or in the game's menu). All of them when nothing says what was applied: a profile
        of an earlier version, one taken back with Undo, or none yet."""
        applied, now = self.app.get('auto_applied') or {}, self.current_settings()
        return [key for _store, key, _value, _why in entries
                if key not in applied or not same_setting(now.get(key), applied[key])]

    def set_by_hand(self, key, this_card=False):
        """Whether the player changed a setting (in the launcher or in the game's menu) since a profile was last
        applied; not when nothing says what was applied. With this_card only a change made for the graphics card
        of now: a profile applied for another card (an AMD iGPU before the GeForce's driver was installed) makes
        an upscaler chosen then no choice for this one, where DLSS may run."""
        applied = self.app.get('auto_applied') or {}
        if key not in applied:
            return False
        if this_card and not self.applied_for_this_card():
            return False
        return not same_setting(self.current_settings().get(key), applied[key])

    def applied_for_this_card(self):
        """Whether the automatic settings were last applied for the graphics card detected now. That one, not the
        hardware remembered (auto_hw): with "Adjust them automatically" off a new card is never remembered. An
        integrated card detected now is no other card (a laptop's discrete one asleep, as for new_hardware); one
        not detected this time and an earlier version's record (no auto_applied_hw) say nothing either way."""
        made_for = hardware.signature_parts(self.app.get('auto_applied_hw', ''))
        detected = hardware.signature(self.gpu_line, self.cpu, self.ram)
        now = hardware.signature_parts(detected or self.app.get('auto_hw', ''))
        if not made_for or not now or (detected and hardware.parse_gpu_line(self.gpu_line)[1]):
            return True
        return hardware.same_card(made_for[:2], now[:2])

    def goal_entries(self, entries):
        """A profile as a goal applies it. The goal is about frame rate and detail: an upscaler the player chose by
        hand for this card since the last automatic choice stays, and sharpening goes off only with an FSR 4
        upscaler. A new card's upscaler follows its recommendation (R84: DLSS on a GeForce RTX)."""
        if not self.set_by_hand('upscaler', this_card=True):
            return entries
        kept = self.var('upscaler', 'ini').get()
        return [entry for entry in entries if entry[1] not in ('upscaler', 'fsr411_backend')
                and not (entry[1] == 'sharpen' and kept not in hardware.FSR4_FAMILY)]

    def drop_automatic_highest_lod(self):
        """R89: up to 1.9.7 the automatic settings chose model detail "Highest" (-2) on strong PCs, which
        breaks some armor and capes. Where the launcher set it and the player kept it, "As in the game"
        (0) instead; a -2 the player chose by hand stays."""
        applied = self.app.get('auto_applied') or {}
        if applied.get('model_lod') != '-2' or self.var('model_lod', 'ini').get() != '-2':
            return
        self.apply_settings({('ini', 'model_lod'): '0'})
        self.app['auto_applied'] = {**applied, 'model_lod': '0'}

    def auto_settings(self):
        """At start, once the PC is rated: new hardware with automatic settings on → the settings for
        it, with an Undo on Picture & performance. The first time (an installation set up before this
        existed, or the guide skipped) only remembers the hardware.

        Only real new hardware counts (hardware.new_hardware): 1.9.3 and 1.9.4 also counted the
        display and whichever card a laptop showed, and set the player's settings back at every start
        where those differed. And never over the player's own settings: when one of the profile's
        settings was changed by hand since it was applied, all of them stay; the status line says so
        once, and the Play page shows what differs from the settings for the new hardware, with Apply
        on Picture & performance. A new bbport.ini (a new folder) always gets them: its values are only
        the defaults, FSR 4 and every effect, which freeze Intel graphics and slow small cards down."""
        if not self.rating or not self.var('setup_done', 'app').get():
            return
        self.drop_automatic_highest_lod()
        new_ini, self.ini_new = getattr(self, 'ini_new', False), False
        if new_ini:
            chosen = self.recommended()
            if chosen:
                self.apply_profile(chosen[2])  # remembers the hardware as well
                self.auto_note = _('New installation: the graphics settings were made for this PC.')
                self.tell(self.auto_note)
            return
        now = hardware.signature(self.gpu_line, self.cpu, self.ram)
        if not now:
            return  # the card or the processor was not detected this time: nothing to compare
        before = hardware.stored_signature(self.app.get('auto_hw', ''))
        if not before:
            self.remember_hardware(now)
            return
        self.remember_hardware(before)  # 1.9.3's and 1.9.4's had the display: written without it
        integrated = hardware.parse_gpu_line(self.gpu_line)[1]
        if not hardware.new_hardware(before, now, self.app['auto_gpus'], integrated):
            return
        if not self.var('auto_graphics', 'app').get():
            return
        chosen = self.recommended()
        if not chosen:
            return
        if self.own_changes(chosen[2]):
            self.remember_hardware(now)  # said once; what differs stays on the Play page
            self.tell(_('New hardware detected. Your own graphics settings were kept; the '
                                         'ones for it are on Picture & performance.',
                                         'Обнаружено новое оборудование. Ваши собственные настройки графики '
                                         'сохранены; подходящие для него — на странице «Изображение и FPS».'))
            return
        self.apply_profile(chosen[2])
        self.auto_note = _('New hardware detected: the graphics settings were adjusted to it.')
        self.tell(self.auto_note)

    def gpu_choices(self):
        """(id, label) of every card in the list, the detected one first."""
        return [('', _('Detected automatically'))] + [(g.id, g.label) for g in hardware.GPU_LIST]

    def goal_name(self, goal):
        """A goal's button text. Its key has ' (goal)' after the English, because "Balanced" alone
        also names an FSR/DLSS preset, which is not translated."""
        english = self.GOAL_TEXTS.get(goal, self.GOAL_TEXTS['smooth'])[0]
        text = _(f'{english} (goal)')
        return english if text == f'{english} (goal)' else text

    def set_goal(self, goal):
        """The player chose a goal: the settings for this PC and that goal, at once (Undo on
        Picture & performance); an upscaler chosen by hand for this card stays (goal_entries)."""
        self.var('goal', 'app').set(goal)
        chosen = self.recommended()
        if chosen:
            self.apply_profile(self.goal_entries(chosen[2]))
        self.show_goal()
        self.refresh_status()
