# SPDX-License-Identifier: GPL-2.0-or-later
"""The Windows port's controls in the shared launcher, as the Tk launcher's Controls page has them:
what the player plays with, the Dark Souls III layout, mouse look, the keyboard and mouse bindings
(three slots an action, combinations with Shift, Ctrl and Alt) and the controller's buttons. All of
it lives in input.ini and is written at once with bbport_input_config's own functions."""
import time

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QDialog, QGridLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget)

import bbport_gamepad  # the Windows port's modules: on the path once the backend has loaded it
import bbport_input_config as ic
import bbport_textfile as textfile

from .i18n import tr
from .widgets import Alert, Combo, Row, Stepper, Switch

# Qt's keys -> input.ini's names (layout-dependent, as the Tk launcher's keysyms are). Keypad keys
# carry Qt's KeypadModifier; Shift, Ctrl, Alt and the Windows key are told left from right by their scan code.
_K = Qt.Key
QT_KEYS = {
    **{getattr(_K, f'Key_{c}'): c.lower() for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'},
    **{getattr(_K, f'Key_{d}'): str(d) for d in range(10)},
    **{getattr(_K, f'Key_F{n}'): f'f{n}' for n in range(1, 13)},
    _K.Key_Escape: 'escape', _K.Key_Backspace: 'backspace', _K.Key_Delete: 'delete', _K.Key_Insert: 'insert',
    _K.Key_Home: 'home', _K.Key_End: 'end', _K.Key_PageUp: 'pgup', _K.Key_PageDown: 'pgdown',
    _K.Key_Tab: 'tab', _K.Key_Backtab: 'tab', _K.Key_CapsLock: 'capslock', _K.Key_Return: 'enter',
    _K.Key_Enter: 'kpenter', _K.Key_Space: 'space', _K.Key_Up: 'up', _K.Key_Down: 'down', _K.Key_Left: 'left',
    _K.Key_Right: 'right', _K.Key_QuoteLeft: 'grave', _K.Key_Minus: 'minus', _K.Key_Equal: 'equals',
    _K.Key_BracketLeft: 'lbracket', _K.Key_BracketRight: 'rbracket', _K.Key_Backslash: 'backslash',
    _K.Key_Semicolon: 'semicolon', _K.Key_Apostrophe: 'apostrophe', _K.Key_Comma: 'comma',
    _K.Key_Period: 'period', _K.Key_Slash: 'slash', _K.Key_Print: 'printscreen', _K.Key_ScrollLock: 'scrolllock',
    _K.Key_Pause: 'pausebreak',
    # with Shift held, the shifted character's key (a US layout), as TK_SHIFTED_KEYSYM_TO_NAME
    _K.Key_Exclam: '1', _K.Key_At: '2', _K.Key_NumberSign: '3', _K.Key_Dollar: '4', _K.Key_Percent: '5',
    _K.Key_AsciiCircum: '6', _K.Key_Ampersand: '7', _K.Key_Asterisk: '8', _K.Key_ParenLeft: '9',
    _K.Key_ParenRight: '0', _K.Key_Underscore: 'minus', _K.Key_Plus: 'equals', _K.Key_BraceLeft: 'lbracket',
    _K.Key_BraceRight: 'rbracket', _K.Key_Bar: 'backslash', _K.Key_Colon: 'semicolon', _K.Key_QuoteDbl: 'apostrophe',
    _K.Key_Less: 'comma', _K.Key_Greater: 'period', _K.Key_Question: 'slash', _K.Key_AsciiTilde: 'grave',
}
QT_KEYPAD = {**{getattr(_K, f'Key_{d}'): f'kp{d}' for d in range(10)},
             _K.Key_Period: 'kpperiod', _K.Key_Comma: 'kpcomma', _K.Key_Slash: 'kpslash',
             _K.Key_Asterisk: 'kpasterisk', _K.Key_Minus: 'kpminus', _K.Key_Plus: 'kpplus',
             _K.Key_Equal: 'kpequals', _K.Key_Enter: 'kpenter'}
QT_MOUSE = {Qt.MouseButton.LeftButton: 'leftbutton', Qt.MouseButton.MiddleButton: 'middlebutton',
            Qt.MouseButton.RightButton: 'rightbutton', Qt.MouseButton.BackButton: 'sidebuttonback',
            Qt.MouseButton.ForwardButton: 'sidebuttonforward'}


def key_name(event):
    """A QKeyEvent's input.ini name, or None (a dead key, a media key...). Right-hand modifiers have
    Windows' extended scan code (0x100 set; right Shift is 0x36)."""
    key, scan = event.key(), event.nativeScanCode()
    if key == _K.Key_Shift:
        return 'rshift' if scan & 0xff == 0x36 else 'lshift'
    if key == _K.Key_Control:
        return 'rctrl' if scan & 0x100 else 'lctrl'
    if key == _K.Key_AltGr:
        return 'ralt'
    if key == _K.Key_Alt:
        return 'ralt' if scan & 0x100 else 'lalt'
    if key == _K.Key_Meta:
        return 'rwin' if scan & 0xff == 0x5c else 'lwin'
    if event.modifiers() & Qt.KeyboardModifier.KeypadModifier and key in QT_KEYPAD:
        return QT_KEYPAD[key]
    return QT_KEYS.get(key)


def wheel_name(event):
    """A wheel step's name. Qt turns a tilt to the right into a negative x (WM_MOUSEHWHEEL's sign flipped)."""
    delta = event.angleDelta()
    if delta.y():
        return 'mousewheelup' if delta.y() > 0 else 'mousewheeldown'
    if delta.x():
        return 'mousewheelleft' if delta.x() > 0 else 'mousewheelright'
    return None


class InputIni:
    """input.ini as the Tk launcher reads it: the bindings, its lines, the reserved keys and the mouse settings."""

    def __init__(self, port):
        self.port = port
        self.path = ic.input_ini_path(port.ini_path())
        self.reload()

    def reload(self):
        self.bindings, self.lines, self.toggle_key, self.reload_key, self.mouse = ic.load_input_ini(self.path)
        self.controller = ic.load_controller_bindings(self.lines)

    def slots(self, output):
        values = list(self.bindings.get(output) or [])
        return values + [None] * (ic.SLOTS - len(values))

    def set_slot(self, output, slot, value):
        values = self.slots(output)
        values[slot] = value
        ic.save_input_ini(self.path, {output: [v for v in values if v]}, self.lines)
        self.reload()

    def set_controller(self, output, name):
        ic.save_controller_bindings(self.path, {output: name}, self.lines)
        self.reload()

    def set_mouse(self, key, value):
        settings = dict(self.mouse, **{key: value})
        ic.save_mouse_settings(self.path, settings, self.lines)
        self.reload()

    def write_layout(self):
        """The Dark Souls III layout over the keyboard and mouse bindings (the controller keeps its own)."""
        textfile.write(self.path, '\n'.join(ic.apply_layout(self.lines)) + '\n')
        self.reload()


def shown(part):
    """An input as a slot shows it: its display name, translated ('Delete' is the key's own word)."""
    name = ic.display_name(part)
    return name if name == 'Delete' else tr(name)


class Capture(QDialog):
    """Waits for a key, a mouse button or a wheel step (Esc cancels). Shift, Ctrl and Alt held first make a
    combination; released alone they are the binding. `keys_only`: a stick direction takes keys only."""

    def __init__(self, parent, title, keys_only, max_combo):
        super().__init__(parent)
        self.setObjectName('alert')
        self.setWindowTitle(title)
        self.keys_only, self.max_combo = keys_only, max_combo
        self.modifiers, self.parts, self.problem = [], None, None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        self.label = QLabel(tr('Press…'))
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.label)
        note = QLabel(tr('Esc cancels.') if keys_only else tr('Press a key, click a mouse button or turn the wheel; '
                                                              'Esc cancels.'))
        note.setObjectName('rowSub')
        lay.addWidget(note)
        self.setMinimumSize(380, 140)
        self.armed = False
        QTimer.singleShot(250, lambda: setattr(self, 'armed', True))  # not the click that opened it

    def take(self, name):
        parts = (self.modifiers + [name])[-self.max_combo:] if name not in self.modifiers else list(self.modifiers)
        self.parts = parts
        self.accept()

    def event(self, event):
        if event.type() == QEvent.Type.ShortcutOverride:  # Tab, Alt... reach keyPressEvent
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if event.isAutoRepeat():
            return
        if event.key() == _K.Key_Escape:
            self.reject()
            return
        name = key_name(event)
        if name is None:
            self.label.setText(tr('That key has no bbport name; pick another one.'))
            return
        if name in ic.MODIFIER_NAMES:
            if name not in self.modifiers and len(self.modifiers) < self.max_combo - 1:
                self.modifiers.append(name)
                self.label.setText(' + '.join(shown(m) for m in self.modifiers) + ' + …')
            return  # another input makes a combination; a release binds it alone
        self.take(name)

    def keyReleaseEvent(self, event):
        if not event.isAutoRepeat() and self.modifiers and key_name(event) in self.modifiers:
            self.take(self.modifiers[-1])

    def mouse_input(self, name):
        if not self.armed or name is None:
            return
        if self.keys_only:
            self.label.setText(tr('A stick direction can only be bound to a key, not a mouse button.'))
            return
        self.take(name)

    def mousePressEvent(self, event):
        self.mouse_input(QT_MOUSE.get(event.button()))

    def wheelEvent(self, event):
        self.mouse_input(wheel_name(event))


class WindowsInput:
    """The rows of options.py's Windows controls (WindowsTools.ROWS)."""
    def __init__(self, tools):
        self.tools, self.window, self.backend, self.port = tools, tools.window, tools.backend, tools.port
        self.ini = InputIni(self.port)
        self.mouse_widgets = {}
        if self.backend.app.get('play_with') not in ('controller', 'keyboard'):  # as the Tk launcher starts
            self.backend.app['play_with'] = 'keyboard' if self.ini.mouse['enabled'] else 'controller'

    def alert(self, title, body, buttons=None):
        alert = Alert(self.window, title, body, buttons or [('ok', 'OK', True)])
        alert.exec()
        return alert.choice

    def saved(self, change):
        try:
            change()
        except OSError as error:
            self.window.toast.show_text(tr('Not saved: {}').format(error), 6)
        for key, widget in self.mouse_widgets.items():  # what the file says now
            widget.blockSignals(True)
            value = self.ini.mouse[key]
            widget.setChecked(value) if isinstance(widget, Switch) else \
                widget.choose(value) if isinstance(widget, Combo) else widget.set(value)
            widget.blockSignals(False)

    # ---- you play with, and the Dark Souls III layout --------------------------------------------
    def play_with_row(self, o):
        combo = Combo([('controller', tr('Controller')), ('keyboard', tr('Keyboard and mouse'))],
                      self.backend.app.get('play_with'))
        combo.changed.connect(self.set_play_with)
        return Row(o.label, o.help, combo)

    def set_play_with(self, device):
        """Keyboard and mouse: the mouse camera on and the Dark Souls III layout, at once while the keys are the
        shipped ones, asked when they were changed. Controller: the mouse camera off; the keys stay."""
        self.window.store_app('play_with', device)
        if device == 'keyboard':
            layout = ic.keyboard_layout(self.ini.lines)
            if layout == 'default' or layout == 'own' and self.alert(
                    'Dark Souls III layout', "You changed the keyboard and mouse bindings yourself. Replace them with "
                    "the Dark Souls III layout? The controller's buttons stay.\n\nNo keeps your keys and only turns "
                    'the mouse camera on.', [('no', 'No', False), ('yes', 'Yes', True)]) == 'yes':
                self.saved(self.ini.write_layout)
        on = device == 'keyboard'
        if self.ini.mouse['enabled'] != on:
            self.saved(lambda: self.ini.set_mouse('enabled', on))

    def layout_row(self, o):
        button = QPushButton(tr('Use the Dark Souls III layout'))
        button.setObjectName('pill')
        button.setCursor(Qt.CursorShape.PointingHandCursor)

        def apply():
            if self.alert('Dark Souls III layout', 'Replace your keyboard and mouse bindings with the Dark Souls III '
                          'layout? Controller bindings stay as they are.',
                          [('no', 'No', False), ('yes', 'Yes', True)]) == 'yes':
                self.saved(self.ini.write_layout)
        button.clicked.connect(apply)
        return Row(o.label, o.help, button)

    # ---- mouse look (input.ini's mouse lines) -----------------------------------------------------
    def mouse_row(self, o):
        key = o.key[len('mouse_'):] if isinstance(o.key, str) else o.key['windows'][len('mouse_'):]
        value = self.ini.mouse[key]
        if isinstance(value, bool):
            widget = Switch(value)
            widget.toggled.connect(lambda v: self.saved(lambda: self.ini.set_mouse(key, v)))
        elif key in ('stick', 'camera'):
            choices = ([('right', tr('Camera (right stick)')), ('left', tr('Movement (left stick)'))] if key == 'stick'
                       else [('direct', tr('Direct (1:1, like a PC game)')), ('stick', tr('Stick emulation'))])
            widget = Combo(choices, value)
            widget.changed.connect(lambda v: self.saved(lambda: self.ini.set_mouse(key, v)))
        else:
            widget = Stepper(float(value), o.low, o.high, 0.05, 2)
            widget.changed.connect(lambda v: self.saved(lambda: self.ini.set_mouse(key, round(v, 3))))
        self.mouse_widgets[key] = widget
        return Row(o.label, o.help, widget)

    # ---- the bindings' editors ---------------------------------------------------------------------
    def editor(self, title, fill):
        dialog = QDialog(self.window)
        dialog.setObjectName('alert')
        dialog.setWindowTitle(title)
        dialog.resize(760, 640)
        outer = QVBoxLayout(dialog)
        area = QScrollArea()
        area.setWidgetResizable(True)
        body = QWidget()
        body.setObjectName('scrollBody')
        grid = QGridLayout(body)
        grid.setHorizontalSpacing(8)
        fill(dialog, grid)
        grid.setRowStretch(grid.rowCount(), 1)
        area.setWidget(body)
        outer.addWidget(area)
        close = QPushButton(tr('Close'))
        close.setObjectName('play')
        close.clicked.connect(dialog.accept)
        outer.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        return dialog

    def ab_swap_row(self, o):
        """Cross on the gamepad's circle button and circle on cross: two bindings at once."""
        switch = Switch(self.ab_swapped())
        self.ab_switch = switch  # the buttons' editor turns it as the two change

        def toggled(on):
            self.saved(lambda: (self.ini.set_controller('cross', 'circle' if on else 'cross'),
                                self.ini.set_controller('circle', 'cross' if on else 'circle')))
        switch.toggled.connect(toggled)
        return Row(o.label, o.help, switch)

    def ab_swapped(self):
        return (self.ini.controller.get('cross'), self.ini.controller.get('circle')) == ('circle', 'cross')

    def keys_editor(self):
        slots = {}  # output -> ([buttons], warning)

        def refresh():
            conflicts = ic.slot_conflicts({o: self.ini.slots(o) for o in slots})
            for output, (buttons, warn) in slots.items():
                values, marked = self.ini.slots(output), conflicts.get(output, {})
                for i, button in enumerate(buttons):
                    value = values[i] if i < len(values) else None
                    text = ' + '.join(shown(p) for p in ic.binding_parts(value)) if value else '—'
                    button.setText(text + ('  ⚠' if i in marked else ''))
                others = sorted({b for slot in marked.values() for b in slot})
                warn.setText('⚠ ' + tr('also {}').format(', '.join(tr(ic.OUTPUT_LABELS[c][0]) for c in others))
                             if others else '')

        def capture(output, slot, dialog):
            box = Capture(dialog, tr(ic.OUTPUT_LABELS[output][0]), output in ic.STICK_OUTPUTS, ic.MAX_COMBO)
            if box.exec() != QDialog.DialogCode.Accepted or not box.parts:
                return
            reserved = [p for p in box.parts if p in ic.reserved_keys(self.ini.toggle_key, self.ini.reload_key)]
            if reserved:
                self.alert('Reserved', tr('{} is reserved (menu, recording, or a hotkey) and cannot be bound to a game '
                                          'action.').format(reserved[0]))
                return
            self.saved(lambda: self.ini.set_slot(output, slot, ', '.join(box.parts)))
            refresh()

        def clear(output, slot):
            self.saved(lambda: self.ini.set_slot(output, slot, None))
            refresh()

        def fill(dialog, grid):
            note = QLabel(tr('Click a slot, then press a key, click a mouse button or turn the wheel; Esc cancels. '
                             'Right-click a slot to clear it. Movement and camera directions take keys only.'))
            note.setWordWrap(True)
            note.setObjectName('rowSub')
            grid.addWidget(note, 0, 0, 1, ic.SLOTS + 2)
            for group, actions in ic.ACTION_GROUPS:
                head = QLabel(tr(group[0]))
                head.setObjectName('groupTitle')
                grid.addWidget(head, grid.rowCount(), 0, 1, ic.SLOTS + 2)
                for output, label in actions:
                    r = grid.rowCount()
                    grid.addWidget(QLabel(tr(label[0])), r, 0)
                    buttons = []
                    for slot in range(ic.SLOTS):
                        button = QPushButton()
                        button.setCursor(Qt.CursorShape.PointingHandCursor)
                        button.setMinimumWidth(130)
                        button.setToolTip(tr('Right-click clears it'))
                        button.setAccessibleName(f'{tr(label[0])} {slot + 1}')
                        button.clicked.connect(lambda _c=False, o=output, s=slot: capture(o, s, dialog))
                        button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                        button.customContextMenuRequested.connect(lambda _p, o=output, s=slot: clear(o, s))
                        grid.addWidget(button, r, slot + 1)
                        buttons.append(button)
                    warn = QLabel()
                    warn.setObjectName('rowSub')
                    grid.addWidget(warn, r, ic.SLOTS + 1)
                    slots[output] = (buttons, warn)
            refresh()
        self.editor(tr('Keyboard and mouse'), fill).exec()

    def pads_editor(self):
        port = self.port
        rows = {}  # output -> (button, warning)
        listening = []

        def refresh():
            current = {o: self.ini.controller.get(o) for o in rows}
            conflicts = ic.controller_conflicts(current)
            for output, (button, warn) in rows.items():
                name = current[output]
                button.setText((tr(ic.controller_display_name(name)) if name else '—') +
                               ('  ⚠' if output in conflicts else ''))
                others = conflicts.get(output, [])
                warn.setText('⚠ ' + tr('also {}').format(', '.join(tr(ic.OUTPUT_LABELS[o][0]) for o in others))
                             if others else '')

        def set_button(output, name):
            self.saved(lambda: self.ini.set_controller(output, name))
            if getattr(self, 'ab_switch', None) is not None:
                self.ab_switch.blockSignals(True)
                self.ab_switch.setChecked(self.ab_swapped())
                self.ab_switch.blockSignals(False)
            refresh()

        def capture(output):
            """A controller button through the game's SDL3 (bbport_gamepad); held ones count once pressed again.
            Esc, or 10 seconds without a press, cancels."""
            if listening:
                return
            if getattr(self, 'pads', None) is None:
                self.pads = bbport_gamepad.Pads(port.PORT_DIR)
            if not self.pads.connected():
                self.alert('Controller', tr('No controller found. Connect one, then click the slot again.') +
                           (f'\n\n{self.pads.problem}' if self.pads.problem else ''))
                return
            button = rows[output][0]
            button.setText(tr('Press a button…'))
            ignored, deadline = set(self.pads.pressed()), time.monotonic() + 10
            listening.append(output)
            timer = QTimer(button)

            def poll():
                held = self.pads.pressed()
                ignored.intersection_update(held)  # released: counts again
                new = sorted(held - ignored)
                if new or time.monotonic() > deadline or not listening:
                    timer.stop()
                    listening.clear()
                    if new:
                        set_button(output, new[0])
                    else:
                        refresh()
            timer.timeout.connect(poll)
            timer.start(15)

        def fill(dialog, grid):
            note = QLabel(tr('Click a slot, then press the controller button for that action; Esc cancels. '
                             'Right-click a slot to put back its default. A button on two actions presses both. '
                             'The sticks always move and turn the camera.'))
            note.setWordWrap(True)
            note.setObjectName('rowSub')
            grid.addWidget(note, 0, 0, 1, 3)
            for group, actions in ic.ACTION_GROUPS:
                outputs = [(o, label) for o, label in actions if o in ic.CONTROLLER_OUTPUTS]
                if not outputs:
                    continue
                head = QLabel(tr(group[0]))
                head.setObjectName('groupTitle')
                grid.addWidget(head, grid.rowCount(), 0, 1, 3)
                for output, label in outputs:
                    r = grid.rowCount()
                    grid.addWidget(QLabel(tr(label[0])), r, 0)
                    button = QPushButton()
                    button.setMinimumWidth(150)
                    button.setCursor(Qt.CursorShape.PointingHandCursor)
                    button.setAccessibleName(tr(label[0]))
                    button.clicked.connect(lambda _c=False, o=output: capture(o))
                    button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                    button.customContextMenuRequested.connect(
                        lambda _p, o=output: set_button(o, ic.DEFAULT_CONTROLLER.get(o)))
                    grid.addWidget(button, r, 1)
                    warn = QLabel()
                    warn.setObjectName('rowSub')
                    grid.addWidget(warn, r, 2)
                    rows[output] = (button, warn)
            reset = QPushButton(tr('Reset controller buttons'))
            reset.clicked.connect(lambda: [set_button(o, ic.DEFAULT_CONTROLLER.get(o)) for o in ic.CONTROLLER_OUTPUTS])
            grid.addWidget(reset, grid.rowCount(), 0)
            refresh()
        dialog = self.editor(tr('Controller'), fill)
        dialog.finished.connect(lambda _r: listening.clear())  # Esc closes it, and the wait with it
        dialog.exec()

    # ---- the controller test (the Tk launcher's card: bbport_pad and bbport_pad_art) -------------------
    def pad_test(self):
        """A picture of the controller (its own layout) whose buttons, sticks and triggers light up as they are
        used: what lights up reaches the game. Not while the game runs (it has the controllers then)."""
        import bbport_pad
        import bbport_pad_art  # Pillow: only here
        port = self.port
        if self.window.process is not None:
            self.alert('Controller test', 'The game is running: the test waits until it is closed.')
            return
        dll = bbport_pad.sdl_path(port.PORT_DIR)
        try:
            if not dll:
                raise OSError(tr("SDL3.dll is missing in the port's bin folder."))
            reader = bbport_pad.Pads(dll)
        except OSError as error:
            self.alert('Controller test', tr('The controller test cannot start: {}').format(error))
            return
        dialog = QDialog(self.window)
        dialog.setObjectName('alert')
        dialog.setWindowTitle(tr('Controller test'))
        lay = QVBoxLayout(dialog)
        lay.setContentsMargins(24, 20, 24, 20)
        picture, status = QLabel(), QLabel()
        picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status.setWordWrap(True)
        note = QLabel(tr('Press the buttons: what lights up here reaches the game.'))
        note.setObjectName('rowSub')
        for widget in (picture, status, note):
            lay.addWidget(widget)
        shown = [None]

        def draw(pad):
            kind = pad.kind if pad else 'playstation'
            buttons = tuple(sorted(b for b, on in pad.buttons.items() if on)) if pad else ()
            axes = tuple(round(pad.axes.get(a, 0.0) * 20) / 20 for a in bbport_pad.AXES) if pad else (0.0,) * 6
            if (kind, buttons, axes) == shown[0]:
                return
            shown[0] = (kind, buttons, axes)
            image = bbport_pad_art.render(kind, dict.fromkeys(buttons, True), dict(zip(bbport_pad.AXES, axes)),
                                          width=480).convert('RGBA')
            data = image.tobytes('raw', 'RGBA')
            picture.setPixmap(QPixmap.fromImage(QImage(data, image.width, image.height, 4 * image.width,
                                                       QImage.Format.Format_RGBA8888).copy()))

        def tick():
            try:
                pads = reader.poll()
            except OSError:
                pads = []
            if pads:
                status.setText('   ·   '.join(f'{pad.name} ({bbport_pad.KIND_NAMES[pad.kind]})' for pad in pads))
                pressed = [pad for pad in pads if any(pad.buttons.values()) or
                           any(abs(v) > 0.2 for v in pad.axes.values())]
                draw((pressed or pads)[0])
            else:
                status.setText(tr('No controller found. Connect it by cable or Bluetooth.'))
                draw(None)
        timer = QTimer(dialog)
        timer.timeout.connect(tick)
        timer.start(40)
        tick()
        dialog.exec()
        timer.stop()
        reader.close()  # the controllers are free again (for the game)

    def pad_test_row(self, o):
        button = QPushButton(tr('Test…'))
        button.setObjectName('pill')
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(self.pad_test)
        return Row(o.label, o.help, button)

    def editor_row(self, o):
        edit = QPushButton(tr('Edit…'))
        edit.setObjectName('pill')
        edit.setCursor(Qt.CursorShape.PointingHandCursor)
        edit.clicked.connect(self.keys_editor if o.key == 'key_bindings' else self.pads_editor)
        return Row(o.label, o.help, edit)
