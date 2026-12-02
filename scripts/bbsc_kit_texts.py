#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Names for Seamless co-op's kit items while Seamless co-op is off, and the Latin American Spanish
texts the game left in English or mistranslated (always).

BBSC gives every character five items of its own (the Hunt, Kin, Bloodlust and Duel Bells and the
Parting Blank) in goods slots the game leaves unused, and puts their texts into the game's text
table in memory while it runs (gpu/bbnet20/bbsc, "The BBSC hunter's kit"). With Seamless co-op off nothing
does, and the items stay in the saves as "?GoodsName?". This layer writes their name, BBSC's
caption and a one-line help saying they need Seamless co-op into the game's item texts
(item.msgbnd.dcx, FMG 10 names, 20 help, 24 captions), in every language: only into slots the
game leaves empty, so no text of the game changes. With Seamless co-op on there is no layer, and
BBSC's own texts show as before. The names and captions are BBSC's, in the languages BBSC has them
in (bbsc_kit_texts.json, made from gpu/bbnet20/bbsc/translations by --update; English otherwise).
"""
import argparse
import hashlib
import json
import re
import shutil
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fromsoft_files import bnd4_files, pack_dcx, read_fmg, rebuild_bnd4, unpack_dcx, write_fmg  # noqa: E402

NAMES, HELP, CAPTIONS = 10, 20, 24  # item.msgbnd.dcx files: goods names, help lines, captions
# gpu/bbnet20/bbsc/core/bbsc_messages.inc (BbscKit in bloodborne_re.cpp): goods id, name, caption.
KIT = {
    4016: ("Hunt Bell",
           "An old bell carried by the hunters of the\nworkshop, its toll heard across every world.\n\n"
           "Ring it, and hunters who answer with a\nKin Bell may join your hunt. Together you\n"
           "walk the night, through every lamp,\ndeath and dream, until the hunt is done."),
    4121: ("Kin Bell",
           "A small bell of the choir, its chime\nfaint, but true.\n\nHunters who hear a Hunt Bell may "
           "answer\nwith it, crossing into another world to\nstand at the side of kin. What is slain\n"
           "there is slain for both."),
    11201: ("Bloodlust Bell",
            "A bell that sounds only for the blood-drunk.\n\nNo maiden need ring for its toll to be\n"
            "heard: every hunter of the night is prey,\nalone or in company, wherever they walk.\n\n"
            "The hunt for hunters never ends."),
    4313: ("Duel Bell",
           "A cracked bell with a sour, discordant chime.\n\nRing it while hunting together, and the\n"
           "resonance binding the hunters turns to\nrivalry: they may strike one another as foes.\n\n"
           "Ring it again to restore the old bond.\nOnly the beckoner decides; a cooperator\n"
           "who rings it merely asks."),
    11251: ("Parting Blank",
            "A blank of silent powder.\n\nIts inaudible burst breaks the resonance\nbinding hunters of "
            "different worlds, and\neach returns to their own night."),
}
# The help line, by the game's text folder (English for the others).
OFF_HELP = {  # one line: the inventory list shows only the first line of an item's help
    'engus': "Needs BBSC on (the launcher's Multiplayer page).",
    'spaes': "Requiere BBSC (página Multijugador del lanzador).",
    'itait': "Richiede BBSC (pagina Multigiocatore del launcher).",
    'frafr': "Nécessite BBSC (page Multijoueur du lanceur).",
    'deude': "Benötigt BBSC (Mehrspieler-Seite des Launchers).",
    'porbr': "Requer o BBSC (página Multijogador do launcher).",
    'rusru': "Нужен BBSC (страница «Мультиплеер» в лаунчере).",
    'zhocn': "需要开启 BBSC（启动器的“多人游戏”页面）。",
}
OFF_HELP.update(spaar=OFF_HELP['spaes'], porpt=OFF_HELP['porbr'], enggb=OFF_HELP['engus'])
# BBSC's translations (gpu/bbnet20/bbsc/translations/<code>.json) by the game's text folders.
TRANSLATION_FOLDERS = {'es': ('spaes',), 'es_419': ('spaar',), 'fr': ('frafr',), 'de': ('deude',), 'it': ('itait',),
                       'pt': ('porbr', 'porpt'), 'ru': ('rusru',)}
TEXTS_FILE = Path(__file__).resolve().with_suffix('.json')

# msg/spaar keeps some names in English that msg/spaes translates ("Cathedral Ward"): (pattern,
# replacement) over its item and menu texts, with the article the sentence needs.
LATIN_FIXES = [(re.compile(pattern), text) for pattern, text in (
    (r'Parte superior de Cathedral Ward', 'Distrito de la Catedral superior'),
    (r'\A(\s*)Cathedral Ward', r'\1Distrito de la Catedral'),
    (r'\bde(\s+)Cathedral Ward', r'del\1Distrito de la Catedral'),
    (r'\bCathedral Ward', 'el Distrito de la Catedral'),
    (r'Old Yharnam, quemada y abandonada', 'Viejo Yharnam, quemado y abandonado'),
    (r'Old Yharnam fue arrasada por la plaga de las bestias, abandonada',
     'Viejo Yharnam fue arrasado por la plaga de las bestias, abandonado'),
    (r'\bOld Yharnam', 'Viejo Yharnam'),
    (r'Callejuela Hemwick Charnel', 'Callejuela del Osario de Hemwick'),
    (r'recolectada por Hemwick Charnel Lane', 'recolectada en la Callejuela del Osario de Hemwick'),
    (r'\bdel Byrgenwerth College', 'de la Universidad de Byrgenwerth'),
    (r'"Liaison"', '"Enlace"'),
    (r'Princesa de Slug', 'Princesa babosa'),
    (r'\bVilebloods?\b', 'Sangrevil'),
    # What it mistranslates, after the Japanese text.
    (r'(?:Un tercio de|Tercio de) [Cc]ordón umbilical', 'Tercer cordón umbilical'),
    (r'Tres tercios de cordón', 'Tres del "tercer cordón".'),
    (r'El cielo y el cosmos son uno', 'El cosmos está en el cielo'),
    (r'La presencia de la luna sin nombre\s+atraída por Laurence y sus compañeros',
     'La presencia de la luna de Laurence y los suyos'),
    (r'Bosques olvidados', 'Bosques prohibidos'),
    (r'Cara celestial', 'Dial celestial'),
    (r'los herejes del taller, los Polvorines\.(\s+)Estos molotov', r'el viejo taller Oto.\1Estos molotov'),
    (r'Con su pesado género de Santo Sudario, se convirtió posteriormente\.',
     'Más tarde se convirtió en la base de todos los atuendos de la Iglesia.'),
    (r'Cuando no se funde en sangre, todo renace', 'La sangre lo disuelve todo, y todo nace de ella'),
    (r'Los ojos simbolizan la verdad en la investigación[\s\S]*',
     'Los ojos son también el símbolo de lo que buscó el Maestro Willem. Desesperado ante el modo de pensar del '
     'hombre, aspiró a ser un pensador de un plano superior, y deseó ojos del pensamiento dentro de su propia '
     'cabeza, en el cerebro.'),
    (r'Los guardias, que siguen a los adormilados Grandes[^.]*\.',
     'Se dice que los guardias, que velan el sueño de los Grandes, ardieron en cuerpo y alma en un fuego infernal '
     'y obtuvieron, como cenizas, una larga vida.'),
    (r'es considerado una evidencia de su compañerismo, forjado en algún pecado',
     'se considera prueba de que eran algún tipo de pecadores'),
    (r'La mayoría de los cazadores de la Iglesia de Sanación son médicos de nivel elemental[^.]*\.',
     'La mayoría son médicos de bajo rango: cazadores preventivos que eliminan a los enfermos del flagelo, y a los '
     'sospechosos de estarlo, antes de que el mal se manifieste.'),
    (r'Su atuendo negro es sinónimo de temor, y de esa peculiar demencia de Yharnam',
     'Por eso su atuendo negro es la oscura locura misma de Yharnam'),
    (r'Los que\s+utilizaban este atuendo cazaban[^.]*quemada\.',
     'Con este atuendo se cazaba a los enfermos sobrevivientes, entre llamas embravecidas y olor a sangre quemada.'),
    (r'Es muy habitual que los cazadores[\s\S]*antiguas\.',
     'Extraer un arte antiguo de sus restos, de su voluntad, es digno de los cazadores, que gracias al sueño '
     'heredan la voluntad de otros.'),
    (r'la noble runa del "Abrazo" fue descubierta', 'se descubrió la amable runa del "Abrazo"'),
    (r'adquirirán una forma espectral y disfrutarán de efectos de transformación acentuados, sobre todo al empuñar '
     r'un arma bestial',
     'adoptan una horrible forma de bestia y potencian la transformación temporal, pero su verdadera naturaleza '
     'solo aflora con un arma bestial'),
    (r'un lumen que observa el cielo y crea fantasmas en su delicioso lecho\. Los fantasmas nos guían, y nos llevan '
     r'a descubrimientos adicionales',
     'un lumen que contempla el cielo y, cual lecho de nutrición, alojan fantasmas en su interior. Los fantasmas '
     'guían y llevan a más descubrimientos'),
    (r'Los cálices de raíz, usados para romper sellos del viejo\s+los Calabozos del Cáliz, cambian la forma del '
     r'laberinto cada vez\.',
     'Los Calabozos del Cáliz que abre un cáliz de raíz\ncambian de forma con cada ritual.'),
    (r'efectividad aumenta\.(\s+cuanto)', r'efectividad aumenta\1'),
    (r'covnertirla', 'convertirla'),
    (r'\bdulde\b', 'dulce'),
    (r'\bestaura\b', 'restaura'),
    (r'posteriormenteen', 'posteriormente en'),
    (r'inadvertidoy', 'inadvertido y'),
    (r'\ba la transcribir\b', 'a transcribir'),
)]

CORD = ('Una gran reliquia también conocida como Cordón del Ojo. Entre los Grandes, solo los infantes lo tienen; '
        'de ahí lo de "cordón umbilical".\n')
CORD_LOSS = 'Todos los Grandes pierden a su hijo, y por eso lo anhelan. '
CORD_USE = ('\nOtorga Conocimiento y, según dicen, también ojos en el interior, aunque ya nadie recuerda '
            'lo que eso implica.')
HUNTER_GARB = ('Uno de los artículos estándar del atuendo de cazador\ncreado en el taller.\n\n'
               'Una excelente pieza del atuendo de cazador que sirve\ncomo defensa estable para cualquiera que se '
               'enfrente\na la amenaza bestial de Yharnam.\n\n'
               'Permite asediar a las bestias sin ser advertido,\nal amparo de la noche.')
# spaar texts that repeat another entry's or lost a part, after the Japanese: {(file, entry): text}.
LATIN_TEXTS = {
    (1, 2700802): '............',
    (20, 4017): 'Colgante de ojo, llave del altar de cirugía.',
    (20, 4021): 'Dial para el gran reloj astral de la Gran Catedral.',
    (24, 704): 'Cosa horrible que los Sangrevil de Cainhurst, cazadores de sangre, hallan en la sangre fría de los '
               'hombres.\nLo más probable es hallarla en los adictos a los ecos de sangre, es decir, en los '
               'cazadores. Por eso los cazan, y la Reina Annalise sorbe las escorias ofrendadas, para tener algún '
               'día en sus brazos al Hijo de Sangre, el anhelo de los Sangrevil.',
    (24, 1700): 'Una especie de ciempiés que los cazadores de la Liga hallan al culminar una cacería.\n\n'
                'Solo la Liga puede ver a las alimañas, que se retuercen ocultas en la escoria y son la raíz de la '
                'impureza del hombre. Hallarlas y aplastarlas es su misión.\n\n'
                'Quizá haya piedad en ello: solo las ve quien lo desea, y le otorgan una misión sin fin.',
    (24, 3020): 'Un bloque sólido que se forma en la sangre fría.\n\n'
                'Después de la muerte, en la sangre una sustancia\nse solidifica, y la porción que no se cristaliza\n'
                'se llama piedra de sangre.\n\n'
                'La sangre de un humano común jamás bastaría para\nformar un bloque. Caza enemigos peligrosos.',
    (24, 4017): 'Colgante de ojo, llave del altar de cirugía.\n'
                'En la Pesadilla del cazador hay dos catedrales. Pasado el río de sangre, en la otra catedral, se '
                'dice que está la Sala de investigaciones que ocultó la Iglesia de Sanación.\n'
                'Solo entran los médicos elegidos, que poseen ojos, o los pacientes miserables.\n'
                'Concédele ojos a la calavera del altar de cirugía.',
    (24, 4021): 'Dial de observación, pareja del gran reloj astral de la Gran Catedral.\n\n'
                'Si se alza hacia el reloj, este volverá a moverse, servirá de guía y revelará un secreto a quien '
                'lo observe.',
    (24, 4320): CORD + CORD_LOSS + 'Así, este cordón propició el encuentro con la luna pálida, que dio origen a los '
                'cazadores y al sueño del cazador.' + CORD_USE,
    (24, 4321): CORD + CORD_LOSS + 'Oedon, el Grande sin forma, no fue la excepción, y la sangre corrupta debió de '
                'propiciar el enlace arcano.' + CORD_USE,
    (24, 4322): CORD + 'El Maestro Willem lo buscó por los "ojos del pensamiento": para albergar ojos en el cerebro '
                'y alcanzar el pensamiento de los Grandes. O para estar, como hombre, a su altura.',
    (24, 4323): CORD + CORD_LOSS + 'Así, este cordón propició el encuentro con Mergo, que otorgó a Mensis un cerebro '
                'malogrado.' + CORD_USE,
    (26, 72000): HUNTER_GARB,
    (26, 73000): HUNTER_GARB,
    (26, 190000): 'La Escuela de Mensis dirige la Aldea Oculta.\n\n'
                  'Esta jaula de hierro hexagonal simboliza sus raras costumbres. Refrena la voluntad y permite ver '
                  'con objetividad el mundo profano. Es también una antena para comunicarse con los Grandes del '
                  'sueño.\n\nY, de hecho, los condujo a la pesadilla que deseaban.',
    (26, 211000): 'Muchos exploradores de tumbas, miembros de la Iglesia de Sanación que descienden al viejo '
                  'laberinto, no soportan la sabiduría arcana y enloquecen.\nEste es el atuendo de esos locos.\n'
                  'Los tentáculos enrollados quizá sean alguna protección. Al menos eso creen, sin dudarlo, los '
                  'pobres locos.',
}


def latin_text(text):
    for pattern, replacement in LATIN_FIXES:
        text = pattern.sub(replacement, text)
    return text


def latin_texts(archive):
    """A spaar .msgbnd.dcx without its English leftovers and errors; None if it has none."""
    bnd = unpack_dcx(archive)
    replace = {}
    for _, offset, length, file_id in bnd4_files(bnd):
        body = bnd[offset:offset + length]
        strings = read_fmg(body)
        fixed = {i: text and (LATIN_TEXTS.get((file_id, i)) or latin_text(text))
                 for i, text in strings.items()}
        if fixed != strings:
            replace[file_id] = write_fmg(body, fixed)
    return pack_dcx(archive, rebuild_bnd4(bnd, replace)) if replace else None


def translated():
    """{text folder: {goods id: (name, caption)}} from bbsc_kit_texts.json; {} without it."""
    try:
        data = json.loads(TEXTS_FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return {folder: {int(goods): tuple(texts) for goods, texts in kit.items()}
            for folder, kit in data.items()}


def update_texts(translations):
    """Writes bbsc_kit_texts.json from BBSC's translations folder (English keys)."""
    data = {}
    for code, folders in TRANSLATION_FOLDERS.items():
        table = json.loads((translations / f'{code}.json').read_text(encoding='utf-8'))
        # Its keys and texts write a line break as a backslash and n.
        def tr(text):
            return table.get(text.replace('\n', '\\n'), text.replace('\n', '\\n')).replace('\\n', '\n')
        kit = {str(goods): [tr(name), tr(caption)] for goods, (name, caption) in KIT.items()}
        for folder in folders:
            data[folder] = kit
    TEXTS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def item_texts(archive, language, texts=None):
    """item.msgbnd.dcx with the kit's texts in the slots the game leaves empty; None if none is."""
    texts = texts or KIT
    bnd = unpack_dcx(archive)
    files = {file_id: bnd[offset:offset + length] for _, offset, length, file_id in bnd4_files(bnd)}
    if not {NAMES, HELP, CAPTIONS} <= files.keys():
        raise ValueError('item texts without the goods name, help or caption files')
    help_line = OFF_HELP.get(language, OFF_HELP['engus'])
    replace = {}
    for file_id in (NAMES, HELP, CAPTIONS):
        strings = read_fmg(files[file_id])
        changes = {goods: (name if file_id == NAMES else help_line if file_id == HELP else caption)
                   for goods, (name, caption) in texts.items() if strings.get(goods) is None}
        if changes:
            strings.update(changes)
            replace[file_id] = write_fmg(files[file_id], strings)
    return pack_dcx(archive, rebuild_bnd4(bnd, replace)) if replace else None


def write_layer(game, out, bbsc=False):
    msg = game / 'dvdroot_ps4' / 'msg'
    languages = translated()
    written = 0
    for folder in sorted(p for p in msg.iterdir() if p.is_dir()):
        language = folder.name.casefold()
        for name in ('item.msgbnd.dcx', 'menu.msgbnd.dcx'):
            source = folder / name
            if not source.is_file():
                continue
            original = archive = source.read_bytes()
            if name.startswith('item') and not bbsc:  # on, BBSC fills the slots in memory
                archive = item_texts(archive, language, languages.get(language)) or archive
            if language == 'spaar':
                archive = latin_texts(archive) or archive
            if archive is original:
                continue
            target = out / 'dvdroot_ps4' / 'msg' / folder.name / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive)
            written += 1
    if not written:
        raise ValueError('no texts to fill in the game')
    print(f'Game texts: {written} files in the layer', file=sys.stderr)
    return written


def layer_key(game, bbsc=False):
    """What the layer is made from: these scripts and the game files they read."""
    digest = hashlib.sha256(b'bbsc' if bbsc else b'')
    here = Path(__file__).resolve().parent
    for script in (here / 'bbsc_kit_texts.py', here / 'fromsoft_files.py', TEXTS_FILE):
        if script.is_file():
            digest.update(script.read_bytes())
    msg = game / 'dvdroot_ps4' / 'msg'
    if msg.is_dir():
        for source in sorted(folder / name for folder in msg.iterdir() if folder.is_dir()
                             for name in ('item.msgbnd.dcx', 'menu.msgbnd.dcx')):
            if source.is_file():
                stat = source.stat()
                digest.update(f'{source.resolve()}\0{stat.st_size}\0{stat.st_mtime_ns}\0'.encode())
    return digest.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('game', type=Path, nargs='?', help='game folder (with dvdroot_ps4)')
    p.add_argument('--out', type=Path, help='mod layer folder to write (replaced)')
    p.add_argument('--bbsc', default='0', help='1: Seamless co-op is on (BBSC shows its own texts; only spaar is made)')
    p.add_argument('--update', type=Path, metavar='TRANSLATIONS',
                   help='rewrite bbsc_kit_texts.json from gpu/bbnet20/bbsc/translations')
    a = p.parse_args()
    if a.update:
        update_texts(a.update)
        return
    if not a.game or not a.out:
        p.error('the game folder and --out are needed')
    stamp = a.out.with_name(a.out.name + '.source')  # beside the layer, not a game file in it
    bbsc = a.bbsc == '1'
    # Made once per game folder.
    key = layer_key(a.game, bbsc)
    try:
        reuse = stamp.read_text() == key
    except OSError:
        reuse = False
    if not reuse:
        shutil.rmtree(a.out, ignore_errors=True)
        try:
            write_layer(a.game, a.out, bbsc)
            stamp.write_text(key)
        except BaseException:
            shutil.rmtree(a.out, ignore_errors=True)  # no half-written layer
            raise
    # The layer for mods.py --ui-mods (run.sh), under the mods: a mod's own item texts win.
    print(a.out)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, struct.error, zlib.error) as error:
        # Optional: the game starts with the game's own texts.
        print(f'Seamless co-op kit: item texts: {error}; the game starts without them', file=sys.stderr)
        print('')
