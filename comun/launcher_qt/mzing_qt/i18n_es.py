# SPDX-License-Identifier: GPL-2.0-or-later
"""The shared launcher in Spanish (i18n.py: the key is the English text)."""

ES = {
    # Sections and the head
    'Graphics': 'Gráficos', 'Controls': 'Controles', 'Multiplayer': 'Multijugador', 'Mods': 'Mods',
    'Trophies': 'Trofeos', 'Setup': 'Configuración', 'Advanced': 'Avanzado', 'Log': 'Registro',
    'About': 'Acerca de', 'Play': 'Jugar', 'Running': 'En marcha',
    # Graphics
    'Display': 'Pantalla', 'Auto': 'Automático', 'Aspect ratio': 'Relación de aspecto',
    'Wider than 16:9 sees more to the sides, taller more above and below; the UI keeps to the screen edges':
        'Más ancha que 16:9: se ve más a los lados; más alta: más arriba y abajo; la interfaz se queda en los bordes',
    'Auto (by monitor)': 'Automática (según el monitor)', 'Output resolution': 'Resolución de salida',
    'The upscaler fills the frame; Steam Deck: 1280×800 (16:10)':
        'El escalador llena la imagen; Steam Deck: 1280×800 (16:10)',
    'Same as the monitor': 'Igual a la del monitor',
    "The output resolution is the monitor's own, set at every start":
        'La resolución de salida es la del monitor y se ajusta en cada inicio',
    'Custom output resolution': 'Resolución de salida personalizada',
    'Width × height; used while the output resolution is 1920 × 1080. Empty: off':
        'Ancho × alto; se usa mientras la resolución de salida sea 1920 × 1080. Vacío: desactivada',
    'Other versions': 'Otras versiones',
    'Install another version of the port, newer or older; saves and settings are kept':
        'Instala otra versión del port, más nueva o más antigua; se conservan las partidas y los ajustes',
    'Loading the list of versions…': 'Cargando la lista de versiones…',
    'Could not load the list of versions: {}': 'No se pudo cargar la lista de versiones: {}',
    'No versions found.': 'No se encontraron versiones.', 'Installed: v{}': 'Instalada: v{}',
    'The launcher closes, installs the version and opens again. To stay on an older one, switch off "Check for '
    'updates".': 'El launcher se cierra, instala la versión y se abre de nuevo. Para quedarte en una más antigua, '
                 'desactiva «Buscar actualizaciones».',
    'HUD position (ultrawide)': 'Posición del HUD (ultrapanorámico)',
    'HUD position': 'Posición del HUD',
    'How far toward the screen edges the HUD goes on a screen that is not 16:9':
        'Cuánto se acerca el HUD a los bordes en una pantalla que no es 16:9',
    'How far toward the screen edges the HUD goes on a screen wider than 16:9':
        'Cuánto se acerca el HUD a los bordes en una pantalla más ancha que 16:9',
    'Screen edges': 'Bordes de la pantalla', 'Halfway': 'A medio camino', 'Centred (16:9)': 'Centrado (16:9)',
    'Field of view': 'Campo de visión',
    "0 the game's, 10 widest (half again); applies at once, also in the game's menu":
        '0 el del juego, 10 el más amplio (1,5 veces); se aplica al instante, también en el menú del juego',
    'Fullscreen': 'Pantalla completa', 'Present mode': 'Modo de presentación', 'Mailbox': 'Mailbox',
    'FIFO (VSync)': 'FIFO (VSync)', 'FIFO Relaxed': 'FIFO relajado', 'Immediate': 'Inmediato',
    'Allow HDR': 'Permitir HDR', 'Display type': 'Tipo de pantalla', 'PC monitor': 'Monitor de PC', 'TV': 'TV', 'Dark monitor': 'Monitor oscuro',
    'Picture for a TV, a PC monitor (darker shadows) or a dark monitor':
        'Imagen para TV, monitor de PC (sombras más oscuras) o monitor oscuro',
    'Camera fade': 'Transparencia de la cámara',
    'Characters close to the camera turn see-through': 'Los personajes pegados a la cámara se vuelven transparentes',
    'Upscaler': 'Escalador', 'Stored in bbport.ini; in game, change it in the menu (Insert or L3+R3)':
        'Se guarda en bbport.ini; en el juego se cambia en el menú (Insert o L3+R3)',
    'TAA (native anti-aliasing)': 'TAA (suavizado nativo)', 'Off': 'Desactivado',
    'DLSS (NVIDIA GeForce RTX)': 'DLSS (NVIDIA GeForce RTX)', 'FSR 4 (best quality)': 'FSR 4 (mejor calidad)',
    'FSR 4.1.2 (experimental)': 'FSR 4.1.2 (experimental)', 'FSR 4.1.1 (experimental)': 'FSR 4.1.1 (experimental)',
    'FSR 3.1 (every GPU)': 'FSR 3.1 (cualquier tarjeta)',
    'Preset': 'Calidad', 'Native AA (×1.0)': 'AA nativo (×1,0)', 'Quality (×1.5)': 'Calidad (×1,5)',
    'Balanced (×1.7)': 'Equilibrado (×1,7)', 'Performance (×2)': 'Rendimiento (×2)',
    'Ultra Performance (×3)': 'Ultra rendimiento (×3)', 'Sharpening (RCAS)': 'Nitidez (RCAS)',
    "Without an upscaler too: over the game's AA or FXAA":
        'También sin escalador: sobre el AA del juego o FXAA',
    'Sharpness': 'Intensidad de la nitidez', 'Object motion vectors': 'Vectores de movimiento de objetos',
    'Less ghosting on characters; costs about 10% FPS': 'Menos estelas en los personajes; cuesta un 10 % de FPS',
    'Show FPS': 'Mostrar FPS', 'Frame rate': 'Fotogramas por segundo', 'Mode': 'Modo',
    'Which frame rate patch to apply to the game': 'Qué parche de fotogramas se aplica al juego',
    'Unlocked (patch)': 'Sin límite (parche)', '30 (as on PS4)': '30 (como en PS4)',
    'Frame generation': 'Generación de fotogramas', "Frames between the game's frames":
        'Fotogramas intercalados entre los del juego',
    'DLSS 2x (NVIDIA RTX 40/50)': 'DLSS 2x (NVIDIA RTX 40/50)', 'DLSS 3x (NVIDIA RTX 50)': 'DLSS 3x (NVIDIA RTX 50)',
    'DLSS 4x (NVIDIA RTX 50)': 'DLSS 4x (NVIDIA RTX 50)',
    'AMD FSR 3.1 Frame Generation (any GPU)': 'Generación de fotogramas AMD FSR 3.1 (cualquier tarjeta)',
    'AMD ML-FG 4.0.1 (RX 9000, experimental)': 'AMD ML-FG 4.0.1 (RX 9000, experimental)',
    'AMD ML-FG 4.0.2 (RX 9000, experimental)': 'AMD ML-FG 4.0.2 (RX 9000, experimental)',
    'NVIDIA DLSS Frame Generation (RTX 40/50)': 'Generación de fotogramas NVIDIA DLSS (RTX 40/50)',
    'Multiplier': 'Multiplicador', '2×': '2×', '3× (DLSS on RTX 50)': '3× (DLSS en RTX 50)',
    '4× (DLSS on RTX 50)': '4× (DLSS en RTX 50)', 'Fit to display refresh': 'Ajustar a la frecuencia de la pantalla',
    "Frame generation keeps to the screen's refresh rate":
        'La generación de fotogramas no pasa de la frecuencia de la pantalla',
    'Game effects': 'Efectos del juego', 'Game patches; they apply when the game starts':
        'Parches del juego; se aplican al iniciarlo',
    'Model detail': 'Detalle de los modelos', 'As in the game': 'Como en el juego', 'Highest (−2)': 'Máximo (−2)',
    'Lower (1)': 'Menor (1)', 'Lowest (2)': 'Mínimo (2)', 'Texture quality': 'Calidad de las texturas',
    'Large textures in video memory': 'Texturas grandes en la memoria de video', 'Full': 'Completa',
    'Half': 'Mitad', 'Quarter': 'Cuarto', 'Anti-aliasing': 'Suavizado de bordes',
    'The upscalers smooth edges by themselves; SMAA only runs without one':
        'Los escaladores ya suavizan los bordes; SMAA solo funciona sin escalador', "The game's own": 'El del juego',
    'FXAA2_GS': 'FXAA2_GS', 'SMAA': 'SMAA', 'GT-VBAO ambient occlusion': 'Oclusión ambiental GT-VBAO',
    "Instead of the game's SSAO (needs SSAO on)": 'En lugar del SSAO del juego (necesita SSAO activado)',
    'Chromatic aberration': 'Aberración cromática', 'Depth of field (DoF)': 'Profundidad de campo (DoF)',
    'Motion blur': 'Desenfoque de movimiento', 'SSAO': 'SSAO', 'Bloom': 'Resplandor (bloom)',
    'Dynamic light shadows': 'Sombras de luces dinámicas',
    'SSR reflections (not in the original game)': 'Reflejos SSR (no estaban en el juego)',
    # Controls
    'Gamepad': 'Mando', 'Button prompts': 'Iconos de botones', 'Automatic (by controller)': 'Automático (según el mando)',
    'PlayStation': 'PlayStation', 'Xbox': 'Xbox', 'Nintendo Switch': 'Nintendo Switch',
    'Keyboard and mouse': 'Teclado y ratón', 'Swap the sticks': 'Intercambiar los sticks',
    'Invert the controller camera horizontally': 'Invertir la cámara del mando en horizontal',
    'Invert the controller camera vertically': 'Invertir la cámara del mando en vertical',
    'Even camera speed on diagonals': 'Misma velocidad de cámara en diagonal',
    'Stick camera speed, horizontal': 'Velocidad de la cámara con el stick, horizontal',
    'Stick camera speed, vertical': 'Velocidad de la cámara con el stick, vertical',
    'Mouse look': 'Cámara con el ratón',
    'A click in the game window takes the mouse, F1 releases it': 'Un clic en la ventana del juego captura el ratón; F1 lo suelta',
    'Mouse sensitivity': 'Sensibilidad del ratón', 'Invert mouse Y axis': 'Invertir el eje Y del ratón',
    'Invert mouse X axis': 'Invertir el eje X del ratón',
    # Multiplayer
    'Online play': 'Juego en línea',
    'Messages, bloodstains, ghosts, bells and summons. Everyone needs game version 1.09 and the same server':
        'Mensajes, manchas de sangre, fantasmas, campanas e invocaciones. Todos necesitan la versión 1.09 del juego '
        'y el mismo servidor',
    'Play online': 'Jugar en línea', 'On: the game signs in to the server when it starts':
        'Activado: el juego inicia sesión en el servidor al arrancar',
    'Server': 'Servidor', 'Mz Server': 'Servidor Mz', 'Seamless Hunt': 'Seamless Hunt',
    'shadNet personalizado': 'shadNet personalizado', "The Hunter's Dream": 'The Hunter\'s Dream',
    "bb.mzing.dev: Mz's server, with BBSC seamless co-op": 'bb.mzing.dev: el servidor de Mz, con cooperativo BBSC',
    'play.seamlesshunt.com: the BBSC community server': 'play.seamlesshunt.com: el servidor BBSC de la comunidad',
    "A shadNet server of your own (shadnet-p2p), or a friend's": 'Un servidor shadNet tuyo (shadnet-p2p) o de un amigo',
    "A shadNet server of your own, or a friend's": 'Un servidor shadNet tuyo o de un amigo',
    "Co-op with bbhost's players; sign in with Discord": 'Cooperativo con los jugadores de bbhost; se entra con Discord',
    'Account': 'Cuenta', 'Each server keeps its own; the launcher remembers one for each':
        'Cada servidor tiene la suya; el launcher recuerda una por servidor',
    'Online ID': 'ID en línea', 'The account name (NPID)': 'El nombre de la cuenta (NPID)', 'Password': 'Contraseña',
    'Create': 'Crear', 'Create a Mz Server account': 'Crear una cuenta en el Servidor Mz',
    'On its registration page': 'En su página de registro',
    'Its account is a Discord sign-in: for now, sign in from the current launcher; this one keeps it':
        'Su cuenta se inicia con Discord: por ahora, inicia sesión desde el launcher actual; este la conserva',
    "The server of your own (shadnet-p2p) or a friend's": 'Tu propio servidor (shadnet-p2p) o el de un amigo',
    'Server address': 'Dirección del servidor', 'host:port; without a port, 31313': 'host:puerto; sin puerto, 31313',
    'WebAPI address': 'Dirección de la WebAPI', "Empty: the server's port 31315": 'Vacío: el puerto 31315 del servidor',
    'Game server': 'Servidor del juego',
    'Messages, bloodstains and ghosts (http://host)': 'Mensajes, manchas de sangre y fantasmas (http://host)',
    'Seamless co-op (BBSC)': 'Cooperativo continuo (BBSC)', 'Applies when the game starts': 'Se aplica al iniciar el juego',
    'Seamless co-op': 'Cooperativo continuo',
    'Summons stay through the whole world; its options are in the current launcher for now':
        'Las invocaciones siguen por todo el mundo; por ahora sus opciones están en el launcher actual',
    'Connection': 'Conexión', 'UPnP': 'UPnP',
    'Opens the co-op port on the router by itself; off with Tailscale or another VPN':
        'Abre solo el puerto del cooperativo en el router; desactívalo con Tailscale u otra VPN',
    # Mods
    'Folders of your mods folder, each with dvdroot_ps4 (or chr/, parts/, ...) inside':
        'Las carpetas de tu carpeta de mods, cada una con dvdroot_ps4 (o chr/, parts/, ...) adentro',
    'Load mods': 'Cargar mods', 'Off: the game as it is, with the included mods only':
        'Desactivado: el juego tal cual, solo con los mods incluidos',
    'Mods folder': 'Carpeta de mods', 'Choose…': 'Elegir…', 'Included mods': 'Mods incluidos',
    'Mods that come with mzing, laid under your own mods': 'Mods que trae mzing, por debajo de los tuyos',
    'Mz UI 2K': 'Mz UI 2K',
    'Sharper menus, icons and item pictures for 1440p and 4K. Downloads its textures (165 MB) the first time; '
    'applies when the game starts':
        'Menús, iconos e imágenes de objetos más nítidos para 1440p y 4K. Descarga sus texturas (165 MB) la primera '
        'vez; se aplica al iniciar el juego',
    'Jump on L3 (mod)': 'Salto en L3 (mod)',
    'L3 jumps, R1 in the air attacks, and you can let go of ladders. "Jump on L3 - Modern" by its author on Nexus '
    'Mods (nexusmods.com/bloodborne/mods/156); support them at ko-fi.com/n3r4_':
        'L3 salta, R1 en el aire ataca y puedes soltarte de las escaleras. "Jump on L3 - Modern", de su autor en '
        'Nexus Mods (nexusmods.com/bloodborne/mods/156); apóyalo en ko-fi.com/n3r4_',
    'Your mods': 'Tus mods', '{} in {}': '{} en {}', 'Open folder': 'Abrir carpeta',
    'Add or remove mods there; this list follows': 'Agrega o quita mods ahí; esta lista se actualiza sola',
    'Not a mod: {}': 'No es un mod: {}', 'None yet: put each mod in its own folder in {}':
        'Ninguno todavía: pon cada mod en su propia carpeta dentro de {}',
    'empty': 'vacía', 'still an archive: extract it here': 'todavía está comprimida: descomprímela aquí',
    'several folders: put each mod in its own folder in Mods (each with dvdroot_ps4, or folders like chr, parts, map)':
        'varias carpetas: pon cada mod en su propia carpeta dentro de Mods (cada una con dvdroot_ps4, o carpetas '
        'como chr, parts, map)',
    'no game files: expected dvdroot_ps4, or folders like chr, parts, map':
        'no tiene archivos del juego: se espera dvdroot_ps4, o carpetas como chr, parts, map',
    # Trophies
    '{} of {} earned ({}%). They are kept when the game unlocks them, and shown in the game':
        '{} de {} conseguidos ({} %). Se guardan cuando el juego los desbloquea y se muestran en el juego',
    'List': 'Lista', 'Platinum': 'Platino', 'Gold': 'Oro', 'Silver': 'Plata', 'Bronze': 'Bronce',
    'Hidden trophy': 'Trofeo oculto', 'Its name shows once you earn it': 'Su nombre aparece cuando lo consigues',
    'Choose the game folder in Setup': 'Elige la carpeta del juego en Configuración',
    # Setup
    'Game': 'Juego', 'The decrypted game (CUSA03173 or another region), its add-ons and your saves':
        'El juego descifrado (CUSA03173 u otra región), sus DLC y tus partidas',
    'Game folder': 'Carpeta del juego', 'The folder with eboot.bin': 'La carpeta con eboot.bin',
    'Add-ons folder': 'Carpeta de los DLC', 'The Old Hunters; empty: none': 'The Old Hunters; vacía: ninguno',
    'Saves folder': 'Carpeta de las partidas', "Empty: the launcher's own": 'Vacía: la del launcher',
    'Languages': 'Idiomas', 'Launcher language': 'Idioma del launcher', 'System': 'El del sistema',
    'Game language': 'Idioma del juego', "The console's system language, which the game follows":
        'El idioma de sistema de la consola, que el juego sigue',
    'Game text': 'Textos del juego', 'Voices': 'Voces', 'As the game picks': 'Como elija el juego',
    'Launcher': 'Launcher', 'Check for updates': 'Buscar actualizaciones',
    'When the launcher opens; a newer version shows a pop-up': 'Al abrir el launcher; si hay una versión nueva, te avisa',
    'Shortcut': 'Acceso directo',
    'Start the game from your desktop or the applications menu': 'Inicia el juego desde el escritorio o el menú de aplicaciones',
    'Applications menu': 'Menú de aplicaciones', 'Start menu': 'Menú Inicio', 'Desktop': 'Escritorio',
    # Advanced
    'Skip the start-up logos': 'Saltar los logos del inicio',
    'Mute when the window is in the background': 'Silenciar cuando la ventana está en segundo plano',
    'Free camera (Cross + L3)': 'Cámara libre (Equis + L3)',
    'Debug menu (touchpad left / Tab; needs the fonts)': 'Menú de depuración (panel táctil izquierdo / Tab; necesita las fuentes)',
    'Tweaks': 'Ajustes', 'No Rally': 'Sin recuperación (Rally)', 'Attacks give no health back': 'Los ataques no devuelven vida',
    'Camera further away': 'Cámara más lejos', 'No automatic camera turn': 'Sin giro automático de cámara',
    'The camera does not turn by itself as you move; the stick and lock-on still work':
        'La cámara no gira sola al moverte; el stick y el fijado siguen funcionando',
    'Run with less stick tilt': 'Correr con menos inclinación del stick',
    'About 70% tilt runs, not 90%': 'Se corre con un 70 % de inclinación, no un 90 %',
    'Dark Souls body physics': 'Física de cuerpos de Dark Souls', 'Bodies and things fly from hits':
        'Los cuerpos y objetos salen volando con los golpes',
    'Circle confirms': 'Círculo confirma',
    'Japanese buttons: Circle confirms, Cross goes back': 'Botones japoneses: Círculo confirma, Equis vuelve',
    'Cheats': 'Trucos', 'Immortal': 'Inmortal', 'Damage lands, but health stays at 1 or more':
        'El daño entra, pero la vida no baja de 1',
    'Invisible': 'Invisible', 'Enemies do not see you until you attack': 'Los enemigos no te ven hasta que atacas',
    'Silent': 'Silencioso', 'Enemies do not hear you, but see you': 'Los enemigos no te oyen, pero sí te ven',
    'Rally does not fade': 'El Rally no se pierde', 'Control an enemy': 'Controlar a un enemigo',
    'R3: control the target, L3: back. Not with the free camera':
        'R3: controlar al objetivo, L3: volver. No junto con la cámara libre',
    # About
    'The native {} port of Bloodborne, for your own copy of the game. No game files are included. Not affiliated '
    'with Sony Interactive Entertainment or FromSoftware.':
        'El port nativo de Bloodborne para {}, para tu propia copia del juego. No incluye archivos del juego. Sin '
        'relación con Sony Interactive Entertainment ni FromSoftware.',
    'Links': 'Enlaces', 'Open': 'Abrir', 'mzing on GitHub': 'mzing en GitHub',
    'The code, the issues and the releases': 'El código, los reportes y las versiones', 'Downloads': 'Descargas',
    'Every version, with what changed': 'Todas las versiones, con sus cambios', 'Credits and licences': 'Créditos y licencias',
    'The projects mzing builds on': 'Los proyectos en los que se basa mzing', 'Updates': 'Actualizaciones',
    'Check now': 'Comprobar ahora', 'Ask GitHub for a newer version': 'Pregunta a GitHub si hay una versión nueva',
    # Messages
    'Not saved: {}': 'No se guardó: {}', 'Could not start: {}': 'No se pudo iniciar: {}',
    'The game ended with an error ({}): see Log': 'El juego terminó con un error ({}): mira el Registro',
    'Could not check for updates: {}': 'No se pudo buscar actualizaciones: {}',
    'You have the latest version ({})': 'Tienes la última versión ({})', 'Version {} is available': 'La versión {} está disponible',
    'Saves and settings are kept.': 'Tus partidas y ajustes se conservan.', "What's new": 'Novedades', 'Later': 'Más tarde',
    'Update': 'Actualizar', 'Download': 'Descargar', 'Downloading… {} %': 'Descargando… {} %',
    'Downloading… {} MB': 'Descargando… {} MB', 'Could not update: {}': 'No se pudo actualizar: {}',
    'Updated: the new version opens next time': 'Actualizado: la versión nueva se abre la próxima vez',
    'Could not create the shortcut: {}': 'No se pudo crear el acceso directo: {}',
    'Shortcut created on the desktop': 'Acceso directo creado en el escritorio',
    'Bloodborne added to the applications menu': 'Bloodborne agregado al menú de aplicaciones',
    'Mz UI 2K: downloading… {} %': 'Mz UI 2K: descargando… {} %', 'Mz UI 2K: downloading… {} MB': 'Mz UI 2K: descargando… {} MB',
    'Mz UI 2K could not be downloaded: {}': 'No se pudo descargar Mz UI 2K: {}',
    'Mz UI 2K is ready: it applies when the game starts': 'Mz UI 2K está listo: se aplica al iniciar el juego',
    'The game ended with an error: its log is last_run.log in the saves folder':
        'El juego terminó con un error: su registro es last_run.log, en la carpeta de las partidas',
    'Close the game before updating.': 'Cierra el juego antes de actualizar.',
    'This section is still in the old launcher.': 'Esta sección sigue en el launcher anterior.',
}

# Options added with the rest of each port's settings.
ES.update({
    "Map (Hunter's Atlas)": "Mapa (Hunter's Atlas)",
    'The maps are prepared in the classic launcher for now': 'Por ahora, los mapas se preparan en el launcher clásico',
    'Map in the game': 'Mapa en el juego', 'Travel to lamps from the map': 'Viajar a las lámparas desde el mapa',
    'Items on the map': 'Objetos en el mapa',
    'Monitor': 'Monitor', 'Where the game opens, in a window and in fullscreen':
        'Dónde se abre el juego, en ventana y en pantalla completa',
    'Main monitor': 'Monitor principal', 'Auto (the one you play with)': 'Automático (el que uses para jugar)',
    'Borderless fullscreen': 'Pantalla completa sin bordes',
    'The game in a window without a frame over the whole monitor: Alt+Tab is instant and other windows can be on '
    'top of it': 'El juego en una ventana sin marco que cubre todo el monitor: Alt+Tab es instantáneo y otras '
                 'ventanas pueden quedar encima',
    'Exclusive fullscreen': 'Pantalla completa exclusiva',
    'Fullscreen takes the display over instead of covering the desktop: frames can arrive more evenly, but '
    'switching windows takes a moment': 'La pantalla completa toma el monitor en vez de cubrir el escritorio: los '
                                        'fotogramas pueden llegar más parejos, pero cambiar de ventana tarda un momento',
    'Window size': 'Tamaño de la ventana',
    'In a window: the size it opens at; you can still drag its edges':
        'En ventana: el tamaño con que se abre; igual puedes arrastrar sus bordes',
    'Same as the output resolution': 'El de la resolución de salida', 'As I left it': 'Como la dejé',
    'Custom size': 'Tamaño personalizado', 'As the game opens it': 'Como la abre el juego',
    'Custom window size': 'Tamaño personalizado de la ventana', 'Width × height, for "Custom size"':
        'Ancho × alto, para "Tamaño personalizado"',
    'Variable refresh rate (VRR)': 'Frecuencia variable (VRR)',
    'For a G-Sync or FreeSync display: no tearing and no V-Sync lag. Turn G-Sync/FreeSync on in the NVIDIA/AMD '
    'control panel; fullscreen works best': 'Para monitores G-Sync o FreeSync: sin cortes de imagen y sin el retraso '
                                            'de V-Sync. Activa G-Sync/FreeSync en el panel de NVIDIA/AMD; funciona '
                                            'mejor en pantalla completa',
    'On (G-Sync / FreeSync)': 'Activada (G-Sync / FreeSync)', 'FSR 4.1 backend': 'Motor de FSR 4.1',
    "Vulkan (fsr4vk), or AMD's DX12 library": 'Vulkan (fsr4vk) o la biblioteca DX12 de AMD',
    'FPS limit': 'Límite de FPS',
    "0: no limit. Above 120 FPS the game's movement may break: running and rolls slow down":
        '0: sin límite. Por encima de 120 FPS el movimiento del juego puede fallar: correr y rodar se vuelven lentos',
    "Above 120 FPS the game's movement may break: running and rolls slow down":
        'Por encima de 120 FPS el movimiento del juego puede fallar: correr y rodar se vuelven lentos',
    'Auto (display refresh, max 120)': 'Automático (la del monitor, máx. 120)',
    'No limit  ⚠': 'Sin límite  ⚠', 'Performance': 'Rendimiento',
    'Low latency (NVIDIA Reflex / AMD Anti-Lag 2)': 'Baja latencia (NVIDIA Reflex / AMD Anti-Lag 2)',
    'Fewer frames queue up before the graphics card: less input lag. NVIDIA: driver 550 or newer':
        'Se acumulan menos fotogramas ante la tarjeta gráfica: menos retraso en los controles. NVIDIA: driver 550 o '
        'más nuevo',
    'On': 'Activada', 'On + Boost': 'Activada + Boost', 'Two-stage GPU pipeline': 'Proceso de GPU en dos etapas',
    '20–30% faster; turn it off if the game is unstable': 'Entre un 20 y un 30 % más rápido; desactívalo si el juego '
                                                          'es inestable',
    'Auto (on with 8 or more CPU threads)': 'Automático (activado con 8 hilos de CPU o más)',
    'Off (steadier, slower)': 'Desactivado (más estable, más lento)',
    'GPU data read by the CPU': 'Lectura de datos de la GPU por la CPU', 'Soft (default)': 'Suave (por defecto)',
    'Off (faster; characters may warp)': 'Desactivada (más rápido; los personajes pueden deformarse)',
    'Exact (slowest, for finding bugs)': 'Exacta (la más lenta, para buscar errores)',
    'Low-VRAM profile': 'Perfil para poca memoria de video',
    'A larger texture budget and, at 1080p with an upscaler, a smaller scene from the start':
        'Más espacio para texturas y, a 1080p con escalador, una escena más chica desde el inicio',
    'Auto (cards up to 6 GB)': 'Automático (tarjetas de hasta 6 GB)',
    'Warn when video memory is full': 'Avisar cuando la memoria de video esté llena',
    'A notice in the game when it stays full, with what to close or lower':
        'Un aviso en el juego cuando sigue llena, con qué cerrar o bajar',
    'Warn when video memory runs low': 'Avisar cuando falte memoria de video',
    'Off: no "Video memory is running low" banner in the game':
        'Desactivado: el juego no muestra el aviso de memoria de video baja',
    'Controller': 'Mando', 'The chosen one is taken as soon as it connects': 'El elegido se usa apenas se conecta',
    'Stick dead zone (%)': 'Zona muerta de los sticks (%)',
    'How far a stick moves before it counts': 'Cuánto hay que mover un stick para que cuente',
    'Gestures menu without motion-control icons': 'Menú de gestos sin iconos de control por movimiento',
    '"Stripped down gesture menu" by Dommo (nexusmods.com/bloodborne/mods/30); applies when the game starts':
        '«Stripped down gesture menu» de Dommo (nexusmods.com/bloodborne/mods/30); se aplica al iniciar el juego',
    'Port menu with L3 + R3': 'Menú del port con L3 + R3',
    "How long both sticks are held to open the port's menu; Insert always opens it":
        'Cuánto mantener ambos sticks para abrir el menú del port; Insert siempre lo abre',
    'Hold 0.8 s': 'Mantener 0,8 s', 'Hold 2 s': 'Mantener 2 s', 'Off (Insert only)': 'Desactivado (solo Insert)',
    'In-game menu on the controller': 'Menú del juego en el mando',
    'L3 + R3 (press both sticks)': 'L3 + R3 (presionar ambos sticks)',
    'Select + Start (View + Menu)': 'Select + Start (Vista + Menú)',
    'Keyboard layout': 'Distribución del teclado', 'Keys you assigned are kept': 'Las teclas que asignaste se conservan',
    'bbport 0.7 (Dark Souls III)': 'bbport 0.7 (Dark Souls III)', 'This PC': 'Este equipo',
    'Classic (Linux versions)': 'Clásica (versiones de Linux)', 'In-game menu key': 'Tecla del menú del juego',
    'Home': 'Inicio', 'End': 'Fin', 'Delete': 'Supr', 'Page Up': 'Re Pág', 'Page Down': 'Av Pág',
    'No key': 'Ninguna',
    'Saves': 'Partidas', 'Back up the saves before each start': 'Copia de las partidas antes de cada inicio',
    'Backups kept': 'Copias que se guardan',
    'The oldest go': 'Las más viejas se borran',
    'Back up the saves when the game closes': 'Copia de las partidas al cerrar el juego',
    'Playing': 'Al jugar', 'Player name': 'Nombre del jugador', 'The name the game shows for you':
        'El nombre que el juego muestra para ti',
    "Show what I'm playing on Discord": 'Mostrar en Discord a qué juego',
    'Where you are or the boss, your build, level and co-op': 'Dónde estás o el jefe, tu build, nivel y cooperativo',
    "Show my hunter's stats on Discord": 'Mostrar en Discord las estadísticas de mi cazador',
    'Steam overlay': 'Overlay de Steam',
    "Steam's button, FPS counter and screenshots when the game starts from Steam":
        'El botón de Steam, su contador de FPS y sus capturas cuando el juego se abre desde Steam',
    'When the game starts': 'Al iniciar el juego', 'Keep the launcher open': 'Dejar el launcher abierto',
    'Minimize it': 'Minimizarlo', 'Close it': 'Cerrarlo',
    'Open the launcher again when the game closes': 'Volver a mostrar el launcher al cerrar el juego',
    'With "Minimize it" or "Close it"': 'Con "Minimizarlo" o "Cerrarlo"',
    'Applications menu': 'Menú de aplicaciones',
    'Graphics card': 'Tarjeta gráfica', 'On a laptop with two: the dedicated one; applies when the game starts':
        'En una laptop con dos: la dedicada; se aplica al iniciar el juego',
    'Skip the "online / offline" choice': 'Saltar la elección "en línea / sin conexión"',
    'The game opens its main menu at once: online when online play is on, offline otherwise (game patch)':
        'El juego abre su menú principal enseguida: en línea si el juego en línea está activado y, si no, sin '
        'conexión (parche del juego)',
    'Loading and smoothness': 'Cargas y fluidez',
    "bbhost's game patches; they apply when the game starts": 'Parches del juego de bbhost; se aplican al iniciarlo',
    'Quick loading after death': 'Carga rápida después de morir',
    'Loading after a death or a lamp trip lasts as long as the area takes (2–3 s), not at least 12 s':
        'La carga después de morir o de viajar desde una lámpara dura lo que tarda la zona (2–3 s), no un mínimo de '
        '12 s',
    'No stutter every ~50 s': 'Sin tirón cada ~50 s',
    "The game packs the player's record faster: the ~23 ms stutter every 50 s or so goes":
        'El juego comprime más rápido los datos del jugador: desaparece el tirón de ~23 ms cada unos 50 s',
    'Third resource thread': 'Tercer hilo de recursos',
    'Three resource threads during play, not two. Experimental': 'Tres hilos de recursos al jugar, no dos. Experimental',
    'For developers': 'Para desarrolladores', 'Save the log and stats to a file':
        'Guardar el registro y las estadísticas en un archivo',
    "In the data folder's logs: to look into stutters and crashes":
        'En logs, dentro de la carpeta de datos: para investigar tirones y cierres',
    'Crash diagnostics': 'Diagnóstico de cierres',
    "Checks the game's heap and records writes to its memory; a little slower":
        'Revisa la memoria del juego y registra lo que se escribe en ella; un poco más lento',
    'Frame stats in the log': 'Estadísticas de fotogramas en el registro',
    'GPU profile in the log': 'Perfil de la GPU en el registro', 'Vulkan validation layers': 'Capas de validación de Vulkan',
    'MangoHud': 'MangoHud', 'Much slower': 'Mucho más lento', 'Extra variables': 'Variables extra',
    'NAME=value, separated by spaces': 'NOMBRE=valor, separadas por espacios',
    'mzing {} is installed': 'mzing {} está instalado',
    'See what changed in this version?': '¿Quieres ver qué cambió en esta versión?',
    '(not connected)': '(no conectado)', '(integrated)': '(integrada)',
})

# The Linux port's tools (linux_tools.py).
ES.update({
    'Install from PKG': 'Instalar desde PKG', 'The game, its update and add-ons from .pkg files':
        'El juego, su actualización y los DLC desde archivos .pkg',
    'Choose files…': 'Elegir archivos…', 'Export saves': 'Exportar partidas',
    'Into a .zip: a backup, or the saves for another computer':
        'A un .zip: una copia de respaldo o las partidas para otra computadora',
    'Export…': 'Exportar…', 'Import saves': 'Importar partidas',
    'From shadPS4, another port, a decrypted PS4 copy or a .zip exported here':
        'Desde shadPS4, otro port, una copia descifrada de PS4 o un .zip exportado aquí',
    'From a folder…': 'Desde una carpeta…', 'From a .zip…': 'Desde un .zip…',
    'Add to Steam': 'Agregar a Steam', 'The game in the Steam library starts at once, with these settings':
        'El juego en la biblioteca de Steam arranca directo, con estos ajustes',
    'Add': 'Agregar', 'Shader cache': 'Caché de shaders',
    'Clear it if the picture breaks after a driver update; it is built again':
        'Bórrala si la imagen falla después de actualizar el driver; se vuelve a armar',
    'Clear': 'Borrar', 'Made from your game files once (about 600 MB, a few minutes)':
        'Se hacen una vez con tus archivos del juego (unos 600 MB, unos minutos)',
    'Maps': 'Mapas', 'Press Prepare again to cancel while they are made':
        'Mientras se preparan, vuelve a presionar Preparar para cancelar',
    'Prepare': 'Preparar', 'Cancel': 'Cancelar', 'OK': 'Aceptar',
    'Steam was not found (or no one has signed in to it yet)': 'No se encontró Steam (o nadie inició sesión todavía)',
    "Flatpak's Steam runs its games in its sandbox, without the game folder or the drivers: the shortcut has to "
    'start the game outside it (flatpak-spawn --host). For that Steam needs the org.freedesktop.Flatpak permission, '
    'with which it can start programs on your system. Give it?':
        'El Steam de Flatpak abre sus juegos en su entorno aislado, sin la carpeta del juego ni los drivers: el acceso '
        'tiene que abrir el juego fuera de él (flatpak-spawn --host). Para eso Steam necesita el permiso '
        'org.freedesktop.Flatpak, con el que puede abrir programas en tu sistema. ¿Dárselo?',
    'Give the permission': 'Dar el permiso', 'Could not give Steam the permission: {}': 'No se pudo dar el permiso a Steam: {}',
    'Steam has to be closed while the game is added; it starts again after. Close Steam?':
        'Steam tiene que estar cerrado mientras se agrega el juego; después se vuelve a abrir. ¿Cerrar Steam?',
    'Close Steam': 'Cerrar Steam', 'Steam did not close. Close it yourself and try again':
        'Steam no se cerró. Ciérralo tú y vuelve a intentarlo',
    'Could not add the game to Steam: {}': 'No se pudo agregar el juego a Steam: {}',
    'Bloodborne added to the Steam library': 'Bloodborne agregado a la biblioteca de Steam',
    '.pkg files: game, update, add-ons': 'Archivos .pkg: juego, actualización, DLC',
    'Where to install the game': 'Dónde instalar el juego', 'pkgextract is missing from this installation':
        'Falta pkgextract en esta instalación',
    'Installed, but the game files are not complete: see Log':
        'Instalado, pero los archivos del juego no están completos: mira el Registro',
    'Game installed: {}': 'Juego instalado: {}', 'Could not install: see Log': 'No se pudo instalar: mira el Registro',
    'Installing… (see Log)': 'Instalando… (mira el Registro)', 'Close the game first': 'Primero cierra el juego',
    'No saves yet: the game will make them here': 'Todavía no hay partidas: el juego las creará aquí',
    'Could not export the saves': 'No se pudieron exportar las partidas', 'Saves exported: {}': 'Partidas exportadas: {}',
    'Folder with Bloodborne saves': 'Carpeta con partidas de Bloodborne',
    'Archive with saves (.zip)': 'Archivo con partidas (.zip)',
    'Could not import the saves': 'No se pudieron importar las partidas',
    "This is a PS4 copy on a USB drive (sdimg_*): it is encrypted with the console's keys. Export the save without "
    'encryption on the PS4 (Apollo Save Tool) or with Save Wizard':
        'Esta es una copia de PS4 en un pendrive (sdimg_*): está cifrada con las claves de la consola. Exporta la '
        'partida sin cifrar en la PS4 (Apollo Save Tool) o con Save Wizard',
    'No Bloodborne saves in this folder (SPRJ0005, userdata)': 'No hay partidas de Bloodborne en esta carpeta (SPRJ0005, userdata)',
    'From {} (changed {}). The current saves are copied into {} first':
        'Desde {} (modificadas el {}). Antes, las partidas actuales se copian a {}',
    'Import saves?': '¿Importar partidas?', 'Import': 'Importar', 'Saves imported': 'Partidas importadas',
    'Clear the shader cache?': '¿Borrar la caché de shaders?',
    'The game builds its shaders again: the first minutes in each area may stutter. Saves and settings are not '
    'touched.': 'El juego vuelve a armar sus shaders: los primeros minutos en cada zona pueden tener tirones. No se '
                'tocan las partidas ni los ajustes.',
    'Could not clear the cache: {}': 'No se pudo borrar la caché: {}', 'Shader cache cleared': 'Caché de shaders borrada',
    'Choose the game folder first': 'Primero elige la carpeta del juego',
    'The maps are made again from the game files (a few minutes). The current ones stay until the new ones are ready':
        'Los mapas se vuelven a hacer con los archivos del juego (unos minutos). Los actuales siguen hasta que estén '
        'los nuevos',
    "The launcher downloads about 200 MB (Python and the map generator's libraries) and makes the maps from your "
    'game files; about 600 MB in the data folder in all. It takes a few minutes; the game cannot be started meanwhile':
        'El launcher descarga unos 200 MB (Python y las bibliotecas del generador de mapas) y hace los mapas con tus '
        'archivos del juego; en total, unos 600 MB en la carpeta de datos. Tarda unos minutos y mientras tanto no se '
        'puede jugar',
    'Prepare the maps?': '¿Preparar los mapas?', 'The maps are ready': 'Los mapas están listos',
    'Map preparation cancelled; the previous maps are untouched': 'Preparación cancelada; los mapas anteriores siguen igual',
    'Could not prepare the maps ({}). Details in the Log': 'No se pudieron preparar los mapas ({}). Detalles en el Registro',
    'Delete the maps?': '¿Borrar los mapas?',
    'The maps and their tools (about {} MB) are deleted. They can be prepared again':
        'Se borran los mapas y sus herramientas (unos {} MB). Se pueden volver a preparar',
    'Delete': 'Borrar', 'Could not delete everything: the folder {} is left': 'No se pudo borrar todo: quedó la carpeta {}',
    'Maps deleted': 'Mapas borrados', 'Downloading uv': 'Descargando uv', 'Installing Python': 'Instalando Python',
    "Installing the generator's libraries": 'Instalando las bibliotecas del generador', 'Making the maps': 'Haciendo los mapas',
    "Names in the game's language": 'Nombres en el idioma del juego', "The map's art": 'El arte del mapa',
    'Installing the maps': 'Instalando los mapas', 'No eboot.bin in the game folder': 'No hay eboot.bin en la carpeta del juego',
    'Not enough space in the data folder: about 900 MB are needed':
        'No hay espacio suficiente en la carpeta de datos: se necesitan unos 900 MB',
    'Could not download uv ({}). Check the internet connection and try again':
        'No se pudo descargar uv ({}). Revisa la conexión a internet y vuelve a intentarlo',
    'Could not install Python ({}). Check the internet connection and try again':
        'No se pudo instalar Python ({}). Revisa la conexión a internet y vuelve a intentarlo',
    "Could not install the generator's libraries ({}). Check the internet connection and try again":
        'No se pudieron instalar las bibliotecas del generador ({}). Revisa la conexión a internet y vuelve a intentarlo',
})

# BBSC's options (bbsc_options.json) whose English differs from the Linux launcher's.
ES.update({
    'Summons stay through the whole world': 'Las invocaciones siguen juntas por todo el mundo',
    'BBSC settings': 'Ajustes de BBSC', 'Show': 'Mostrar', 'Hide': 'Ocultar',
    'The guest uses the Doll, workshop and messengers': 'El invitado usa la Muñeca, el taller y los mensajeros',
    'A dead player respawns / spectates instead of leaving': 'Quien muere reaparece o mira en vez de irse',
    "Removes the summoned guest's 30% max HP cut": 'Quita el recorte del 30 % de la vida máxima del invitado',
    "The kit's bells ring anywhere, the Hunter's Dream included, and without Insight (your role and being online "
    'still count)': 'Las campanas de BBSC suenan en cualquier lugar, también en el Sueño del Cazador, y sin '
                    'Conocimiento (Lucidez) (tu rol y estar en línea siguen contando)',
    'Henryk, Djura and the other hostile hunters also get the enemy scaling (off = vanilla)':
        'Henryk, Djura y los otros cazadores hostiles también se escalan (desactivado = como el original)',
    'Harder to stagger normal enemies, per guest': 'Cuesta más aturdir a los enemigos normales, por invitado',
    'Harder to stagger bosses, per guest': 'Cuesta más aturdir a los jefes, por invitado',
    "When a guest goes home, bosses, shortcuts, doors and lamps the host has done are added to the guest's own world "
    '(adds only, never removes; NPC quests and your character are not touched; saves backed up first)':
        'Al volver a su mundo, el invitado suma los jefes, atajos, puertas y lámparas que hizo el anfitrión (solo '
        'suma, nunca quita; no toca misiones de NPC ni tu personaje; antes respalda las partidas)',
    'host:20444 - leave empty to use the game server address from host_overrides.json (JOIN-HOST sets it)':
        'host:20444; vacío: la dirección del servidor de juego de host_overrides.json (la pone JOIN-HOST)',
})

ES.update({
    'Reaches the chosen server with these settings': 'Prueba el servidor elegido con estos ajustes',
    'The check stopped: {}': 'La prueba se detuvo: {}',
})

ES.update({
    'Swap A and B': 'Intercambiar A y B',
    'For Nintendo-style controllers: confirm on A, cancel on B. Applies when the game starts':
        'Para mandos estilo Nintendo: confirmar con A, cancelar con B. Se aplica al iniciar el juego',
    'Controller light bar colour': 'Color de la barra de luz del mando',
    "DualShock 4 and DualSense; off: the player's colour. Applies when the game starts":
        'DualShock 4 y DualSense; desactivado: el color del jugador. Se aplica al iniciar el juego',
})

ES.update({
    'Patches folder': 'Carpeta de parches', 'Third-party patches': 'Parches de terceros', 'No patches': 'Sin parches',
    'shadPS4-format XML patches for version 01.09 from the patches folder. Applies when the game starts.':
        'Parches XML en formato shadPS4 para la versión 01.09, de la carpeta de parches. Se aplican al iniciar el juego.',
    'Author: {}': 'Autor: {}',
})

ES.update({
    "Frames between the game's frames. FSR 3.1: any GPU, experimental. DLSS: GeForce RTX 40 or newer; 3x and 4x, "
    'RTX 50': 'Fotogramas entre los del juego. FSR 3.1: cualquier GPU, experimental. DLSS: GeForce RTX 40 o más '
              'nueva; 3x y 4x, RTX 50',
    'FSR 3.1 improved': 'FSR 3.1 mejorado',
    'FSR 3.1 improved + effects': 'FSR 3.1 mejorado + efectos',
    "AMD's original version, unchanged.": 'La versión original de AMD, sin cambios.',
    'FSR 3.1 modified: sharper in motion and lighter than the original.': 'FSR 3.1 modificado: más nítido en movimiento y más liviano que el original.',
    'It also works out flames, sparks and spells again, so they do not look doubled. Better effects; it uses more of the GPU.': 'Además recalcula llamas, chispas y hechizos para que no se vean dobles. Mejor calidad en los efectos; consume más.',
})

ES.update({
    'FSR 4.1.1 and 4.1.2 from your AMD files': 'FSR 4.1.1 y 4.1.2 desde tus archivos de AMD',
    "From amd_fidelityfx_upscaler_dx12.dll 4.1.x (OptiScaler's FSR4_LATEST, or a game with FSR 4.1); 4.1.2 also "
    'takes the AMD driver (Adrenalin .exe or amdxcffx64.dll). Needs GE-Proton 10+, Proton Experimental or '
    'Proton-CachyOS; 2 to 5 minutes. Press again to cancel':
        'Desde amd_fidelityfx_upscaler_dx12.dll 4.1.x (FSR4_LATEST de OptiScaler, o un juego con FSR 4.1); 4.1.2 '
        'también usa el driver de AMD (el .exe de Adrenalin o amdxcffx64.dll). Necesita GE-Proton 10+, Proton '
        'Experimental o Proton-CachyOS; de 2 a 5 minutos. Vuelve a presionar para cancelar',
    'DLL (4.1.1)…': 'DLL (4.1.1)…', 'Driver file (4.1.2)…': 'Archivo del driver (4.1.2)…',
})

ES.update({"DLSS: NVIDIA's library": 'DLSS: biblioteca de NVIDIA', 'Choose file…': 'Elegir archivo…', 'Remove': 'Quitar'})

ES.update({
    'Gamepad buttons': 'Botones del mando', 'Which button does what; applies when the game starts':
        'Qué hace cada botón; se aplica al iniciar el juego',
    'Keys and mouse buttons': 'Teclas y botones del ratón', 'Which key does what; applies when the game starts':
        'Qué hace cada tecla; se aplica al iniciar el juego',
})
ES.update({'Edit…': 'Editar…'})
ES.update({'Close': 'Cerrar'})

ES.update({
    'Local co-op': 'Cooperativo local',
    'Several games on this PC, one for each player, each in its part of the screen and with its own controller. '
    "Player 1 plays with the launcher's settings; the others have their own saves and bbport.ini (a copy of player "
    "1's settings), with no online play or Discord. The windows are placed through X11 (on Wayland, XWayland)":
        'Varios juegos en este PC, uno por jugador, cada uno en su parte de la pantalla y con su propio mando. El '
        'jugador 1 juega con la configuración del launcher; los demás tienen sus propias partidas y su bbport.ini '
        '(una copia de la configuración del jugador 1), sin juego en línea ni Discord. Las ventanas se colocan con '
        'X11 (en Wayland, con XWayland)',
    'Players': 'Jugadores', 'Layout': 'Disposición',
    'Three and four players always take the quarters of the screen':
        'Con tres y cuatro jugadores, siempre en cuartos de la pantalla',
    'One above the other': 'Uno encima del otro', 'Side by side': 'Uno al lado del otro',
    "As the game's (Graphics → Monitor)": 'El del juego (Gráficos → Monitor)',
    'Sound from player 1 only': 'Sonido solo del jugador 1', 'Otherwise every game sounds at once':
        'Si no, suenan todos los juegos a la vez',
    'Controllers': 'Mandos',
    'The keyboard player in menus: I, J, K, L are the arrows, Space confirms, left Shift goes back':
        'El jugador con teclado, en los menús: I, J, K, L son las flechas, Espacio confirma y Shift izquierdo vuelve',
    "Copy player 1's saves": 'Copiar las partidas del jugador 1',
    "Their characters to another player; that player's saves are first copied to their savedata-backups":
        'Sus personajes a otro jugador; antes, las partidas de ese jugador se copian a su savedata-backups',
    'To player 2': 'Al jugador 2', 'To player 3': 'Al jugador 3', 'To player 4': 'Al jugador 4',
    'Play together': 'Jugar juntos', 'Player 1 starts first, the others a few seconds apart':
        'El jugador 1 empieza primero y los demás unos segundos después',
})

ES.update({
    'Motion-vector cache (experimental)': 'Caché de vectores de movimiento (experimental)',
    'May solve general FSR FPS drops; uses extra VRAM. Requires object motion vectors. Applies at next game start.':
        'Puede resolver caídas de FPS generales con FSR; usa VRAM extra. Requiere vectores de movimiento de objetos. '
        'Se aplica al iniciar el juego.',
    'Host rules': 'Reglas del anfitrión',
    "The team leader's rules count for the whole team. Changes count from the next start.":
        'Las reglas del líder valen para todo el equipo. Los cambios cuentan desde el próximo inicio.',
    'Enemies': 'Enemigos',
    'Harder: enemy health ×3, damage ×1.5, poise ×3 (a bit harder: ×1.5, ×1.25, ×1.5; much harder: ×5, ×2, ×5). Auto '
    'goes up to Harder for a full team.':
        'Más difíciles: vida ×3, daño ×1,5 y aguante ×3 de los enemigos (un poco más difíciles: ×1,5, ×1,25, ×1,5; '
        'mucho más difíciles: ×5, ×2, ×5). Automático llega a Más difíciles con el equipo completo.',
    'Auto: stronger with each hunter on the same map': 'Automático: más fuertes con cada cazador en el mismo mapa',
    'A bit harder': 'Un poco más difíciles', 'Harder': 'Más difíciles', 'Much harder': 'Mucho más difíciles',
    "Custom: your own, each from 1 (the game's own) to 10.":
        'Personalizado: los tuyos, cada uno de 1 (el del juego) a 10.',
    'Health ×': 'Vida ×', 'Damage ×': 'Daño ×', 'Poise ×': 'Aguante ×',
    'Boss tempo': 'Ritmo de los jefes',
    "Bosses rest less between their attacks and turn faster; their moves and damage stay the game's.":
        'Los jefes descansan menos entre ataques y giran más rápido; sus movimientos y daño siguen siendo los del juego.',
    "Vanilla: the game's own": 'Original: el del juego', 'Aggressive: half the pauses, turns ×1.3':
        'Agresivo: la mitad de las pausas, giros ×1,3', 'Relentless: a quarter of the pauses, turns ×1.6':
        'Implacable: un cuarto de las pausas, giros ×1,6',
    'Rot: each real death adds a penalty (up to 5)': 'Podredumbre: cada muerte real suma una penalización (hasta 5)',
    'A lamp, a level up, a boss, your killer or your bloodstain takes it away.':
        'Una lámpara, subir de nivel, un jefe, tu asesino o tu mancha de sangre la quitan.',
    'Travel together': 'Viajar juntos',
    'A lamp or headstone asks to take the whole team with you. Off: everyone travels on their own.':
        'Una lámpara o lápida pregunta si llevar a todo el equipo contigo. Desactivado: cada uno viaja por su cuenta.',
    'With a vote': 'Con votación', 'The team has 20 s; one No stops the trip.':
        'El equipo tiene 20 s; un solo No detiene el viaje.',
    'Revival: a fallen hunter goes down and teammates strike them back up':
        'Reanimación: un cazador caído queda en el suelo y sus compañeros lo levantan de un golpe',
    'Off: a fallen hunter dies for real, as in the normal game.':
        'Desactivado: un cazador caído muere de verdad, como en el juego normal.',
})

ES.update({
    'Respec': 'Redistribuir atributos', 'Respec a character…': 'Redistribuir un personaje…',
    'The same points placed anew; the saves from before are kept in the backups':
        'Los mismos puntos repartidos de nuevo; las partidas de antes quedan en las copias de seguridad',
    'Close the game first: it would save over the change.': 'Cierra el juego primero: guardaría encima del cambio.',
    'No characters found in {}.': 'No se encontraron personajes en {}.',
    'Slot {}: {} (level {})': 'Ranura {}: {} (nivel {})', 'Points to place: {}': 'Puntos por repartir: {}',
    '{} points too many': '{} puntos de más', 'Apply': 'Aplicar',
    'Done. A copy of the saves from before is in {}.': 'Listo. Una copia de las partidas de antes está en {}.',
})
ES.update({'Reset': 'Restablecer'})

ES.update({
    'Minimize to the system tray': 'Minimizar a la bandeja del sistema',
    'Minimized, the launcher leaves the task bar for an icon next to the clock: click it to open the launcher again.':
        'Al minimizarlo, el launcher deja la barra de tareas por un icono junto al reloj: haz clic en él para volver '
        'a abrirlo.',
    'Quit': 'Salir',
})

ES.update({'FSR 4 assets': 'Archivos de FSR 4', "From FireBurn/Q2RTX on GitHub (built from AMD's MIT-licensed FidelityFX source), about 30 MB, into the fsr4_shaders folder of the port.": 'Desde FireBurn/Q2RTX en GitHub (compilados del código FidelityFX de AMD con licencia MIT), unos 30 MB, en la carpeta fsr4_shaders del port.', 'FSR 4.1.1 (experimental)': 'FSR 4.1.1 (experimental)', 'Download fsr4vk here. AMD DX12 is included.': 'Descarga fsr4vk aquí. AMD DX12 está incluido.', 'Installed: {} files in {}.': 'Instalados: {} archivos en {}.', '{} of {} files missing in {}.': 'Faltan {} de {} archivos en {}.', 'Vulkan (fsr4vk): files missing or need updating.': 'Vulkan (fsr4vk): faltan archivos o necesitan actualizarse.', 'Download failed: {}': 'La descarga falló: {}', 'Installed in {}.': 'Instalado en {}.'})

ES.update({'Party (play with friends)': 'Grupo (jugar con amigos)', "While you are in a party, your bells and summon signs find only your party's hunters, with no level limit. Leave the password in the game's network settings empty: the party brings you together.": 'Mientras estés en un grupo, tus campanas y señales de invocación solo encuentran a los cazadores de tu grupo, sin límite de nivel. Deja vacía la contraseña de los ajustes de red del juego: el grupo los reúne.', 'Not in a party.': 'No estás en un grupo.', 'Your party': 'Tu grupo', 'Copy': 'Copiar', 'New code': 'Código nuevo', 'Party code': 'Código de grupo', 'Send this code to your friends. A new code stops the old one; friends already in stay.': 'Envía este código a tus amigos. Un código nuevo anula el anterior; los amigos que ya están se quedan.', 'Join': 'Unirse', 'Join a party': 'Unirse a un grupo', 'Paste the code a friend sent you (SM-XXXX-XXXX).': 'Pega el código que te envió un amigo (SM-XXXX-XXXX).', 'Make party code': 'Crear código de grupo', 'Leave party': 'Salir del grupo', 'Refresh': 'Actualizar', 'IN THE PARTY  {}/{}': 'EN EL GRUPO  {}/{}', 'Level {}': 'Nivel {}', 'Kick': 'Expulsar', 'Sign in to your SuperMedo account first (above).': 'Primero inicia sesión en tu cuenta de SuperMedo (arriba).', 'Checking…': 'Comprobando…', 'an answer that is not a party': 'una respuesta que no es un grupo', 'SuperMedo Server said: {}': 'SuperMedo Server respondió: {}'})

ES.update({'Keyboard and mouse turns the mouse camera on and uses the Dark Souls III layout (asked first if you changed keys yourself). Controller turns the mouse camera off, so the game leaves the pointer alone. Keys and controller buttons keep working either way.': 'Teclado y ratón activa la cámara de ratón y usa el esquema de Dark Souls III (se pregunta antes si cambiaste teclas tú mismo). Mando desactiva la cámara de ratón para que el juego no retenga el puntero. Las teclas y los botones del mando siguen funcionando en ambos casos.', 'You play with': 'Juegas con'})

ES.update({  # Windows controls (windows_input.py)
    'You play with': 'Juegas con',
    'Keyboard and mouse turns the mouse camera on and uses the Dark Souls III layout (asked first if you changed keys '
    'yourself). Controller turns the mouse camera off, so the game leaves the pointer alone. Keys and controller '
    'buttons keep working either way.':
        'Teclado y ratón activa la cámara con el ratón y usa la distribución de Dark Souls III (pregunta antes si '
        'cambiaste las teclas). Mando la desactiva, y el juego deja el puntero en paz. Las teclas y los botones del '
        'mando siguen funcionando en ambos casos.',
    'WASD, Space to dodge, left click / Shift + left click to attack, right click / Shift + right click (or Ctrl) for '
    'the off hand, E interact, R item, F vial, Q lock on, Tab or Esc menu, and the 1:1 mouse camera. Replaces the '
    'keyboard and mouse bindings; the controller keeps its own.':
        'WASD, Espacio para esquivar, clic izquierdo / Shift + clic izquierdo para atacar, clic derecho / Shift + clic '
        'derecho (o Ctrl) para la mano izquierda, E interactuar, R objeto, F frasco de sangre, Q fijar objetivo, Tab o Esc menú, y '
        'la cámara del ratón 1:1. Reemplaza las teclas y botones del ratón; el mando conserva los suyos.',
    'Use the Dark Souls III layout': 'Usar la distribución de Dark Souls III',
    'Dark Souls III layout': 'Distribución de Dark Souls III',
    'Replace your keyboard and mouse bindings with the Dark Souls III layout? Controller bindings stay as they are.':
        '¿Reemplazar tus teclas y botones del ratón por la distribución de Dark Souls III? Los del mando no cambian.',
    "You changed the keyboard and mouse bindings yourself. Replace them with the Dark Souls III layout? The "
    "controller's buttons stay.\n\nNo keeps your keys and only turns the mouse camera on.":
        'Cambiaste tú las teclas y botones del ratón. ¿Reemplazarlos por la distribución de Dark Souls III? Los botones '
        'del mando no cambian.\n\nNo conserva tus teclas y solo activa la cámara con el ratón.',
    'Yes': 'Sí', 'No': 'No', 'Reserved': 'Reservada', 'Controller': 'Mando',
    'Enable mouse look': 'Activar la cámara con el ratón',
    'F7 also toggles this in-game, instantly; F8 reloads these settings without restarting.':
        'F7 también lo cambia en el juego, al instante; F8 recarga estos ajustes sin reiniciar.',
    'Mouse controls': 'El ratón controla', 'Camera (right stick)': 'La cámara (stick derecho)',
    'Movement (left stick)': 'El movimiento (stick izquierdo)', 'Camera': 'Cámara',
    'Direct (1:1, like a PC game)': 'Directa (1:1, como en un juego de PC)', 'Stick emulation': 'Emulación de stick',
    "Direct turns the game's camera by exact angles: no stick acceleration or turn-speed cap. While locked on, moving "
    'the mouse switches target.':
        'Directa gira la cámara del juego en ángulos exactos: sin aceleración de stick ni límite de giro. Con un '
        'objetivo fijado, mover el ratón cambia de objetivo.',
    'Sensitivity (direct)': 'Sensibilidad (directa)',
    'How far the direct camera turns per mouse movement (1.00 = 900 counts per radian).':
        'Cuánto gira la cámara directa por movimiento del ratón (1,00 = 900 cuentas por radián).',
    'Sensitivity (stick)': 'Sensibilidad (stick)',
    'How fast the camera turns for a given mouse movement in stick emulation.':
        'Qué tan rápido gira la cámara con un movimiento del ratón en la emulación de stick.',
    'Minimum turn speed (stick)': 'Velocidad mínima de giro (stick)',
    'A constant added on top of sensitivity; raises the floor for slow movements without affecting fast ones as much.':
        'Una constante que se suma a la sensibilidad; sube el mínimo de los movimientos lentos sin afectar tanto a '
        'los rápidos.',
    'Vertical sensitivity': 'Sensibilidad vertical',
    'Up and down as a multiple of left and right (1.00 = the same).':
        'Arriba y abajo como múltiplo de izquierda y derecha (1,00 = igual).',
    'Invert horizontal': 'Invertir horizontal', 'Invert vertical': 'Invertir vertical',
    'Vertical sensitivity and inverting apply to both camera modes.':
        'La sensibilidad vertical y la inversión valen para los dos modos de cámara.',
    'Press…': 'Presiona…', 'Esc cancels.': 'Esc cancela.',
    'Press a key, click a mouse button or turn the wheel; Esc cancels.':
        'Presiona una tecla, haz clic con un botón del ratón o gira la rueda; Esc cancela.',
    'That key has no bbport name; pick another one.': 'Esa tecla no tiene nombre en bbport; elige otra.',
    'A stick direction can only be bound to a key, not a mouse button.':
        'Una dirección del stick solo se puede asignar a una tecla, no a un botón del ratón.',
    '{} is reserved (menu, recording, or a hotkey) and cannot be bound to a game action.':
        '{} está reservada (menú, grabación o atajo) y no se puede asignar a una acción del juego.',
    'Click a slot, then press a key, click a mouse button or turn the wheel; Esc cancels. Right-click a slot to clear '
    'it. Movement and camera directions take keys only.':
        'Haz clic en una casilla y presiona una tecla, un botón del ratón o gira la rueda; Esc cancela. Clic derecho en '
        'una casilla la vacía. Las direcciones de movimiento y cámara solo aceptan teclas.',
    'Click a slot, then press the controller button for that action; Esc cancels. Right-click a slot to put back its '
    'default. A button on two actions presses both. The sticks always move and turn the camera.':
        'Haz clic en una casilla y presiona el botón del mando para esa acción; Esc cancela. Clic derecho vuelve al '
        'predeterminado. Un botón en dos acciones presiona ambas. Los sticks siempre mueven y giran la cámara.',
    'Right-click clears it': 'Clic derecho la vacía', 'also {}': 'también {}',
    'No controller found. Connect one, then click the slot again.':
        'No se encontró ningún mando. Conecta uno y vuelve a hacer clic en la casilla.',
    'Press a button…': 'Presiona un botón…', 'Reset controller buttons': 'Restablecer los botones del mando',
    'Movement and camera': 'Movimiento y cámara', 'Combat': 'Combate', 'Items and menus': 'Objetos y menús',
    'Move forward': 'Avanzar', 'Move back': 'Retroceder', 'Move left': 'Ir a la izquierda', 'Move right': 'Ir a la derecha',
    'Walk (hold)': 'Caminar (mantener)', 'Camera up': 'Cámara arriba', 'Camera down': 'Cámara abajo',
    'Camera left': 'Cámara a la izquierda', 'Camera right': 'Cámara a la derecha',
    'Dodge / dash (hold); back in menus (Circle)': 'Esquivar / correr (mantener); atrás en los menús (Círculo)',
    'Left stick click (L3)': 'Clic del stick izquierdo (L3)', 'Lock on / reset camera (R3)':
        'Fijar objetivo / centrar cámara (R3)', 'Attack (R1)': 'Atacar (R1)', 'Strong attack (R2)': 'Ataque fuerte (R2)',
    'Transform weapon (L1)': 'Transformar arma (L1)', 'Firearm (L2)': 'Arma de fuego (L2)',
    'Interact; confirm in menus (Cross)': 'Interactuar; confirmar en los menús (Equis)',
    'Use quick item (Square)': 'Usar objeto rápido (Cuadrado)', 'Blood vial (Triangle)': 'Frasco de sangre (Triángulo)',
    'Switch left hand weapon (d-pad left)': 'Cambiar arma izquierda (cruceta izquierda)',
    'Switch right hand weapon (d-pad right)': 'Cambiar arma derecha (cruceta derecha)',
    'Switch quick item (d-pad down)': 'Cambiar objeto rápido (cruceta abajo)', 'D-pad up': 'Cruceta arriba',
    'Game menu (Options)': 'Menú del juego (Options)', 'Gestures (touchpad)': 'Gestos (panel táctil)',
    'Right half of the touchpad (debug menu)': 'Mitad derecha del panel táctil (menú de depuración)',
    'Space': 'Espacio', 'Left click': 'Clic izquierdo', 'Right click': 'Clic derecho', 'Wheel click': 'Clic de la rueda',
    'Wheel up': 'Rueda arriba', 'Wheel down': 'Rueda abajo', 'Wheel left': 'Rueda a la izquierda',
    'Wheel right': 'Rueda a la derecha', 'Mouse back': 'Ratón atrás', 'Mouse forward': 'Ratón adelante',
    'Right Shift': 'Shift derecho', 'Right Ctrl': 'Ctrl derecho', 'Left Alt': 'Alt izquierdo', 'Right Alt': 'Alt derecho',
    'Right Win': 'Win derecha', 'Right Meta': 'Meta derecha', 'Print Screen': 'Impr Pant', 'Scroll Lock': 'Bloq Despl',
    'Pause': 'Pausa', 'Caps Lock': 'Bloq Mayús', 'Backspace': 'Retroceso',
})

ES.update({'Look for them': 'Buscarlos'})

ES.update({
    'Bring achievements from another installation': 'Traer logros de otra instalación',
    'From an older port folder, the drive of your old PC or shadPS4: added to yours, none removed.':
        'De una carpeta anterior del port, el disco de tu PC anterior o shadPS4: se suman a los tuyos, sin quitar ninguno.',
    'Looking for achievements on this PC…': 'Buscando logros en este PC…',
    'No achievements in {} that are not here yet.': 'En {} no hay logros que no estén ya aquí.',
    'No other installation on this PC has achievements that are not here yet.':
        'Ninguna otra instalación de este PC tiene logros que no estén ya aquí.',
    'Choose a folder to look in? An old port folder, a shadPS4 folder or the drive of your old PC.':
        '¿Elegir una carpeta donde buscar? Una carpeta anterior del port, una de shadPS4 o el disco de tu PC anterior.',
    'Choose the folder with the achievements': 'Elige la carpeta con los logros',
    '{}: {} new here': '{}: {} nuevos aquí',
    'Achievements found:\n\n{}\n\nAdd them to yours? Your trophies.log is copied first, and no trophy is removed.':
        'Logros encontrados:\n\n{}\n\n¿Sumarlos a los tuyos? Antes se copia tu trophies.log, y no se quita ningún trofeo.',
    'Could not add the achievements: {}': 'No se pudieron agregar los logros: {}',
    'Achievements added: {} new.': 'Logros agregados: {} nuevos.',
    'Your previous list is kept as {}.': 'Tu lista anterior se guarda como {}.',
})

ES.update({
    'Controller test': 'Prueba del mando', 'Test…': 'Probar…',
    'Press the buttons: what lights up here reaches the game.': 'Presiona los botones: lo que se ilumina aquí llega al juego.',
    'The game is running: the test waits until it is closed.': 'El juego está abierto: la prueba espera a que se cierre.',
    "SDL3.dll is missing in the port's bin folder.": 'Falta SDL3.dll en la carpeta bin del port.',
    'The controller test cannot start: {}': 'La prueba del mando no puede iniciar: {}',
    'No controller found. Connect it by cable or Bluetooth.': 'No se encontró ningún mando. Conéctalo por cable o Bluetooth.',
})

ES.update({
    'Bloodstains on Seamless Hunt': 'Manchas de sangre en Seamless Hunt',
    "This server's bloodstains and death visions crash the game with \"Transaction failed\": without them it doesn't "
    'crash': 'Las manchas de sangre y visiones de muerte de este servidor cierran el juego con «Transaction failed»: '
             'sin ellas no se cierra',
    'An online account is filled in, but “Play online” is off':
        'Hay una cuenta en línea puesta, pero «Jugar en línea» está desactivado',
    "Don't ask again": 'No volver a preguntar', 'Play offline': 'Jugar sin conexión', 'Play online': 'Jugar en línea',
})

ES.update({
    'Load earlier': 'Cargar antes', 'Load later': 'Cargar después', 'Loaded over the ones above': 'Se carga encima de los de arriba',
    'Export log…': 'Exportar registro…', 'Export log': 'Exportar registro',
    'Could not save the log: {}': 'No se pudo guardar el registro: {}', 'Log saved: {}': 'Registro guardado: {}',
})
ES.update({'How to host your own server': 'Cómo montar tu propio servidor'})

ES.update({
    'Settings for your PC': 'Ajustes para tu PC',
    'From the hardware check of this PC; every setting below stays yours to change':
        'Según la revisión del hardware de este PC; todos los ajustes de abajo los sigues pudiendo cambiar',
    'Checking your PC…': 'Revisando tu PC…',
})

ES.update({
    'Seamless co-op shortcuts': 'Accesos directos de Seamless co-op',
    "Seamless co-op straight away, with its own characters: a desktop shortcut and a Steam entry beside the normal "
    "game's": 'Seamless co-op directamente, con sus propios personajes: un acceso directo en el escritorio y una '
              'entrada en Steam junto a la del juego normal',
    'Seamless co-op is not in this installation.': 'Seamless co-op no está en esta instalación.',
})

ES.update({
    'Reading what changed…': 'Leyendo qué cambió…', 'On GitHub': 'En GitHub', 'Show': 'Mostrar',
    'What changed could not be read ({}). It is on GitHub.': 'No se pudo leer qué cambió ({}). Está en GitHub.',
    "What's new in this version": 'Novedades de esta versión',
})

ES.update({
    'Game folder': 'Carpeta del juego', 'Resolution': 'Resolución',
    'Downloading the FSR 4 files…': 'Descargando los archivos de FSR 4…', 'FSR 4 is ready.': 'FSR 4 está listo.',
})

ES.update({'Help': 'Ayuda', 'Check this installation': 'Revisar esta instalación', 'Upkeep': 'Mantenimiento'})

# Windows settings that were only in the classic launcher.
ES.update({
    'FPS counter': 'Contador de FPS',
    'One switch per line of the counter in the top right; also in the in-game menu':
        'Un interruptor por línea del contador de arriba a la derecha; también en el menú del juego',
    'Frame time': 'Tiempo de fotograma', 'The time between two frames': 'El tiempo entre dos fotogramas',
    'Render latency': 'Latencia de renderizado',
    'From the game starting a frame to it being shown; Low latency lowers it':
        'Desde que el juego empieza un fotograma hasta que se muestra; Baja latencia la reduce',
    'Video memory (VRAM)': 'Memoria de video (VRAM)', 'GPU usage': 'Uso de GPU', 'CPU usage': 'Uso de CPU',
    'RAM usage': 'Uso de RAM', 'Frame time graph': 'Gráfica del tiempo de fotograma',
    'Value colours': 'Colores de los valores',
    'Colour-coded shows at a glance how each value stands':
        'Con colores se ve de un vistazo cómo está cada valor',
    'Colour-coded (green, orange, red)': 'Con colores (verde, naranja, rojo)', 'Plain (grey)': 'Sencillo (gris)',
    'Sharp UI': 'Interfaz nítida',
    'Menus, HUD and text drawn at the output resolution instead of 1080p stretched up: much sharper at 1440p and 4K. '
    'From the next start, with live resolution changes off; not on ultrawide screens yet':
        'Menús, HUD y texto dibujados a la resolución de salida en vez de 1080p estirado: mucho más nítidos en 1440p '
        'y 4K. Desde el próximo inicio, con el cambio de resolución en vivo desactivado; aún no en pantallas ultrapanorámicas',
    'Menus, HUD and text drawn at the output resolution instead of 1080p stretched up: sharper at 1440p and 4K. '
    'From the next start':
        'Menús, HUD y texto dibujados a la resolución de salida en vez de 1080p estirado: más nítidos en 1440p y 4K. '
        'Desde el próximo inicio',
    'Live resolution changes': 'Cambio de resolución en vivo',
    'Off: outputs other than 1080p are set by a patch at start (fastest). On: change output and preset in the game '
    'without a restart, at a cost':
        'Desactivado: las salidas distintas de 1080p se fijan con un parche al inicio (lo más rápido). Activado: cambia la '
        'salida y el preset en el juego sin reiniciar, a cambio de rendimiento',
    'Auto (by graphics card)': 'Automático (según la tarjeta gráfica)', 'Off (faster)': 'Desactivado (más rápido)',
    'On (change without restarting)': 'Activado (cambiar sin reiniciar)',
    'Less input lag: each frame starts just in time. Boost keeps the GPU clocks up':
        'Menos retraso de entrada: cada fotograma empieza justo a tiempo. Boost mantiene altas las frecuencias de la GPU',
    'Auto (NVIDIA: On + Boost)': 'Automático (NVIDIA: Activado + Boost)', 'On + Boost': 'Activado + Boost',
    'Frames ahead of the GPU': 'Fotogramas por delante de la GPU',
    '1 keeps frame pacing even; more can raise FPS when the graphics card is the limit':
        '1 mantiene un ritmo de fotogramas parejo; más puede subir los FPS cuando la tarjeta gráfica es el límite',
    '1 (default)': '1 (predeterminado)', 'Unbounded': 'Sin límite',
    'Send frames to the GPU in parts': 'Enviar los fotogramas a la GPU por partes',
    'About 2 ms less lag; a little more CPU. Turn it off if you see flickering or missing objects. Not on Radeon cards':
        'Unos 2 ms menos de retraso; algo más de CPU. Desactívalo si ves parpadeos u objetos que faltan. No en tarjetas '
        'Radeon',
    'On (about 2 ms less lag)': 'Activado (unos 2 ms menos de retraso)',
    'New shaders while playing': 'Shaders nuevos durante el juego',
    'In the background: a new place does not stutter while its shaders are compiled; things drawn with them appear '
    'a moment later':
        'En segundo plano: un lugar nuevo no da tirones mientras se compilan sus shaders; lo que se dibuja con ellos '
        'aparece un momento después',
    'In the background (no stutter)': 'En segundo plano (sin tirones)', 'Wait for each (exact)': 'Esperar a cada uno (exacto)',
    'Quit to Desktop': 'Salir al escritorio', 'In the title menu and in the System menu':
        'En el menú de título y en el menú Sistema',
    'PC Settings in the System menu': 'Ajustes de PC en el menú Sistema',
    'Graphics, frame rate, effects and camera in the game': 'Gráficos, FPS, efectos y cámara dentro del juego',
    'Rebirth at the Doll': 'Renacer con la Muñeca',
    "Back to your origin's attributes for 5 Insight, levels regained free":
        'Vuelves a los atributos de tu origen por 5 de Conocimiento (Lucidez); los niveles se recuperan gratis',
    'Cloth as on PS4': 'Ropa como en PS4',
    'At higher frame rates capes and coats hang and move as at 30 FPS':
        'Con más FPS, capas y abrigos cuelgan y se mueven como a 30 FPS',
    "The game's own anti-aliasing": 'El suavizado de bordes del juego',
})


ES.update({
    'Where you are or the boss, and co-op': 'Dónde estás o el jefe, y cooperativo',
    'Check the game files': 'Revisar los archivos del juego',
    'Compares every file with the clean 1.09 (a few minutes).':
        'Compara cada archivo con la versión 1.09 limpia (unos minutos).',
    'Save a report': 'Guardar un reporte',
    "For asking for help: the log, your settings and this PC's details (no passwords)":
        'Para pedir ayuda: el registro, tu configuración y los datos de este PC (sin contraseñas)',
    'Check': 'Revisar', 'Save…': 'Guardar…',
    '{} of {} game files differ from the clean 1.09 or are missing, for example: {}. Install the game again from your '
    'own copy.': '{} de {} archivos del juego faltan o no son los de la 1.09 limpia, por ejemplo: {}. Vuelve a '
                 'instalar el juego desde tu propia copia.',
})

# The settings for this PC (bbport_hardware, bbport_profile, pc_page, linux_pc).
ES.update({
    '(chosen by hand)': '(elegido a mano)',
    '1 setting differs from the recommendation.': '1 ajuste difiere de la recomendación.',
    '120+ FPS': '120+ FPS',
    '30–60 FPS': '30–60 FPS',
    '4K-ready': 'Lista para 4K',
    '60 FPS and a little less detail: the graphics card works less, stays cooler and quieter (laptops).':
        '60 FPS y algo menos de detalle: la tarjeta gráfica trabaja menos y se mantiene más fresca y silenciosa (laptops).',
    '60–120 FPS': '60–120 FPS',
    'A steady 60 FPS with the best picture your graphics card has room for.':
        '60 FPS estables con la mejor imagen que permita tu tarjeta gráfica.',
    'A steady cap at what your PC is expected to hold.': 'Un tope fijo en lo que se espera que tu PC mantenga.',
    'About 30 FPS': 'Unos 30 FPS',
    'Above minimum': 'Por encima del mínimo',
    'Above the minimum.': 'Por encima del mínimo.',
    'Adjust them automatically when the hardware changes': 'Ajustarlos automáticamente cuando cambie el hardware',
    'All settings match the recommendation.': 'Todos los ajustes coinciden con la recomendación.',
    'Ambient occlusion costs GPU time: on from "Above minimum".':
        'La oclusión ambiental cuesta tiempo de GPU: activada a partir de «Por encima del mínimo».',
    'Apply the settings for my PC': 'Aplicar los ajustes para mi PC',
    'As many frames as the game allows, up to 120 FPS; the picture made for your PC.':
        'Tantos fotogramas como permita el juego, hasta 120 FPS; la imagen ajustada a tu PC.',
    "Auto: the display refresh, at most 120 (the game's timing breaks above).":
        'Automático: la frecuencia de la pantalla, como máximo 120 (por encima se descompone la sincronización del juego).',
    'Balanced (goal)': 'Equilibrado',
    'Balanced: Performance would render 720p from only 360 lines.':
        'Equilibrado: Performance dibujaría 720p a partir de solo 360 líneas.',
    'Below minimum': 'Por debajo del mínimo',
    'Below the minimum (Core i3-10100 / Ryzen 3 3100): expect low frame rates and stutter.':
        'Por debajo del mínimo (Core i3-10100 / Ryzen 3 3100): espera FPS bajos y tirones.',
    'Below the minimum (GTX 1050 Ti / GTX 1650 / RX 570).':
        'Por debajo del mínimo (GTX 1050 Ti / GTX 1650 / RX 570).',
    'Below the minimum at 1080p: 720p, the low end of the minimum requirements.':
        'Por debajo del mínimo a 1080p: 720p, lo más bajo de los requisitos mínimos.',
    'DLSS on a GeForce RTX.': 'DLSS en una GeForce RTX.',
    'Detected automatically': 'Detectado automáticamente',
    'Enough for 4K (RTX 4070 / RTX 5070 / RX 7800 XT / RX 9070 class).':
        'Suficiente para 4K (gama RTX 4070 / RTX 5070 / RX 7800 XT / RX 9070).',
    'Expected: {} at {}': 'Esperado: {} en {}',
    "FSR 3.1: DLSS needs NVIDIA's driver and its library (chosen below).":
        'FSR 3.1: DLSS necesita el controlador de NVIDIA y su biblioteca (se elige más abajo).',
    'FSR 3.1: FSR 4 is slow below the Radeon RX 7000/9000.':
        'FSR 3.1: FSR 4 va lento por debajo de las Radeon RX 7000/9000.',
    'FSR 4 on a Radeon RX 7000/9000.': 'FSR 4 en una Radeon RX 7000/9000.',
    'FSR 4 sharpens by itself: sharpening on top of it brings flaws along edges.':
        'FSR 4 aplica nitidez por sí mismo: más nitidez encima deja defectos en los bordes.',
    'Frame generation needs about 60 base FPS and 12–16 GB of video memory.':
        'La generación de fotogramas necesita unos 60 FPS base y 12–16 GB de memoria de video.',
    'Goal': 'Objetivo',
    'Goal "Balanced": a steady 60 FPS.': 'Objetivo «Equilibrado»: 60 FPS estables.',
    'Goal "Balanced": at 60 FPS your card has room for a sharper picture, one quality step up.':
        'Objetivo «Equilibrado»: a 60 FPS tu tarjeta permite una imagen más nítida, un paso más de calidad.',
    'Goal "Quiet": 60 FPS; the card rests between frames.':
        'Objetivo «Silencioso»: 60 FPS; la tarjeta descansa entre fotogramas.',
    'Goal "Quiet": model detail as in the game.': 'Objetivo «Silencioso»: detalle de modelos como en el juego.',
    'Goal "Quiet": object motion vectors off (they cost about 5–10% FPS).':
        'Objetivo «Silencioso»: vectores de movimiento de objetos desactivados (cuestan un 5–10% de FPS).',
    'Goal "Quiet": one quality step down, less work for the graphics card.':
        'Objetivo «Silencioso»: un paso menos de calidad, menos trabajo para la tarjeta gráfica.',
    'Good for 1440p at 60 FPS or more.': 'Bien para 1440p a 60 FPS o más.',
    'Integrated graphics use your RAM as video memory.':
        'Los gráficos integrados usan tu RAM como memoria de video.',
    'Intel graphics: stretched polygons can still appear with an upscaler on.':
        'Gráficos Intel: con un escalador activado aún pueden aparecer polígonos estirados.',
    'It may start, but expect low frame rates and problems.':
        'Puede que se inicie, pero espera FPS bajos y problemas.',
    'Laptop processor: counted lower than the desktop chip of its generation (it holds lower clocks under long load).':
        'Procesador de laptop: cuenta menos que el chip de escritorio de su generación (mantiene frecuencias más bajas con carga prolongada).',
    'Lower model detail: below "Above minimum" every millisecond counts.':
        'Menos detalle de modelos: por debajo de «Por encima del mínimo» cada milisegundo cuenta.',
    'Meets the minimum (Core i3-10100 / Ryzen 3 3100).': 'Cumple el mínimo (Core i3-10100 / Ryzen 3 3100).',
    'Meets the minimum (GTX 1050 Ti / GTX 1650 / RX 570 / RX 6500 XT).':
        'Cumple el mínimo (GTX 1050 Ti / GTX 1650 / RX 570 / RX 6500 XT).',
    'Meets the recommendation (RTX 3060 Ti / RTX 4060 / RX 6700 XT / RX 7600).':
        'Cumple la recomendación (RTX 3060 Ti / RTX 4060 / RX 6700 XT / RX 7600).',
    'Meets the recommendation (Ryzen 7 5700X / Core i7-12700).':
        'Cumple la recomendación (Ryzen 7 5700X / Core i7-12700).',
    'Memory': 'Memoria',
    'Minimum': 'Mínimo',
    'Model detail as in the game.': 'Detalle de modelos como en el juego.',
    'New hardware detected. Your own graphics settings were kept; the ones for it are on Graphics.':
        'Nuevo hardware detectado. Se mantuvieron tus propios ajustes gráficos; los adecuados para él están en Gráficos.',
    'New hardware detected: the graphics settings were adjusted to it.':
        'Nuevo hardware detectado: los ajustes gráficos se han adaptado a él.',
    'New installation: the graphics settings were made for this PC.':
        'Instalación nueva: los ajustes gráficos se eligieron para este PC.',
    "Not in the website's list; it has every instruction the port needs. Counted as the minimum.":
        'No está en la lista del sitio web, pero tiene todas las instrucciones que necesita el port. Se cuenta como el mínimo.',
    'Not recommended': 'No recomendado',
    'Not supported': 'No compatible',
    'Not supported: no Vulkan 1.3 driver for this card.':
        'No compatible: no hay controlador Vulkan 1.3 para esta tarjeta.',
    'Not supported: the port needs AVX, BMI1 and LZCNT (Intel 4th gen or newer, or any Ryzen).':
        'No compatible: el port necesita AVX, BMI1 y LZCNT (Intel de 4.ª generación o posterior, o cualquier Ryzen).',
    'Object motion vectors cost about 5–10% FPS: on from "Recommended".':
        'Los vectores de movimiento de objetos cuestan alrededor de un 5–10% de FPS: activados a partir de «Recomendado».',
    'Playable at 1080p; 1440p with upscaling.': 'Jugable a 1080p; 1440p con escalado.',
    'Playable at 720p–1080p at about 30 FPS.': 'Jugable a 720p–1080p a unos 30 FPS.',
    'Processor': 'Procesador',
    'Quiet (goal)': 'Silencioso',
    'Ready for 4K with upscaling, and high frame rates at 1440p.':
        'Preparado para 4K con escalado, y FPS altos a 1440p.',
    'Recommended': 'Recomendado',
    'Screen-space reflections are expensive: off below "4K-ready" headroom.':
        'Los reflejos en espacio de pantalla son costosos: desactivados si la tarjeta no está preparada para 4K.',
    'Shadows of dynamic lights: on from "Above minimum".':
        'Sombras de luces dinámicas: activadas a partir de «Por encima del mínimo».',
    'Smooth (goal)': 'Fluido',
    "The display's refresh rate, at most 120 (the game's timing breaks above).":
        'La frecuencia de la pantalla, como máximo 120 (por encima se descompone la sincronización del juego).',
    "The game's own anti-aliasing only without an upscaler: the upscaler smooths edges itself.":
        'El suavizado de bordes del juego solo sin escalador: el escalador ya suaviza los bordes por sí mismo.',
    'The highest resolution up to your display at which your PC is expected to reach 60 FPS or more (else 30–60, else 1080p).':
        'La resolución más alta, hasta la de tu pantalla, a la que se espera que tu PC alcance 60 FPS o más (si no, 30–60; si no, 1080p).',
    "The website's settings for 4 GB cards: FSR 3.1.": 'Ajustes para tarjetas de 4 GB: FSR 3.1.',
    "The website's settings for 4 GB cards: Performance.": 'Ajustes para tarjetas de 4 GB: Performance.',
    "The website's settings for 4 GB cards: a 60 FPS cap.": 'Ajustes para tarjetas de 4 GB: un límite de 60 FPS.',
    "The website's settings for 4 GB cards: model detail as in the game.":
        'Ajustes para tarjetas de 4 GB: detalle de modelos como en el juego.',
    "The website's suggestion for the expected frame rate.": 'Lo sugerido para los FPS esperados.',
    "This PC can't run the port.": 'Este PC no puede ejecutar el port.',
    'Too slow for the port.': 'Demasiado lenta para el port.',
    'Under 30 FPS': 'Menos de 30 FPS',
    'Undo': 'Deshacer',
    'Unknown processor': 'Procesador desconocido',
    'Unlocked, capped at the display refresh (at most 120): your PC is expected above 60 FPS.':
        'Sin límite, con tope en la frecuencia de la pantalla (como máximo 120): se espera que tu PC supere los 60 FPS.',
    'Upscaler off': 'Escalador desactivado',
    'Upscaler off, lower details': 'Escalador desactivado, menos detalle',
    'Wrong graphics card?': '¿Tarjeta gráfica equivocada?',
    'Your graphics card ({}) is not in the list of the hardware check. Pick it or the closest model:':
        'Tu tarjeta gráfica ({}) no está en la lista de la comprobación de hardware. Elígela o el modelo más parecido:',
    'Your graphics card sets the limit.': 'El límite lo pone tu tarjeta gráfica.',
    'Your graphics card was not detected. Pick it or the closest model:':
        'No se ha detectado tu tarjeta gráfica. Elígela o el modelo más parecido:',
    'Your memory sets the limit.': 'El límite lo pone tu memoria.',
    'Your processor sets the limit.': 'El límite lo pone tu procesador.',
    'Your processor sets the limit: a steady cap at what it is expected to hold. Lower graphics settings would not raise the frame rate.':
        'El límite lo pone tu procesador: un tope fijo en lo que se espera que mantenga. Bajar los ajustes gráficos no subiría la tasa de fotogramas.',
    '{} GB is below the minimum of 16 GB: the game may run out of memory.':
        '{} GB están por debajo del mínimo de 16 GB: al juego le puede faltar memoria.',
    '{} GB meets the minimum (32 GB recommended).': '{} GB cumplen el mínimo (se recomiendan 32 GB).',
    '{} GB meets the recommendation.': '{} GB cumplen la recomendación.',
    '{} settings differ from the recommendation.': '{} ajustes difieren de la recomendación.',
})

# The Saves page (bbport_save_manager, bbport_saves).
ES.update({
    'Your characters': 'Tus personajes',
    'From other versions': 'De otras versiones',
    'Backups': 'Copias de seguridad',
    'Your normal characters': 'Tus personajes normales',
    'A character without a readable name': 'Un personaje sin nombre legible',
    'Rename': 'Renombrar',
    'A name for this backup.': 'Un nombre para esta copia.',
    'Open the folder': 'Abrir la carpeta',
    'Bring characters into Seamless co-op': 'Traer personajes al cooperativo continuo',
    'Safety copy by Seamless co-op': 'Copia de seguridad del cooperativo continuo',
    'Characters': 'Personajes',
    'No characters yet. The game makes them, or bring yours from another version (below).':
        'Aún no hay personajes. El juego los crea, o trae los tuyos de otra versión (abajo).',
    'Back up now': 'Hacer copia ahora',
    'Slot {}': 'Ranura {}',
    'saved {}': 'guardado {}',
    'Deaths': 'Muertes',
    'Hide the earlier states': 'Ocultar los estados anteriores',
    'Weapons': 'Armas',
    'Bosses': 'Jefes',
    'None beaten yet': 'Ninguno derrotado aún',
    "Copies a save into Seamless co-op's characters: your normal characters, a copy Seamless co-op made, or another version. Seamless co-op's characters are backed up first; the copied save stays as it is.":
        'Copia una partida a los personajes del cooperativo continuo: tus personajes normales, una copia que hizo el cooperativo continuo u otra versión. Antes se hace una copia de seguridad de sus personajes; la partida copiada queda igual.',
    "Characters from shadPS4, Awaken's port or a PS4 export: found on this PC and copied into this port's saves folder. Your current saves are backed up first.":
        'Personajes de shadPS4, el port de Awaken o una exportación de PS4: se buscan en este PC y se copian en la carpeta de partidas de este port. Antes se hace una copia de seguridad de tus partidas actuales.',
    "Searching this PC for saves of shadPS4 and Awaken's port…":
        'Buscando en este PC partidas de shadPS4 y el port de Awaken…',
    'No backups yet.': 'Aún no hay copias de seguridad.',
    'Copy to…': 'Copiar a…',
    'Show in folder': 'Mostrar en la carpeta',
    "Seamless co-op's characters": 'Personajes del cooperativo continuo',
    'Its level, weapons and bosses cannot be read from this save.':
        'No se pueden leer su nivel, sus armas ni sus jefes de esta partida.',
    'same as now': 'igual que ahora',
    "No saves from shadPS4 or Awaken's port found on this PC. If yours are somewhere else (a backup, a PS4 export), choose their folder.":
        'No se encontraron partidas de shadPS4 ni el port de Awaken en este PC. Si las tuyas están en otro sitio (una copia de seguridad, una exportación de PS4), elige su carpeta.',
    'Search again': 'Volver a buscar',
    'Choose a folder…': 'Elegir una carpeta…',
    'Add a backup file…': 'Agregar un archivo de copia…',
    'In the game, {} loads the character you played last; {} on the title screen lists all of them.':
        'En el juego, «{}» carga el último personaje con el que jugaste; «{}» en la pantalla de título los muestra todos.',
    'Earlier states in your backups ({})': 'Estados anteriores en tus copias de seguridad ({})',
    'Restore': 'Restaurar',
    'Copy into Seamless co-op': 'Copiar al cooperativo continuo',
    'Show fewer': 'Mostrar menos',
    'no characters': 'sin personajes',
    'Could not rename the backup: {}': 'No se pudo renombrar la copia: {}',
    'Show all ({})': 'Mostrar todas ({})',
    'last played {}': 'jugado por última vez {}',
    "Saves imported. Your characters are in the game's Load Game menu.":
        'Partidas importadas. Tus personajes están en el menú «Cargar partida» del juego.',
    'Play starts with these characters.': 'El juego empieza con estos personajes.',
    '1 character': '1 personaje',
    'Play starts with these characters: Seamless co-op is chosen on Online play. Your normal characters stay apart and untouched.':
        'El juego empieza con estos personajes: el cooperativo continuo está elegido en Juego en línea. Tus personajes normales quedan aparte e intactos.',
    "These are Seamless co-op's own characters. Play starts with your normal ones: Seamless co-op is not chosen on Online play.":
        'Estos son los personajes propios del cooperativo continuo. El juego empieza con los normales: el cooperativo continuo no está elegido en Juego en línea.',
    "These are your normal characters, untouched by Seamless co-op. Play starts with Seamless co-op's characters: it is chosen on Online play.":
        'Estos son tus personajes normales, intactos por el cooperativo continuo. El juego empieza con los suyos: está elegido en Juego en línea.',
    "Backup put back. Your characters are in the game's Load Game menu.":
        'Copia restaurada. Tus personajes están en el menú Cargar partida del juego.',
    'Choose the folder with the saves': 'Elige la carpeta con las partidas',
    "These are a PS4's own encrypted backups (sdimg_…); they cannot be used. Export the save with Apollo Save Tool on the PS4 instead.":
        'Son copias de seguridad cifradas propias de una PS4 (sdimg_…); no se pueden usar. En su lugar, exporta la partida con Apollo Save Tool en la PS4.',
    'Close the game first; it writes its saves while it runs.':
        'Primero cierra el juego; escribe sus partidas mientras está en marcha.',
    "These are Seamless co-op's characters, with its own items in them: they can only go into Seamless co-op's characters (Saves page, Seamless co-op characters).":
        'Estos son personajes del cooperativo continuo, con sus propios objetos: solo pueden ir a los personajes del cooperativo continuo (página Partidas guardadas, personajes del cooperativo continuo).',
    'Import the saves from {} ({}, last played {})?': '¿Importar las partidas de {} ({}, jugado por última vez {})?',
    'There is no save to back up yet.': 'Aún no hay ninguna partida que copiar.',
    'Every character in this backup goes back to this state.':
        'Todos los personajes de esta copia vuelven a este estado.',
    'Choose a backup (zip)': 'Elige una copia de seguridad (zip)',
    'Copy the backup to…': 'Copiar la copia de seguridad a…',
    'Could not move the backup to the Recycle Bin.': 'No se pudo mover la copia a la Papelera.',
    '{} characters': '{} personajes',
    '{} is back at this state.': '{} ha vuelto a este estado.',
    'No complete Bloodborne save in {} or its subfolders: it needs userdata0010 and at least one character (userdata0000 to userdata0009).':
        'No hay una partida completa de Bloodborne en {} ni en sus subcarpetas: necesita userdata0010 y al menos un personaje (userdata0000 a userdata0009).',
    "They replace this port's saves ({}). Those are packed into {} first, so nothing is lost.":
        'Reemplazan las partidas de este port ({}). Antes se empaquetan en {}, así que no se pierde nada.',
    'Your achievements from there came along: {} new here.':
        'Tus logros de allí también se han traído: {} nuevos aquí.',
    'Your previous saves: {}': 'Tus partidas anteriores: {}',
    'Put this backup back?': '¿Restaurar esta copia?',
    'Your current saves ({}) are backed up first ("{}"), so nothing is lost.':
        'Tus partidas actuales ({}) se copian antes («{}»), así que no se pierde nada.',
    'Put {} back to this state?': '¿Devolver a {} a este estado?',
    'Only this character changes; your other characters stay as they are. Its current state is backed up first ("{}"), so nothing is lost.':
        'Solo cambia este personaje; tus otros personajes se quedan como están. Antes se hace una copia de su estado actual («{}»), así que no se pierde nada.',
    'Could not import the saves: {}': 'No se pudieron importar las partidas: {}',
    'Could not back up the saves: {}': 'No se pudieron copiar las partidas: {}',
    'Could not put the backup back: {}': 'No se pudo restaurar la copia: {}',
    'This character cannot be put back on its own ({}). Restore the whole backup under Backups instead.':
        'Este personaje no se puede restaurar por separado ({}). Restaura la copia completa en Copias de seguridad.',
    'This file is no Bloodborne save backup: {}': 'Este archivo no es una copia de partidas de Bloodborne: {}',
    'Could not copy the backup: {}': 'No se pudo copiar la copia: {}',
    'Delete this backup? It goes to the Recycle Bin.': '¿Eliminar esta copia? Irá a la Papelera de reciclaje.',
    'Saved by hand': 'Guardada a mano',
    'Before playing': 'Antes de jugar',
    'After playing': 'Después de jugar',
    'Before an import': 'Antes de una importación',
    'Before a restore': 'Antes de restaurar',
    'Before a respec': 'Antes de una redistribución',
    'From a file': 'Desde un archivo',
    'Earlier backup': 'Copia anterior',
    'Level': 'Nivel',
    'Blood Echoes': 'Ecos de sangre',
    'Insight': 'Conocimiento',
    'Play Time': 'Tiempo',
    'Continue': 'Continuar',
    'Load Game': 'Cargar partida',
    'Vitality': 'Vitalidad',
    'Endurance': 'Aguante',
    'Strength': 'Fuerza',
    'Skill': 'Habilidad',
    'Bloodtinge': 'Matiz de sangre',
    'Arcane': 'Arcano',
    'The Saves page has them': 'Están en la página Partidas',
})
