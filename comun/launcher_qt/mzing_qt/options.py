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
    kind: str = 'switch'        # switch, combo, spin
    store: str = 'ini'
    choices: object = None      # [(value, text)], or {platform: [...]}
    platforms: tuple = BOTH
    low: float = 0
    high: float = 1
    step: float = 1
    digits: int = 0
    scale: tuple = (1, 0)       # spin: shown = (stored - offset) / factor, as (factor, offset)
    on: object = '1'            # switch: the stored values for on and off
    off: object = '0'

    def key_for(self, platform):
        if platform not in self.platforms:
            return None
        return self.key.get(platform) if isinstance(self.key, dict) else self.key

    def choices_for(self, platform):
        return self.choices.get(platform) if isinstance(self.choices, dict) else self.choices


@dataclass
class GroupSpec:
    title: str
    description: str = ''
    options: list = field(default_factory=list)


def app_switch(key, label, help='', platforms=BOTH):
    return Option(key, label, help, store='app', on=True, off=False, platforms=platforms)


OUTPUTS = [('1280x720', '1280×720 (16:9)'), ('1920x1080', '1920×1080 (16:9)'), ('2560x1440', '2560×1440 (16:9)'),
           ('3840x2160', '3840×2160 (16:9)'), ('2560x1080', '2560×1080 (21:9)'), ('3440x1440', '3440×1440 (21:9)'),
           ('3840x1600', '3840×1600 (21:9)'), ('5120x2160', '5120×2160 (21:9)'), ('3840x1080', '3840×1080 (32:9)'),
           ('5120x1440', '5120×1440 (32:9)')]
PRESETS = [('0', 'Native AA (×1.0)'), ('1', 'Quality (×1.5)'), ('2', 'Balanced (×1.7)'), ('3', 'Performance (×2)'),
           ('4', 'Ultra Performance (×3)')]
EFFECTS = [('effect_chromatic_aberration', 'Chromatic aberration', BOTH),
           ('effect_dof', 'Depth of field (DoF)', BOTH), ('effect_motion_blur', 'Motion blur', BOTH),
           ('effect_ssao', 'SSAO', BOTH), ('effect_bloom', 'Bloom', ('linux',)),
           ('effect_dynamic_shadows', 'Dynamic light shadows', BOTH),
           ('effect_ssr', 'SSR reflections (not in the original game)', BOTH)]

GRAPHICS = [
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
        app_switch('fullscreen', 'Fullscreen'),
        Option('present_mode', 'Present mode', '', 'combo', store='app',
               choices=[('Mailbox', 'Mailbox'), ('Fifo', 'FIFO (VSync)'), ('FifoRelaxed', 'FIFO Relaxed'),
                        ('Immediate', 'Immediate')]),
        app_switch('hdr', 'Allow HDR'),
        Option('display', 'Display', 'Picture for a TV, a PC monitor (darker shadows) or a dark monitor', 'combo',
               choices=[('monitor', 'PC monitor'), ('tv', 'TV'), ('dark', 'Dark monitor')]),
        Option('camera_fade', 'Camera fade', 'Characters close to the camera turn see-through'),
    ]),
    GroupSpec('Upscaler', 'Stored in bbport.ini; in game, change it in the menu (Insert or L3+R3)', [
        Option('upscaler', 'Upscaler', '', 'combo', choices={
            'linux': [('fsr4', 'FSR 4'), ('fsr411', 'FSR 4.1.1'), ('fsr3', 'FSR 3'), ('dlss', 'DLSS (NVIDIA RTX)'),
                      ('taa', 'TAA (native anti-aliasing)'), ('off', 'Off')],
            'windows': [('dlss', 'DLSS (NVIDIA GeForce RTX)'), ('fsr4', 'FSR 4 (best quality)'),
                        ('fsr412', 'FSR 4.1.2 (experimental)'), ('fsr411', 'FSR 4.1.1 (experimental)'),
                        ('fsr3', 'FSR 3.1 (every GPU)'), ('taa', 'TAA (native anti-aliasing)'), ('off', 'Off')]}),
        Option('preset', 'Preset', '', 'combo', choices=PRESETS),
        Option('sharpen', 'Sharpening (RCAS)', "Without an upscaler too: over the game's AA or FXAA"),
        Option('sharpness', 'Sharpness', '', 'spin', low=0, high=1, step=0.05, digits=2),
        Option('object_motion', 'Object motion vectors', 'Less ghosting on characters; costs about 10% FPS'),
        Option('show_fps', 'Show FPS'),
    ]),
    GroupSpec('Frame rate', options=[
        Option('fps_mode', 'Mode', 'Which frame rate patch to apply to the game', 'combo', store='app',
               choices=[('uncap', 'Unlocked (patch)'), ('60', '60'), ('90', '90'), ('30', '30 (as on PS4)')]),
        Option({'linux': 'frame_generation', 'windows': 'frame_gen'}, 'Frame generation',
               'Frames between the game\'s frames', 'combo', choices={
                   'linux': [('off', 'Off'), ('dlss2', 'DLSS 2x (NVIDIA RTX 40/50)'), ('dlss3', 'DLSS 3x (NVIDIA RTX 50)'),
                             ('dlss4', 'DLSS 4x (NVIDIA RTX 50)')],
                   'windows': [('off', 'Off'), ('fsr3', 'AMD FSR 3.1 Frame Generation (any GPU)'),
                               ('fsr401', 'AMD ML-FG 4.0.1 (RX 9000, experimental)'),
                               ('fsr402', 'AMD ML-FG 4.0.2 (RX 9000, experimental)'),
                               ('dlss', 'NVIDIA DLSS Frame Generation (RTX 40/50)')]}),
        Option('frame_gen_multiplier', 'Multiplier', '', 'combo', platforms=('windows',),
               choices=[('2', '2×'), ('3', '3× (DLSS on RTX 50)'), ('4', '4× (DLSS on RTX 50)')]),
        Option('frame_gen_fit_display', 'Fit to display refresh', 'Frame generation keeps to the screen\'s '
               'refresh rate', platforms=('windows',)),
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
        Option('button_prompts', 'Button prompts', '', 'combo',
               choices=[('auto', 'Automatic (by controller)'), ('playstation', 'PlayStation'), ('xbox', 'Xbox'),
                        ('switch', 'Nintendo Switch'), ('keyboard', 'Keyboard and mouse')]),
        Option('pad_swap_sticks', 'Swap the sticks', platforms=('linux',)),
        Option('pad_invert_look_x', 'Invert the controller camera horizontally', platforms=('linux',)),
        Option('pad_invert_look_y', 'Invert the controller camera vertically', platforms=('linux',)),
        Option('pad_camera_diagonal', 'Even camera speed on diagonals', platforms=('linux',)),
        Option('camera_speed_x', 'Stick camera speed, horizontal', '', 'spin', platforms=('linux',),
               low=0.25, high=3, step=0.05, digits=2),
        Option('camera_speed_y', 'Stick camera speed, vertical', '', 'spin', platforms=('linux',),
               low=0.25, high=3, step=0.05, digits=2),
    ]),
    GroupSpec('Keyboard and mouse', options=[
        Option('mouse_look', 'Mouse look', 'A click in the game window takes the mouse, F1 releases it',
               platforms=('linux',)),
        Option('mouse_sensitivity', 'Mouse sensitivity', '', 'spin', platforms=('linux',),
               low=0.1, high=5, step=0.05, digits=2),
        Option('mouse_invert_y', 'Invert mouse Y axis', platforms=('linux',)),
        Option('mouse_invert_x', 'Invert mouse X axis', platforms=('linux',)),
    ]),
]

PAGES = {'graphics': GRAPHICS, 'controls': CONTROLS}
