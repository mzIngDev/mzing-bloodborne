# mzing — Bloodborne for Linux

The PlayStation 4 version of *Bloodborne* running natively on Linux. The game's own code runs
directly on the CPU and its graphics are translated to Vulkan: it is not an emulator.

mzing is a fork of [ayozetr/bloodborne_linux](https://github.com/ayozetr/bloodborne_linux), built on
[bbport](https://github.com/deadinside28/bloodborne_pc) by deadinside28, with improvements of its own
(the Mz Server, bb.mzing.dev, by default) and others from the community, taken from pull requests and
other projects ([credits](docs/CREDITS.md)). **[Download](https://github.com/mzIngDev/mzing-bloodborne/releases)**: the newest release that ends in `-linux`.

> **No game files are included.** You need your own decrypted dump of Bloodborne with update
> 1.09, from a retail release ([which ones](docs/COMPATIBILITY.md)). Use a clean dump: one that
> another emulator has changed can break the HUD and the button prompts. This project is not
> affiliated with Sony Interactive Entertainment or FromSoftware.

**Guides**: [getting started](docs/getting-started.md), [playing online](docs/ONLINE.md), [Steam and the Steam
Deck](docs/steam-deck.md) and [when something goes wrong](docs/TROUBLESHOOTING.md).

## Features

- **Multiplayer**: online messages, bloodstains, ghosts, bells and summons, on the
  Mz Server (bb.mzing.dev), [The Hunter's Dream](https://thehuntersdream.com) or a server of your own; and **Seamless
  Co-op** (experimental), co-op that lasts through deaths, lamps and areas, for up to 5 hunters.
- **Frame rate unlocked** (up to 120 FPS recommended; the game's movement can break above it)
  or capped at **30, 60 or 90**, and changed while you play from the in-game menu. Resolutions from
  **720p to 4K**, and any **aspect ratio** (4:3 to 32:9 ultrawide, [how](docs/TROUBLESHOOTING.md#the-picture-is-stretched-on-an-ultrawide-screen)).
- **Settings for your PC:** the launcher rates your hardware and sets the graphics for the goal you
  choose (smooth, balanced or quiet), with the reason for each setting.
- **Upscaling:** AMD **FSR 3.1** and **FSR 4**, NVIDIA **DLSS** (GeForce RTX) and TAA, and
  **frame generation** (FSR 3.1, or DLSS on GeForce RTX 40 and newer).
- **Any controller:** PlayStation, Xbox and Switch pads with their own **button prompts in the
  game**, and **keyboard and mouse**, with keys you can rebind (bbport 0.7's Dark Souls
  III-style layout, or the classic one of earlier Linux versions), movement keys that keep a
  sprint through turns (the last of two opposite keys wins; `keyboard_movement=0.7` in
  `bbport.ini` for bbport 0.7's ramped stick) and the mouse as a pointer in the game's menus.
- **Exit to desktop** from the game's title and System menus.
- **Cheats and gameplay tweaks:** never die, stealth, camera distance, ragdoll physics and more.
- **Your saves in the launcher:** each character with its level, weapons and bosses, backups to go back to
  (all, or one character alone), and saves brought from shadPS4.
- **Trophies and the platinum**, with a notice in the game like on the PS4.
- **Add to Steam** in one click, and **Discord Rich Presence** with your area, your co-op
  partners and a button to this repository.
- **Launcher and in-game menu** (Insert, or hold L3 + R3) in 13 languages: English, Spanish, Portuguese,
  French, Italian, German, Russian, Polish, Turkish, Arabic, Simplified Chinese, Japanese and Korean.
- **AppImage** ready for any distribution and the Steam Deck, which **updates itself** from the
  launcher (and can go back to an earlier release).
- **Mods and community patches**, without touching the game files ([how](docs/MODS.en.md)).

## Requirements

- Linux x86-64 and a GPU with Vulkan 1.3: AMD or Intel with Mesa, or NVIDIA with NVIDIA's driver.
- About 6 GB of free memory, 10 GB for 1440p or 4K.

## Getting started

1. Download `mzing-bloodborne-x86_64.AppImage` from the newest `-linux`
   [release](https://github.com/mzIngDev/mzing-bloodborne/releases).
2. Make it executable and run it.
3. Choose your game folder (the one with `eboot.bin`) and press **Play**.

Saves and settings go to `~/.local/share/bbport`; the **Saves** page shows your
characters, finds saves of shadPS4 and other versions, and makes and restores backups; **Setup → Saves** can
make one by itself before each game and after it (off by default). The Game of the Year edition
already has The Old Hunters; with the base game, its DLC goes in **Setup → DLC folder** ([how](docs/COMPATIBILITY.md)).

## Online play

On the launcher's **Multiplayer** page, turn on **Play online**, choose a server and sign in:

- **Mz Server** (the default): bb.mzing.dev, with BBSC seamless co-op. The page opens its registration.
- **Seamless Hunt**: the community server of Seamless Co-op (BBSC), with players on
  the Windows port. Make an account from the launcher with **Create** ([docs/ONLINE.md](docs/ONLINE.md#seamless-hunt)).
- **The Hunter's Dream**: sign in with Discord. You play with bbhost's players
  ([docs/ONLINE.md](docs/ONLINE.md#the-hunters-dream-with-bbhosts-players)).
- **Your own server**: for your group, with Docker and Tailscale ([docs/SERVER.md](docs/SERVER.md)).
- **Seamless Co-op (BBSC)**, on the same page: every player needs it, and summons across areas need
  its game server, which your own server can run ([docs/ONLINE.md](docs/ONLINE.md#seamless-co-op-bbsc)).

The game always asks at the start whether to play online or offline. If you pick offline, choose **Log In** on
the title screen later for online play; until then the co-op bells are greyed out.

Everyone in a session needs update 1.09. Turn cheats off when you play with others. Ports,
firewalls and the rest: [docs/ONLINE.md](docs/ONLINE.md).

## Building from source

On Arch Linux (or CachyOS, Manjaro…):

```bash
sudo pacman -S --needed base-devel cmake ninja python python-gobject gtk4 libadwaita sdl3 \
    vulkan-headers vulkan-icd-loader glslang spirv-headers spirv-cross ffmpeg boost fmt \
    robin-map xxhash zydis miniz protobuf nlohmann-json openssl miniupnpc python-pillow ttf-dejavu
paru -S magic_enum vulkan-memory-allocator xbyak   # from the AUR

git clone --recursive https://github.com/mzIngDev/mzing-bloodborne
cd mzing-bloodborne/linux
bash build.sh
python3 ../comun/launcher_qt/mzing_launcher.py   # needs PySide6
```

With [Nix](https://nixos.org), `bash build.sh` gets every dependency by itself. DLSS needs
`bash tools/build_dlss.sh` once; the AppImage is `bash packaging/appimage-sharun.sh`, which bundles
the libraries of the PC it runs on. Releases are built with `bash packaging/appimage-in-arch.sh`
(Docker, plain Arch Linux): on distributions built for newer processors (CachyOS's x86-64-v3
repositories, for example) the AppImage would otherwise not start on CPUs without AVX2;
`python3 packaging/check-appimage.py dist/Bloodborne-bbport-x86_64.AppImage` checks that. The
*AppImage* workflow on GitHub does both, started by hand from the Actions tab. Environment
variables for the launcher's **Advanced → Developer → Extra variables**: [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md).
Problems: [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

Tests: `python3 -m unittest discover -s tests -p 'test_*.py'`, `bash build.sh --test` (it builds
first) and then `bash .github/cxx-tests.sh`. GitHub runs all three on every push to `main` and on
every pull request, in the same Arch Linux image the releases are built in
([.github/workflows/tests.yml](.github/workflows/tests.yml)).

## On Windows

mzing for Windows is in this same repository: [windows/](../windows/).

## Credits

mzing is a fork of [ayozetr/bloodborne_linux](https://github.com/ayozetr/bloodborne_linux) (support its
author on [Ko-fi](https://ko-fi.com/ayozetr)). Built on [bbport](https://github.com/deadinside28/bloodborne_pc) by deadinside28, with
[shadPS4](https://github.com/shadps4-emu/shadPS4)'s renderer, and with work from many people and
projects: everyone is in [docs/CREDITS.md](docs/CREDITS.md). It includes code from
Lantern Engine by Awaken (https://github.com/Awakenchan/LanternEngine). Components and their licenses:
[BBPORT.md](BBPORT.md#credits-and-licenses).

## License

GNU GPL v3 or later ([LICENSE](LICENSE)). Files taken from other projects keep their own notices:
most are GPL-2.0-or-later (bbport, shadPS4), which allows them to be distributed under
GPL-3.0-or-later. Third-party components keep their own licenses. NVIDIA
and DLSS are trademarks of NVIDIA Corporation.
