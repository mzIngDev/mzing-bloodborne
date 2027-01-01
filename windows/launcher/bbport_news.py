# SPDX-License-Identifier: GPL-2.0-or-later
"""What's new: shown over the launcher at its first start in a new version (VERSION_TEXT, so every beta
counts), and again from Help > What's new (and the Play page's "New in version" line until seen).
NOTES holds each version's notice (what players must know or do, in every language: bbport_lang_news) and its changes (in English, like the
release notes on GitHub). A version without notes shows nothing at start."""
import bbport_theme as theme

L = None  # bbport_launcher_win, set by bind()


def bind(module):
    global L
    L = module


def _(*texts):
    return L._(*texts)


def notes(version):
    """(notice, [(section, [change, ...]), ...]) of a version, or None."""
    return NOTES.get(version)


NOTES = {
    '1.9.8.5': (
        None,
        [('Graphics', [
            'Fixed: a broken or smeared picture for the whole session after a load (the game rewrote a command '
            'buffer it had already submitted), and a smeared, frozen-looking picture from the first camera turn on '
            '(a saved pipeline was lost after a start with an empty shader cache).',
            'Fixed: rainbow tiles on hit enemies, a light line along the top in cutscenes.',
            "Shaders follow the PS4 GPU's rules for NaN and infinity, and a NaN or infinity written to a float "
            "render target becomes 0 or its largest number (black blotches after Vicar Amelia's cutscene with "
            'screen-space reflections).',
            'Vertex inputs without data, draws without a pixel shader and the reuse of vertex shaders are fixed (an '
            'NVIDIA device loss, broken geometry).',
            'Crash fixes: the copy shader, switching frame generation off, a damaged command buffer, nothing sent '
            'to the GPU while the swapchain is made again, and a damaged shader cache record no longer stops the game.',
            'FSR 4.1.2 uses AMD SDK 2.4 (Vulkan and DX12), FSR 4.1 sharpening works with SDR output, Radeon RX 6000 '
            'cards get object motion vectors, and DLSS Frame Generation gets its jitter and motion vectors in the '
            "units NVIDIA's SDK asks for.",
            'The shader cache is built again at the first start: the first load takes longer.',
        ]),
         ('Performance', [
            'Shaders are built in the background: a new effect no longer stops the game while it compiles ("New '
            'shaders while playing": "Wait for each" is the old way).',
            'Fewer frame drops when the game writes to memory the GPU uses, and with 6 or more CPU threads the GPU '
            'thread runs small copies itself instead of waiting for them.',
            'Frame rate: more of what the game ties to a 30 FPS frame follows the frame rate, and a frame cap holds '
            'its number (120 held about 118.5).',
         ]),
         ('Game', [
            'Game of the Year dumps with the 1.09 code get the 1.09 patches again.',
            'Patches for the Laurence cutscene hang, a crash when talking to NPCs and the render command limit.',
            'US and other retail editions start on older CPUs, and the launcher accepts them.',
            'Offline Chalice Glyphs: glyph dungeons without a server.',
         ]),
         ('Launcher', [
            'Borderless fullscreen option.',
            '"Check the game files" no longer calls a clean game damaged.',
            'Model detail "Highest" is never set automatically; every new installation gets its automatic settings.',
            'Save backups are also kept outside the port folder, and the launcher opens where it was closed.',
            'Signing in keeps asking after "already signed in" instead of staying offline.',
            'Discord Rich Presence shows hunter stats. Korean: text input, PC Settings and launcher texts.',
            'Closing the window ends the game at once; fault reports name the thread, and a hang writes thread '
            'snapshots to the log.',
         ]),
         ('Seamless co-op', [
            'Its own desktop shortcut and Steam entry ("Bloodborne Seamless co-op", on the Seamless co-op page): '
            'both start Seamless co-op straight away. The normal game keeps its own.',
            'A teammate whose character comes back hidden after a re-join is shown again, and a third player can '
            'join a room that already has a guest.',
            'The Seamless co-op engine has every fix above.',
         ])]),
    '1.9.8.5 beta 3': (
        None,
        [('Graphics', [
            'Fixed: a broken or smeared picture for the whole session after a load. The game rewrote a command '
            'buffer it had already submitted before the GPU thread read it; every submitted buffer is now copied '
            'first (BB_COPY_GPU_BUFFERS=0: as before).',
            'Fixed: a smeared, frozen-looking picture from the first camera turn on (the motion blur kept blurring '
            'the last frame). After a start with an empty shader cache, one saved pipeline could be lost for the '
            'whole next session.',
            'The shader cache is built again at the first start: the first load takes longer.',
        ]),
         ('Performance', [
            'Shaders are built in the background by default: a new effect no longer stops the game while it '
            'compiles; for a moment it is not drawn instead ("New shaders while playing": "Wait for each", or '
            'BB_ASYNC_PIPELINES=0: as before).',
            'Fewer frame drops when the game writes to memory the GPU uses: one fault opens a larger window, and '
            'a fault where no texture lives skips the texture lock (BB_FAULT_MERGE=0, BB_FAULT_TEX_SKIP=0: as before).',
            'With 6 or more CPU threads the GPU thread runs small copies itself instead of waiting for them '
            '(BB_COPY_HELP=0: as before).',
         ]),
         ('Seamless co-op', [
            'Its own desktop shortcut and Steam entry ("Bloodborne Seamless co-op", on the Seamless co-op page): '
            'both start Seamless co-op straight away with the saved settings. The normal game keeps its own.',
            'The Seamless co-op engine has all of the above.',
         ])]),
    '1.9.8.5 beta 2': (
        None,
        [('Graphics', [
            "To test: black blotches on characters and floors after Vicar Amelia's cutscene with screen-space "
            "reflections on. Shaders follow the PS4 GPU's rules where Vulkan leaves NaN and infinity open "
            "(min/max, clamping, legacy multiplies, compares; BB_GCN_FLOAT=0: as before), and a NaN or "
            "infinity written to a float render target becomes 0 or its largest number (BB_NAN_GUARD=0: as before).",
            "To test: DLSS Frame Generation gets its jitter and motion vectors in the units NVIDIA's SDK asks for.",
            'A vertex input without data was an undefined format (an NVIDIA device loss followed); a draw '
            'without a pixel shader takes its clip-plane discard from its own vertex shader, also from a '
            'preloaded cache; a vertex shader is reused only with the same binding base.',
            'Nothing is sent to the GPU while the swapchain is made again (resizing, HDR, frame generation).',
            'Closing the window ends the game at once (a driver could keep it running in the background).',
            'The shader cache is built again at the first start: the first load takes longer.',
        ]),
         ('Performance', [
            'A sampler taken out of the cache is destroyed once the GPU is done with it, not at once.',
         ])]),
    '1.9.8.5 beta 1': (
        None,
        [('Game', [
            'Game of the Year dumps with the 1.09 code get the 1.09 patches again (they started without them).',
            'Patches for the Laurence cutscene hang, a crash when talking to NPCs and the render command limit.',
            'US and other retail editions start on older CPUs, and the launcher accepts them.',
            'Frame rate: more of what the game ties to a 30 FPS frame follows the frame rate, and a frame cap '
            'holds its number (120 held about 118.5).',
            'Offline Chalice Glyphs: glyph dungeons without a server.',
        ]),
         ('Graphics', [
            'Fixed: rainbow tiles on hit enemies, a light line along the top in cutscenes.',
            'Three crash fixes (copy shader, switching frame generation off, a damaged command buffer), and '
            'fixes from other ports: stale descriptor tables and vertex inputs, constant engine waits, shared '
            'memory barriers in compute shaders, every mip level in depth copies, draws without an index '
            'buffer, and a damaged shader cache record no longer stops the game.',
            'FSR 4.1.2 uses AMD SDK 2.4 (Vulkan and DX12), Radeon RX 6000 object motion fixes, FSR 4.1 '
            'sharpening with SDR output.',
            'The shader cache is built again at the first start: the first load takes longer.',
         ]),
         ('Launcher', [
            'Borderless fullscreen option.',
            '"Check the game files" no longer calls a clean game damaged.',
            'Model detail "Highest" is never set automatically; every new installation gets its automatic settings.',
            'Save backups are also kept outside the port folder.',
            'The launcher opens where it was closed.',
            'Signing in keeps asking after "already signed in" instead of staying offline.',
            'Discord Rich Presence shows hunter stats.',
            'Korean: text input, PC Settings and launcher texts.',
            'Fault reports name the thread and driver frames, and a hang writes thread snapshots to the log.',
         ]),
         ('Seamless co-op', [
            'To test: a third player joining a room that already has a guest (the lookup of that guest had no online '
            'version).',
            'To test: a teammate whose character comes back hidden after a re-join is shown again (the log says '
            'when it happens).',
         ])]),
    '1.9.8.4': (
        None,
        [('Seamless co-op', [
            'The Russia route works for Seamless co-op too: with it on (Online page or the Seamless co-op page), '
            'Seamless co-op connects through the relay in Kazakhstan to the seamless server. It went straight to '
            'the server before, which networks in Russia block.',
            'Chalice glyph search finds every SuperMedo dungeon in Seamless co-op (a server fix, live already).',
        ])]),
    '1.9.8.3': (
        None,
        [('Online', [
            "Russia route (Online page, SuperMedo Server): for players whose network in Russia cannot reach the "
            'SuperMedo server. The game and the launcher connect through a relay in Kazakhstan to the same server '
            'and the same players. Leave it off if online already works for you.',
        ]),
         ('Seamless co-op', [
             "Your own world's progress stays yours: after helping in another hunter's world, your world came back "
             "with their world's state (bosses, doors, Chalice items they did not have). The host's world written "
             "into the guest is no longer kept as the guest's own progress.",
             "The Bath Messengers in the Hunter's Dream talk again in seamless co-op: they waited for the 'hat' "
             'event to end, which stayed on as a world flag shared by the team.',
         ])]),
    '1.9.8.2': (
        None,
        [('Online', [
            'Summoning the same hunter again (on the next layer of a Chalice dungeon, or after a summon ended) '
            'joins again: when the old connection to them had died, the summon never reached them and the host '
            "waited a minute for nobody. A connection that stopped answering is now made anew, through the "
            "server's relay when routers block the direct way.",
        ])]),
    '1.9.8.1': (
        None,
        [('Seamless co-op', [
            'Seamless co-op starts again with mods whose event files hold an empty event: it stopped with '
            '"Making the co-op event files failed".',
        ])]),
    '1.9.8': (
        None,
        [('Seamless co-op (new)', [
            "Seamless co-op is here: BBSC 1.0.0 (Yharnam Together) on its own Seamless co-op page under Online "
            "play, on SuperMedo's seamless server with your SuperMedo account. Up to 5 hunters stay together "
            'through deaths, lamps and areas.',
            "It runs on this port's own engine with every setting of this launcher: picture, frame rate, controls, "
            'mods and patches. The normal game and normal online play are unchanged.',
            "BBSC's co-op screens are in the game: the team screen at the title (F2 in the game), the party HUD, "
            'the compass, team pings (T), the map (M), trades, duels and travelling together. On a controller, '
            'hold View/Back (the touchpad on PlayStation) for the map and tap it twice for a ping.',
            "Each teammate's character picture shows in the party list, on the compass and on the map.",
            "The team plays the host's world and its progress stays in the host's save. A player who joins is "
            'placed next to the host; a new character joining late gets the starter weapons.',
            'Host rules: enemy difficulty with a Custom choice (your own health, damage and poise, 1 to 10), a '
            'Revival switch, boss tempo, Rot and travelling together.',
            'Seamless co-op keeps its own save folder (seamless\\user); a new game is recommended.',
        ]), ('Parties and online', [
            'Parties: make a party code on the Online page and send it to your friends. In a party, your summon '
            "signs and Beckoning Bell find only your party's hunters, with no level limit.",
            'Sign in to SuperMedo Server with your Online ID and password, or make a new account, not only with '
            'Discord.',
            'Cheat and debug patches are left out of online games; with one on, Play asks what to do.',
            'Back online by itself after a dropped connection; a player who joins again is no longer kicked; '
            "players who needed a VPN join through the server's relay; no more short freeze about once a minute.",
        ]), ('Performance and fixes', [
            'Faster locks inside the engine: a few more frames per second. Three rare freezes fixed.',
            'Low latency is Auto by default: NVIDIA Reflex and Boost on NVIDIA cards, off on the others.',
        ]), ('Trophies, saves and patches', [
            'A pop-up shows each trophy as you earn it, with its own picture and a short chime.',
            'Characters deleted in the game no longer show in the launcher; named backups are kept.',
            'Every patch in the list is from the public community list or written for this port.',
        ])]),
    '1.9.8 beta 14': (
        None,
        [('Online', [
            "Seamless co-op: the Doll's level-up message shows only once, as in the normal game, and her talk "
            'no longer gets stuck after a level up (she sat down and nothing happened until you travelled).',
            'Seamless co-op start message: Seamless co-op keeps its own save folder; a new game is recommended, and '
            'main-game saves can be put into the seamless folder by hand at your own risk.',
            'Seamless co-op no longer closes with a "GPU library assertion failed" error (code 23) when the game '
            'hands the graphics an unreadable shader: that one draw is skipped instead.',
            "Seamless co-op keeps its own co-op event files over a mod's (MOAL's turned floors red and broke co-op "
            "events): such a mod's event files are not used in seamless, its other files are.",
        ])]),
    '1.9.8 beta 13': (
        None,
        [('Online', [
            'Seamless co-op host rules: Enemies has a Custom choice with your own health, damage and poise '
            "multipliers (1 to 10), and a Revival switch: off, a fallen hunter dies for real instead of going down.",
            "The Doll's level-up message no longer comes back at every talk in Seamless co-op, and leaving her talk "
            'quickly no longer leaves it stuck.',
        ])]),
    '1.9.8 beta 12': (
        None,
        [('Online', [
            "Seamless co-op plays the host's world: every time the team starts, its world is made from the host's "
            "own save, and the progress stays in the host's save. Guests get their own world back when they play "
            'alone.',
            'A player who joins the team is placed next to the host, a new character too.',
            'Going back to the title and loading another save no longer stops players joining each other until '
            'the game is restarted.',
            'A new character who joins a team late gets the starter weapons (Saw Cleaver, Hunter Axe, Threaded '
            'Cane, Hunter Pistol and Hunter Blunderbuss).',
            'Seamless co-op plays at your own frame rate setting, as the normal game does.',
            'Starting Seamless co-op reminds you to use a new character, not your main save.',
        ])]),
    '1.9.8 beta 11': (
        None,
        [('Online', [
            "Seamless co-op shows each teammate's character picture in the party list, on the compass and on the "
            'map. Your picture is taken from your hunter as they look now, and taken again when you change outfit.',
        ]), ('Patches', [
            'Every patch in the patch list is now from the public community list or written for this port.',
        ])]),
    '1.9.8 beta 10': (
        None,
        [('Online', [
            'Seamless co-op on a controller: hold View/Back (the touchpad on a PlayStation pad) for the map, tap it '
            'twice for a ping. The map and the co-op team are also in the game menu, under System.',
            "Seamless co-op runs as a release build, as BBSC's own releases do.",
        ])]),
    '1.9.8 beta 9': (
        None,
        [('Online', [
            "Seamless co-op runs on this port's own engine now (bin\\bb-probe-seamless.exe, built with BBSC "
            "1.0.0's co-op), started by this launcher with every one of its settings: picture, controls, mods and "
            'patches. The normal game and its engine are unchanged.',
            "BBSC's co-op screens are in the game: the team screen at the title (your team, invites, quick match, "
            'the world, Begin the hunt or Alone; F2 opens it in the game), the party HUD, the compass, team pings '
            '(T), the map (M), trades, duels and travelling together.',
        ])]),
    '1.9.8 beta 8': (
        None,
        [('Online', [
            "Seamless co-op is BBSC 1.0.0 (BBSC: Yharnam Together) now, on its own Seamless co-op page under Online "
            "play: it plays on SuperMedo's seamless server with your SuperMedo account, and your party is your co-op "
            'team. The host rules (enemies, boss tempo, Rot, travelling together) are on that page; the picture '
            'follows yours. The normal online game is as before.',
            "BBSC 1.0.0 keeps its characters in its own folder (seamless\\user): the earlier Seamless co-op's "
            'characters are not moved there. Everyone in a seamless session needs this version.',
        ])]),
    '1.9.8 beta 7': (
        None,
        [('Trophies', [
            'A pop-up shows each trophy as you earn it, with its own picture from your game and a short chime '
            '(BB_TROPHY_SOUND=0 turns the chime off, BB_TROPHY_POPUPS=0 the pop-up).',
        ]), ('Performance', [
            'Faster locks inside the engine: a few more frames per second, and a rare freeze between two locks is '
            'gone.',
            'Low latency is Auto by default: NVIDIA Reflex and Boost on NVIDIA cards, off on the others. Its '
            'settings are translated now.',
        ]), ('Game and saves', [
            'Characters deleted in the game no longer show in the launcher.',
            "The game files check's list of the 1.09 files is fixed.",
            'Windows: every open game file keeps its own read position.',
            'For crash reports: BB_GPU_CHECKPOINTS=1 records where the GPU was when it stopped (code 23 crashes). '
            'Off by default.',
        ])]),
    '1.9.8 beta 6': (
        None,
        [('Online', [
            'Sign in to SuperMedo Server with your Online ID and password, or make a new account, not only with '
            'Discord: on the Online page, at Play, and in the setup guide.',
            'Cheat and debug patches are left out of online games (Seamless co-op too). With one on, Play asks: online '
            'without it, or this one start offline with it.',
            'Seamless co-op: new difficulty steps (Normal is gentler now), the party box shows there too, and the '
            'Online page says who hosts and when new characters get the bells.',
            'Parties take 5 hunters now, for Seamless co-op with 4 guests.',
            'Seamless co-op: dead and watching a hunter, your unseen body now goes with them, so their area stays '
            'loaded and you see them, also far from where you fell.',
            "Seamless co-op: a guest who dies while the host fights a boss now watches the fight instead of waking "
            'at the lamp (when the boss bar had not come up on their own screen).',
            'Co-op: a player whose game dropped and who joins again is no longer kicked by the host right away '
            '(the host kept the old, dead connection to them). They show up again.',
            'Online: connections to the servers are kept and reused, so each call waits one trip instead of two '
            'or more. Far from the servers this ends the short freeze about once a minute.',
            "Co-op: players behind their provider's shared address (they needed a VPN) join through the server's "
            'relay when only one way gets through, instead of failing.',
            "A character played in Seamless co-op gets the game's own bells back when it is played normally (they "
            "showed as ?GoodsName? and did nothing), and BBSC's items have names in every language.",
        ]), ('Saves', [
            "Seamless co-op's characters and BBSC's own backups are never offered to your normal saves.",
            'Automatic backups you named are kept, and a backup added from a file no longer stops the next one.',
        ])]),
    '1.9.8 beta 5': (
        None,
        [('Online', [
            "Seamless co-op: BBSC's own direct channel between players works now. The port refused it, so warps, "
            "world sync and the host's progress went the long way through the server's relay, late.",
            'Seamless co-op settings on the Online page: the difficulty (how much stronger enemies and bosses get '
            "for every guest) and BBSC's main options. The host's settings count for the whole session.",
            "Seamless co-op's bells are given once you reach the Hunter's Dream, not at the very start.",
            "Looking up another player by name no longer fails on SuperMedo's servers.",
        ])]),
    '1.9.8 beta 4': (
        None,
        [('Online', [
            'Seamless co-op has its own characters again. Beta 3 played your normal ones, and Seamless co-op '
            'swaps their bells for its own items: back in the normal game they showed as "?GoodsName?" and the '
            'bells were gone. If that happened to you, put back a backup from before you played Seamless co-op '
            '(Saves page).',
            'The Saves page follows your choice: with Seamless co-op chosen it shows, backs up and restores '
            "Seamless co-op's characters, and offers your normal characters to copy in.",
            "Parties: a box beside the party code shows who is in your party, with each hunter's level and who "
            'is online. It updates by itself.',
            'Test connection no longer says the Seamless co-op game server is not reachable.',
        ])]),
    '1.9.8 beta 2': (
        None,
        [('Online', [
            "SuperMedo Seamless co-op (beta): BBSC's seamless co-op on SuperMedo's own seamless server, with your "
            'SuperMedo account. Choose it on the Online page; everyone in a session picks it.',
            'Parties: make a party code on the Online page and send it to your friends. While you are in a party, '
            "your summon signs and your Beckoning Bell find only your party's hunters, with no level limit.",
            'Back online by itself after a dropped connection, within a minute.',
        ]), ('Fixes', [
            'Two rare freezes fixed (the game could hang for good while loading areas or adding new shaders).',
        ])]),
    '1.9.7': (
        None,
        [('Fixes', [
            'Updates install safely: the new version is put in place in one step and undone when Windows holds a '
            'file, so an update can no longer leave a launcher that does not start ("Failed to start embedded '
            'python interpreter").',
            'Restart Game in PC Settings keeps you online: the game came back signed out before.',
            'Graphics for your PC: no sharpening on top of FSR 4 (it left flaws along edges), and a new graphics '
            'card gets its own upscaler (DLSS on a GeForce RTX). The frame rate you chose stays.',
            'Saves and settings are written in one piece, so a crash or a full disk cannot cut them in half.',
            'Starting from the desktop shortcut or Steam without an online account plays offline instead of '
            'failing.',
        ]), ('Checks before you play', [
            'The launcher tells you when Windows sees a graphics card that Vulkan does not, when the game folder '
            'is in OneDrive, when a driver is too old, when a runtime for AMD\'s FSR 4 is missing, and when the '
            'firewall blocks the game.',
            'A changed eboot.bin is swapped for a clean copy found on your PC, and Help can check every game file.',
        ]), ('Launcher', [
            'Achievements can be brought over from another installation.',
            'Help asks on our forum now: Help & Support on forum.bbport.de. The Discord invite works again.',
            'Search finds more of what players ask for, and the side bar fits small windows.',
        ])]),
    '1.9.6': (
        None,
        [('Fixes', [
            'Online: "Failed to connect to Bloodborne server" at Play Online on some PCs is fixed. The port now '
            "carries Let's Encrypt's root certificates itself, so it trusts SuperMedo Server even before Windows "
            "has downloaded them, and Windows' own check gets the server's whole certificate chain.",
        ])]),
    '1.9.5': (
        None,
        [('Online', [
            'SuperMedo Server, our own online servers, is the default: sign in with Discord or make a free '
            'account on the Online page.',
            'Co-op through a relay when routers block a direct connection, and over the LAN for players behind '
            'the same connection.',
        ]), ('Gameplay at any frame rate', [
            'Capes and cloth hang as on the PS4 and no longer spaz out when the frame rate stutters.',
            "Plants sway with the time that passed: no more jolting or rushing grass (Hemwick's lavender).",
            'Jumps go as far at any frame rate as on the PS4.',
            "Ebrietas: no more particle pile-up above 60 FPS, and her arena no longer loses its map and "
            'textures.',
        ]), ('Crashes and fixes', [
            'The most common random crash (ucrtbase.dll, often after about an hour) is fixed.',
            'Error 21 at start (memory in use by another program) no longer stops the game.',
            'Rebirth at the Doll: no T-pose, free levels again, and leaving the level-up screen undoes it.',
            'Common mistakes repaired for you: read-only saves, saves in the wrong folder, antivirus locks, '
            'game files from a PKG tool.',
        ]), ('New', [
            "PC Settings in the game's own System menu, for the controller.",
            'Low latency (Reflex, Anti-Lag 2), VRR, and new shaders built in the background: All graphics > '
            'Frame rate.',
            'FPS counter: choose its lines and colours (All graphics > FPS counter).',
            'Discord status with your area, boss and level; Discord and website buttons in the side bar.',
            'FSR 4.1.2 and ML frame generation 4.0.2 on AMD (experimental).',
            "This window: Help > What's new opens it again.",
        ])]),
    '1.9.5 beta 10': (
        None,
        [('Fixes', [
            'Ebrietas: the big frame drops in her fight are gone. Above 60 FPS (Uncap FPS++ and 90 FPS++), '
            'effects now step in whole 1/60 s, so her particles no longer pile up.',
            'Ebrietas: her arena no longer loses its map and textures until a restart, when the game leaves '
            'a table empty for a moment.',
            'Launcher: opening it from the tray no longer closes it.',
            'Object motion vectors: shown as unavailable, with the reason, on RX 6000 and older Radeons and on '
            'cards under 6 GB, where the game runs without them anyway.',
        ]), ('New options (All graphics > Frame rate, all off by default)', [
            'Low latency: NVIDIA Reflex on GeForce, AMD Anti-Lag 2 on Radeon.',
            'Variable refresh rate for G-Sync and FreeSync displays.',
            'Send frames to the GPU in parts: about 2 ms less lag (not on AMD Radeon, where it is slower).',
            'New shaders while playing: built in the background, without stutter.',
        ]), ('Also', [
            'Faster starts: saved shaders are built on all CPU cores, and the driver keeps its own compiled '
            'shaders between starts.',
            'Fresher input: the controller is read as the game asks for it, keyboard and mouse every '
            'millisecond.',
            'FPS counter: choose its lines (FPS, frame time, render latency, VRAM, GPU, CPU, RAM, graph) in All '
            'graphics > FPS counter or the in-game menu. Render latency has its own line, off by default. '
            'Value colours: colour-coded (green, orange, red) or plain grey.',
            "This window: what has changed, at the first start of each new version; Help > What's new opens "
            'it again.',
            'Our Discord and website: two buttons at the bottom of the side bar. Come say hi!',
            'The low latency options in every launcher language.',
        ])]),
}
# 1.9.8.6 is 1.9.8.5 with a new Seamless co-op engine (button icons, party HUD): the same notes.
NOTES['1.9.8.6'] = NOTES['1.9.8.5']
NOTES['1.9.8.7'] = (
    None,
    [('Fixes', [
        'Fixed: the game closing with a lost GPU ("device lost") after 15 to 75 minutes on some PCs. A particle '
        'effect sometimes asked the GPU for billions of work groups, and the GPU hung until Windows reset it. '
        'Such a request is now skipped, and the log names the shader.',
        "Fixed: a crash when the driver's shader cache was saved while the PC was short on memory. It is saved "
        'later instead.',
        'The launcher no longer calls a lost GPU "video memory full" when the log also shows texture memory '
        'pressure.',
     ]),
     ('Performance', [
        'Screen-space reflections cost less at 1440p and 4K: native 4K went from about 62 to 83 FPS on an '
        'RTX 5080.',
     ]),
     ('Seamless co-op', [
        'The Seamless co-op engine is the one from 1.9.8.6.',
     ])])
NOTES['1.9.8.8'] = (
    None,
    [('Smoother frame times', [
        'Frames are shown at an even rhythm. With low latency on (the default on NVIDIA) the spread between '
        'frames went from about 0.5 ms to about 0.1 ms on the test PC, and in the 60 FPS mode from 0.55 ms to '
        '0.1 ms or less.',
        'The 30, 60 and 90 FPS modes no longer keep two frames waiting: with low latency on, input lag went from '
        'about 50 ms to about 6 ms.',
        'The present thread runs at a higher priority and waits wake up on time more often.',
     ]),
     ('Linux', [
        "FSR 4.1.2 can be chosen on Linux: it plays a set you record from AMD's SDK 2.4 DLL with tools/fsr4cap "
        '(FSR_VERSION=4.1.2, folder fsr4_412).',
        'Recording on RDNA 4 cards (RX 9070) now gives the right shaders, for 4.1.1 too. Thanks to the tester who '
        'found it.',
     ]),
     ('Seamless co-op', [
        'The Seamless co-op engine is the one from 1.9.8.6.',
     ])])
NOTES['1.9.8.9'] = (
    None,
    [('Fewer hitches', [
        'Far less shader stutter after loading in: the shaders for motion vectors are now saved and loaded at '
        'the start like the others. On the test PC: none built on the test route, and about 25 instead of '
        '120 to 280 in a real session. The first start after the update builds the shaders once more.',
        'Reflex no longer oversleeps: the sleep ends as soon as the GPU has finished the frame, and never lasts '
        'more than about two frames. Sleeps of 10 to 37 ms after a hitch are gone.',
        'Fewer short hitches when the game reads back from the GPU: on NVIDIA the data is copied on a second '
        'queue instead of waiting for the whole GPU. About 3 times fewer of these hitches on the test PC.',
        'Smaller load-in hitches on cards with 8 GB or more: upload memory is made at the start and kept, new '
        'textures are uploaded ahead of the frame, and the upscaler (DLSS, FSR) is prepared on a menu frame. '
        'The first frame in the world went from about 170 to about 50 ms on the test PC.',
     ]),
     ('Low-end PCs', [
        'Cards with less than 7 GB and integrated GPUs keep the memory use they had: none of the reserves above.',
     ]),
     ('Seamless co-op', [
        'The Seamless co-op engine is the one from 1.9.8.6.',
     ])])
NOTES['1.9.9'] = (
    None,
    [('Online', [
        'Online play works with the Traditional Chinese text and with the CUSA03023 game: the game asked for an '
        'empty server address and stopped at "cannot obtain server information". Thanks to Moodow for the fix.',
     ]),
     ('Controller', [
        'With more than one controller listed (a virtual one left by DS4Windows, ViGEm or Steam next to the real '
        'one), the game follows the controller you press buttons on instead of always reading the first one.',
     ]),
     ('Seamless co-op', [
        'Seamless co-op opens on the monitor and at the window size chosen in the Display settings, like Play.',
        'The Seamless co-op engine is the one from 1.9.8.6.',
     ]),
     ('Laptops', [
        "AMD processor with an NVIDIA card: the launcher turns off AMD's switchable-graphics Vulkan layer, which "
        'could hide the NVIDIA card ("no graphics card found").',
     ])])

NOTES['0.1.8-windows.1'] = (
    None,
    [('Controller', [
        'New option: the gestures menu without the motion-control icons ("Stripped down gesture menu" by Dommo, '
        'Nexus Mods). Off unless you turn it on; it works with Mz UI 2K too.',
     ])])
NOTES['0.1.7-windows.4'] = (
    None,
    [('Controller', [
        'With Mz UI 2K, the prompts in the world (open a door, search a body, pick up an item) show the buttons of '
        'your controller, or your keys, not always the PlayStation ones.',
     ])])
NOTES['0.1.7-windows.3'] = (
    None,
    [('In Spanish', [
        "The game's Latin American Spanish: texts that were cut (the brightness screen, the network settings) now fit, "
        'and about 20 that said something else are corrected.',
        'The launcher uses the same words everywhere.',
     ]),
     ('In the game', [
        "Shorter help lines for the port's pages in the System menu.",
     ])])
NOTES['0.1.7-windows.2'] = (
    None,
    [('In the game', [
        'DLSS is back on GeForce RTX cards: the package did not include its files, so it was missing from the list '
        'of upscalers.',
        'The opening movie follows the voice language chosen in the launcher.',
        'The FPS counter shows the right frame generation multiplier (it said 3x whatever was chosen).',
     ]),
     ('Launcher', [
        "Log shows the game's messages as they come, while you play.",
     ])])
NOTES['0.1.7-windows.1'] = (
    None,
    [('Launcher', [
        'Saves: the button with more actions for a backup (rename, copy, show in folder, delete) was drawn as a blank '
        'white square.',
     ])])
NOTES['0.1.6-windows.1'] = (
    None,
    [('Controller', [
        'New on Controls: swap the sticks, invert the camera sideways or up and down, the speed of the stick camera '
        '(0.25 to 2), the dead zone, even camera speed on diagonals, A and B swapped, and the light bar colour '
        '(DualShock 4 and DualSense).',
        'The stick and camera options are also in the in-game menu (Insert or L3 + R3) and apply at once.',
     ])])
NOTES['0.1.5-windows.1'] = (
    None,
    [('In the game', [
        "Much shorter loading after a death: about 4.5 s instead of 14 s in our test.",
        "The stutter about every 50 s, when the game saves the player's recording, is meant to be gone.",
        "Bloom can be turned off (Graphics).",
        "The cloth fix is always on.",
     ]),
     ('Launcher', [
        "Choose the graphics card the game uses (Advanced).",
        '"Close it" when the game starts: the launcher opens again when the game closes, if you asked for it, and '
        "always when the game ends with an error.",
        "Checking the game files, the shader cache and the report are in Advanced now.",
     ]),
     ('Removed', [
        "The setup guide, the Help page, Respec, the system tray icon, the hunter's stats on Discord, frames sent "
        "in parts and the bug benchmark. Saves and settings are kept.",
     ])])
NOTES['0.1.4-windows.1'] = (
    None,
    [('Seamless co-op', [
        "The Kin and Bloodlust Bells can be rung in the Hunter's Dream again while signed in to the server "
        "(Windows read the game's own check as unreadable and left them greyed).",
        "Other Seamless co-op features that check where the game called them from work on Windows too.",
        "The game's log says why a bell was left unusable.",
     ])])
NOTES['0.1.4'] = (
    None,
    [('Launcher', [
        "The graphics card is found again: 0.1.3 did not check it, so the settings for your PC could not be made.",
        "The game's effect options apply again: Skip Intro, Mz UI 2K, the effects and tweaks were left out in 0.1.3.",
        "The window with what changed is readable: dark, like the launcher.",
        "No more windows flashing open and shut when the launcher starts or a page opens.",
        "The classic launcher is gone from Setup: the new one has everything it had.",
     ])])
NOTES['0.1.3'] = (
    None,
    [('Launcher', [
        "A new launcher, the same on Windows and Linux, with everything the classic one had. The classic one is "
        "still under Setup > Classic launcher.",
        "Mz UI 2K: sharper menus and HUD with one switch (Mods).",
        "Before Play it warns about what would stop the game; after a crash it names the cause and its fix.",
        "After an update, what changed is shown in the pop-up itself.",
     ]), ('In the game', [
        "Jump on L3 is built in (Mods); the older L3 run-jump tweak is gone.",
        "Live resolution changes are off by default (faster); the game says when a change needs a restart.",
     ])])
NOTES['0.1.2'] = (
    None,
    [('Seamless co-op', [
        "The Kin Bell and the Bloodlust Bell ring in the Hunter's Dream while you are connected to the server.",
     ])])
NOTES['0.1.1'] = (
    None,
    [('In the game', [
        "The System menu has a mzing page, as on Linux: display type, field of view and camera fade.",
     ]),
     ('Seamless co-op', [
        'The Kin Bell and the other co-op bells need no Insight: a new hunter can join others from the start.',
     ]),
     ('Launcher', [
        'mzing on GitHub and Downloads in the side bar; updates come from mzing\'s releases.',
     ])])
NOTES['0.1.0'] = (
    None,
    [('mzing', [
        "mzing's first release: Supermedo's Windows port 1.9.9 with mzing's changes. Its version is shared "
        'with the Linux port; updates come from github.com/mzIngDev/mzing-bloodborne.',
        'The Mz Server (bb.mzing.dev) is the default online server.',
     ]),
     ('Discord', [
        'The Discord status shows the area or the boss, your build, your level and co-op.',
     ]),
     ('Launcher', [
        'A new look: the blood moon in the headers and plainer type. The Saves page reads the disk only when '
        'opened, so the launcher starts faster.',
     ])])



class NewsPanel:
    """Over the whole window below the title bar, like the setup guide: a card with the version's notice
    and changes. Continue (Enter / Esc) closes it; it counts as seen once shown."""

    def __init__(self, app, version):
        self.app, tk, ttk, px = app, app.tk, app.ttk, app.px
        notice, sections = notes(version)
        self.frame = tk.Frame(app.root, bg=theme.DEEP)
        top = app.titlebar_height() if hasattr(app, 'titlebar_height') else 0
        self.frame.place(x=0, y=top, relwidth=1, relheight=1, height=-top)
        self.frame.lift()
        card = tk.Frame(self.frame, bg=theme.CARD, highlightthickness=1, highlightbackground=theme.BORDER_STRONG)
        card.place(relx=0.5, rely=0.5, anchor='center', width=px(760), relheight=0.88)

        head = tk.Frame(card, bg=theme.CARD)
        head.pack(fill='x', padx=px(28), pady=(px(24), px(10)))
        tk.Label(head, text=_("WHAT'S NEW"), bg=theme.CARD, fg=theme.GOLD, font=(theme.HEAD, 9)).pack(anchor='w')
        tk.Label(head, text=_('Version {}').format(version), bg=theme.CARD, fg=theme.TEXT_STRONG,
                 font=(theme.HEAD_BOLD, 19)).pack(anchor='w')

        bar = tk.Frame(card, bg=theme.CARD)
        bar.pack(side='bottom', fill='x', padx=px(28), pady=(px(12), px(22)))
        ttk.Button(bar, text=_('Continue'), style='Accent.TButton', command=self.close).pack(side='right')
        page = L.BETA_PAGE if L.BETA else L.RELEASES_PAGE
        ttk.Button(bar, text=_('Full notes on GitHub'), command=lambda: L.webbrowser.open(page)).pack(
            side='right', padx=(0, px(8)))

        if notice:
            box = tk.Frame(card, bg=theme.SURFACE, highlightthickness=1, highlightbackground=theme.GOLD)
            box.pack(fill='x', padx=px(28), pady=(0, px(12)))
            tk.Label(box, text='ⓘ  ' + _('Important'), bg=theme.SURFACE, fg=theme.GOLD_LIGHT,
                     font=(theme.BODY_SEMI, 10)).pack(anchor='w', padx=px(14), pady=(px(10), 0))
            tk.Label(box, text=notice(), bg=theme.SURFACE, fg=theme.TEXT, font=(theme.BODY, 10), justify='left',
                     wraplength=px(680)).pack(anchor='w', padx=px(14), pady=(px(4), px(12)))

        body = tk.Frame(card, bg=theme.CARD)
        body.pack(fill='both', expand=True, padx=(px(28), px(12)))
        text = tk.Text(body, bg=theme.CARD, fg=theme.TEXT, relief='flat', bd=0, highlightthickness=0, wrap='word',
                       font=(theme.BODY, 10), padx=0, pady=0, cursor='arrow', spacing1=px(2), spacing3=px(4))
        scroll = ttk.Scrollbar(body, orient='vertical', command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        text.pack(side='left', fill='both', expand=True)
        text.tag_configure('section', font=(theme.BODY_SEMI, 11), foreground=theme.GOLD_LIGHT,
                           spacing1=px(10), spacing3=px(4))
        text.tag_configure('item', lmargin1=px(4), lmargin2=px(20))
        for index, (section, items) in enumerate(sections):
            text.insert('end', ('\n' if index else '') + _(section) + '\n', 'section')
            for item in items:
                text.insert('end', '•  ' + _(item) + '\n', 'item')
        text.configure(state='disabled')  # read only (still scrolls and selects)

        for key in ('<Escape>', '<Return>'):  # on the panel, which has the focus: the launcher's own stay
            self.frame.bind(key, lambda _e: self.close())
        self.frame.focus_set()
        app.app['seen_version'] = version  # shown: not again at the next start, whatever closes it

    def close(self):
        self.frame.destroy()
        self.app.news_panel = None
        self.app.collect()  # the seen version saved now, not only when the launcher closes
        self.app.refresh_status()

NOTES['0.1.10-windows.2'] = (
    None,
    [('Launcher', [
        'New in the Qt launcher: Install from PKG, in Setup: the game, its 1.09 update and the add-ons from .pkg files '
        'dumped from your own copy.',
        "New in the Qt launcher: a custom output resolution, or always the monitor's own.",
        'New in the Qt launcher: Other versions installs a newer or an older version of the port; saves and settings are '
        'kept.',
    ])])

NOTES['0.1.17-windows.1'] = (
    None,
    [('English', [
        "Fixed: a start that failed could delete the files in the port's folder, your saves too, when the path of the port or the game has letters your Windows does not use (for example Cyrillic or Polish letters on an English Windows). The game now starts from such a folder, and the clean-up only removes what it made itself.",
        "Fixed: at more than 30 FPS, some continuous attacks took more health than on the PS4, up to double at 60 FPS and triple at 90: Mensis' Brain in the Nightmare of Mensis, and the piercing gazes in the Nightmare Frontier and the Fishing Hamlet. They now do the PS4's damage at any frame rate. Some continuous healing follows the same rule.",
        'Fixed: at more than 30 FPS, the ghosts of other hunters moved too fast.',
        'Fixed: in ordinary co-op (without Seamless), a call to another hunter could be lost, and the game took a minute or more to call again. Seamless Co-op already had this fix.',
        'New: before starting, the launcher warns you if a game file is cut off (a copy or an unpacking that did not finish), which could leave the game loading forever.',
    ]),
     ('Español', [
        'Arreglado: un inicio fallido podía borrar los archivos de la carpeta del port, también tus partidas, si la ruta del port o del juego tiene letras que tu Windows no usa (por ejemplo, cirílicas o polacas en un Windows en inglés). Ahora el juego inicia desde esas carpetas y la limpieza solo borra lo que ella misma creó.',
        'Arreglado: a más de 30 FPS, algunos ataques continuos quitaban más vida que en la PS4, hasta el doble a 60 FPS y el triple a 90: el Cerebro de Mensis en la Pesadilla de Mensis, y las miradas que atraviesan en la Frontera de la Pesadilla y la Aldea Pesquera. Ahora hacen el daño de la PS4 a cualquier velocidad. Algunas curaciones continuas siguen la misma regla.',
        'Arreglado: a más de 30 FPS, los fantasmas de otros cazadores se movían demasiado rápido.',
        'Arreglado: en el cooperativo normal (sin Seamless), una llamada a otro cazador podía perderse y el juego tardaba un minuto o más en volver a llamar. Seamless Co-op ya tenía este arreglo.',
        'Nuevo: antes de iniciar, el launcher te avisa si un archivo del juego está cortado (una copia o descompresión que no terminó), lo que podía dejar el juego cargando para siempre.',
    ])],
)
NOTES['0.1.16-windows.1'] = (
    None,
    [('English', [
        'Changed: "FSR 3.1 improved" is now called "FSR 3.1 optimized by mzing". It is the same version, and still the '
        'default.',
        'Changed: "FSR 3.1 improved + effects" is now called "FSR 3.1 mzing with effects (alpha)", because it still has '
        'errors: candle flames can flicker, and swirls can show in the picture when you move. If you see them, choose '
        '"FSR 3.1 optimized by mzing". Your choice is kept.',
    ]),
     ('Español', [
        'Cambio: «FSR 3.1 mejorado» se llama ahora «FSR 3.1 optimizado por mzing». Es la misma versión y sigue siendo la '
        'opción por defecto.',
        'Cambio: «FSR 3.1 mejorado + efectos» se llama ahora «FSR 3.1 mzing con efectos (alpha)», porque todavía tiene '
        'errores: las llamas de las velas pueden tiritar y a veces salen vórtices en la imagen al moverte. Si te pasa, '
        'elige «FSR 3.1 optimizado por mzing». Se mantiene la opción que tenías elegida.',
    ])])

NOTES['0.1.15-windows.1'] = (
    None,
    [('English', [
        "Fixed: a guest who quit to the title and loaded another character no longer takes the host's world and "
        'progress into it. Quitting now ends the session for both players.',
        'Fixed: a guest whose game closed suddenly can ring the bell and join again.',
        "Changed: Shared progress is now off by default, because it could leave a guest's quests and key items half "
        'done. If you had set it yourself, your choice is kept. You can still turn it on in the Seamless Co-op '
        'settings.',
    ]),
     ('Español', [
        'Arreglado: un invitado que salía al título y cargaba otro personaje ya no le pasa a ese personaje el mundo y'
        ' el avance del anfitrión. Ahora, al salir, la sesión se cierra para los dos.',
        'Arreglado: un invitado al que se le cerró el juego de golpe puede tocar la campana y volver a entrar.',
        'Cambio: «Avance compartido» viene ahora apagado, porque podía dejar a medias las misiones y los objetos '
        'clave del invitado. Sigue como estaba si lo habías cambiado tú. Se puede encender en los ajustes de Seamless'
        ' Co-op.',
    ])])

NOTES['0.1.14-windows.1'] = (
    None,
    [('English', [
        'New: the launcher is complete in 13 languages, the same on Windows and Linux. Arabic reads from right to left.',
        'Fixed: long descriptions, buttons and notes in the launcher were cut. They are now shown whole.',
    ]),
     ('Español', [
        'Nuevo: el launcher está completo en 13 idiomas, los mismos en Windows y Linux. El árabe se lee de derecha a '
        'izquierda.',
        'Arreglado: las descripciones, los botones y las notas largas del launcher salían cortados. Ahora se ven enteros.',
    ])])

NOTES['0.1.13-windows.2'] = (
    None,
    [('English', [
        'New: FSR 3.1 frame generation has three choices, as on Linux. "FSR 3.1 improved", the default, is sharper in '
        "motion and lighter than AMD's original.",
        'New: "FSR 3.1 improved + effects" draws flames, sparks and spells again for each generated frame, so they do '
        'not look doubled. It uses more of the GPU.',
        'New: "FSR 3.1 (AMD)" keeps AMD\'s original version, unchanged. All three switch at once from the game\'s menus.',
        'Improved: the largest beasts, foliage and items such as the Tonitrus in the hand leave less of a trail with '
        'the upscaler and frame generation.',
        'Changed: mzing now has a single launcher. The classic one no longer opens.',
    ]),
     ('Español', [
        'Nuevo: la generación de fotogramas FSR 3.1 tiene tres opciones, igual que en Linux. «FSR 3.1 mejorado», la '
        'opción por defecto, es más nítida en movimiento y más liviana que la original de AMD.',
        'Nuevo: «FSR 3.1 mejorado + efectos» vuelve a dibujar llamas, chispas y hechizos en cada fotograma generado, '
        'para que no se vean dobles. Consume más.',
        'Nuevo: «FSR 3.1 (AMD)» mantiene la versión original de AMD, sin cambios. Las tres se cambian al instante '
        'desde los menús del juego.',
        'Mejorado: las bestias más grandes, el follaje y objetos como el Tonitrus en la mano dejan menos estela con el '
        'escalador y la generación de fotogramas.',
        'Cambio: mzing tiene ahora un solo launcher. El clásico ya no se abre.',
    ])])

NOTES['0.1.13-windows.1'] = (
    None,
    [('English', [
        "Fixed: a guest whose own altar is empty fell and died without end when entering the host's Chalice Dungeon. It "
        'now loads and they play in it.',
    ]),
     ('Español', [
        "Arreglado: un invitado con su propio altar vacío caía y moría sin parar al entrar a la mazmorra de cáliz del "
        'anfitrión. Ahora la carga y juega en ella.',
    ])])

NOTES['0.1.12-windows.1'] = (
    None,
    [('Seamless Co-op', [
        'Fixed: a summoned friend could take more than a minute to join. They now join at the first call.',
        "Fixed: the Parting Blank's 'End co-op' no longer says that the function is not available.",
    ])])

NOTES['0.1.11-windows.1'] = (
    None,
    [('Graphics', [
        "Fixed: with an upscaler, areas with water reflections (Central Yharnam's canals and sewers) gave it the "
        "reflection's depth instead of the scene's, which could smear the picture when the camera turned.",
    ])])

NOTES['0.1.10-windows.3'] = (
    None,
    [('Graphics', [
        "New: a choice of anti-aliasing: the game's own, FXAA, SMAA or off. SMAA applies at once and works without an "
        'upscaler; the others apply after a restart.',
        'New: texture quality (full, half, quarter or auto), for graphics cards with little memory. Full unless you '
        'change it.',
        "New: GT-VBAO, a better ambient occlusion in place of the game's SSAO. Off unless you turn it on.",
    ]),
     ('Menu', [
        "Fixed: a strip of the screen stayed bright behind the port's pages in the game's menu.",
    ])])

NOTES['0.1.10-windows.1'] = (
    None,
    [('Seamless Co-op', [
        "In testing: Chalice Dungeons with a friend. The guest now loads the host's own dungeon instead of falling and "
        "dying again and again; the guest's own dungeons come back at home. Both players need this version.",
        'Fixed: a very fast answer from the online server could arrive before the game knew its own request.',
    ])])

NOTES['0.1.9-windows.1'] = (
    None,
    [('Game', [
        'Fixed: three ways the game could close by itself over textures, some of them after a while of changing areas.',
        "Fixed: some sounds, such as your weapon's, were gone after going back to the title and loading again.",
        'Fixed: the character twitching on kerbs and sliding wrong on slopes at high frame rates.',
        'Fixed: blue flashes in the Research Hall and wrong blurs above 30 FPS.',
    ])],
)
