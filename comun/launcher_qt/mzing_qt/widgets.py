# SPDX-License-Identifier: GPL-2.0-or-later
"""The launcher's widgets: libadwaita's look (the Linux launcher's, with launcher/mzing.css) drawn
with Qt, the same on Linux and Windows."""
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, QTimer, Property, Signal
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QBoxLayout, QColorDialog, QDialog, QFrame, QHBoxLayout, QLabel, QMenu,
                               QPushButton, QToolButton, QVBoxLayout, QWidget)

from . import i18n
from .i18n import tr

HERE = Path(__file__).resolve().parent.parent

# launcher/mzing.css (Linux): the same colours.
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
#row:disabled {{ color: #6b6a66; }}
#sep {{ background: {C['border']}; max-height: 1px; min-height: 1px; border: none; }}
QPushButton#play {{ background: {C['accent_bg']}; color: {C['fg_strong']}; border: none; border-radius: 9px;
                   padding: 6px 16px; font-weight: bold; }}
QPushButton#play:hover {{ background: {C['accent_hover']}; }}
QPushButton#play:disabled {{ background: #3a3b40; color: #8b8a86; }}
QToolButton#combo {{ background: transparent; border: none; border-radius: 7px; padding: 5px 9px; }}
QToolButton#combo:hover {{ background: {C['button_hover']}; }}
QPushButton#pill {{ background: {C['button_bg']}; border: none; border-radius: 7px; padding: 6px 12px; }}
QPushButton#pill:hover {{ background: {C['button_hover']}; }}
QPushButton#round, QToolButton#round {{ background: {C['button_bg']}; border: none; border-radius: 14px; min-width: 28px;
                    max-width: 28px; min-height: 28px; max-height: 28px; font-weight: bold; }}
QToolButton#round::menu-indicator {{ image: none; }}
QPushButton#round:hover, QToolButton#round:hover {{ background: {C['button_hover']}; }}
QPushButton#round:disabled {{ background: #18191c; color: #4a4b50; }}
QMenu {{ background: {C['card_bg']}; border: 1px solid {C['border']}; border-radius: 12px; padding: 6px; }}
QMenu::item {{ padding: 7px 26px 7px 12px; border-radius: 7px; }}
QMenu::item:selected {{ background: {C['card_hover']}; }}
QScrollArea, #scrollBody {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 4px 2px; }}
QScrollBar::handle:vertical {{ background: rgba(217,212,202,0.28); border-radius: 3px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
QDialog#alert {{ background: {C['card_bg']}; }}
#alertTitle {{ color: {C['fg_strong']}; font-weight: bold; }}
QDialog#alert QPushButton {{ background: {C['button_bg']}; border: none; border-radius: 9px; padding: 8px 18px; }}
QDialog#alert QPushButton:hover {{ background: {C['button_hover']}; }}
QDialog#alert QPushButton#play {{ background: {C['accent_bg']}; color: {C['fg_strong']}; font-weight: bold; }}
QDialog#alert QPushButton#play:hover {{ background: {C['accent_hover']}; }}
QPlainTextEdit#log {{ background: {C['card_bg']}; border: 1px solid {C['border']}; border-radius: 12px;
                      padding: 8px; font-family: monospace; }}
QTextBrowser#news {{ background: {C['card_bg']}; color: {C['fg']}; border: 1px solid {C['border']};
                     border-radius: 12px; padding: 8px; }}
QLineEdit#field {{ background: {C['button_bg']}; border: 1px solid transparent; border-radius: 7px;
                   padding: 6px 9px; color: {C['fg_strong']}; }}
QLineEdit#field:focus {{ border-color: {C['gold']}; }}
#toast {{ background: #2a2b30; color: {C['fg_strong']}; border-radius: 18px; padding: 9px 18px; }}
"""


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


class Switch(QAbstractButton):
    """libadwaita's switch: a pill track and a knob that slides; on, a light track."""

    def __init__(self, on=False):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(on)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._knob = 1.0 if on else 0.0
        self.anim = QPropertyAnimation(self, b'knob', self)
        self.anim.setDuration(140)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self.slide)

    def slide(self, on):
        self.anim.stop()
        self.anim.setEndValue(1.0 if on else 0.0)
        self.anim.start()

    def sizeHint(self):
        return QSize(48, 26)

    def get_knob(self):
        return self._knob

    def set_knob(self, value):
        self._knob = value
        self.update()

    knob = Property(float, get_knob, set_knob)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.4)
        r = QRectF(1, 2, 46, 22)
        off, on = QColor('#3a3b40'), QColor('#e6e1d8')
        mix = lambda a, b: round(a + (b - a) * self._knob)  # noqa: E731
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(mix(off.red(), on.red()), mix(off.green(), on.green()), mix(off.blue(), on.blue())))
        p.drawRoundedRect(r, 11, 11)
        p.setBrush(QColor('#ffffff'))
        p.drawEllipse(QRectF(r.left() + 3 + (r.width() - 22) * self._knob, r.top() + 3, 16, 16))


class Combo(QToolButton):
    """libadwaita's combo row: the choice and an arrow; a popover list. `choices`: [(value, text)]."""
    changed = Signal(object)

    def __init__(self, choices, value=None):
        super().__init__()
        self.setObjectName('combo')
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        # The arrow after the text: Adwaita's pan-down (a glyph is missing in some fonts).
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight if i18n.LANG == 'ar' else Qt.LayoutDirection.RightToLeft)
        self.setIcon(QIcon(symbolic('pan-down', C['fg'])))
        self.setIconSize(QSize(16, 16))
        self.choices = [(v, tr(t)) for v, t in choices]
        self.popup_menu = QMenu(self)
        for v, text in self.choices:
            self.popup_menu.addAction(text, lambda v=v: self.choose(v, user=True))
        self.clicked.connect(lambda: self.popup_menu.exec(self.mapToGlobal(self.rect().bottomLeft())))
        self.value = None
        self.choose(value if any(v == value for v, _t in self.choices) else self.choices[0][0])

    WIDEST = 340  # px of text: a longer choice is cut with … (the whole text in its tooltip and the list)

    def choose(self, value, user=False):
        self.value = value
        text = next(t for v, t in self.choices if v == value)
        shown = self.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, self.WIDEST)
        self.setText(shown)
        self.setToolTip(text if shown != text else '')
        if user:
            self.changed.emit(value)


class Stepper(QWidget):
    """A number with − and + (libadwaita's spin row)."""
    changed = Signal(float)

    def __init__(self, value, low, high, step=1, digits=0):
        super().__init__()
        self.low, self.high, self.step, self.digits = low, high, step, digits
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.label = QLabel()
        self.minus, self.plus = QPushButton('−'), QPushButton('+')
        for b in (self.minus, self.plus):
            b.setObjectName('round')
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.minus.clicked.connect(lambda: self.set(self.value - self.step, user=True))
        self.plus.clicked.connect(lambda: self.set(self.value + self.step, user=True))
        lay.addWidget(self.label)
        lay.addWidget(self.minus)
        lay.addWidget(self.plus)
        self.value = low
        self.set(value)

    def set(self, value, user=False):
        self.value = max(self.low, min(self.high, round(value, 4)))
        self.label.setText(f'{self.value:.{self.digits}f}'.replace('.', ','))
        self.minus.setEnabled(self.value > self.low)
        self.plus.setEnabled(self.value < self.high)
        if user:
            self.changed.emit(self.value)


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
        # The row as their parent from the start: shown without one, Windows opened each as a window of its own.
        self.title = QLabel(tr(title), self)
        self.title.setWordWrap(True)
        self.title.setMinimumWidth(220)  # a long choice on the right never squeezes the title to a column
        self.title.setVisible(bool(title))
        text.addWidget(self.title)
        self.subtitle = QLabel(tr(subtitle), self)
        self.subtitle.setObjectName('rowSub')
        self.subtitle.setWordWrap(True)
        f = self.subtitle.font()
        f.setPointSizeF(f.pointSizeF() * 0.86)
        self.subtitle.setFont(f)
        self.subtitle.setVisible(bool(subtitle))
        text.addWidget(self.subtitle)
        lay.addLayout(text, 1)
        self.suffix = suffix
        if suffix is not None:
            lay.addWidget(suffix, 0, Qt.AlignmentFlag.AlignVCenter)
        # Width 1: a row that asks for more than the page has makes Qt give the group the height of a wider one,
        # and descriptions in it were cut.
        self.setMinimumSize(1, 58)
        if isinstance(suffix, Switch):  # the whole row flips it, as in libadwaita
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def resizeEvent(self, event):
        # Buttons that do not fit beside the title go one above the other, never with their text cut.
        inner = self.suffix.layout() if self.suffix is not None else None
        beside = 0 if self.title.isHidden() else self.title.minimumWidth() + 16
        if isinstance(inner, QBoxLayout) and inner.count() > 1 and \
                self.suffix.sizeHint().width() > self.width() - beside - 32:
            inner.setDirection(QBoxLayout.Direction.TopToBottom)
        super().resizeEvent(event)

    def mousePressEvent(self, event):
        if isinstance(self.suffix, Switch) and self.isEnabled():
            self.suffix.toggle()
        super().mousePressEvent(event)


class Group(QWidget):
    """A preferences group: gold title, description, the rows in a rounded card."""

    def __init__(self, title, description=''):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        head = QLabel(tr(title))
        head.setObjectName('groupTitle')
        lay.addWidget(head)
        if description:
            d = QLabel(tr(description))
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
        self.card.hide()  # a group with only a title and text has no card

    def add(self, row):
        self.card.show()
        if self.rows.count():
            sep = QFrame()
            sep.setObjectName('sep')
            self.rows.addWidget(sep)
        self.rows.addWidget(row)
        return row


class Content(QWidget):
    """The page side: the art behind the head and the first rows, solid from 340 px down
    (mzing.css .mz-content), fixed while the page scrolls."""

    def __init__(self, art):
        super().__init__()
        self.art = QPixmap(str(art)) if art and Path(art).is_file() else QPixmap()
        self.cover, self.cover_for = QPixmap(), None

    def paintEvent(self, _event):
        p = QPainter(self)
        w, h = self.width(), self.height()
        base = QColor(C['window_bg'])
        p.fillRect(0, 0, w, h, base)
        if self.art.isNull():
            return
        if self.cover_for != (w, h):  # background-size: cover, made once per size
            self.cover = self.art.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                         Qt.TransformationMode.SmoothTransformation)
            self.cover_for = (w, h)
        x = -(self.cover.width() - w) // 2
        y = -int((self.cover.height() - h) * 0.28)  # background-position: center 28%
        p.drawPixmap(x, y, self.cover, 0, 0, self.cover.width(), min(self.cover.height(), 340 - y))
        g = QLinearGradient(0, 0, 0, 340)
        for stop, alpha in ((0.0, 0.35), (200 / 340, 0.82), (1.0, 1.0)):
            c = QColor(base)
            c.setAlphaF(alpha)
            g.setColorAt(stop, c)
        p.fillRect(0, 0, w, 340, g)


class Toast(QLabel):
    """libadwaita's toast: a short note at the bottom of the page."""

    def __init__(self, parent):
        super().__init__(parent)
        self.page = parent
        self.setObjectName('toast')
        self.hide()
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.hide)

    def show_text(self, text, seconds=3):
        self.setText(tr(text))
        self.setWordWrap(False)
        width = self.sizeHint().width()
        if width > self.page.width() - 48:
            self.setWordWrap(True)
            width = self.page.width() - 48
        self.resize(width, self.heightForWidth(width) if self.wordWrap() else self.sizeHint().height())
        self.move((self.page.width() - self.width()) // 2, self.page.height() - self.height() - 24)
        self.show()
        self.raise_()
        self.timer.start(int(seconds * 1000))


class Alert(QDialog):
    """libadwaita's alert dialog: a title, a body and a row of buttons, the suggested one in the
    accent. `buttons`: [(key, text, suggested)]; exec() leaves the chosen key in .choice (None: closed)."""

    def __init__(self, parent, title, body, buttons):
        super().__init__(parent)
        self.setObjectName('alert')
        self.setWindowTitle('Bloodborne')
        self.choice = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 24, 26, 22)
        lay.setSpacing(10)
        head = QLabel(tr(title))
        head.setObjectName('alertTitle')
        head.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f = head.font()
        f.setPointSizeF(f.pointSizeF() * 1.25)
        head.setFont(f)
        lay.addWidget(head)
        text = QLabel(tr(body))
        text.setWordWrap(True)
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(text)
        lay.addSpacing(12)
        row = QHBoxLayout()
        row.setSpacing(10)
        for key, label, suggested in buttons:
            b = QPushButton(tr(label))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            if suggested:
                b.setObjectName('play')
                b.setDefault(True)
            b.clicked.connect(lambda _c=False, key=key: self.pick(key))
            row.addWidget(b, 1)
        lay.addLayout(row)
        self.setMinimumWidth(380)

    def pick(self, key):
        self.choice = key
        self.accept()


def lightbar_row(tools, o):
    """The controller light bar's colour and its switch (settings.json), for both ports' tools."""
    app = tools.backend.app
    holder = QWidget()
    lay = QHBoxLayout(holder)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(12)
    colour = QPushButton()
    colour.setFixedSize(44, 28)
    colour.setCursor(Qt.CursorShape.PointingHandCursor)
    switch = Switch(bool(app.get('pad_lightbar')))

    def paint(value):
        colour.setStyleSheet(f'background: {value}; border-radius: 6px; border: 1px solid rgba(255,255,255,0.25);')
    current = app.get('pad_lightbar_colour') or ''
    paint(current if QColor.isValidColorName(current) else '#b00000')

    def pick():
        chosen = QColorDialog.getColor(QColor(app.get('pad_lightbar_colour') or '#b00000'), tools.window,
                                       tr(o.label))
        if chosen.isValid():
            paint(chosen.name())
            tools.window.store_app('pad_lightbar_colour', chosen.name())
    colour.clicked.connect(pick)
    switch.toggled.connect(lambda on: (colour.setEnabled(on), tools.window.store_app('pad_lightbar', on)))
    colour.setEnabled(switch.isChecked())
    lay.addWidget(colour)
    lay.addWidget(switch)
    return Row(o.label, o.help, holder)


FSR3_TEXTS = {
    'fsr3_amd': "AMD's original version, unchanged.",
    'fsr3': 'FSR 3.1 modified: sharper in motion and lighter than the original.',
    'fsr3_effects': 'It also works out flames, sparks and spells again, so they do not look doubled. '
                    'Better effects; it uses more of the GPU.'}


def frame_gen_row(tools, o, choices):
    """Frame generation: one choice, two bbport.ini keys (the ports' frame_gen_choice / frame_gen_ini)."""
    backend = tools.backend
    combo = Combo(choices, tools.port.frame_gen_choice(backend.ini))
    row = Row(o.label, o.help, combo)

    def describe(value):  # what the chosen one is, under the option
        row.subtitle.setText(tr(FSR3_TEXTS.get(value, o.help)))

    def chosen(value):
        describe(value)
        try:
            for key, written in tools.port.frame_gen_ini(value).items():
                backend.ini[key] = written
            backend.set('ini', key, written)
        except OSError as error:
            tools.window.toast.show_text(tr('Not saved: {}').format(error), 6)
    combo.changed.connect(chosen)
    describe(combo.value)
    return row
