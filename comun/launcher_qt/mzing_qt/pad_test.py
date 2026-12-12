# SPDX-License-Identifier: GPL-2.0-or-later
"""The controller test of both ports: the Windows port's reader (bbport_pad, SDL3) and picture (bbport_pad_art)."""
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout

from .i18n import tr
from .widgets import Row


class PadTest:
    """Mixed into what has window, port, alert() and game_running()."""

    def pad_test(self):
        """A picture of the controller (its own layout) whose buttons, sticks and triggers light up as they are
        used: what lights up reaches the game. Not while the game runs (it has the controllers then)."""
        import bbport_pad
        import bbport_pad_art  # Pillow: only here
        if self.game_running():
            self.alert('Controller test', 'The game is running: the test waits until it is closed.')
            return
        # Linux: the package's library, else the system's
        dll = 'libSDL3.so.0' if sys.platform.startswith('linux') else bbport_pad.sdl_path(self.port.PORT_DIR)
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
