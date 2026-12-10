# SPDX-License-Identifier: GPL-2.0-or-later
"""The port under the shared launcher: its settings (settings.json, "app") and the game's
bbport.ini ("ini"), read and written with each port's own launcher functions, so both launchers
keep the same files while the old ones remain.

Linux: linux/launcher/bbport_launcher.py (its GTK window is not opened). Windows:
windows/launcher/bbport_launcher_win.py (Tk is only imported by its window)."""
import importlib
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PLATFORM = 'windows' if sys.platform == 'win32' else 'linux'


def port_launcher_dir(platform=PLATFORM):
    """The port's launcher folder: MZING_PORT_LAUNCHER (a package sets it), else this checkout's."""
    return Path(os.environ.get('MZING_PORT_LAUNCHER') or REPO / platform / 'launcher')


class Backend:
    """Settings of one port. `get`/`set` by store ('app' or 'ini') and key; `set` writes at once,
    as the launchers do."""

    def __init__(self, platform=PLATFORM):
        self.platform = platform
        folder = port_launcher_dir(platform)
        sys.path.insert(0, str(folder))
        self.port = importlib.import_module('bbport_launcher' if platform == 'linux' else 'bbport_launcher_win')
        p = self.port
        if platform == 'linux':
            self.app = p.load_settings()
            self.ini, self.ini_lines = p.load_ini()
            p.migrate_ini(self.app, self.ini, self.ini_lines)
        else:
            self.app = {**p.APP_DEFAULTS, **p.load_settings()}
            self.ini, self.ini_lines = p.load_ini(self.app)

    def defaults(self, store):
        p = self.port
        if store == 'ini':
            return p.INI_DEFAULTS
        return p.DEFAULTS if self.platform == 'linux' else p.APP_DEFAULTS

    def get(self, store, key):
        values = self.ini if store == 'ini' else self.app
        return values.get(key, self.defaults(store).get(key))

    def set(self, store, key, value):
        if store == 'ini':
            self.ini[key] = value
            self.port.save_ini(self.ini, self.ini_lines)
            self.ini, self.ini_lines = self.ini, self.ini_path_lines()
        else:
            self.app[key] = value
            (self.port.save_settings if self.platform == 'linux' else self.port.write_settings)(self.app)

    def ini_path_lines(self):
        """bbport.ini's lines as now written (save_ini keeps them in place next time)."""
        try:
            return self.port.ini_path().read_text(encoding='utf-8').splitlines()
        except OSError:
            return self.ini_lines

    def game_found(self):
        folder = Path(str(self.app.get('game_dir') or '')).expanduser()
        return (folder / 'eboot.bin').is_file()

    # ---- updates --------------------------------------------------------------------------------
    def update_offer(self):
        """{'version', 'page', 'download'} of a newer published release of this port, or None. Asks
        GitHub with the port's own check (its tag prefix, pre-releases left out); raises when it cannot."""
        if self.platform == 'linux':
            import bbport_update
            latest = bbport_update.latest_release()
            if not bbport_update.is_newer(latest['tag']):
                return None
            return {'version': latest['tag'], 'page': latest['url'], 'download': latest['appimage']}
        offer = self.port.update_to_offer()
        return offer and {'version': offer[0], 'page': offer[2], 'download': offer[1]}

    def can_install(self, offer):
        """Whether the launcher puts `offer` in place itself: the Linux AppImage, over the running one."""
        if self.platform != 'linux' or not offer.get('download'):
            return False
        import bbport_update
        return bool(bbport_update.running_appimage())

    def install(self, offer, progress):
        """Downloads the new AppImage over the running one; progress(done, total). Raises OSError."""
        import bbport_update
        bbport_update.install(offer['download'], bbport_update.running_appimage(), progress)
