# SPDX-License-Identifier: GPL-2.0-or-later
"""The Multiplayer page: online play, the server, its account, shadNet personalizado, seamless co-op
and the connection, on each port's own settings (backend.py)."""
import webbrowser

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLineEdit, QPushButton, QVBoxLayout, QWidget

from .i18n import tr
from .widgets import Combo, Group, Row, Stepper, Switch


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

        self.thd_group = Group("The Hunter's Dream", 'Its account is a Discord sign-in: for now, sign in from '
                                                     'the current launcher; this one keeps it')
        lay.addWidget(self.thd_group)

        self.own_group = Group('shadNet personalizado', 'The server of your own (shadnet-p2p) or a friend\'s')
        own_keys = [('online_server', 'Server address', 'host:port; without a port, 31313'),
                    ('online_webapi', 'WebAPI address', 'Empty: the server\'s port 31315')]
        if platform == 'windows':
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
        lay.addWidget(net)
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
