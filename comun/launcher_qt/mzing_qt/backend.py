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
            # Nothing of the player's yet: the settings for this PC may replace the defaults (linux_pc).
            self.new_install = not p.CONFIG_FILE.exists() and not p.ini_path().exists()
            self.app = p.load_settings()
            self.ini, self.ini_lines = p.load_ini()
            p.migrate_ini(self.app, self.ini, self.ini_lines)
        else:
            self.app = {**p.APP_DEFAULTS, **p.load_settings()}
            self.ini_new = not p.ini_path().exists()  # its defaults only: the automatic settings make it for the PC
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
        """Whether the launcher puts `offer` in place itself: the Linux AppImage over the running one, or the Windows
        package (frozen) with the port's own installer."""
        if not offer.get('download'):
            return False
        if self.platform == 'windows':
            return bool(getattr(self.port, 'FROZEN', False))
        import bbport_update
        return bool(bbport_update.running_appimage())

    def install(self, offer, progress, say):
        """Puts `offer` in place; progress(done, total) or say(text) tell how far it is. Linux: the new AppImage
        over the running one (it opens next time), returns False. Windows: the port's download and check, then
        its installer, which waits for this launcher to close and opens the new one: returns True, the window
        must close now. Raises OSError (Windows: whatever the download raised)."""
        if self.platform == 'linux':
            import bbport_update
            bbport_update.install(offer['download'], bbport_update.running_appimage(), progress)
            return False
        p = self.port
        installer, folder, new = p.download_update(offer['version'], offer['download'], say,
                                                   p.ASSET_DIGESTS.get(offer['download']))
        say(p._('Starting the installation…'))
        try:
            process = p.launch_installer(offer['version'], installer, folder, new)
            problem = p.updater.wait_for_installer(process)
        except OSError as failure:
            problem = failure
        if problem is not None:
            import shutil
            shutil.rmtree(folder, ignore_errors=True)
            raise OSError(f'the new version did not start ({problem}); an antivirus program may have stopped it')
        return True

    # ---- the game -------------------------------------------------------------------------------
    def play_command(self):
        """The port's own start with the saved settings (its launcher's --play: what it prepares,
        checks and runs stays in one place)."""
        if self.platform == 'linux':
            return [sys.executable, str(Path(self.port.__file__)), '--play']
        # Windows: --play-only (--play would find this window open and only bring it to the front). Frozen,
        # Bloodborne.exe is the port's launcher itself.
        if getattr(sys, 'frozen', False):
            return [sys.executable, '--play-only']
        return [sys.executable, str(Path(self.port.__file__)), '--play-only']

    # ---- lists made at run time (options.py: choices given as a str) -----------------------------------
    def listed(self, name, current):
        """[(value, text)] of 'monitors', 'gpus' or 'gamepads' on this PC, the chosen one kept while it is gone."""
        from .i18n import tr
        p = self.port
        if name == 'outputs':  # a size of the player's own is kept
            from .options import OUTPUTS
            return OUTPUTS + ([] if current in dict(OUTPUTS) else [(current, str(current).replace('x', ' × '))])
        if name == 'monitors' and self.platform == 'windows':
            return [(value, label[0]) for value, label in p.monitor_options(current)]
        if name == 'monitors':
            choices = [('', 'Main monitor')] + [(value, label) for value, label in p.connected_displays()]
        elif name == 'gpus':
            choices = [('', 'Auto')] + [(gpu[3], gpu[3] + (' ' + tr('(integrated)') if gpu[2] == 'integrated' else ''))
                                        for gpu in p.connected_gpus()]
        elif name == 'gamepads':
            choices = [('', 'Auto')] + list(p.connected_gamepads())
        else:
            raise ValueError(name)
        if current and current not in [value for value, _text in choices]:
            shown = self.get('app', 'gamepad_name') if name == 'gamepads' else current
            choices.append((current, f"{shown or current} {tr('(not connected)')}"))
        return choices

    def restart_command(self):
        """This launcher again (its language applies at start); Windows: the port's start, once this one closed
        (--after; one launcher at a time), which opens this one."""
        import os
        env = {key: value for key, value in os.environ.items() if key != 'MZING_TK_LAUNCHER'}
        if self.platform == 'linux':
            return [sys.executable, *sys.argv], env
        start = [sys.executable] if getattr(sys, 'frozen', False) else [sys.executable, str(Path(self.port.__file__))]
        return start + ['--after', str(os.getpid())], env

    # ---- shortcuts ------------------------------------------------------------------------------
    def create_shortcut(self, desktop):
        """The launcher's shortcut on the desktop or in the applications (Start) menu; its path.
        Raises OSError."""
        if self.platform == 'linux':
            return self.port.create_shortcut(desktop)
        import subprocess
        p = self.port
        target = Path(sys.executable) if getattr(p, 'FROZEN', False) else Path(sys.executable).with_name('pythonw.exe')
        arguments = '' if getattr(p, 'FROZEN', False) else f'"{Path(p.__file__)}"'
        icon = p.PORT_DIR / 'launcher' / 'bloodborne.ico'
        # WScript.Shell writes .lnk files; the values go in the environment, never into the script's text.
        script = ("$f=[Environment]::GetFolderPath($env:MZ_WHERE);"
                  "$l=Join-Path $f 'Bloodborne (mzing).lnk';"
                  "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($l);"
                  "$s.TargetPath=$env:MZ_TARGET;$s.Arguments=$env:MZ_ARGS;$s.WorkingDirectory=$env:MZ_DIR;"
                  "if(Test-Path $env:MZ_ICON){$s.IconLocation=$env:MZ_ICON};$s.Save();Write-Output $l")
        env = {**os.environ, 'MZ_WHERE': 'Desktop' if desktop else 'Programs', 'MZ_TARGET': str(target),
               'MZ_ARGS': arguments, 'MZ_DIR': str(p.PORT_DIR), 'MZ_ICON': str(icon)}
        done = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', script], env=env,
                              capture_output=True, text=True, errors='replace', timeout=30,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if done.returncode or not done.stdout.strip():
            raise OSError(done.stderr.strip() or 'PowerShell could not write the shortcut')
        return done.stdout.strip().splitlines()[-1]

    # ---- trophies -------------------------------------------------------------------------------
    def user_dir(self):
        chosen = str(self.app.get('user_dir') or '')
        return Path(chosen).expanduser() if chosen else self.port.DATA_DIR / 'user'

    def trophy_list(self):
        """Bloodborne's trophies, each {'id', 'grade' (P/G/S/B), 'name', 'detail', 'hidden', 'earned'
        (Unix time or None), 'icon' (PNG bytes or None)}, in the port's language; [] without a game."""
        game = Path(str(self.app.get('game_dir') or '')).expanduser()
        if self.platform == 'linux':
            import trophies
            language = self.port.number(self.app.get('language') or self.port.system_game_language(),
                                        self.port.system_game_language(), int)
            directory = trophies.prepare(game, self.user_dir(), trophies.parse_key(self.app.get('trophy_key', '')),
                                         language)
            if directory is None:
                return []
            earned = trophies.read_earned(directory)
            found = []
            for line in (directory / 'trophies.tsv').read_text(encoding='utf-8').splitlines():
                i, grade, hidden, name, detail = line.split('\t')[:5]
                icon = directory / 'icons' / f'TROP{int(i):03d}.PNG'
                found.append({'id': int(i), 'grade': grade, 'name': name or f'#{i}', 'detail': detail,
                              'hidden': hidden == '1', 'earned': earned.get(int(i)),
                              'icon': icon.read_bytes() if icon.is_file() else None})
            return found
        import bbport_trophies
        from bbport_lang_trophies import TRANSLATIONS
        from bbport_trophy_icons import TrophyIcons
        tracker = bbport_trophies.Tracker(self.user_dir())
        tracker.poll(run_log=True)
        words = TRANSLATIONS.get(self.port.LANG, {})
        art = TrophyIcons(str(game))
        return [{'id': i, 'grade': grade[0].upper(), 'name': words.get(name, name),
                 'detail': ' '.join(words.get(detail, detail).split()), 'hidden': False,
                 'earned': tracker.unlocked.get(i), 'icon': art.get(i)}
                for i, name, detail, grade, _group in bbport_trophies.TROPHIES]

    # ---- about ----------------------------------------------------------------------------------
    def release_notes(self, version=None):
        """(changes, page) of a version (the one installed by default), from its release on GitHub: its list of
        changes (Markdown), without the download notes below it. Raises OSError (or ValueError) when it cannot be read."""
        import json
        import urllib.error
        import urllib.request
        if self.platform == 'linux':
            import bbport_update
            installed, opener = bbport_update.VERSION, urllib.request.urlopen
        else:
            installed, opener = self.port.VERSION, self.port.bbport_tls.urlopen
        version = str(version or installed)
        for tag in (version, f'{self.platform}-v{version}'):  # the second: the tags up to 0.1.5
            request = urllib.request.Request(
                f'https://api.github.com/repos/mzIngDev/mzing-bloodborne/releases/tags/{tag}',
                headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'mzing-launcher'})
            try:
                with opener(request, timeout=15) as reply:
                    release = json.load(reply)
                break
            except urllib.error.HTTPError as error:
                if error.code != 404 or tag != version:
                    raise
        return changes_only(str(release.get('body') or '')), release.get('html_url')

    def version(self):
        if self.platform == 'linux':
            import bbport_update
            return bbport_update.VERSION_TEXT
        return getattr(self.port, 'VERSION_TEXT', self.port.VERSION)

    # ---- mods -----------------------------------------------------------------------------------
    def mods_dir(self):
        return Path(str(self.app.get('mods_dir') or '') or self.port.DATA_DIR / 'mods').expanduser()

    def mods_config(self):
        return self.port.DATA_DIR / 'mods.json'

    def mod_list(self):
        """[(name, on)] of the mods folder in the order the game lays them, and [(name, problem)] of
        folders that are not mods (the port's scripts/mods.py)."""
        import json
        import mods
        folder = self.mods_dir()
        on = mods.selected(folder, self.mods_config())
        try:  # the saved order, switched-off mods in their place (as the GTK launcher lists them)
            order = json.loads(self.mods_config().read_text(encoding='utf-8')).get('order') or []
        except (OSError, ValueError, AttributeError):
            order = []
        available = mods.discover(folder)
        names = [n for n in dict.fromkeys([*order, *on, *available]) if n in available]
        return [(n, n in on) for n in names], mods.unrecognized(folder)

    def set_mod(self, name, on=None, move=0):
        """mods.json as both launchers write it: the order, and the folders switched off. `move`: -1 loads
        `name` earlier, 1 later."""
        import json
        listed, _bad = self.mod_list()
        if on is None:
            on = dict(listed).get(name, True)
        disabled = [n for n, active in listed if not active and n != name] + ([] if on else [name])
        index = [n for n, _a in listed].index(name)
        if move and 0 <= index + move < len(listed):
            listed[index], listed[index + move] = listed[index + move], listed[index]
        config = self.mods_config()
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(json.dumps({'order': [n for n, _a in listed], 'disabled': disabled}, indent=2,
                                     ensure_ascii=False) + '\n', encoding='utf-8')

    # ---- third-party patches --------------------------------------------------------------------
    def patches_dir(self):
        return Path(str(self.app.get('patches_dir') or '') or self.port.DATA_DIR / 'patches').expanduser()

    def patch_list(self):
        """[(key, metadata, default, on)] of the XML patches for 1.09 in the patches folder; patches.json
        ({"enabled": [...], "disabled": [...]}) overrides each one's isEnabled, as both launchers keep it."""
        import json
        from patches import external_patches
        try:
            profile = json.loads((self.port.DATA_DIR / 'patches.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            profile = {}
        listed = []
        for key, _path, meta in external_patches(self.patches_dir()):
            default = meta.get('isEnabled', 'false').lower() == 'true'
            on = key in profile.get('enabled', []) or (default and key not in profile.get('disabled', []))
            listed.append((key, meta, default, on))
        return listed

    def set_patch(self, key, on, default):
        """patches.json keeps only the switches that differ from the file's isEnabled."""
        import json
        path = self.port.DATA_DIR / 'patches.json'
        try:
            profile = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            profile = {}
        enabled = set(profile.get('enabled', [])) - {key}
        disabled = set(profile.get('disabled', [])) - {key}
        if on != default:
            (enabled if on else disabled).add(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({'enabled': sorted(enabled), 'disabled': sorted(disabled)}, indent=2,
                                   ensure_ascii=False) + '\n', encoding='utf-8')

    # ---- Mz UI 2K -------------------------------------------------------------------------------
    # The textures, a release asset of their own (they are not in the packages); the icon atlas patch
    # is in each port's patches/Bloodborne.xml, applied while bbport.ini ui_2k=1.
    UI_2K_URL = 'https://github.com/mzIngDev/mzing-bloodborne/releases/download/mz-ui-2k-v1/mz-ui-2k.zip'
    UI_2K_SHA256 = 'b680eab905016319d9bf143aff0430fc105a848b246fc460e90818ff9b6632c4'

    def ui_2k_dir(self):
        return self.port.DATA_DIR / 'extras' / 'ui_2k'

    def ui_2k_ready(self):
        return (self.ui_2k_dir() / 'dvdroot_ps4').is_dir()

    def install_ui_2k(self, progress, url=None, digest=None):
        """Downloads the textures, checks them against UI_2K_SHA256 and unpacks them into
        <data>/extras/ui_2k, whole or not at all; progress(done, total). Raises OSError or ValueError."""
        import hashlib
        import shutil
        import tempfile
        import urllib.request
        import zipfile
        target = self.ui_2k_dir()
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent, prefix='.ui_2k-') as work:
            archive = Path(work) / 'mz-ui-2k.zip'
            request = urllib.request.Request(url or self.UI_2K_URL, headers={'User-Agent': 'mzing-launcher'})
            sha = hashlib.sha256()
            with urllib.request.urlopen(request, timeout=60) as reply, open(archive, 'wb') as out:
                total, done = int(reply.headers.get('Content-Length') or 0), 0
                while chunk := reply.read(1 << 20):
                    out.write(chunk)
                    sha.update(chunk)
                    done += len(chunk)
                    progress(done, total)
            if sha.hexdigest() != (digest or self.UI_2K_SHA256):
                raise ValueError('the download is not the expected file (SHA-256 differs)')
            unpacked = Path(work) / 'ui_2k'
            with zipfile.ZipFile(archive) as package:
                for name in package.namelist():  # only dvdroot_ps4/..., never outside the folder
                    if not name.startswith('dvdroot_ps4/') or '..' in Path(name).parts:
                        raise ValueError(f'unexpected file in the download: {name}')
                package.extractall(unpacked)
            shutil.rmtree(target, ignore_errors=True)
            unpacked.rename(target)

    # ---- online ---------------------------------------------------------------------------------
    # The server choice: Linux online_server_kind, Windows online_pool; (value, text, help).
    SERVERS = {
        'linux': [('mz', 'Mz Server', "bb.mzing.dev: Mz's server, with BBSC seamless co-op"),
                  ('seamlesshunt', 'Seamless Hunt', 'play.seamlesshunt.com: the BBSC community server'),
                  ('own', 'Custom shadNet', 'A shadNet server of your own (shadnet-p2p), or a friend\'s'),
                  ('thd', "The Hunter's Dream", "Co-op with bbhost's players; sign in with Discord")],
        'windows': [('supermedo', 'Mz Server', "bb.mzing.dev: Mz's server, with BBSC seamless co-op"),
                    ('seamless', 'Seamless Hunt', 'play.seamlesshunt.com: the BBSC community server'),
                    ('shadnet', 'Custom shadNet', 'A shadNet server of your own, or a friend\'s')],
    }
    OWN_SERVER = {'linux': 'own', 'windows': 'shadnet'}
    MZ_REGISTER_URL = 'https://bbregister.mzing.dev'

    def server_key(self):
        return 'online_server_kind' if self.platform == 'linux' else 'online_pool'

    def server_kind(self):
        if self.platform == 'linux':
            import online
            return online.server_kind(self.app)  # unset or the old "public": Mz Server, as the GTK launcher shows it
        return self.port.chosen_pool(self.app)

    def set_server_kind(self, kind):
        if self.platform == 'linux':  # the game signs in with the chosen server's own account
            self.app['online_npid'], self.app['online_password'] = self.account(kind)
        self.set('app', self.server_key(), kind)
        if self.platform == 'windows':  # the port reads the address fields only with this on (game_server)
            self.set('app', 'online_custom_servers', kind == 'shadnet')

    def check_connection(self):
        """[(ok, line)] about each online address of the chosen server, as each port's own test does it.
        Blocking (network): run it off the window's thread."""
        from .i18n import tr
        kind = self.server_kind()
        if self.platform == 'windows':
            p, s = self.port, self.app
            address, webapi = ((p.SUPERMEDO_SERVER, p.SUPERMEDO_WEBAPI) if kind == 'supermedo' else
                               (p.SEAMLESS_SERVER, p.SEAMLESS_WEBAPI) if kind == 'seamless' else p.shadnet_servers(s))
            text = p.server_check(address, webapi, p.game_server({**s, 'online_pool': kind}))
            return [(None, line) for line in text.splitlines()]  # the port's lines say it themselves
        import online
        names = {'game': 'Game server', 'shadnet': 'shadNet server', 'service': 'Co-op service',
                 'stun': "shadNet server's UDP (summons)", 'webapi': 'WebAPI', 'login': 'shadNet sign-in'}
        login_errors = {'wrong name or password': 'wrong name or password',
                        'no such account': 'no such account on this server',
                        'already signed in': 'this account is already signed in (is the game running?)'}
        if kind == 'thd':
            results = online.check_thd(self.app.get('thd_server'))
        else:
            server, webapi, community = online.addresses(self.app)
            results = online.check(server, webapi, community, self.account(kind))
        lines = []
        for name, address, ok, detail in results:
            if name == 'stun' and ok:
                status = tr('answers; your public address: {}').format(detail)
            elif name == 'stun' and detail == 'timeout':
                status = tr('no answer: summons will not connect')
            elif name == 'login':
                status = tr('signed in') if ok else (tr(login_errors[detail]) if detail in login_errors
                                                     else tr('sign-in failed ({})').format(detail))
            else:
                status = tr('reachable') if ok else f"{tr('not reachable')} ({detail})"
            lines.append((ok, f'{tr(names[name])}: {address}: {status}'))
        return lines

    def account(self, kind):
        """(online ID, password) kept for one server: Linux keeps one per server (online_accounts),
        Windows one for Mz Server and Seamless Hunt, another for shadNet's boxes."""
        if self.platform == 'linux':
            import online
            return online.account(self.app, kind)
        if kind in ('supermedo', 'seamless'):
            return str(self.app.get('supermedo_npid') or ''), str(self.app.get('supermedo_pass') or '')
        return str(self.app.get('online_npid') or ''), str(self.app.get('online_password') or '')

    def set_account(self, kind, npid, password):
        if self.platform == 'linux':
            accounts = dict(self.app.get('online_accounts') or {})
            accounts[kind] = {'npid': npid, 'password': password}
            self.app['online_accounts'] = accounts
            if kind == self.server_kind():  # what the game signs in with (online.account of the chosen one)
                self.app['online_npid'], self.app['online_password'] = npid, password
            self.port.save_settings(self.app)
        elif kind in ('supermedo', 'seamless'):
            self.app['supermedo_npid'], self.app['supermedo_pass'] = npid, password
            self.port.write_settings(self.app)
        else:
            self.app['online_npid'], self.app['online_password'] = npid, password
            self.port.write_settings(self.app)


def changes_only(body):
    """A release's notes as the launcher shows them: its list of changes (the "- " lines and what continues them)
    under its language's heading ("## English", "## Español"); the whole text when it has no list."""
    lines, kept, inside, heading = body.replace('\r', '').split('\n'), [], False, None
    for line in lines:
        if line.startswith('- '):
            inside = True
            if heading:
                kept += ['', heading, '']
                heading = None
        elif line in ('## English', '## Español'):
            inside, heading = False, line
        elif not line.strip() or not line.startswith(' '):
            inside = False
        if inside:
            kept.append(line)
    return '\n'.join(kept).strip() or body.strip()
