# SPDX-License-Identifier: GPL-2.0-or-later
"""The Multiplayer page: online play, the server, its account, shadNet personalizado, seamless co-op
and the connection, on each port's own settings (backend.py)."""
import threading
import webbrowser

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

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
        online.add(Row('Play online', 'On: the game signs in to the server when it starts', play_online))
        self.server = Combo([(v, t) for v, t, _h in servers], self.kind)
        self.server.changed.connect(self.server_chosen)
        self.server_row = online.add(Row('Server', self.help_of(self.kind), self.server))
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

        self.own_group = Group('shadNet personalizado', 'The server of your own (shadnet-p2p) or a friend\'s')
        own_keys = [('online_server', 'Server address', 'host:port; without a port, 31313'),
                    ('online_webapi', 'WebAPI address', 'Empty: the server\'s port 31315')]
        own_keys.append(('online_community', 'Game server', 'Messages, bloodstains and ghosts (http://host)'))
        for key, title, help in own_keys:
            field = text_field(str(b.app.get(key) or ''), placeholder=help)
            field.editingFinished.connect(lambda key=key, field=field: self.window.store_app(key, field.text().strip()))
            self.own_group.add(Row(title, help, field))
        lay.addWidget(self.own_group)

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

    def bbsc_group(self):
        """BBSC's own options (scripts/bbsc.py); settings keep only the ones the player changed
        (bbsc_options), so BBSC's defaults stay its own. None without its list."""
        port = self.backend.port
        path = getattr(port, 'BBSC_OPTIONS', None)
        listed = port.bbsc.options(path) if path else port.bbsc.options()
        if not listed:
            return None
        group = Group('BBSC settings')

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
            group.add(Row(option.get('name', ''), option.get('description', ''), widget))
        return group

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
            try:
                self.backend.set_account(self.kind, npid, password)
            except OSError as error:
                self.window.toast.show_text(tr('Not saved: {}').format(error), 6)

    def show_kind(self):
        own = self.kind == self.backend.OWN_SERVER[self.backend.platform]
        self.own_group.setVisible(own)
        self.thd_group.setVisible(self.kind == 'thd')
        self.account_group.setVisible(self.kind != 'thd')
        self.register_row.setVisible(self.kind in ('mz', 'supermedo'))
