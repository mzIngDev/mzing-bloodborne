# mzing — Bloodborne para Linux y Windows

[English](README.md) | **Español**

Juega Bloodborne en tu PC, de forma nativa, en **Linux, Steam Deck y Windows**. **[Descargar](../../releases)**

> **No incluye archivos del juego.** Necesitas tu propia copia descifrada de Bloodborne. Este proyecto
> no tiene relación con Sony Interactive Entertainment ni FromSoftware.

## Lo que agrega mzing

mzing parte de otros dos ports ([mira cuáles](#los-dos-ports)). Esto es lo que suma sobre ellos.

**Jugar juntos**

- **Cooperativo en las mazmorras de cáliz:** invoca a un amigo en Seamless Co-op y exploren la mazmorra juntos.
- **Invocaciones que entran al primer llamado:** ya no hay que esperar cerca de un minuto a que aparezca tu amigo.
- **Tu mundo sigue siendo tuyo:** el invitado vuelve a su propio mundo, aunque salga al título o se le cierre el juego.
- **Un servidor en línea propio, listo para usar:** [Mz Server](#mz-server), con más de 4400 mazmorras de cáliz.
- **Arreglos de Seamless Co-op traídos de
  [Yharnam Together](https://github.com/Amanises-Yharnam-Together/BBSC-Yharnam-Together):** los mensajeros del baño
  vuelven a vender las armas y los objetos de tu propio personaje, los invitados conservan el avance de su propio Sueño
  del Cazador y los personajes vuelven a entregar sus gestos.

**La historia, mejor contada**

- **Textos del juego corregidos a partir del original japonés:** cientos de nombres y descripciones de objetos y menús que venían
  sin traducir, repetidos o mal traducidos, algunos con detalles de la historia perdidos o cambiados. En inglés, español de España
  y español de Latinoamérica. Siempre activo, sin modificar los archivos de tu juego.

**Glifos de cáliz**

- **Más de 4400 en línea**, con [Mz Server](#mz-server), y **2351 glifos de la comunidad sin conexión**, incluidos en el port
  ([créditos](windows/docs/LOCAL_CHALICE.md), en inglés). Búscalos en el altar ritual, en los dos sistemas.

**Más fluido y más nítido**

- **Una generación de fotogramas FSR 3.1 mejorada, con tres opciones:** en cualquier tarjeta gráfica compatible con
  FSR 3.1.
  - **FSR 3.1 optimizado por mzing** (la opción por defecto): la versión propia de mzing, más nítida en movimiento que la de AMD, con menos
    halos, bordes de pantalla más limpios y más detalle en el follaje. También es más liviana: entre 34 y 47 % menos tiempo de
    GPU que la de AMD en una Radeon RX 6700 XT.
  - **FSR 3.1 mzing con efectos (alpha):** vuelve a dibujar llamas, chispas y hechizos en cada fotograma generado, para que no se vean
    dobles. Más cerca de la imagen real que la de AMD en 10 de 11 escenas de prueba; consume más GPU que la de AMD.
    Sigue en alpha: las llamas de las velas pueden tiritar y a veces salen vórtices en la imagen al moverte.
  - **FSR 3.1 (AMD):** la original de AMD, sin cambios.
- **FSR 4.1.1 y 4.1.2 listos para usar en Linux:** los modelos vienen en el paquete, sin nada que compilar (las RX 9000
  tienen su propio modelo FP8, aún sin probar en una de ellas). El tramo final de mzing les quita entre 12 y 19 % de tiempo
  de GPU en una Radeon 680M, con la imagen idéntica hasta el último bit.
- **Más opciones gráficas también en Windows:** suavizado de bordes (FXAA, SMAA), calidad de texturas para tarjetas con
  poca memoria y oclusión ambiental GT-VBAO, igual que en Linux.
- **Mz UI 2K:** menús y HUD más nítidos, hechos por mzing. Se descargan y activan con un solo interruptor.

**Comodidad y estabilidad**

- **Lo mejor de cada port, en los dos:** Linux suma la página de partidas con respaldos, los ajustes recomendados para tu PC y el
  Renacimiento con la Muñeca; Windows suma las cargas rápidas al morir y más opciones para el control.
- **El daño de la PS4 a cualquier velocidad:** a más de 30 FPS, algunos ataques continuos (el Cerebro de Mensis, las miradas de la
  Frontera de la Pesadilla y la Aldea Pesquera) quitaban hasta dos o tres veces la vida que debían.
- **Menos cierres inesperados:** corregimos varios errores que cerraban el juego solo, con arreglos propios y de la comunidad.
- **Un mismo launcher para Linux y Windows:** el mismo aspecto y las mismas páginas en ambos, y te instala las versiones nuevas.
- **El launcher en 13 idiomas:** inglés, español, portugués, francés, italiano, alemán, ruso, polaco, turco, árabe, chino,
  japonés y coreano. En Linux, también el menú del port dentro del juego.
- **Saltar con L3** y un **menú de gestos sin los iconos del control por movimiento (giroscopio)**, como opciones del
  launcher (mira [Mods incluidos](#mods-incluidos)).

## Mz Server

El servidor en línea de mzing, **bb.mzing.dev**. Los dos ports lo usan desde el principio, en Linux y en Windows.

- **El juego en línea:** mensajes, manchas de sangre, fantasmas de otros cazadores, campanas e invocaciones.
- **Seamless Co-op (BBSC):** cooperativo que continúa tras las muertes, las lámparas y los cambios de zona.
- **Más de 4400 mazmorras de cáliz** para buscar por glifo en el altar ritual.

Para entrar, activa **Jugar en línea** en la página Multijugador del launcher y crea tu cuenta desde ahí. Ahí mismo puedes
elegir otro servidor.

## Mods incluidos

Todos vienen desactivados y no modifican los archivos de tu juego.

| Mod | Autor | Qué hace |
|---|---|---|
| Mz UI 2K | mzing | Menús y HUD más nítidos. Lo descarga el launcher. |
| [Jump on L3 - Modern](https://www.nexusmods.com/bloodborne/mods/156) (Enhanced) | su autor en Nexus Mods ([n3r4_ en Ko-fi](https://ko-fi.com/n3r4_)) | L3 salta, R1 ataca en el aire y puedes soltarte de las escaleras. Su script de acciones va sin cambios (`extras/jump_on_l3`) y es el único archivo del juego editado que incluye mzing. |
| [Stripped down gesture menu](https://www.nexusmods.com/bloodborne/mods/30) | Dommo, subido a Nexus Mods por goomab | El menú de gestos sin los iconos del control por movimiento. También funciona con Mz UI 2K. |

## Los dos ports

Dos ports nativos de Bloodborne (versión 1.09 del juego) en un solo repositorio:

| Carpeta | Port | Basado en |
|---|---|---|
| [linux/](linux/) | **mzing para Linux** (AppImage, Steam Deck) | [ayozetr/bloodborne_linux](https://github.com/ayozetr/bloodborne_linux), a su vez basado en [bbport](https://github.com/deadinside28/bloodborne_pc) |
| [windows/](windows/) | **mzing para Windows** (Windows 10 y 11) | [Supermedo/bloodborne_pc](https://github.com/Supermedo/bloodborne_pc) |
| [comun/](comun/) | Lo que comparten: el arte, la aplicación de Discord y el aspecto | |

Cada port conserva su propio código e historial (cada carpeta entró con `git subtree`); lo que gana uno se
lleva al otro a mano. Sus README explican, en inglés, qué hace cada uno y quién lo hizo:
[linux/README.md](linux/README.md), [windows/README.md](windows/README.md).

**Versiones.** Los dos ports comparten un número de versión, seguido del sistema y su propia cuenta:
`0.1.7-linux.1`, `0.1.7-windows.1`. Una versión que cambia un solo port sube su cuenta (`0.1.7-linux.2`).

Todas las demás personas cuyo trabajo está en los ports: [créditos de Linux](linux/docs/CREDITS.md) y
[créditos de Windows](windows/README.md#credits), en inglés.
