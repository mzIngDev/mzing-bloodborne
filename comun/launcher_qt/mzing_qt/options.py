# SPDX-License-Identifier: GPL-2.0-or-later
"""The settings the shared launcher shows, described once for both ports.

Each Option names where its value lives (store 'app': the launcher's settings.json; 'ini': the
game's bbport.ini) and its key, which may differ per port ({'linux': ..., 'windows': ...}); a port
missing from a dict, or from `platforms`, does not show the option. Choices are (value, text),
shared or per port. Values are kept as each port writes them (ini: strings; app: as JSON has them).
"""
from dataclasses import dataclass, field

BOTH = ('linux', 'windows')


@dataclass
class Option:
    key: object                 # str, or {platform: key}
    label: str
    help: str = ''
    kind: str = 'switch'        # switch, combo, spin, folder, text; tool: a row the port's tools make
    store: object = 'ini'      # 'ini' or 'app', or {platform: ...}
    choices: object = None      # [(value, text)], or {platform: [...]}; a str: a list the backend makes
                                # at run time (Backend.listed: 'monitors', 'gpus', 'gamepads')
    platforms: tuple = BOTH
    low: float = 0
    high: float = 1
    step: float = 1
    digits: int = 0
    scale: tuple = (1, 0)       # spin: shown = (stored - offset) / factor, as (factor, offset)
    on: object = '1'            # switch: the stored values for on and off
    off: object = '0'
    turns_off: str = ''         # switch: the switch it turns off when it goes on (one or the other)
    placeholder: str = ''       # text: shown while empty

    def key_for(self, platform):
        if platform not in self.platforms:
            return None
        return self.key.get(platform) if isinstance(self.key, dict) else self.key

    def store_for(self, platform):
        return self.store.get(platform) if isinstance(self.store, dict) else self.store

    def choices_for(self, platform):
        return self.choices.get(platform) if isinstance(self.choices, dict) else self.choices


@dataclass
class Action:
    """A row of buttons; each button's key names the window's handler (Window.act)."""
    label: str
    help: str = ''
    buttons: list = field(default_factory=list)   # [(key, text)]
    platforms: tuple = BOTH

    def key_for(self, platform):
        return 'action' if platform in self.platforms else None


@dataclass
class GroupSpec:
    title: str
    description: str = ''
    options: list = field(default_factory=list)


def app_switch(key, label, help='', platforms=BOTH, turns_off=''):
    return Option(key, label, help, store='app', on=True, off=False, platforms=platforms, turns_off=turns_off)


def app_combo(key, label, help, choices, platforms=BOTH):
    return Option(key, label, help, 'combo', store='app', choices=choices, platforms=platforms)


WINDOWS, LINUX = ('windows',), ('linux',)


OUTPUTS = [('1280x720', '1280×720 (16:9)'), ('1920x1080', '1920×1080 (16:9)'), ('2560x1440', '2560×1440 (16:9)'),
           ('3840x2160', '3840×2160 (16:9)'), ('2560x1080', '2560×1080 (21:9)'), ('3440x1440', '3440×1440 (21:9)'),
           ('3840x1600', '3840×1600 (21:9)'), ('5120x2160', '5120×2160 (21:9)'), ('3840x1080', '3840×1080 (32:9)'),
           ('5120x1440', '5120×1440 (32:9)')]
PRESETS = [('0', 'Native AA (×1.0)'), ('1', 'Quality (×1.5)'), ('2', 'Balanced (×1.7)'), ('3', 'Performance (×2)'),
           ('4', 'Ultra Performance (×3)')]
EFFECTS = [('effect_chromatic_aberration', 'Chromatic aberration', BOTH),
           ('effect_dof', 'Depth of field (DoF)', BOTH), ('effect_motion_blur', 'Motion blur', BOTH),
           ('effect_ssao', 'SSAO', BOTH), ('effect_game_aa', "The game's own anti-aliasing", WINDOWS), ('effect_bloom', 'Bloom', ('linux',)),
           ('effect_dynamic_shadows', 'Dynamic light shadows', BOTH),
           ('effect_ssr', 'SSR reflections (not in the original game)', BOTH)]

GRAPHICS = [
    GroupSpec('Settings for your PC', 'From the hardware check of this PC; every setting below stays yours to change',
              options=[Option('pc_settings', 'Settings for your PC', '', 'tool', platforms=WINDOWS)]),
    GroupSpec('Display', options=[
        Option('aspect_ratio', 'Aspect ratio', 'Wider than 16:9 sees more to the sides, taller more above and '
               'below; the UI keeps to the screen edges', 'combo', platforms=('linux',),
               choices=[('auto', 'Auto'), ('4:3', '4:3'), ('16:10', '16:10'), ('16:9', '16:9'), ('21:9', '21:9'),
                        ('32:9', '32:9')]),
        Option('output_res', 'Output resolution', 'The upscaler fills the frame; Steam Deck: 1280×800 (16:10)',
               'combo', choices={'linux': [('auto', 'Auto (by monitor)')] + OUTPUTS, 'windows': OUTPUTS}),
        Option('hud_position', 'HUD position (ultrawide)', 'How far toward the screen edges the HUD goes on a '
               'screen wider than 16:9', 'combo', platforms=('windows',),
               choices=[('100', 'Screen edges'), ('75', '75%'), ('50', 'Halfway'), ('25', '25%'),
                        ('0', 'Centred (16:9)')]),
        Option('fov_scale', 'Field of view', "0 the game's, 10 widest (half again); applies at once, also in the "
               "game's menu", 'spin', low=0, high=10, scale=(5, 100)),
        Option({'linux': 'display', 'windows': 'game_monitor'}, 'Monitor',
               'Where the game opens, in a window and in fullscreen', 'combo', store='app', choices='monitors'),
        app_switch('fullscreen', 'Fullscreen', turns_off='borderless_fullscreen'),
        app_switch('borderless_fullscreen', 'Borderless fullscreen', 'The game in a window without a frame over the '
                   'whole monitor: Alt+Tab is instant and other windows can be on top of it', WINDOWS,
                   turns_off='fullscreen'),
        app_switch('exclusive_fullscreen', 'Exclusive fullscreen', 'Fullscreen takes the display over instead of '
                   'covering the desktop: frames can arrive more evenly, but switching windows takes a moment', WINDOWS),
        app_combo('window_size', 'Window size', 'In a window: the size it opens at; you can still drag its edges',
                  [('output', 'Same as the output resolution'), ('last', 'As I left it'), ('custom', 'Custom size'),
                   ('game', 'As the game opens it')], WINDOWS),
        Option('window_custom', 'Custom window size', 'Width × height, for "Custom size"', 'text', store='app',
               platforms=WINDOWS, placeholder='1600x900'),
        app_combo('vrr', 'Variable refresh rate (VRR)', 'For a G-Sync or FreeSync display: no tearing and no V-Sync '
                  'lag. Turn G-Sync/FreeSync on in the NVIDIA/AMD control panel; fullscreen works best',
                  [('', 'Off'), ('1', 'On (G-Sync / FreeSync)')], WINDOWS),
        Option('present_mode', 'Present mode', '', 'combo', store='app',
               choices=[('Mailbox', 'Mailbox'), ('Fifo', 'FIFO (VSync)'), ('FifoRelaxed', 'FIFO Relaxed'),
                        ('Immediate', 'Immediate')]),
        app_switch('hdr', 'Allow HDR'),
        Option('display', 'Display type', 'Picture for a TV, a PC monitor (darker shadows) or a dark monitor', 'combo',
               choices=[('monitor', 'PC monitor'), ('tv', 'TV'), ('dark', 'Dark monitor')]),
        Option('camera_fade', 'Camera fade', 'Characters close to the camera turn see-through'),
        Option('sharp_ui', 'Sharp UI', 'Menus, HUD and text drawn at the output resolution instead of 1080p '
               'stretched up: much sharper at 1440p and 4K. From the next start, with live resolution changes off; '
               'not on ultrawide screens yet', platforms=WINDOWS),
        Option('live_resolution', 'Live resolution changes', 'Off: outputs other than 1080p are set by a patch at '
               'start (fastest). On: change output and preset in the game without a restart, at a cost', 'combo',
               platforms=WINDOWS, choices=[('auto', 'Auto (by graphics card)'), ('0', 'Off (faster)'),
                                           ('1', 'On (change without restarting)')]),
    ]),
    GroupSpec('Upscaler', 'Stored in bbport.ini; in game, change it in the menu (Insert or L3+R3)', [
        Option('upscaler', 'Upscaler', '', 'combo', choices={
            'linux': [('fsr4', 'FSR 4'), ('fsr411', 'FSR 4.1.1'), ('fsr3', 'FSR 3'), ('dlss', 'DLSS (NVIDIA RTX)'),
                      ('taa', 'TAA (native anti-aliasing)'), ('off', 'Off')],
            'windows': [('dlss', 'DLSS (NVIDIA GeForce RTX)'), ('fsr4', 'FSR 4 (best quality)'),
                        ('fsr412', 'FSR 4.1.2 (experimental)'), ('fsr411', 'FSR 4.1.1 (experimental)'),
                        ('fsr3', 'FSR 3.1 (every GPU)'), ('taa', 'TAA (native anti-aliasing)'), ('off', 'Off')]}),
        Option('fsr411_backend', 'FSR 4.1 backend', "Vulkan (fsr4vk), or AMD's DX12 library", 'combo',
               platforms=WINDOWS, choices=[('vk', 'Vulkan (fsr4vk)'), ('dx12', 'AMD DX12')]),
        Option('fsr4_assets', 'FSR 4 assets', "From FireBurn/Q2RTX on GitHub (built from AMD's MIT-licensed "
               'FidelityFX source), about 30 MB, into the fsr4_shaders folder of the port.', 'tool', platforms=WINDOWS),
        Option('fsr4vk', 'FSR 4.1.1 (experimental)', 'Download fsr4vk here. AMD DX12 is included.', 'tool',
               platforms=WINDOWS),
        Action('FSR 4.1.1 from your DLL', 'From amd_fidelityfx_upscaler_dx12.dll 4.1.x (OptiScaler\'s FSR4_LATEST, or a '
               'game with FSR 4.1); 4.1.2 also takes the AMD driver (Adrenalin .exe or amdxcffx64.dll). Needs '
               'GE-Proton 10+, Proton Experimental or Proton-CachyOS; 2 to 5 minutes. Press again to cancel',
               [('fsr411_dll', 'Choose DLL…'), ('fsr412_driver', 'Driver file (4.1.2)…')], LINUX),
        Option('dlss_library', 'DLSS: NVIDIA\'s library', '', 'tool', platforms=LINUX),
        Option('preset', 'Preset', '', 'combo', choices=PRESETS),
        Option('sharpen', 'Sharpening (RCAS)', "Without an upscaler too: over the game's AA or FXAA"),
        Option('sharpness', 'Sharpness', '', 'spin', low=0, high=1, step=0.05, digits=2),
        Option('object_motion', 'Object motion vectors', 'Less ghosting on characters; costs about 10% FPS'),
        Option('object_motion_cache', 'Motion-vector cache (experimental)', 'May solve general FSR FPS drops; uses '
               'extra VRAM. Requires object motion vectors. Applies at next game start.', platforms=WINDOWS),
        Option('show_fps', 'Show FPS'),
    ]),
    GroupSpec('FPS counter', 'One switch per line of the counter in the top right; also in the in-game menu', [
        *[Option(key, label, help, platforms=WINDOWS) for key, label, help in (
            ('show_frame_times', 'Frame time', 'The time between two frames'),
            ('show_latency', 'Render latency', 'From the game starting a frame to it being shown; Low latency '
             'lowers it'),
            ('show_vram', 'Video memory (VRAM)', ''), ('show_gpu', 'GPU usage', ''), ('show_cpu', 'CPU usage', ''),
            ('show_ram', 'RAM usage', ''), ('show_fps_graph', 'Frame time graph', ''))],
        Option('counter_colors', 'Value colours', 'Colour-coded shows at a glance how each value stands', 'combo',
               platforms=WINDOWS, choices=[('1', 'Colour-coded (green, orange, red)'), ('0', 'Plain (grey)')]),
    ]),
    GroupSpec('Frame rate', options=[
        Option('fps_mode', 'Mode', 'Which frame rate patch to apply to the game', 'combo', store='app',
               choices=[('uncap', 'Unlocked (patch)'), ('60', '60'), ('90', '90'), ('30', '30 (as on PS4)')]),
        # Linux keeps DLSS's 2x/3x/4x in two keys (frame_generation=dlss, frame_generation_multiplier): a row of its own.
        Option('frame_generation', 'Frame generation', "Frames between the game's frames. FSR 3.1: any GPU, "
               'experimental. DLSS: GeForce RTX 40 or newer; 3x and 4x, RTX 50', 'tool', platforms=LINUX),
        Option({'windows': 'frame_gen'}, 'Frame generation',
               'Frames between the game\'s frames', 'combo', platforms=WINDOWS, choices={
                   'windows': [('off', 'Off'), ('fsr3', 'AMD FSR 3.1 Frame Generation (any GPU)'),
                               ('fsr401', 'AMD ML-FG 4.0.1 (RX 9000, experimental)'),
                               ('fsr402', 'AMD ML-FG 4.0.2 (RX 9000, experimental)'),
                               ('dlss', 'NVIDIA DLSS Frame Generation (RTX 40/50)')]}),
        Option('fps_limit', 'FPS limit', "0: no limit. Above 120 FPS the game's movement may break: running and "
               'rolls slow down', 'spin', store='app', platforms=LINUX, low=0, high=480),
        app_combo('frame_cap', 'FPS limit', "Above 120 FPS the game's movement may break: running and rolls slow down",
                  [('', 'Auto (display refresh, max 120)'), ('60', '60'), ('90', '90'), ('120', '120'),
                   ('144', '144  ⚠'), ('165', '165  ⚠'), ('240', '240  ⚠'), ('0', 'No limit  ⚠')], WINDOWS),
        Option('frame_gen_multiplier', 'Multiplier', '', 'combo', platforms=('windows',),
               choices=[('2', '2×'), ('3', '3× (DLSS on RTX 50)'), ('4', '4× (DLSS on RTX 50)')]),
        Option('frame_gen_fit_display', 'Fit to display refresh', 'Frame generation keeps to the screen\'s '
               'refresh rate', platforms=('windows',)),
    ]),
    GroupSpec('Performance', options=[
        Option('low_latency', 'Low latency (NVIDIA Reflex / AMD Anti-Lag 2)', 'Fewer frames queue up before the '
               'graphics card: less input lag. NVIDIA: driver 550 or newer', 'combo', platforms=LINUX,
               choices=[('on', 'On'), ('boost', 'On + Boost'), ('off', 'Off')]),
        app_combo('low_latency', 'Low latency (NVIDIA Reflex / AMD Anti-Lag 2)', 'Less input lag: each frame starts '
                  'just in time. Boost keeps the GPU clocks up', [('auto', 'Auto (NVIDIA: On + Boost)'),
                                                                  ('off', 'Off'), ('on', 'On'),
                                                                  ('boost', 'On + Boost')], WINDOWS),
        app_combo('frames_ahead', 'Frames ahead of the GPU', '1 keeps frame pacing even; more can raise FPS when the '
                  'graphics card is the limit', [('', '1 (default)'), ('2', '2'), ('0', 'Unbounded')], WINDOWS),
        app_combo('early_submit', 'Send frames to the GPU in parts', 'About 2 ms less lag; a little more CPU. Turn '
                  'it off if you see flickering or missing objects. Not on Radeon cards',
                  [('', 'Off'), ('1', 'On (about 2 ms less lag)')], WINDOWS),
        app_combo('async_pipelines', 'New shaders while playing', 'In the background: a new place does not stutter '
                  'while its shaders are compiled; things drawn with them appear a moment later',
                  [('', 'In the background (no stutter)'), ('0', 'Wait for each (exact)')], WINDOWS),
        app_combo('draw_pipe', 'Two-stage GPU pipeline', '20–30% faster; turn it off if the game is unstable',
                  [('', 'Auto (on with 8 or more CPU threads)'), ('1', 'On'), ('0', 'Off (steadier, slower)')],
                  ('linux', 'windows')),
        Option('readbacks', 'GPU data read by the CPU', '', 'combo', store='app', choices={
            'linux': [('', 'Soft (default)'), ('0', 'Off (faster; characters may warp)'),
                      ('2', 'Exact (slowest, for finding bugs)')],
            'windows': [('', 'Soft (default)'), ('2', 'Exact (slowest, for finding bugs)')]}),
        app_combo('low_vram', 'Low-VRAM profile', 'A larger texture budget and, at 1080p with an upscaler, a smaller '
                  'scene from the start', [('', 'Auto (cards up to 6 GB)'), ('1', 'On'), ('0', 'Off')], WINDOWS),
        app_switch('vram_warning', 'Warn when video memory runs low', 'Off: no "Video memory is running low" banner '
                   'in the game', WINDOWS),
    ]),
    GroupSpec('Game effects', 'Game patches; they apply when the game starts', [
        Option('model_lod', 'Model detail', '', 'combo',
               choices=[('0', 'As in the game'), ('-2', 'Highest (−2)'), ('1', 'Lower (1)'), ('2', 'Lowest (2)')]),
        Option('texture_quality', 'Texture quality', 'Large textures in video memory', 'combo', platforms=('linux',),
               choices=[('auto', 'Auto'), ('full', 'Full'), ('half', 'Half'), ('quarter', 'Quarter')]),
        Option('anti_aliasing', 'Anti-aliasing', '', 'combo', platforms=('linux',),
               choices=[('auto', 'Auto'), ('game', "The game's own"), ('fxaa', 'FXAA2_GS'), ('smaa', 'SMAA'),
                        ('off', 'Off')]),
        Option('vbao', 'GT-VBAO ambient occlusion', "Instead of the game's SSAO (needs SSAO on)", platforms=('linux',)),
        *[Option(key, label, platforms=platforms) for key, label, platforms in EFFECTS],
    ]),
]

CONTROLS = [
    GroupSpec('Gamepad', options=[
        Option('play_with', 'You play with', 'Keyboard and mouse turns the mouse camera on and uses the Dark Souls III '
               'layout (asked first if you changed keys yourself). Controller turns the mouse camera off, so the game '
               'leaves the pointer alone. Keys and controller buttons keep working either way.', 'tool',
               platforms=WINDOWS),
        Option('gamepad', 'Controller', 'The chosen one is taken as soon as it connects', 'combo', store='app',
               platforms=LINUX, choices='gamepads'),
        Option('button_prompts', 'Button prompts', '', 'combo',
               choices=[('auto', 'Automatic (by controller)'), ('playstation', 'PlayStation'), ('xbox', 'Xbox'),
                        ('switch', 'Nintendo Switch'), ('keyboard', 'Keyboard and mouse')]),
        Option('pad_test', 'Controller test', 'Press the buttons: what lights up here reaches the game.', 'tool',
               platforms=WINDOWS),
        Option('pad_bindings', 'Gamepad buttons', 'Which button does what; applies when the game starts', 'tool'),
        Option('ab_swap', 'Swap A and B', 'For Nintendo-style controllers: confirm on A, cancel on B. Applies when '
               'the game starts', 'tool', platforms=LINUX),
        Option('lightbar', "Controller light bar colour", "DualShock 4 and DualSense; off: the player's colour. "
               'Applies when the game starts', 'tool', platforms=LINUX),
        Option('pad_swap_sticks', 'Swap the sticks', platforms=('linux',)),
        Option('pad_invert_look_x', 'Invert the controller camera horizontally', platforms=('linux',)),
        Option('pad_invert_look_y', 'Invert the controller camera vertically', platforms=('linux',)),
        Option('pad_camera_diagonal', 'Even camera speed on diagonals', platforms=('linux',)),
        Option('camera_speed_x', 'Stick camera speed, horizontal', '', 'spin', platforms=('linux',),
               low=0.25, high=3, step=0.05, digits=2),
        Option('camera_speed_y', 'Stick camera speed, vertical', '', 'spin', platforms=('linux',),
               low=0.25, high=3, step=0.05, digits=2),
        Option('pad_deadzone', 'Stick dead zone (%)', 'How far a stick moves before it counts', 'spin', store='app',
               platforms=LINUX, low=0, high=50),
        app_switch('gestures_no_motion', 'Gestures menu without motion-control icons', platforms=LINUX),
        Option('menu_pad_hold_ms', 'Port menu with L3 + R3', 'How long both sticks are held to open the port\'s '
               'menu; Insert always opens it', 'combo', platforms=LINUX,
               choices=[('800', 'Hold 0.8 s'), ('2000', 'Hold 2 s'), ('0', 'Off (Insert only)')]),
        app_combo('menu_pad', 'In-game menu on the controller', '', [('l3+r3', 'L3 + R3 (press both sticks)'),
                  ('back+start', 'Select + Start (View + Menu)'), ('off', 'Off')], WINDOWS),
    ]),
    GroupSpec('Keyboard and mouse', options=[
        Option('keyboard_layout', 'Keyboard layout', 'Keys you assigned are kept', 'combo', platforms=LINUX,
               choices=[('0.7', 'bbport 0.7 (Dark Souls III)'), ('classic', 'Classic (Linux versions)')]),
        app_combo('menu_key', 'In-game menu key', '', [(k, k) for k in ('Insert', 'Home', 'End', 'Delete')] +
                  [('PageUp', 'Page Up'), ('PageDown', 'Page Down')] +
                  [(f'F{n}', f'F{n}') for n in range(1, 13) if n not in (7, 8, 9)] + [('none', 'No key')], WINDOWS),
        Option('key_bindings', 'Keys and mouse buttons', 'Which key does what; applies when the game starts', 'tool'),
        Option('ds3_layout', 'Layout', 'WASD, Space to dodge, left click / Shift + left click to attack, right click / '
               'Shift + right click (or Ctrl) for the off hand, E interact, R item, F vial, Q lock on, Tab or Esc menu, '
               'and the 1:1 mouse camera. Replaces the keyboard and mouse bindings; the controller keeps its own.',
               'tool', platforms=WINDOWS),
        *[Option({'windows': f'mouse_{key}'}, label, help, 'tool', platforms=WINDOWS, low=low, high=high)
          for key, label, help, low, high in (
              ('enabled', 'Enable mouse look', 'F7 also toggles this in-game, instantly; F8 reloads these settings '
               'without restarting.', 0, 1),
              ('stick', 'Mouse controls', '', 0, 1),
              ('camera', 'Camera', "Direct turns the game's camera by exact angles: no stick acceleration or "
               'turn-speed cap. While locked on, moving the mouse switches target.', 0, 1),
              ('camera_sensitivity', 'Sensitivity (direct)', 'How far the direct camera turns per mouse movement '
               '(1.00 = 900 counts per radian).', 0.1, 5),
              ('speed', 'Sensitivity (stick)', 'How fast the camera turns for a given mouse movement in stick '
               'emulation.', 0.1, 5),
              ('speed_offset', 'Minimum turn speed (stick)', 'A constant added on top of sensitivity; raises the '
               'floor for slow movements without affecting fast ones as much.', 0, 1),
              ('sensitivity_y', 'Vertical sensitivity', 'Up and down as a multiple of left and right (1.00 = the '
               'same).', 0.1, 3),
              ('invert_x', 'Invert horizontal', '', 0, 1),
              ('invert_y', 'Invert vertical', 'Vertical sensitivity and inverting apply to both camera modes.', 0, 1))],
        Option('mouse_look', 'Mouse look', 'A click in the game window takes the mouse, F1 releases it',
               platforms=('linux',)),
        Option('mouse_sensitivity', 'Mouse sensitivity', '', 'spin', platforms=('linux',),
               low=0.1, high=5, step=0.05, digits=2),
        Option('mouse_invert_y', 'Invert mouse Y axis', platforms=('linux',)),
        Option('mouse_invert_x', 'Invert mouse X axis', platforms=('linux',)),
    ]),
]

def folder(key, label, help=''):
    return Option(key, label, help, 'folder', store='app')


SETUP = [
    GroupSpec('Game', 'The decrypted game (CUSA03173 or another region), its add-ons and your saves', [
        folder('game_dir', 'Game folder', 'The folder with eboot.bin'),
        folder('dlc_dir', 'Add-ons folder', 'The Old Hunters; empty: none'),
        folder('user_dir', 'Saves folder', 'Empty: the launcher\'s own'),
        Action('Install from PKG', 'The game, its update and add-ons from .pkg files', [('pkg', 'Choose files…')],
               LINUX),
    ]),
    GroupSpec('Languages', options=[
        Option('ui_language', 'Launcher language', '', 'combo', store='app', choices={
            'linux': [('', 'System'), ('ru', 'Русский'), ('en', 'English'), ('pt_BR', 'Português (Brasil)'),
                      ('es', 'Español'), ('it', 'Italiano'), ('fr', 'Français'), ('de', 'Deutsch'),
                      ('zh_CN', '简体中文')],
            'windows': [('', 'System'), ('en', 'English'), ('ru', 'Русский'), ('ar', 'العربية'), ('es', 'Español'),
                        ('pt', 'Português (Brasil)'), ('fr', 'Français'), ('de', 'Deutsch'), ('it', 'Italiano'),
                        ('pl', 'Polski'), ('tr', 'Türkçe'), ('zh', '简体中文'), ('ja', '日本語'), ('ko', '한국어')]}),
        Option('language', 'Game language', "The console's system language, which the game follows", 'combo',
               store='app', choices={
                   'linux': [('', 'System'), ('1', 'English'), ('8', 'Русский'), ('0', '日本語'), ('2', 'Français'),
                             ('3', 'Español'), ('20', 'Español (Latinoamérica)'), ('4', 'Deutsch'),
                             ('5', 'Italiano')],
                   'windows': [('1', 'English'), ('8', 'Русский'), ('0', '日本語'), ('2', 'Français'),
                               ('3', 'Español'), ('4', 'Deutsch'), ('5', 'Italiano'), ('9', '한국어'),
                               ('10', '繁體中文'), ('11', '简体中文'), ('17', 'Português (Brasil)')]}),
        Option('game_text_language', 'Game text', '', 'combo', platforms=('linux',),
               choices=[('auto', 'As the game picks'), ('enus', 'English (US)'), ('engb', 'English (UK)'),
                        ('ruru', 'Русский'), ('jajp', '日本語'), ('frfr', 'Français'), ('itit', 'Italiano'),
                        ('dede', 'Deutsch'), ('eses', 'Español'), ('esar', 'Español (Latinoamérica)'),
                        ('ptbr', 'Português (Brasil)'), ('ptpt', 'Português'), ('nlnl', 'Nederlands'),
                        ('plpl', 'Polski'), ('dadk', 'Dansk'), ('nono', 'Norsk'), ('fifi', 'Suomi'),
                        ('svse', 'Svenska'), ('trtr', 'Türkçe'), ('zhcn', '中文（简体）'), ('zhtw', '中文（繁體）'),
                        ('kokr', '한국어')]),
        Option({'linux': 'game_voice_language', 'windows': 'voice_language'}, 'Voices', '', 'combo',
               store={'linux': 'ini', 'windows': 'app'}, choices={
                   'linux': [('auto', 'As the game picks'), ('engb', 'English'), ('jajp', '日本語'), ('frfr', 'Français'),
                             ('itit', 'Italiano'), ('dede', 'Deutsch'), ('eses', 'Español'),
                             ('esar', 'Español (Latinoamérica)'), ('ptbr', 'Português (Brasil)')],
                   'windows': [('auto', 'As the game picks'), ('eng', 'English'), ('ptb', 'Português (Brasil)'),
                               ('ded', 'Deutsch'), ('esa', 'Español (América)'), ('ese', 'Español (España)'),
                               ('frf', 'Français'), ('iti', 'Italiano'), ('jaj', '日本語')]}),
    ]),
    GroupSpec('Saves', options=[
        app_switch({'linux': 'saves_auto_backup', 'windows': 'auto_backup'}, 'Back up the saves before each start',
                   'In savedata-backups'),
        Option('saves_auto_backup_keep', 'Backups kept', 'The oldest go', 'spin', store='app', platforms=LINUX,
               low=1, high=50),
        app_switch('exit_backup', 'Back up the saves when the game closes', platforms=WINDOWS),
        Action('Export saves', 'Into a .zip: a backup, or the saves for another computer',
               [('saves_export', 'Export…')], LINUX),
        Action('Import saves', 'From shadPS4, another port, a decrypted PS4 copy or a .zip exported here',
               [('saves_import_folder', 'From a folder…'), ('saves_import_zip', 'From a .zip…')], LINUX),
    ]),
    GroupSpec('Playing', options=[
        Option('player_name', 'Player name', 'The name the game shows for you', 'text', store='app',
               platforms=WINDOWS),
        app_switch({'linux': 'discord', 'windows': 'discord_status'}, "Show what I'm playing on Discord",
                   'Where you are or the boss, your build, level and co-op'),
        app_switch('discord_stats', "Show my hunter's stats on Discord", platforms=WINDOWS),
        app_switch('steam_overlay', 'Steam overlay', "Steam's button, FPS counter and screenshots when the game "
                   'starts from Steam', LINUX),
        Action('Add to Steam', 'The game in the Steam library starts at once, with these settings',
               [('steam', 'Add')]),
        app_combo('on_play', 'When the game starts', '', [('stay', 'Keep the launcher open'),
                  ('minimize', 'Minimize it'), ('close', 'Close it')], WINDOWS),
        app_switch('reopen_after_game', 'Open the launcher again when the game closes', 'With "Minimize it"',
                   WINDOWS),
    ]),
    GroupSpec('Launcher', options=[
        app_switch('check_updates', 'Check for updates', 'When the launcher opens; a newer version shows a pop-up'),
        app_switch('minimize_to_tray', 'Minimize to the system tray', 'Minimized, the launcher leaves the task bar for '
                   'an icon next to the clock: click it to open the launcher again.', WINDOWS),
        Action('Shortcut', 'Start the game from your desktop or the applications menu', {
            'linux': [('shortcut_menu', 'Applications menu'), ('shortcut_desktop', 'Desktop')],
            'windows': [('shortcut_menu', 'Start menu'), ('shortcut_desktop', 'Desktop')]}),
        Action('Classic launcher', {'linux': 'The previous launcher; this one closes',
                                    'windows': 'The previous launcher, with what this one does not have yet (the '
                                               'benchmark, the first-start guide); this one closes'}, [('classic', 'Open')]),
    ]),
]

ADVANCED = [
    GroupSpec('Game', options=[
        Option('skip_intro', 'Skip the start-up logos'),
        Option('mute_unfocused', 'Mute when the window is in the background'),
        Option('debug_camera', 'Free camera (Cross + L3)'),
        Option('debug_menu', 'Debug menu (touchpad left / Tab; needs the fonts)'),
    ]),
    GroupSpec('Tweaks', 'Game patches; they apply when the game starts', [
        Option('tweak_no_rally', 'No Rally', 'Attacks give no health back'),
        Option('tweak_camera_distance', 'Camera further away'),
        Option('tweak_no_camera_rotation', 'No automatic camera turn',
               'The camera does not turn by itself as you move; the stick and lock-on still work'),
        Option('tweak_easy_run', 'Run with less stick tilt', 'About 70% tilt runs, not 90%'),
        Option('tweak_ragdoll', 'Dark Souls body physics', 'Bodies and things fly from hits'),
        Option('tweak_circle_confirm', 'Circle confirms', 'Japanese buttons: Circle confirms, Cross goes back',
               platforms=('windows',)),
        Option('quit_to_desktop', 'Quit to Desktop', 'In the title menu and in the System menu', platforms=WINDOWS),
        Option('pc_menu', 'PC Settings in the System menu', 'Graphics, frame rate, effects and camera in the game',
               platforms=WINDOWS),
        Option('rebirth', 'Rebirth at the Doll', "Back to your origin's attributes for 5 Insight, levels regained "
               'free', platforms=WINDOWS),
        Option('steady_cloth', 'Cloth as on PS4', 'At higher frame rates capes and coats hang and move as at 30 FPS',
               platforms=WINDOWS),
    ]),
    GroupSpec('Loading and smoothness', "bbhost's game patches; they apply when the game starts", [
        Option('tweak_quick_reentry', 'Quick loading after death', 'Loading after a death or a lamp trip lasts as long '
               'as the area takes (2–3 s), not at least 12 s', platforms=LINUX),
        Option('tweak_fast_deflate', 'No stutter every ~50 s', "The game packs the player's record faster: the ~23 ms "
               'stutter every 50 s or so goes', platforms=LINUX),
        Option('tweak_post_processors', 'Third resource thread', 'Three resource threads during play, not two. '
               'Experimental', platforms=LINUX),
    ]),
    GroupSpec('Cheats', options=[
        Option('cheat_no_death', 'Immortal', 'Damage lands, but health stays at 1 or more'),
        Option('cheat_stealth', 'Invisible', 'Enemies do not see you until you attack'),
        Option('cheat_silent', 'Silent', 'Enemies do not hear you, but see you'),
        Option('cheat_rally_no_decay', 'Rally does not fade'),
        Option('cheat_enemy_control', 'Control an enemy', 'R3: control the target, L3: back. Not with the free '
               'camera'),
        Action('Respec', 'The same points placed anew; the saves from before are kept in the backups',
               [('respec', 'Respec a character…')], WINDOWS),
    ]),
]

ADVANCED.insert(0, GroupSpec('This PC', options=[
    Option('gpu', 'Graphics card', 'On a laptop with two: the dedicated one; applies when the game starts', 'combo',
           store='app', platforms=LINUX, choices='gpus'),
    Action('Shader cache', 'Clear it if the picture breaks after a driver update; it is built again',
           [('cache_clear', 'Clear')], LINUX),
    app_switch('skip_network_choice', 'Skip the "online / offline" choice', 'The game opens its main menu at once: '
               'online when online play is on, offline otherwise (game patch)', LINUX),
]))
ADVANCED.append(GroupSpec('For developers', options=[
    app_switch('mangohud', 'MangoHud', platforms=LINUX),
    app_switch('save_log', 'Save the log and stats to a file', 'In the data folder\'s logs: to look into stutters '
               'and crashes', LINUX),
    app_switch('crash_diag', 'Crash diagnostics', "Checks the game's heap and records writes to its memory; a "
               'little slower', LINUX),
    app_switch('frame_stats', 'Frame stats in the log', platforms=BOTH),
    app_switch('gpu_profile', 'GPU profile in the log', platforms=BOTH),
    app_switch('vk_validation', 'Vulkan validation layers', 'Much slower', BOTH),
    Option('extra_env', 'Extra variables', 'NAME=value, separated by spaces', 'text', store='app', platforms=BOTH),
    Action('Benchmark for bug reports', 'A fixed route in Cathedral Ward with your settings (about 3 minutes): one '
           'zip to send', [('bug_benchmark', 'Start')], WINDOWS),
]))

MODS = [
    GroupSpec('Mods', 'Folders of your mods folder, each with dvdroot_ps4 (or chr/, parts/, ...) inside', [
        app_switch('mods_enabled', 'Load mods', 'Off: the game as it is, with the included mods only'),
        folder('mods_dir', 'Mods folder', 'Empty: the launcher\'s own'),
        folder('patches_dir', 'Patches folder', 'Empty: the launcher\'s own'),
    ]),
    GroupSpec("Map (Hunter's Atlas)", 'Made from your game files once (about 600 MB, a few minutes)', [
        app_switch('atlas', 'Map in the game', platforms=LINUX),
        app_switch('atlas_travel', 'Travel to lamps from the map', platforms=LINUX),
        app_switch('atlas_items', 'Items on the map', platforms=LINUX),
        Action('Maps', 'Press Prepare again to cancel while they are made',
               [('atlas_prepare', 'Prepare'), ('atlas_delete', 'Delete')], LINUX),
    ]),
    GroupSpec('Included mods', 'Mods that come with mzing, laid under your own mods', [
        Option('ui_2k', 'Mz UI 2K', 'Sharper menus, icons and item pictures for 1440p and 4K. Downloads its '
               'textures (165 MB) the first time; applies when the game starts'),
        app_switch('jump_on_l3', 'Jump on L3 (mod)', 'L3 jumps, R1 in the air attacks, and you can let go of '
                   'ladders. "Jump on L3 - Modern" by its author on Nexus Mods (nexusmods.com/bloodborne/mods/156); support '
                   'them at ko-fi.com/n3r4_'),
    ]),
]

COOP = [
    GroupSpec('Local co-op', 'Several games on this PC, one for each player, each in its part of the screen and with '
              "its own controller. Player 1 plays with the launcher's settings; the others have their own saves and "
              "bbport.ini (a copy of player 1's settings), with no online play or Discord. The windows are placed "
              'through X11 (on Wayland, XWayland)', [
        Option('coop_players', 'Players', '', 'spin', store='app', low=2, high=4, platforms=LINUX),
        app_combo('coop_layout', 'Layout', 'Three and four players always take the quarters of the screen',
                  [('rows', 'One above the other'), ('columns', 'Side by side')], LINUX),
        Option('coop_display', 'Monitor', '', 'combo', store='app', choices='coop_monitors', platforms=LINUX),
        app_switch('coop_sound_first_only', 'Sound from player 1 only', 'Otherwise every game sounds at once', LINUX),
        Option('coop_controllers', 'Controllers', 'The keyboard player in menus: I, J, K, L are the arrows, Space '
               'confirms, left Shift goes back', 'tool', platforms=LINUX),
        Action("Copy player 1's saves", "Their characters to another player; that player's saves are first copied "
               'to their savedata-backups', [('coop_saves_2', 'To player 2'), ('coop_saves_3', 'To player 3'),
                                            ('coop_saves_4', 'To player 4')], LINUX),
        Action('Play together', 'Player 1 starts first, the others a few seconds apart',
               [('coop_play', 'Play together')], LINUX),
    ]),
    # Seamless co-op's host rules (bbport_yharnam), as the Tk launcher's Seamless co-op page has them.
    GroupSpec('Host rules', "The team leader's rules count for the whole team. Changes count from the next start.", [
        app_combo('yt_enemies', 'Enemies', 'Harder: enemy health ×3, damage ×1.5, poise ×3 (a bit harder: ×1.5, '
                  '×1.25, ×1.5; much harder: ×5, ×2, ×5). Auto goes up to Harder for a full team.',
                  [('off', 'Normal'), ('auto', 'Auto: stronger with each hunter on the same map'),
                   ('bit', 'A bit harder'), ('on', 'Harder'), ('much', 'Much harder'), ('custom', 'Custom')], WINDOWS),
        *[Option(key, label, "Custom: your own, each from 1 (the game's own) to 10.", 'spin', store='app', low=1,
                 high=10, step=0.25, digits=2, platforms=WINDOWS)
          for key, label in (('yt_custom_hp', 'Health ×'), ('yt_custom_damage', 'Damage ×'),
                             ('yt_custom_poise', 'Poise ×'))],
        app_combo('yt_tempo', 'Boss tempo', "Bosses rest less between their attacks and turn faster; their moves and "
                  "damage stay the game's.", [('', "Vanilla: the game's own"),
                                               ('aggressive', 'Aggressive: half the pauses, turns ×1.3'),
                                               ('relentless', 'Relentless: a quarter of the pauses, turns ×1.6')],
                  WINDOWS),
        app_switch('yt_rot', 'Rot: each real death adds a penalty (up to 5)',
                   'A lamp, a level up, a boss, your killer or your bloodstain takes it away.', WINDOWS),
        app_switch('yt_travel', 'Travel together',
                   'A lamp or headstone asks to take the whole team with you. Off: everyone travels on their own.',
                   WINDOWS),
        app_switch('yt_vote', 'With a vote', 'The team has 20 s; one No stops the trip.', WINDOWS),
        app_switch('yt_revive', 'Revival: a fallen hunter goes down and teammates strike them back up',
                   'Off: a fallen hunter dies for real, as in the normal game.', WINDOWS),
        Action('Seamless co-op shortcuts', 'Seamless co-op straight away, with its own characters: a desktop '
               'shortcut and a Steam entry beside the normal game\'s',
               [('seamless_shortcut', 'Desktop'), ('seamless_steam', 'Steam')], WINDOWS),
    ]),
]

PAGES = {'mods': MODS, 'graphics': GRAPHICS, 'controls': CONTROLS, 'setup': SETUP, 'advanced': ADVANCED}
