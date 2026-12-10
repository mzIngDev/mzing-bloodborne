# SPDX-License-Identifier: GPL-2.0-or-later
"""Prototype of the shared mzing launcher in Qt (PySide6): the Linux launcher's look (libadwaita
with launcher/mzing.css) drawn with Qt widgets, for Linux and Windows alike.

Only the look: the sidebar, the page head with the art, preference groups with switch, choice and
number rows, a toast. No setting is read or written.

    python3 prototipo.py                 # a window
    python3 prototipo.py --shots DIR     # PNGs of each page, offscreen (QT_QPA_PLATFORM=offscreen)
"""
import sys
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, QTimer, Property, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QLinearGradient, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QApplication, QFrame, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QMenu, QPushButton, QScrollArea, QSizePolicy, QStackedWidget,
                               QToolButton, QVBoxLayout, QWidget)

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1] / 'linux' / 'launcher' / 'assets' / 'background.jpg'

# launcher/mzing.css (Linux): the same names, the same values.
C = {
    'window_bg': '#0d0e10', 'fg': '#d9d4ca', 'fg_strong': '#ece7dd', 'sidebar_bg': '#08090a',
    'card_bg': '#16171a', 'card_hover': '#1c1d21', 'border': '#25272b', 'gold': '#c2a878',
    'accent_bg': '#8a1118', 'accent_hover': '#a3161e', 'button_bg': '#26272b', 'button_hover': '#303136',
}

QSS = f"""
QWidget {{ color: {C['fg']}; }}
#window {{ background: {C['window_bg']}; }}
#sidebar {{ background: {C['sidebar_bg']}; border: none; border-right: 1px solid {C['border']}; }}
#sidebarTitle, #pageTitle {{ font-weight: bold; color: {C['fg_strong']}; }}
QListWidget#nav {{ background: transparent; border: none; outline: none; padding: 0 6px; }}
QListWidget#nav::item {{ padding: 0 10px; border-radius: 8px; margin: 0; }}
QListWidget#nav::item:hover {{ background: #15161a; }}
QListWidget#nav::item:selected {{ background: {C['card_hover']}; color: {C['fg_strong']}; font-weight: bold; }}
#groupTitle {{ color: {C['gold']}; font-weight: bold; }}
#groupDesc, #rowSub {{ color: rgba(217, 212, 202, 0.72); }}
#card {{ background: {C['card_bg']}; border: 1px solid {C['border']}; border-radius: 12px; }}
#row {{ background: transparent; border-radius: 0; }}
#row:hover {{ background: {C['card_hover']}; }}
#sep {{ background: {C['border']}; max-height: 1px; min-height: 1px; border: none; }}
QPushButton#play {{ background: {C['accent_bg']}; color: {C['fg_strong']}; border: none; border-radius: 9px;
                   padding: 6px 16px; font-weight: bold; }}
QPushButton#play:hover {{ background: {C['accent_hover']}; }}
QPushButton#flat, QToolButton#combo {{ background: transparent; border: none; border-radius: 7px; padding: 5px 9px; }}
QPushButton#flat:hover, QToolButton#combo:hover {{ background: {C['button_hover']}; }}
QPushButton#pill {{ background: {C['button_bg']}; border: none; border-radius: 7px; padding: 6px 12px; }}
QPushButton#pill:hover {{ background: {C['button_hover']}; }}
QPushButton#round {{ background: {C['button_bg']}; border: none; border-radius: 14px; min-width: 28px;
                    max-width: 28px; min-height: 28px; max-height: 28px; font-weight: bold; }}
QPushButton#round:hover {{ background: {C['button_hover']}; }}
QPushButton#round:disabled {{ background: #18191c; color: #4a4b50; }}
QMenu {{ background: {C['card_bg']}; border: 1px solid {C['border']}; border-radius: 12px; padding: 6px; }}
QMenu::item {{ padding: 7px 26px 7px 12px; border-radius: 7px; }}
QMenu::item:selected {{ background: {C['card_hover']}; }}
QMenu::indicator {{ width: 0; }}
QScrollArea, #scrollBody {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 4px 2px; }}
QScrollBar::handle:vertical {{ background: rgba(217,212,202,0.28); border-radius: 3px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
#toast {{ background: #2a2b30; color: {C['fg_strong']}; border-radius: 18px; padding: 9px 18px; }}
"""


class Switch(QAbstractButton):
    """libadwaita's switch: a pill track, a round knob that slides; on: light track (as in the shots)."""

    def __init__(self, on=False):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(on)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pos = 1.0 if on else 0.0
        self.anim = QPropertyAnimation(self, b'knob', self)
        self.anim.setDuration(140)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(lambda on: (self.anim.stop(), self.anim.setEndValue(1.0 if on else 0.0),
                                         self.anim.start()))

    def sizeHint(self):
        return QSize(48, 26)

    def get_knob(self):
        return self._pos

    def set_knob(self, value):
        self._pos = value
        self.update()

    knob = Property(float, get_knob, set_knob)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(1, 2, 46, 22)
        off, on = QColor('#3a3b40'), QColor('#e6e1d8')
        mix = lambda a, b: round(a + (b - a) * self._pos)  # noqa: E731
        track = QColor(mix(off.red(), on.red()), mix(off.green(), on.green()), mix(off.blue(), on.blue()))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(r, 11, 11)
        p.setBrush(QColor('#ffffff') if self._pos > 0.5 else QColor('#f3f1ec'))
        x = r.left() + 3 + (r.width() - 22) * self._pos
        p.drawEllipse(QRectF(x, r.top() + 3, 16, 16))


class Combo(QToolButton):
    """libadwaita's combo row: the choice and an arrow; a popover list."""
    changed = Signal(str)

    def __init__(self, choices, current=0):
        super().__init__()
        self.setObjectName('combo')
        self.choices = choices
        # The arrow after the text: Adwaita's pan-down, as GTK's combo row (a glyph is missing in some fonts).
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setIcon(QIcon(symbolic('pan-down', C['fg'])))
        self.setIconSize(QSize(16, 16))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.popup_menu = QMenu(self)
        for i, text in enumerate(choices):
            self.popup_menu.addAction(text, lambda i=i: self.choose(i))
        self.clicked.connect(lambda: self.popup_menu.exec(self.mapToGlobal(self.rect().bottomLeft())))
        self.choose(current)

    def choose(self, i):
        self.setText(self.choices[i])
        self.changed.emit(self.choices[i])


class Stepper(QWidget):
    """A number with − and + (libadwaita's spin row)."""

    def __init__(self, value, low, high, step=1, digits=0):
        super().__init__()
        self.value, self.low, self.high, self.step, self.digits = value, low, high, step, digits
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.label = QLabel()
        self.minus, self.plus = QPushButton('−'), QPushButton('+')
        for b in (self.minus, self.plus):
            b.setObjectName('round')
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.minus.clicked.connect(lambda: self.set(self.value - self.step))
        self.plus.clicked.connect(lambda: self.set(self.value + self.step))
        lay.addWidget(self.label)
        lay.addWidget(self.minus)
        lay.addWidget(self.plus)
        self.set(value)

    def set(self, value):
        self.value = max(self.low, min(self.high, round(value, 2)))
        self.label.setText(f'{self.value:.{self.digits}f}'.replace('.', ','))
        self.minus.setEnabled(self.value > self.low)
        self.plus.setEnabled(self.value < self.high)


class Row(QFrame):
    """An action row: title, an optional subtitle, the control on the right."""

    def __init__(self, title, subtitle='', suffix=None):
        super().__init__()
        self.setObjectName('row')
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 12, 14, 12)
        lay.setSpacing(16)
        text = QVBoxLayout()
        text.setSpacing(3)
        t = QLabel(title)
        t.setWordWrap(True)
        text.addWidget(t)
        if subtitle:
            s = QLabel(subtitle)
            s.setObjectName('rowSub')
            s.setWordWrap(True)
            f = s.font()
            f.setPointSizeF(f.pointSizeF() * 0.86)
            s.setFont(f)
            text.addWidget(s)
        lay.addLayout(text, 1)
        if suffix is not None:
            lay.addWidget(suffix, 0, Qt.AlignmentFlag.AlignVCenter)
        self.setMinimumHeight(58)
        if isinstance(suffix, Switch):  # the whole row flips it, as in libadwaita
            self.mousePressEvent = lambda _e: suffix.toggle()
            self.setCursor(Qt.CursorShape.PointingHandCursor)


class Group(QWidget):
    """A preferences group: gold title, description, the rows in a rounded card."""

    def __init__(self, title, description=''):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        head = QLabel(title)
        head.setObjectName('groupTitle')
        lay.addWidget(head)
        if description:
            d = QLabel(description)
            d.setObjectName('groupDesc')
            d.setWordWrap(True)
            lay.addWidget(d)
        lay.addSpacing(6)
        self.card = QFrame()
        self.card.setObjectName('card')
        self.rows = QVBoxLayout(self.card)
        self.rows.setContentsMargins(1, 1, 1, 1)
        self.rows.setSpacing(0)
        lay.addWidget(self.card)

    def add(self, row):
        if self.rows.count():
            sep = QFrame()
            sep.setObjectName('sep')
            self.rows.addWidget(sep)
        self.rows.addWidget(row)
        return row


class Content(QWidget):
    """The page side: the art behind the head and the first rows, solid from 340 px down
    (mzing.css .mz-content), fixed while the page scrolls."""

    def __init__(self):
        super().__init__()
        self.art = QPixmap(str(ART)) if ART.is_file() else QPixmap()
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    def paintEvent(self, _event):
        p = QPainter(self)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor(C['window_bg']))
        if not self.art.isNull():
            if getattr(self, 'cover', None) is None or self.cover_for != (w, h):  # background-size: cover
                self.cover = self.art.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                             Qt.TransformationMode.SmoothTransformation)
                self.cover_for = (w, h)
            x = -(self.cover.width() - w) // 2
            y = -int((self.cover.height() - h) * 0.28)  # background-position: center 28%
            p.drawPixmap(x, y, self.cover, 0, 0, self.cover.width(), min(self.cover.height(), 340 - y))
            g = QLinearGradient(0, 0, 0, 340)
            base = QColor(C['window_bg'])
            for stop, alpha in ((0.0, 0.35), (200 / 340, 0.82), (1.0, 1.0)):
                c = QColor(base)
                c.setAlphaF(alpha)
                g.setColorAt(stop, c)
            p.fillRect(0, 0, w, 340, g)
            p.fillRect(0, 340, w, h - 340, base)


class Toast(QLabel):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName('toast')
        self.hide()
        self.timer = QTimer(self, singleShot=True, timeout=self.hide)

    def show_text(self, text, seconds=3):
        self.setText(text)
        self.adjustSize()
        self.move((self.parent().width() - self.width()) // 2, self.parent().height() - self.height() - 24)
        self.show()
        self.raise_()
        self.timer.start(seconds * 1000)


SECTIONS = [('graphics', 'Graphics', 'video-display'), ('controls', 'Controls', 'input-gaming'),
            ('multiplayer', 'Multiplayer', 'system-users'), ('mods', 'Mods', 'application-x-addon'),
            ('trophies', 'Trophies', 'starred'), None, ('setup', 'Setup', 'folder'),
            ('advanced', 'Advanced', 'preferences-other'), ('log', 'Log', 'utilities-terminal'),
            ('about', 'About', 'help-about')]


def symbolic(name, colour, size=16):
    """An Adwaita symbolic icon (icons/, LGPL/CC-BY-SA) in one colour, as GTK draws them."""
    from PySide6.QtSvg import QSvgRenderer
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    QSvgRenderer(str(HERE / 'icons' / f'{name}-symbolic.svg')).render(p)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    p.fillRect(pixmap.rect(), QColor(colour))
    p.end()
    pixmap.setDevicePixelRatio(2)
    return pixmap


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName('window')
        self.setWindowTitle('Bloodborne')
        self.resize(1000, 840)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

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
        self.nav.setSpacing(0)
        self.names = []
        for entry in SECTIONS:
            if entry is None:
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
            item = QListWidgetItem(QIcon(symbolic(icon, C['fg'])), text)
            item.setSizeHint(QSize(0, 36))
            self.nav.addItem(item)
            self.names.append(name)
        sl.addWidget(self.nav, 1)
        lay.addWidget(side)

        self.content = Content()
        cl = QVBoxLayout(self.content)
        cl.setContentsMargins(0, 12, 14, 0)
        head = QHBoxLayout()
        head.addStretch(1)
        self.page_title = QLabel('Graphics')
        self.page_title.setObjectName('pageTitle')
        head.addWidget(self.page_title)
        head.addStretch(1)
        self.play = QPushButton('Play')
        self.play.setObjectName('play')
        self.play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play.clicked.connect(lambda: self.toast.show_text('Starting Bloodborne…'))
        head.addWidget(self.play)
        cl.addLayout(head)
        self.stack = QStackedWidget()
        cl.addWidget(self.stack, 1)
        lay.addWidget(self.content, 1)
        self.toast = Toast(self.content)

        self.pages = {}
        for name in [n for n in self.names if n]:
            page = getattr(self, f'page_{name}', None)
            self.pages[name] = self.scrolled(page() if page else self.placeholder(name))
            self.stack.addWidget(self.pages[name])
        self.nav.currentRowChanged.connect(self.show_row)
        self.nav.setCurrentRow(0)

    def show_row(self, row):
        name = self.names[row]
        if name:
            self.stack.setCurrentWidget(self.pages[name])
            self.page_title.setText(dict((e[0], e[1]) for e in SECTIONS if e)[name])

    def scrolled(self, body):
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.viewport().setAutoFillBackground(False)
        body.setObjectName('scrollBody')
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

    def placeholder(self, name):
        w = QWidget()
        l = QVBoxLayout(w)
        g = Group(name.title(), 'Not in the prototype yet.')
        l.addWidget(g)
        l.addStretch(1)
        return w

    def page(self, groups):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(30)
        for g in groups:
            l.addWidget(g)
        l.addStretch(1)
        return w

    def page_graphics(self):
        display = Group('Display')
        display.add(Row('Aspect ratio', 'Wider than 16:9 sees more to the sides, taller more above and below; '
                        'the UI keeps to the screen edges', Combo(['Auto', '16:9', '16:10', '21:9', '32:9'], 1)))
        display.add(Row('Output resolution', 'The upscaler fills the frame; Steam Deck: 1280×800 (16:10)',
                        Combo(['1280×720 (16:9)', '1920×1080 (16:9)', '2560×1440 (16:9)', '3840×2160 (16:9)'], 1)))
        display.add(Row('Field of view', '0 the game\'s, 10 widest (half again); applies at once, also in the '
                        'game\'s menu', Stepper(10, 0, 10)))
        display.add(Row('Fullscreen', '', Switch(True)))
        display.add(Row('Monitor', '', Combo(['Primary', 'DP-1', 'HDMI-A-1'])))
        display.add(Row('Present mode', 'No tearing, capped at the screen\'s refresh rate: a little more latency, '
                        'less load (good for the Steam Deck)', Combo(['Mailbox', 'FIFO (VSync)', 'Immediate'], 1)))
        display.add(Row('Allow HDR', '', Switch(False)))
        upscaler = Group('Upscaler', 'Stored in bbport.ini; in game, change it in the menu (Insert or L3+R3)')
        upscaler.add(Row('Upscaler', '', Combo(['FSR 3', 'FSR 4', 'DLSS', 'Off'])))
        upscaler.add(Row('Preset', '', Combo(['Quality (×1.5)', 'Balanced (×1.7)', 'Performance (×2)'], 2)))
        upscaler.add(Row('Sharpening (RCAS)', 'Without an upscaler too: over the game\'s AA or FXAA', Switch(True)))
        upscaler.add(Row('Sharpness', '', Stepper(0.60, 0, 1, 0.05, 2)))
        upscaler.add(Row('Object motion vectors', 'Less ghosting on characters; costs about 10% FPS', Switch(True)))
        upscaler.add(Row('Show FPS', '', Switch(True)))
        return self.page([display, upscaler])

    def page_controls(self):
        pad = Group('Gamepad')
        pad.add(Row('Controller', 'The one you play with\nThe chosen one is used as soon as it connects',
                    Combo(['Auto', 'DualSense', 'Xbox Wireless Controller'])))
        pad.add(Row('Button prompts', '', Combo(['Automatic (by controller)', 'PlayStation', 'Xbox', 'Keyboard'])))
        pad.add(Row('Swap A and B', 'For Nintendo-style controllers: confirm on A, back on B. Applies when the '
                    'game starts', Switch(False)))
        pad.add(Row('Swap the sticks', '', Switch(False)))
        pad.add(Row('Invert the controller camera horizontally', '', Switch(False)))
        pad.add(Row('Invert the controller camera vertically', '', Switch(False)))
        pad.add(Row('Stick camera speed, horizontal', '', Stepper(1.0, 0.25, 3, 0.05, 2)))
        pad.add(Row('Stick camera speed, vertical', '', Stepper(1.0, 0.25, 3, 0.05, 2)))
        keys = Group('Keyboard and mouse')
        keys.add(Row('Mouse look', 'A click in the game window takes the mouse, F1 releases it', Switch(True)))
        keys.add(Row('Mouse sensitivity', '', Stepper(1.0, 0.1, 5, 0.05, 2)))
        keys.add(Row('Invert mouse Y axis', '', Switch(False)))
        return self.page([pad, keys])


def main(argv):
    app = QApplication(argv[:1])
    if sys.platform == 'win32':  # Windows: Adwaita Sans (fonts/, OFL), GNOME's own font, in every weight
        loaded = QFontDatabase.addApplicationFont(str(HERE / 'fonts' / 'AdwaitaSans-Regular.ttf'))
        families = QFontDatabase.applicationFontFamilies(loaded) if loaded >= 0 else []
        app.setFont(QFont(families[0] if families else 'Segoe UI Variable Text', 11))
    elif sys.platform.startswith('linux'):  # GTK's font (GNOME's interface font), as the GTK launcher
        import subprocess
        try:
            name = subprocess.run(['gsettings', 'get', 'org.gnome.desktop.interface', 'font-name'],
                                  capture_output=True, text=True, timeout=2).stdout.strip().strip("'")
            family, _, size = name.rpartition(' ')
            scale = float(subprocess.run(['gsettings', 'get', 'org.gnome.desktop.interface', 'text-scaling-factor'],
                                         capture_output=True, text=True, timeout=2).stdout.strip() or 1)
            font = QFont(family)
            font.setPointSizeF(float(size) * scale)  # GTK scales the font by GNOME's text scaling factor
            app.setFont(font)
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    app.setStyleSheet(QSS)
    window = Window()
    if '--shots' in argv:
        out = Path(argv[argv.index('--shots') + 1])
        out.mkdir(parents=True, exist_ok=True)
        window.show()
        for row, name in enumerate(window.names):
            if not name or name not in ('graphics', 'controls'):
                continue
            window.nav.setCurrentRow(row)
            app.processEvents()
            window.grab().save(str(out / f'qt-{name}.png'))
        menu = window.pages['graphics'].widget().findChildren(Combo)[0].popup_menu
        window.nav.setCurrentRow(0)
        window.toast.show_text('Bloodborne added to the applications menu', 30)
        app.processEvents()
        window.grab().save(str(out / 'qt-toast.png'))
        menu.popup(window.mapToGlobal(window.rect().center()))
        app.processEvents()
        menu.grab().save(str(out / 'qt-menu.png'))
        return 0
    window.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main(sys.argv))
