# SPDX-License-Identifier: GPL-2.0-or-later
"""The Multiplayer page: online play, the server, its account, Custom shadNet, seamless co-op
and the connection, on each port's own settings (backend.py)."""
import threading
import webbrowser

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from .i18n import tr
from .widgets import Combo, Group, Row, Stepper, Switch


class Later(QObject):
    """Runs a function on the window's thread (from a network thread)."""
    call = Signal(object)


def pill(text, clicked):
    button = QPushButton(tr(text))
    button.setObjectName('pill')
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(clicked)
    return button


def text_field(value, secret=False, placeholder=''):
    field = QLineEdit(value)
    field.setObjectName('field')
    field.setMinimumWidth(240)
    field.setPlaceholderText(tr(placeholder))
    if secret:
        field.setEchoMode(QLineEdit.EchoMode.Password)
    return field


class MultiplayerPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window, self.backend = window, window.backend
        self.setObjectName('scrollBody')
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(30)
        b, platform = self.backend, self.backend.platform
        servers = b.SERVERS[platform]
        self.kind = b.server_kind()
        self.later = Later()
        self.later.call.connect(lambda function: function())
        self.thd_cancel = None  # an Event while the Discord sign-in waits

        online = Group('Online play', 'Messages, bloodstains, ghosts, bells and summons. Everyone needs game '
                                      'version 1.09 and the same server')
        play_online = Switch(bool(b.app.get('online')))
        play_online.toggled.connect(lambda v: self.window.store_app('online', v))
        if platform == 'linux':  # turned on: asked again about an account with it off (window.play_clicked)
            play_online.toggled.connect(lambda v: v and self.window.store_app('ask_online_off', True))
        self.window.online_switch = play_online
        online.add(Row('Play online', 'On: the game signs in to the server when it starts', play_online))
        self.server = Combo([(v, t) for v, t, _h in servers], self.kind)
        self.server.changed.connect(self.server_chosen)
        self.server_row = online.add(Row('Server', self.help_of(self.kind), self.server))
        self.tombs_row = None
        if platform == 'linux':  # its own server and Seamless Hunt's (the GTK launcher's game server group)
            tombs = Switch(bool(b.app.get('online_seamlesshunt_tombs')))
            tombs.toggled.connect(lambda v: self.window.store_app('online_seamlesshunt_tombs', v))
            self.tombs_row = online.add(Row('Bloodstains on Seamless Hunt', "This server's bloodstains and death "
                                            'visions crash the game with "Transaction failed": without them it '
                                            "doesn't crash", tombs))
        lay.addWidget(online)

        self.account_group = Group('Account', 'Each server keeps its own; the launcher remembers one for each')
        npid, password = b.account(self.kind)
        self.npid, self.password = text_field(npid), text_field(password, secret=True)
        for field in (self.npid, self.password):
            field.editingFinished.connect(self.account_typed)
        self.account_group.add(Row('Online ID', 'The account name (NPID)', self.npid))
        self.account_group.add(Row('Password', '', self.password))
        register = QPushButton(tr('Create'))
        register.setObjectName('pill')
        register.setCursor(Qt.CursorShape.PointingHandCursor)
        register.clicked.connect(lambda: webbrowser.open(b.MZ_REGISTER_URL))
        self.register_row = self.account_group.add(Row('Create a Mz Server account', 'On its registration page',
                                                       register))
        lay.addWidget(self.account_group)

        self.thd_group = Group("The Hunter's Dream account", "A Discord account linked to The Hunter's Dream is "
                                                            'needed')
        if platform == 'linux':
            import online
            thd_server = text_field(str(b.app.get('thd_server') or ''), placeholder=online.HUNTERS_DREAM_SERVER)
            thd_server.editingFinished.connect(lambda: self.window.store_app('thd_server', thd_server.text().strip()))
            self.thd_group.add(Row('Server address', '', thd_server))
            self.thd_button = pill('Sign in with Discord', self.thd_sign)
            self.thd_row = self.thd_group.add(Row('Not signed in', '', self.thd_button))
            self.show_thd()
        lay.addWidget(self.thd_group)

        self.own_group = Group('Custom shadNet', 'The server of your own (shadnet-p2p) or a friend\'s')
        own_keys = [('online_server', 'Server address', 'host:port; without a port, 31313'),
                    ('online_webapi', 'WebAPI address', 'Empty: the server\'s port 31315')]
        own_keys.append(('online_community', 'Game server', 'Messages, bloodstains and ghosts (http://host)'))
        for key, title, help in own_keys:
            field = text_field(str(b.app.get(key) or ''), placeholder=help)
            field.editingFinished.connect(lambda key=key, field=field: self.window.store_app(key, field.text().strip()))
            self.own_group.add(Row(title, help, field))
        guide = 'https://github.com/mzIngDev/mzing-bloodborne/blob/main/linux/docs/SERVER.md'
        self.own_group.add(Row('How to host your own server', guide, pill('Open', lambda: webbrowser.open(guide))))
        lay.addWidget(self.own_group)

        self.party_group = self.party() if platform == 'windows' else None
        if self.party_group is not None:
            lay.addWidget(self.party_group)

        coop = Group('Seamless co-op (BBSC)', 'Applies when the game starts')
        bbsc_key = 'bbsc' if platform == 'linux' else 'online_bbsc'
        bbsc = Switch(bool(b.app.get(bbsc_key, True)))
        bbsc.toggled.connect(lambda v: self.window.store_app(bbsc_key, v))
        coop.add(Row('Seamless co-op', 'Summons stay through the whole world', bbsc))
        lay.addWidget(coop)
        self.bbsc_options = self.bbsc_group()
        if self.bbsc_options is not None:
            more = QPushButton(tr('Show'))
            more.setObjectName('pill')
            more.setCursor(Qt.CursorShape.PointingHandCursor)
            more.clicked.connect(lambda: (self.bbsc_options.setVisible(not self.bbsc_options.isVisible()),
                                          more.setText(tr('Hide' if self.bbsc_options.isVisible() else 'Show'))))
            coop.add(Row('BBSC settings', 'Applies when the game starts', more))
            bbsc.toggled.connect(self.bbsc_options.setEnabled)
            self.bbsc_options.setEnabled(bbsc.isChecked())
            self.bbsc_options.hide()
            lay.addWidget(self.bbsc_options)

        net = Group('Connection')
        upnp = Switch(bool(b.app.get('online_upnp', True)))
        upnp.toggled.connect(lambda v: self.window.store_app('online_upnp', v))
        net.add(Row('UPnP', 'Opens the co-op port on the router by itself; off with Tailscale or another VPN', upnp))
        if platform == 'linux':
            import online
            port = text_field(str(b.app.get('online_p2p_port') or 0))
            port.setMaximumWidth(120)
            port.setMinimumWidth(120)

            def port_typed():
                value = int(port.text()) if port.text().strip().isdigit() and int(port.text()) <= 65535 else 0
                port.setText(str(value))
                self.window.store_app('online_p2p_port', value)
            net.add(Row('Co-op port (UDP)', tr('0: the default port, {}. Open it in the firewall or on the router by '
                                               'hand').format(online.P2P_PORT), port))
            # ufw and firewalld drop the peers' packets and, for UPnP, the router's answers.
            gateway = online.default_gateway()
            warnings = []
            for firewall in online.active_firewalls():
                warning = net.add(Row(tr('Firewall on: {}').format(firewall), '', None))
                warning.subtitle.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                warnings.append((warning, firewall))

            def show_firewalls():
                number = int(b.app.get('online_p2p_port') or 0) or online.P2P_PORT
                for warning, firewall in warnings:
                    port_rule, router_rule = online.firewall_commands(firewall, gateway, number)
                    lines = [tr("UPnP opens the port on the router only; this computer's firewall still blocks "
                                'co-op. Open the port: {}').format(port_rule)]
                    if router_rule:
                        lines.append(tr("UPnP needs the router's answers: {}").format(router_rule))
                    warning.subtitle.setText('\n'.join(lines))
                    warning.subtitle.setVisible(True)
            port.editingFinished.connect(lambda: (port_typed(), show_firewalls()))
            show_firewalls()
        self.test_button = pill('Test', self.test_connection)
        net.add(Row('Connection test', 'Reaches the chosen server with these settings', self.test_button))
        self.test_result = QLabel()
        self.test_result.setWordWrap(True)
        self.test_result.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.test_result.setObjectName('rowSub')
        self.test_result.hide()
        lay.addWidget(net)
        lay.addWidget(self.test_result)
        lay.addStretch(1)
        self.show_kind()

    def party(self):
        """Party (play with friends, Windows): a party code from SuperMedo Server (/party/v1, the Tk launcher's
        party_call). While in a party, the hunter's signs and bells find only the party's hunters."""
        b, port = self.backend, self.backend.port
        group = Group('Party (play with friends)', "While you are in a party, your bells and summon signs find only "
                      "your party's hunters, with no level limit. Leave the password in the game's network settings "
                      'empty: the party brings you together.')
        line = QLabel(tr('Not in a party.'))
        line.setWordWrap(True)
        group.add(Row('Your party', '', line))
        code = QLabel()
        code.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        holder = QWidget()
        row_lay = QHBoxLayout(holder)
        row_lay.setContentsMargins(0, 0, 0, 0)
        row_lay.addWidget(code)
        row_lay.addWidget(pill('Copy', lambda: QGuiApplication.clipboard().setText(code.text())))
        row_lay.addWidget(pill('New code', lambda: act('new_code')))
        code_row = group.add(Row('Party code', 'Send this code to your friends. A new code stops the old one; friends '
                                 'already in stay.', holder))
        kicks = QWidget()
        kick_lay = QHBoxLayout(kicks)
        kick_lay.setContentsMargins(0, 0, 0, 0)
        kick_row = group.add(Row('', '', kicks))
        typed = text_field('', placeholder='SM-XXXX-XXXX')
        join = QWidget()
        join_lay = QHBoxLayout(join)
        join_lay.setContentsMargins(0, 0, 0, 0)
        join_lay.addWidget(typed)
        join_lay.addWidget(pill('Join', lambda: act('join', {'code': typed.text().strip()})))
        group.add(Row('Join a party', 'Paste the code a friend sent you (SM-XXXX-XXXX).', join))
        buttons = QWidget()
        button_lay = QHBoxLayout(buttons)
        button_lay.setContentsMargins(0, 0, 0, 0)
        button_lay.addWidget(pill('Make party code', lambda: act('host')))
        leave = pill('Leave party', lambda: act('leave'))
        button_lay.addWidget(leave)
        button_lay.addWidget(pill('Refresh', lambda: act('status')))
        said = QLabel()
        said.setObjectName('rowSub')
        said.setWordWrap(True)
        group.add(Row('', '', buttons))
        group.layout().addWidget(said)

        def show(answer):
            party = answer.get('party')
            while kick_lay.count():
                kick_lay.takeAt(0).widget().deleteLater()
            if not party:
                line.setText(tr('Not in a party.'))
                code_row.hide()
                kick_row.hide()
                leave.setEnabled(False)
                return
            hunters = party.get('members', [])
            line.setText(tr('IN THE PARTY  {}/{}').format(len(hunters), party.get('size', 4)) + '\n' + '\n'.join(
                ('● ' if m.get('online') else '○ ') + m['name'] + ('  ★' if m.get('host') else '') +
                ('  ' + tr('Level {}').format(m['level']) if m.get('level') else '') for m in hunters))
            leave.setEnabled(True)
            code_row.setVisible(bool(party.get('code')))  # the host's: copy it, and kick a hunter
            code.setText(party.get('code') or '')
            for m in hunters if party.get('code') else []:
                if not m.get('host'):
                    kick_lay.addWidget(pill(tr('Kick') + ' ' + m['name'], lambda _c=False, n=m['name']: act('kick', {'member': n})))
            kick_row.setVisible(kick_lay.count() > 0)

        def act(call, body=None, quiet=False):
            name, password = b.account(self.kind)
            if not name or not password:
                if not quiet:
                    said.setText(tr('Sign in to your SuperMedo account first (above).'))
                return
            if not quiet:
                said.setText(tr('Checking…'))
            stored = b.app.get('party_key') or ''

            def work():
                try:
                    status, answer = port.party_call(call, body, stored) if stored else (401, {})
                    if status == 401:  # no key yet, or an old one: sign in with the account once
                        status, signed = port.party_call('signin', {'name': name, 'password': password})
                        if status != 200:
                            raise ValueError(signed.get('error', status))
                        # kept only while the account is still the one asked for
                        self.later.call.emit(lambda k=signed['key']: self.window.store_app('party_key', k)
                                             if b.account(self.kind)[0] == name else None)
                        status, answer = port.party_call(call, body, signed['key'])
                    if status != 200:
                        raise ValueError(answer.get('error', status))
                    if not isinstance(answer, dict):
                        raise ValueError(tr('an answer that is not a party'))
                except Exception as error:  # every failure answers (a broken reply too)
                    if not quiet:
                        self.later.call.emit(lambda e=error: said.setText(tr('SuperMedo Server said: {}').format(e)))
                    return
                self.later.call.emit(lambda: (show(answer), quiet or said.setText(''))
                                     if b.account(self.kind)[0] == name else None)
            threading.Thread(target=work, daemon=True).start()

        def poll():  # while the party is on screen: friends who join or leave show up by themselves
            if group.isVisible() and leave.isEnabled() and b.app.get('party_key'):
                act('status', quiet=True)
        code_row.hide()
        kick_row.hide()
        leave.setEnabled(False)
        self.party_timer = QTimer(self)
        self.party_timer.timeout.connect(poll)
        self.party_timer.start(15000)
        if all(b.account(self.kind)) and b.app.get('party_key'):
            QTimer.singleShot(500, lambda: act('status', quiet=True))
        return group

    def bbsc_group(self):
        """BBSC's own options (scripts/bbsc.py); settings keep only the ones the player changed
        (bbsc_options), so BBSC's defaults stay its own. An option's "section" puts it in a group of
        that name. None without its list."""
        port = self.backend.port
        path = getattr(port, 'BBSC_OPTIONS', None)
        listed = port.bbsc.options(path) if path else port.bbsc.options()
        if not listed:
            return None
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        groups = {}

        def chosen_now(option_id, value):
            chosen = dict(self.backend.app.get('bbsc_options') or {})
            chosen[option_id] = value
            self.window.store_app('bbsc_options', chosen)

        chosen = self.backend.app.get('bbsc_options') or {}
        for option in listed:
            value = port.bbsc.value_of(option, chosen)
            if option['type'] == 'bool':
                widget = Switch(value)
                widget.toggled.connect(lambda v, i=option['id']: chosen_now(i, v))
            elif option['type'] == 'int':
                widget = Stepper(value, option.get('min', 0), option.get('max', 1000), 5)
                widget.changed.connect(lambda v, i=option['id']: chosen_now(i, int(v)))
            else:
                widget = text_field(value)
                widget.editingFinished.connect(lambda w=widget, i=option['id']: chosen_now(i, w.text().strip()))
            section = option.get('section', 'BBSC settings')
            if section not in groups:
                groups[section] = Group(section)
                lay.addWidget(groups[section])
            groups[section].add(Row(option.get('name', ''), option.get('description', ''), widget))
        return box

    def test_connection(self):
        self.account_typed()
        self.test_button.setEnabled(False)
        self.test_button.setText(tr('Checking…'))

        def work():
            try:
                lines = self.backend.check_connection()
            except Exception as error:  # the button never stays at "Checking…"
                lines = [(False, tr('The check stopped: {}').format(error))]
            self.later.call.emit(lambda: show(lines))

        def show(lines):
            self.test_button.setEnabled(True)
            self.test_button.setText(tr('Test'))
            self.test_result.setText('\n'.join(('' if ok is None else '✓ ' if ok else '✗ ') + line
                                               for ok, line in lines))
            self.test_result.show()
        threading.Thread(target=work, daemon=True).start()

    def show_thd(self, code_text=None):
        app = self.backend.app
        if self.thd_cancel is not None:
            self.thd_button.setText(tr('Cancel'))
            if code_text:
                self.thd_row.title.setText(code_text[0])
                self.thd_note(code_text[1])
        elif app.get('thd_online_id') and app.get('thd_token'):
            self.thd_row.title.setText(tr('Signed in as {}').format(app['thd_online_id']))
            self.thd_note('')
            self.thd_button.setText(tr('Sign out'))
        else:
            self.thd_row.title.setText(tr('Not signed in'))
            self.thd_note('')
            self.thd_button.setText(tr('Sign in with Discord'))

    def thd_note(self, text):
        self.thd_row.subtitle.setText(text)
        self.thd_row.subtitle.setVisible(bool(text))

    def thd_sign(self):
        """online.thd_sign_in: a code to approve on The Hunter's Dream's page, then its account."""
        import online
        if self.thd_cancel is not None:
            self.thd_cancel.set()  # the waiting thread stops; done() shows the row again
            return
        app = self.backend.app
        if app.get('thd_online_id') and app.get('thd_token'):
            app['thd_online_id'] = ''
            self.window.store_app('thd_token', '')
            self.show_thd()
            return
        cancel = self.thd_cancel = threading.Event()
        self.show_thd()
        server = str(app.get('thd_server') or '')

        def show_code(page, code):
            QGuiApplication.clipboard().setText(code)
            webbrowser.open(page)
            self.show_thd((tr('Sign-in code: {}').format(code), tr(
                'On {}: 1) press “Sign in with Discord to link” and sign in; 2) back on the page, enter the code in '
                'the code field (not in “Sign in with a code from the game”). The code is on the clipboard').format(page)))

        def done(name, token, error):
            self.thd_cancel = None
            if not error:
                app['thd_online_id'] = name
                self.window.store_app('thd_token', token)
                self.window.toast.show_text(tr('Signed in: {}').format(name), 6)
            self.show_thd()
            if error and error != 'cancelled':
                self.thd_note(error)

        def work():
            try:
                name, token = online.thd_sign_in(server, lambda page, code: self.later.call.emit(
                    lambda: show_code(page, code)), device='bbport on Linux', cancelled=cancel.is_set)
            except (ValueError, OSError) as error:
                self.later.call.emit(lambda error=str(error): done('', '', error))
                return
            self.later.call.emit(lambda: done(name, token, ''))
        threading.Thread(target=work, daemon=True).start()

    def help_of(self, kind):
        return next((h for v, _t, h in self.backend.SERVERS[self.backend.platform] if v == kind), '')

    def server_chosen(self, kind):
        self.account_typed()  # the one typed stays with the server it was typed for
        self.backend.set_server_kind(kind)
        self.kind = kind
        npid, password = self.backend.account(kind)
        self.npid.setText(npid)
        self.password.setText(password)
        self.server_row.subtitle.setText(self.help_of(kind))
        self.show_kind()

    def account_typed(self):
        npid, password = self.npid.text().strip(), self.password.text()
        if (npid, password) != self.backend.account(self.kind):
            if self.kind in ('supermedo', 'seamless') and npid != self.backend.account(self.kind)[0]:
                self.backend.app['party_key'] = ''  # another account: its own party key
            try:
                self.backend.set_account(self.kind, npid, password)
            except OSError as error:
                self.window.toast.show_text(tr('Not saved: {}').format(error), 6)

    def show_kind(self):
        own = self.kind == self.backend.OWN_SERVER[self.backend.platform]
        self.own_group.setVisible(own)
        self.thd_group.setVisible(self.kind == 'thd')
        self.account_group.setVisible(self.kind != 'thd')
        if self.tombs_row is not None:
            self.tombs_row.setVisible(self.kind in ('own', 'seamlesshunt'))
        if self.party_group is not None:
            self.party_group.setVisible(self.kind in ('supermedo', 'seamless'))
        self.register_row.setVisible(self.kind in ('mz', 'supermedo'))
