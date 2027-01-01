# mzing — Bloodborne for Linux and Windows

**English** | [Español](README.es.md)

Play Bloodborne on your PC, natively, on **Linux, Steam Deck and Windows**. **[Download](../../releases)**

> **No game files are included.** You need your own decrypted dump of Bloodborne. This project is
> not affiliated with Sony Interactive Entertainment or FromSoftware.

## What mzing adds

mzing starts from two other ports ([see which](#the-two-ports)). This is what it adds to them.

**Play together**

- **Co-op in Chalice Dungeons:** summon a friend in Seamless Co-op and explore the dungeon together.
- **Summons that join at the first call:** no more waiting about a minute for your friend to appear.
- **Your world stays yours:** a guest goes home to its own world, even after quitting to the title or a crash.
- **An online server of its own, ready to use:** the [Mz Server](#mz-server), with more than 4400 Chalice Dungeons.
- **Seamless Co-op fixes brought from
  [Yharnam Together](https://github.com/Amanises-Yharnam-Together/BBSC-Yharnam-Together):** the Bath
  Messengers sell your own character's weapons and stock again, guests keep their own Hunter's Dream progress,
  and NPCs give their gestures again.

**The story, better told**

- **Game texts corrected after the original Japanese:** hundreds of item and menu names and descriptions that were left
  untranslated, repeated or mistranslated, some with details of the story lost or changed. In English, European Spanish
  and Latin American Spanish. Always on, and your game files are not modified.

**Chalice glyphs**

- **More than 4400 online**, with the [Mz Server](#mz-server), and **2351 community glyphs offline**, included in the port
  ([credits](windows/docs/LOCAL_CHALICE.md)). Search them at the Ritual Altar, on both systems.

**Smoother and sharper**

- **A better FSR 3.1 frame generation, with three choices:** on any graphics card that FSR 3.1 supports.
  - **FSR 3.1 optimized by mzing** (the default): mzing's own version, sharper in motion than AMD's, with fewer halos, cleaner screen
    edges and more detail in foliage. It is lighter too: 34 to 47% less GPU time than AMD's on a Radeon RX 6700 XT.
  - **FSR 3.1 mzing with effects (alpha):** flames, sparks and spells are drawn again for each generated frame, so they do not look
    doubled. Closer to the real picture than AMD's in 10 of 11 test scenes; it uses more of the GPU than AMD's. Still an
    alpha: candle flames can flicker, and swirls can show in the picture when you move.
  - **FSR 3.1 (AMD):** AMD's original, unchanged.
- **FSR 4.1.1 and 4.1.2 ready to use on Linux:** the models come in the package, with nothing to build (RX 9000 cards get
  their own FP8 model, not yet tried on one). mzing's last steps take 12 to 19% off their GPU time on a Radeon 680M, with
  the same picture to the last bit.
- **More graphics options on Windows too:** anti-aliasing (FXAA, SMAA), texture quality for cards with little memory, and
  GT-VBAO ambient occlusion, as on Linux.
- **Mz UI 2K:** mzing's own sharper menus and HUD. One switch downloads and turns it on.

**Comfort and stability**

- **The best of each port, on both:** Linux gains the Saves page with backups, recommended settings for your PC and Rebirth
  at the Doll; Windows gains quick loading after a death and more controller options.
- **The PS4's damage at any frame rate:** above 30 FPS, some continuous attacks (Mensis' Brain, the piercing gazes of the
  Nightmare Frontier and the Fishing Hamlet) took up to two or three times the health they should.
- **Fewer unexpected closes:** we fixed several errors that closed the game by itself, with fixes of our own and from the
  community.
- **One launcher for Linux and Windows:** the same look and pages on both, and it installs new versions for you.
- **The launcher in 13 languages:** English, Spanish, Portuguese, French, Italian, German, Russian, Polish, Turkish, Arabic,
  Chinese, Japanese and Korean. On Linux, so is the port's menu inside the game.
- **Jump on L3** and a **gestures menu without the motion-control (gyro) icons**, as launcher options
  (see [Included mods](#included-mods)).

## Mz Server

mzing's online server, **bb.mzing.dev**. Both ports use it from the start, on Linux and Windows.

- **Online play:** messages, bloodstains, other hunters' ghosts, bells and summons.
- **Seamless Co-op (BBSC):** co-op that goes on through deaths, lamps and changes of area.
- **More than 4400 Chalice Dungeons** to search by glyph at the Ritual Altar.

To join, turn on **Play online** on the launcher's Multiplayer page and make your account from there. You can choose another
server on the same page.

## Included mods

All of them are off by default and leave your game files unchanged.

| Mod | By | What it does |
|---|---|---|
| Mz UI 2K | mzing | Sharper menus and HUD. Downloaded by the launcher. |
| [Jump on L3 - Modern](https://www.nexusmods.com/bloodborne/mods/156) (Enhanced) | its author on Nexus Mods ([n3r4_ on Ko-fi](https://ko-fi.com/n3r4_)) | L3 jumps, R1 in the air attacks, and you can let go of ladders. Its action script ships unchanged (`extras/jump_on_l3`), the only edited game file mzing includes. |
| [Stripped down gesture menu](https://www.nexusmods.com/bloodborne/mods/30) | Dommo, uploaded to Nexus Mods by goomab | The gestures menu without the motion-control icons. Works with Mz UI 2K too. |

## The two ports

Two native ports of Bloodborne (game version 1.09), one repository:

| Folder | Port | Built on |
|---|---|---|
| [linux/](linux/) | **mzing for Linux** (AppImage, Steam Deck) | [ayozetr/bloodborne_linux](https://github.com/ayozetr/bloodborne_linux), itself built on [bbport](https://github.com/deadinside28/bloodborne_pc) |
| [windows/](windows/) | **mzing for Windows** (Windows 10 and 11) | [Supermedo/bloodborne_pc](https://github.com/Supermedo/bloodborne_pc) |
| [comun/](comun/) | What both share: the art, the Discord application, the look | |

The two ports keep their own code and history (each folder came in with `git subtree`); what one
gains is carried to the other by hand. Their READMEs say what each does and who made it:
[linux/README.md](linux/README.md), [windows/README.md](windows/README.md).

**Versions.** Both ports share one version number, followed by the system and its own count:
`0.1.7-linux.1`, `0.1.7-windows.1`. A release that changes one port alone raises its count (`0.1.7-linux.2`).

Everyone else whose work is in the ports: [Linux credits](linux/docs/CREDITS.md),
[Windows credits](windows/README.md#credits).
