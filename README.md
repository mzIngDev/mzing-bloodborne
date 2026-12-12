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

**[Download](../../releases)**: each release's name ends with its system: `0.1.5-linux.1`, `0.1.5-windows.1`.

**Versions.** Both ports share one version number, followed by the system and its own count:
`0.1.5-linux.1`, `0.1.5-windows.1`. A release that changes one port alone raises its count (`0.1.5-linux.2`).

> **No game files are included.** You need your own decrypted dump of Bloodborne. This project is
> not affiliated with Sony Interactive Entertainment or FromSoftware.

Online play uses the Mz Server (bb.mzing.dev) by default.

## Included mods

- **[Jump on L3 - Modern](https://www.nexusmods.com/bloodborne/mods/156)** (Enhanced), by its author on Nexus Mods
  ([Ko-fi](https://ko-fi.com/n3r4_)): L3 jumps, R1 in the air attacks, and you can let go of ladders. Off by
  default; the launcher's "Jump on L3 (mod)" switch lays its action script (`extras/jump_on_l3`) over the
  game. It is the only file of the game's own (an edited one) that mzing ships.
