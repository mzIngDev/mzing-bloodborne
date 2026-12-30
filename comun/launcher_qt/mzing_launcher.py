# SPDX-License-Identifier: GPL-2.0-or-later
"""mzing's shared launcher (Qt), for both ports: it reads and writes each port's settings through that
port's launcher module, which also plays the game (Linux --play, Windows --play-only).

    python3 mzing_launcher.py                # the window
    python3 mzing_launcher.py --shots DIR    # a PNG of each page (QT_QPA_PLATFORM=offscreen)
"""
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from mzing_qt import i18n
from mzing_qt.backend import Backend
from mzing_qt.i18n import tr
from mzing_qt.widgets import QSS, HERE, Alert
from mzing_qt.window import Window


def launcher_font(app):
    """Windows: Adwaita Sans (fonts/, OFL), GNOME's font. Linux: the desktop's font scaled by GNOME's text
    scaling factor, as GTK draws it."""
    if sys.platform == 'win32':
        loaded = QFontDatabase.addApplicationFont(str(HERE / 'fonts' / 'AdwaitaSans-Regular.ttf'))
        families = QFontDatabase.applicationFontFamilies(loaded) if loaded >= 0 else []
        app.setFont(QFont(families[0] if families else 'Segoe UI Variable Text', 11))
        return

    def gsetting(key):
        return subprocess.run(['gsettings', 'get', 'org.gnome.desktop.interface', key],
                              capture_output=True, text=True, timeout=2).stdout.strip().strip("'")
    try:
        family, _, size = gsetting('font-name').rpartition(' ')
        font = QFont(family)
        font.setPointSizeF(float(size) * float(gsetting('text-scaling-factor') or 1))
        app.setFont(font)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass


def main(argv, notice=None, failed=False, front_requests=None):
    """The window. From the Windows launcher's start: `notice`, why its --play could not start; `failed`, the
    game it started ended with an error; `front_requests(callback)` calls back when another start asks for
    this window (from a helper thread)."""
    if sys.platform.startswith('linux'):
        # No theme that loads GTK 3 (gtk3, and xdgdesktopportal on GNOME, which builds on it): with GTK 3 in the
        # process the port's module hangs loading GTK 4 (GdkRGBA taken). Qt's own GNOME theme loads no GTK; the
        # launcher draws its own look anyway.
        os.environ['QT_QPA_PLATFORMTHEME'] = 'gnome'
    app = QApplication(argv[:1])
    launcher_font(app)
    app.setStyleSheet(QSS)
    backend = Backend()
    i18n.setup(backend)
    if i18n.LANG == 'ar':
        app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    window = Window(backend)
    if '--shots' in argv:
        out = Path(argv[argv.index('--shots') + 1])
        out.mkdir(parents=True, exist_ok=True)
        window.show()
        for row, name in enumerate(window.names):
            if name in ('graphics', 'controls', 'setup', 'advanced'):
                window.nav.setCurrentRow(row)
                app.processEvents()
                window.grab().save(str(out / f'{name}.png'))
        return 0
    window.show()
    if front_requests:
        front_requests(window.relay.front.emit)
    if failed and not notice and backend.platform == 'windows':
        # After a failed --play (Steam, a shortcut): the cause the game's log names, with the fix.
        window.toast.show_text('The game ended with an error: its log is last_run.log in the saves folder', 10)
        QTimer.singleShot(300, lambda: window.tools.pc.after_exit(failed))
    elif notice or failed:
        text = notice or tr('The game ended with an error: its log is last_run.log in the saves folder')
        QTimer.singleShot(300, lambda: Alert(window, 'Bloodborne', text, [('ok', 'OK', True)]).exec())
    return app.exec()


if __name__ == '__main__':
    sys.exit(main(sys.argv))
