# mzing — Bloodborne for Linux and Windows

Two native ports of Bloodborne (game version 1.09), one repository:

| Folder | Port | Built on |
|---|---|---|
| [linux/](linux/) | **mzing for Linux** (AppImage, Steam Deck) | [ayozetr/bloodborne_linux](https://github.com/ayozetr/bloodborne_linux), itself built on [bbport](https://github.com/deadinside28/bloodborne_pc) |
| [windows/](windows/) | **mzing for Windows** (Windows 10 and 11) | [Supermedo/bloodborne_pc](https://github.com/Supermedo/bloodborne_pc) |
| [comun/](comun/) | What both share: the art, the Discord application, the look | |

The two ports keep their own code and history (each folder came in with `git subtree`); what one
gains is carried to the other by hand. Their READMEs say what each does and who made it:
[linux/README.md](linux/README.md), [windows/README.md](windows/README.md).

**[Download](../../releases)**: each release's name ends with its system: `0.1.7-linux.1`, `0.1.7-windows.1`.

**Versions.** Both ports share one version number, followed by the system and its own count:
`0.1.7-linux.1`, `0.1.7-windows.1`. A release that changes one port alone raises its count (`0.1.7-linux.2`).

> **No game files are included.** You need your own decrypted dump of Bloodborne. This project is
> not affiliated with Sony Interactive Entertainment or FromSoftware.

## What mzing adds

- **Mz Server by default:** online play and Seamless Co-op (BBSC) use the Mz Server (bb.mzing.dev), and
  you can choose another server on the launcher's Multiplayer page.
- **Chalice glyphs on the Mz Server:** search a glyph at the Ritual Altar while playing Seamless Co-op, with a catalog of
  2351 community glyphs ([credits](windows/docs/LOCAL_CHALICE.md)).
- **Offline Chalice glyphs on both systems:** the same 2351 glyphs, searched at the Ritual Altar without a server.
- **Seamless Co-op in Chalice Dungeons:** the guest enters the dungeon with the host.
- **Summons that join at the first call:** a guest no longer has to wait about a minute for the host's second call.
- **FSR 4.1.1 and 4.1.2 ready to use on Linux too:** the models come in the package, with nothing to build (RX 9000 cards get their own FP8 model, not yet tried on one).
- **One launcher for Linux and Windows:** the same look and pages on both, adapted to what each system offers.
- **More graphics options on Windows too:** anti-aliasing (FXAA, SMAA), texture quality for cards with little memory, and
  GT-VBAO ambient occlusion, as on Linux.
- **Updates from the launcher** on both systems: it tells you when a new version is out and installs it.
- **Mz UI 2K:** mzing's own sharper menus and HUD. One switch downloads and turns it on.
- **Jump on L3** and the **gestures menu without the motion-control (gyro) icons**, built in as launcher options
  (see [Included mods](#included-mods)).
- **Seamless Co-op fixes brought from
  [Yharnam Together](https://github.com/Amanises-Yharnam-Together/BBSC-Yharnam-Together):** the Bath
  Messengers sell your own character's weapons and stock again, guests keep their own Hunter's Dream progress,
  and NPCs give their gestures again.

## Included mods

All of them are off by default and leave your game files unchanged.

| Mod | By | What it does |
|---|---|---|
| Mz UI 2K | mzing | Sharper menus and HUD. Downloaded by the launcher. |
| [Jump on L3 - Modern](https://www.nexusmods.com/bloodborne/mods/156) (Enhanced) | its author on Nexus Mods ([n3r4_ on Ko-fi](https://ko-fi.com/n3r4_)) | L3 jumps, R1 in the air attacks, and you can let go of ladders. Its action script ships unchanged (`extras/jump_on_l3`), the only edited game file mzing includes. |
| [Stripped down gesture menu](https://www.nexusmods.com/bloodborne/mods/30) | Dommo, uploaded to Nexus Mods by goomab | The gestures menu without the motion-control icons. Works with Mz UI 2K too. |

Everyone else whose work is in the ports: [Linux credits](linux/docs/CREDITS.md),
[Windows credits](windows/README.md#credits).
