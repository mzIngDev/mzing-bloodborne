# SPDX-License-Identifier: GPL-2.0-or-later
"""Install from PKG, for both ports: the files and the folder asked for, then the shared
linux/scripts/pkg_install.py with pkgextract, its output in Log."""
import subprocess
import threading
from pathlib import Path

from PySide6.QtWidgets import QFileDialog

from .i18n import tr
from .widgets import Alert


def install_pkg(tools, command, extractor):
    """`command`: how the port starts pkg_install.py; `extractor`: pkgextract, None without it."""
    window, backend = tools.window, tools.backend
    if getattr(tools, 'pkg_process', None) is not None:
        window.toast.show_text('Installing… (see Log)', 8)
        return
    if not extractor:
        Alert(window, 'PKG', 'pkgextract is missing from this installation', [('ok', 'OK', True)]).exec()
        return
    pkgs, _filter = QFileDialog.getOpenFileNames(window, tr('.pkg files: game, update, add-ons'), str(Path.home()),
                                                 'PS4 .pkg (*.pkg *.PKG)')
    if not pkgs:
        return
    dest = QFileDialog.getExistingDirectory(window, tr('Where to install the game'), str(Path(pkgs[0]).parent))
    if not dest:
        return
    try:
        process = subprocess.Popen(
            [*command, '--dest', dest, '--extractor', str(extractor), *pkgs], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace',
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except OSError as error:
        window.toast.show_text(tr('Could not start: {}').format(error), 8)
        return
    tools.pkg_process = process
    found = {}

    def finished(code):
        tools.pkg_process = None
        if 'GAME_DIR' in found:
            backend.set('app', 'game_dir', found['GAME_DIR'])
            if 'DLC_DIR' in found:
                backend.set('app', 'dlc_dir', found['DLC_DIR'])
            window.play.setEnabled(window.process is None and backend.game_found())
        if code == 0:
            window.toast.show_text(tr('Game installed: {}').format(found.get('GAME_DIR', dest)), 8)
        else:  # 3: installed, and the game check says in the Log what is missing
            window.toast.show_text('Installed, but the game files are not complete: see Log' if code == 3 else
                                   'Could not install: see Log', 8)

    def work():
        for text in process.stdout:
            text = text.rstrip('\n')
            key, sep, value = text.partition('=')
            if sep and key in ('GAME_DIR', 'DLC_DIR'):
                found[key] = value
            window.relay.line.emit(text)
        code = process.wait()
        window.relay.call.emit(lambda: finished(code))
    window.nav.setCurrentRow(window.names.index('log'))
    window.toast.show_text('Installing… (see Log)', 8)
    threading.Thread(target=work, daemon=True).start()
