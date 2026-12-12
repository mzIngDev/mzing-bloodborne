#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Names for Seamless co-op's kit items while Seamless co-op is off, and the English and Spanish
texts the game left untranslated or mistranslated, after the Japanese (always).

BBSC gives every character five items of its own (the Hunt, Kin, Bloodlust and Duel Bells and the
Parting Blank) in goods slots the game leaves unused, and puts their texts into the game's text
table in memory while it runs (gpu/bbnet20/bbsc, "The BBSC hunter's kit"). With Seamless co-op off nothing
does, and the items stay in the saves as "?GoodsName?". This layer writes their name, BBSC's
caption and a one-line help saying they need Seamless co-op into the game's item texts
(item.msgbnd.dcx, FMG 10 names, 20 help, 24 captions), in every language: only into slots the
game leaves empty, so no text of the game changes. With Seamless co-op on only the corrected
texts are in the layer, and BBSC's own texts show as before. The names and captions are BBSC's, in the languages BBSC has them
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
# Corrected engus, enggb and spaes texts: {text folder: {text: ["file:entry", ...]}}.
FIXES_FILE = Path(__file__).resolve().with_name('text_fixes.json')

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
    (r'\bIntoxicad([oa]) por la caza', r'Ebri\1 por la caza'),
    (r'(por lo que su\s+naturaleza\s+es\s+desconocida\.)\s+Quien\s+piense[^.]*inocencia\.', r'\1'),
    (r'Inocente y linda, a(\s+)diferencia(\s+)de(\s+)su(\s+)dueño\.', r'Inocentes y lindos, a\1diferencia\2de\3su\4dueña.'),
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
    (r'\b(de)l\s+suministro de sangre', r'\1 la medicina de sangre'),
    (r'\bel(\s+)suministro(\s+)de(\s+)sangre', r'la\1medicina\2de\3sangre'),
    (r'\bEl suministro de sangre', 'La medicina de sangre'),
    (r'\bel(\s+)suministro(\s+)experimental', r'la\1medicina\2experimental'),
    (r'Capilla Odeon', 'Capilla Oedon'),
    (r'Clínica de losefka', 'Clínica de Iosefka'),
    (r'sonido pegajoso', 'sonido húmedo'),
    (r'inhumanos y pegajosos', 'inhumanos y húmedos'),
    (r'(ATQ vs\. )enemigo\b', r'\1semejante'),
    (r'del enemigo inhumano del cosmos', 'de los semejantes inhumanos del cosmos'),
    (r'\bEnemigo del cosmos', 'Semejante del cosmos'),
    (r'\benemigo del cosmos', 'semejante del cosmos'),
    (r'\benemigos del cosmos', 'semejantes del cosmos'),
    (r'(?:\bdel? )?\bcaz(?:ador|\.)(?: de)? enemigos', 'de cazasemejantes'),
    (r'húm\. maldita de cazasemejantes', 'húm. maldita cazasemejantes'),
    (r'Sangre fría de pariente', 'Sangre fría de semejante'),
    (r'\bcazador de sangre sucia', 'cazador ebrio de sangre'),
    (r'\b([Cc])azador de sang\. sucia', r'\1azador ebrio de sang.'),
    (r'\bcaz\. de sang\. sucia', 'cazad. ebrios de sang.'),
    (r'Entraste en el planeta de', 'Entraste en el mundo de'),
    (r'este espantoso sueño del cazador', 'esta espantosa pesadilla de cazadores'),
    (r'el cielo y el cosmos son uno solo', 'el cosmos está en el cielo'),
    (r'para presenciar un milagro', 'y contemplarás lo arcano'),
    (r'\A([Rr])eunión\Z', r'\1ecuperación'),
    (r'\APisada\Z', 'Punto de apoyo'),
    (r'\Apisada\Z', 'punto de apoyo'),
    (r'Celebración de cazador|Reunión de cazadores', 'Arenga de cazador'),
    (r'recup\. HP frascos', 'recup. PS frascos'),
    (r'enem\. Caídos', 'enem. caídos'),
    (r'estas fijado', 'estás fijado'),
    (r'desestabilizara\b', 'desestabilizará'),
    (r'hace se desestabilice', 'hace que se desestabilice'),
    (r'Un solado', 'Un soldado'),
    (r'nivel e bestialidad', 'nivel de bestialidad'),
    (r'Conformar configuración', 'Confirmar configuración'),
    (r'\ASi, lo haría', 'Sí, lo haría'),
    (r'Muñeca de sabio', 'Muñeca de santo'),
    (r'Cabello de sabio', 'Cráneo de santo'),
    (r'Órgano infligido', 'Órgano enfermo'),
    (r'los Ebrietas', 'Ebrietas'),
    (r'Inscripción "Transformación Antihoraria"', 'Inscripción "Metamorfosis Antihoraria"'),
    (r'herrero (?:rúnico )?Caryll', 'escriba Caryll'),
    (r'mensajeros que simulan', 'mensajeros confundidos'),
    (r'Capucha de (viejo cazador|cazadora de María)\Z', r'Gorra de \1'),
    (r'Ihyll Pthumeru', 'Pthumeru Ihyll'),
    (r'(Pthumeru Ihyll maldito):', r'\1'),
    (r'Laberinto pthumerio siniestro fétido', 'Laberinto pthumerio inferior siniestro'),
    (r'Admirador de Izzy', 'Sucesor de Izzy'),
    (r'Cazador derrotado', 'Cazador desesperado'),
    (r'Mar profundo increíble', 'Mar profundo hermoso'),
    (r'habitantes\s+del\s+sueño\s+que\s+reverencian', 'habitantes de la pesadilla que reverencian'),
    (r'moradores\s+del\s+sueño\s+que\s+veneran', 'moradores de la pesadilla que veneran'),
    (r'Dispara\s+para\s+terminar\s+cooperación\s+y\s+evita\s+volver\s+a\s+cooperar\.', 'Al disparar, termina la cooperación y se deja de pedirla.'),
    (r'cazadores\s+de\s+otros\s+planetas', 'cazadores de otros mundos'),
    (r'No\s+habrá\s+misericordia\s+para\s+quienes\s+participen\s+de\s+la\s+misión\s+sangrienta\s+de\s+la\s+Liga\.\s+Es\s+irrelevante\s+que\s+se\s+deba\s+prestar\s+juramento\s+para\s+conservar\s+la\s+ilusión\.', 'Nadie más comprenderá su misión sangrienta. Es la ilusión, precisamente, la que necesita un juramento.'),
    (r'restaura\s+una\s+mayor\s+cantidad\s+de\s+puntos\s+de\s+vida\.', 'restaura una mayor cantidad de puntos de salud.'),
    (r'este\s+raro\s+frasco\s+de\s+sangre\s+parece\s+ser\s+exclusivo\s+de\s+la\s+clínica\.', 'este raro frasco de sangre debe de haberlo preparado la propia doctora.'),
    (r'utilicen\s+mucha\s+sangre\.', 'consuman sangre con asiduidad.'),
    (r'La\s+sangre\s+lívida\s+eventualmente\s+desató', 'La sangre lívida, con el tiempo, desató'),
    (r'Naturalmente,\s+esto\s+generalmente\s+deriva\s+en\s+una\s+dependencia\s+de\s+la\s+sangre\.', 'Este\nfue el germen de lo que llegaría a ser la medicina de sangre.'),
    (r'calzan\s+en\s+la\s+tierra\s+cuando\s+se\s+les\s+lanza', 'se clavan en la tierra cuando se los lanza'),
    (r'Es\s+muy\s+emocionante\.', 'Nada más que eso.'),
    (r'penetrante\s+cuando\s+es\s+arrojada\s+y', 'penetrante al ser arrojado y'),
    (r'En\s+Yharnam,\s+producen\s+más\s+sangre\s+que\s+alcohol,\s+ya\s+que\s+la\s+primera\s+es\s+más\s+embriagante\.', 'El alcohol no va con Yharnam: allí la gente se embriaga de sangre.'),
    (r'Papel\s+crudo', 'Papel áspero'),
    (r'se\s+dice\s+era\s+un\s+espíritu\s+de\s+un\s+Grande\.', 'el invertebrado es conocido como heraldo de los Grandes.'),
    (r'La\s+conchas\s+con\s+lodo', 'Las conchas aún viscosas'),
    (r'infame y(\s+)excéntrico', r'infame\1excéntrico'),
    (r'para\s+la\s+prosperidad\.', 'para la posteridad.'),
    (r'No\s+escarbes\s+más\s+allá\s+de\s+la\s+humanidad,\s+verdad\s+sobrenatural\s+mencionada\s+hace\s+mucho\s+en\s+Byrgenwerth\.', 'De aquí en adelante está lo que supera al hombre: la\nVerdad sobrenatural que Byrgenwerth contempló hace mucho.'),
    (r'Resto\s+de\s+la\s+Verdad\s+sobrenatural\s+hallados\s+en\s+Byrgenwerth\.', 'Vestigio de la Verdad sobrenatural hallada por Byrgenwerth.'),
    (r'a\s+Ebrietas\s+abandonados\.', 'a Ebrietas, la Grande abandonada.'),
    (r'herramientas\s+de\s+cazador\s+prohibida', 'herramientas de cazador prohibidas'),
    (r'El\s+sonido\s+indescriptible\s+es\s+emitido\s+con\s+las\s+cuerdas\s+vocales\s+del\s+hechicero,\s+que\s+realiza\s+la\s+pregunta\s+"¿qué\s+cosas\s+terribles\s+acechan\s+en\s+las\s+profundidades\s+de\s+los\s+hombres\?"', 'Pero ese estruendo sale de las cuerdas vocales de quien la usa.\n¿Qué es lo que acecha dentro de los hombres?'),
    (r'Este\s+es\s+una\s+masa', 'Esta es una maza'),
    (r'Al\s+igual\s+que\s+la\s+obra\s+maestra\s+de\s+Archibald,\s+esta\s+también\s+es\s+un\s+fabuloso\s+conductor\s+de\s+las\s+poderosas\s+chispas\s+azules\.', 'Es un fabuloso conductor de las poderosas chispas azules, y por eso se la considera la obra maestra de Archibald.'),
    (r'estos\s+guantes\s+para\s+invocar\s+espíritus\s+irascibles\s+del\s+pasado\s+manchándolos\s+con\s+sangre\.', 'hoy son morada de espíritus vengativos,\na los que se invoca con sangre.'),
    (r'Se\s+los\s+descubrió\s+a\s+través\s+del\s+contacto\s+de\s+Byrgenwerth\s+con\s+el\s+arcano,\s+pero\s+al\s+final\s+no\s+revelaron\s+nada\.', 'Es un vestigio de lo arcano que Byrgenwerth contempló, pero nunca llegó a reflejar nada.'),
    (r'Con\s+la\s+más\s+mínima\s+fricción\s+de\s+la\s+pequeña\s+órbita,\s+la\s+roca\s+comenzará\s+a\s+elevarse\s+y\s+dar\s+vueltas\.', 'Con solo frotarlo un poco, los meteoros saldrán disparados.'),
    (r'Aquellos\s+que\s+ofrecen\s+cánticos\s+dañinos\.\s+Llora\s+con\s+ellos,\s+como\s+en\s+trance\.', 'Los que maldicen, los que maldicen. Llora con ellos.'),
    (r'del\s+Cruce\s+de\s+Hemwick\Z', 'del Cruce de Hemwick.'),
    (r'del estrado superior(\s+)del Distrito', r'de la parte superior\1del Distrito'),
    (r'calendario\s+lunar', 'lunario'),
    (r'el\s+pasado\s+de\s+Laurence\s+y\s+aquello\s+que\s+no\s+logró\s+proteger\.', 'un juramento del pasado que Laurence no logró cumplir.'),
    (r'se\s+deteriora\s+en\s+las\s+tinieblas', 'se deterioran en las tinieblas'),
    (r'debajo\s+de\s+la\s+Gran\s+catedral', 'debajo de la Gran Catedral'),
    (r'para\s+reforzarlas\s+y\s+la\s+sangre\s+define\s+al\s+organismo\.', 'para reforzarlas, tal como la sangre define al organismo.'),
    (r'a\s+un\s+forastero\s+de\s+las\s+tierras\s+internas\.', 'a un forastero de tierras remotas.'),
    (r'Y\s+entonces,\s+el\s+clérigo\s+se\s+transformó\s+en\s+las\s+bestias\s+más\s+horribles\.', 'Y son los clérigos quienes se convierten en las bestias más horribles.'),
    (r'"Camina\s+con\s+cuidado\s+alrededor\s+de\s+la\s+gran\s+catedral\s+y\s+busca\s+una\s+antigua\s+iglesia\s+amortajada\.\.\.\s+El\s+don\s+de\s+la\s+divinidad\s+te\s+otorgará\s+fuerza\.\.\.”', '"Visita la antigua iglesia oculta a la derecha de la Gran Catedral... Es lo arcano; sin duda fortalecerá tu cacería..."'),
    (r'Después\s+de\s+todo,\s+la\s+noche\s+de\s+caza\s+es\s+larga\s+y\s+monótona\.', 'Solo la noche de cacería nunca cambia.'),
    (r'solo\s+duerme,\s+y\s+despierta\s+con\s+movimientos\s+perturbadores\.', 'solo duerme... nada más que eso.'),
    (r'de\s+la\s+víctimas', 'de las víctimas'),
    (r'fosas\s+sépticas\s+de\s+serpientes\s+e\s+insectos\s+dañinos', 'y nido de serpientes e insectos venenosos'),
    (r'Prueba\s+tu\s+uso\s+de\s+maldiciones:\s+busca\s+al\s+Bastardo\s+de\s+Loran\.', 'Si vas a desafiar la maldición, busca al Bastardo de Loran.'),
    (r'del\s+enfermo,\s+Loran\.', 'de la enferma Loran.'),
    (r'permitió\s+el\s+Coro\s+tener', 'permitió\nal Coro tener'),
    (r'malditas\s+en\s+medio\s+de\s+la\s+profanación\?', 'malditas que en medio de la profanación?'),
    (r'cubierto\s+con\s+ojos\s+en\s+el\s+interior', 'lleno de ojos en su interior'),
    (r'se\s+dejó\s+como\s+reliquia\.', 'dejó una reliquia.'),
    (r'Una\s+reliquia\s+viviente,\s+es', 'Una reliquia viviente es'),
    (r'el\s+rito\s+se\s+consume\s+con\s+la\s+misma\s+esencia\s+de\s+quien\s+la\s+empuña\.', 'el rito consume la esencia misma de quien la empuña.'),
    (r'cosas\s+aún\s+peor\.', 'cosas aún peores.'),
    (r'Armas\s+de\s+truco\s+forjadas\s+en\s+el\s+taller\s+de\s+la\s+Iglesia\s+de\s+Sanación\.\s+Yacen\s+ocultas\s+en\s+la\s+Gran\s+Catedral,\s+fueron\s+hechas\s+según\s+principios\s+de\s+una\s+escuela\s+rival\s+de\s+oficio\.', 'El taller de la Iglesia de Sanación, una de las dos escuelas de armas con truco, estuvo oculto en algún lugar del Distrito de la Catedral.'),
    (r'visiones febriles', 'placer'),
    (r'es\s+difícil\s+utilizar\s+y', 'es difícil de utilizar y'),
    (r'depende\s+más\s+de\s+matiz', 'depende más del matiz'),
    (r'Prototipos\s+de\s+armas\s+de\s+fuego\s+grandes\s+creados\s+por\s+los\s+herejes\s+del\s+taller,\s+los\s+Polvorines\.', 'Prototipo de arma de fuego grande creado hace tiempo por el taller de la Iglesia de Sanación.'),
    (r'balas\s+de\s+mercurio,\s+Tal\s+monstruosidad', 'balas de mercurio.\nTal monstruosidad'),
    (r'de\s+las\s+bestias\s+más\s+resistentes,\s+ya\s+que\s+puede', 'de las bestias más resistentes, y también puede'),
    (r'lo\s+que\s+implica\s+que\s+las\s+prácticas\s+de\s+los\s+viejos\s+cazadores\s+eran\s+horribles,\s+y\s+está\s+pintada\s+de\s+negro\s+y\s+rojo\s+sangre\.', 'por eso la caza de los viejos cazadores era atroz, y ellos acababan cubiertos de sangre negruzca.'),
    (r'portátil\s+y\s+altamente\s+personalizable', 'portátil, modificada a la fuerza,'),
    (r'sostenida\s+con\s+fuerza\s+y\s+equilibrio', 'empuñada con fuerza para golpear'),
    (r'Pantalones\s+de\s+Dores,\s+guardia\s+de\s+tumbas\s+de\s+los\s+Bosques\s+prohibidos\.\s+Cubiertas\s+en\s+la\s+sangre', 'Pantalones de Dores, guardia de tumbas de los Bosques prohibidos. Cubiertos de la sangre'),
    (r'Cubiertas\s+en\s+la\s+sangre', 'Cubiertas de la sangre'),
    (r'Pantalones\s+de\s+cazador\s+utilizado\s+por', 'Pantalones de cazador utilizados por'),
    (r'Armadura\s+de\s+plata\s+usado', 'Armadura de plata usada'),
    (r'Guanteletes\s+de\s+plata\s+usado\s+por', 'Guanteletes de plata usados por'),
    (r'Pantalones\s+de\s+plata\s+usado\s+por', 'Pantalones de plata usados por'),
    (r'dar\s+a\s+luz\s+a\s+un\s+Hijo\s+de\s+Sangre', 'tener en brazos al Hijo de Sangre'),
    (r'Similar\s+al\s+traje\s+de\s+cazador\s+creado\s+en\s+el\s+taller,\s+con\s+la\s+diferencia\s+de\s+que\s+estos\s+están\s+penetrados\s+por\s+un\s+hedor\s+acre\s+bestial\s+que\s+mortifica\s+a\s+Gascoigne\.', 'Similar al traje de cazador creado en el taller, pero impregnado del hedor que corroía a Gascoigne y acabó por convertirlo en una bestia horrible.'),
    (r'Los\s+ribetes\s+de\s+latón', 'Los remaches de latón'),
    (r'combate\s+mano\s+a\s+mano', 'combate cuerpo a cuerpo'),
    (r'en\s+el\s+sueño\s+de\s+un\s+cazador', 'en el sueño del cazador'),
    (r'de\s+repuesto\s+para\s+un\s+vestido', 'un repuesto para vestirla'),
    (r'al\s+despertar\s+en\s+la\s+pesadilla', 'al despertar de la pesadilla'),
    (r'Extremadamente\s+desgastada\s+e\s+insalubre', 'Extremadamente desgastado e insalubre'),
    (r'fina\s+confección,\s+Utilizado', 'fina confección, utilizado'),
    (r'Yharnam\.\s+Gastada\s+y\s+húmeda', 'Yharnam.\nGastada y húmeda'),
    (r'para\s+disecarlas', 'para diseccionarlas'),
    (r'Capucha\s+de\s+viejo\s+cazador\s+suficientemente\s+holgada\s+como\s+para\s+ocultar\s+la\s+mirada\s+penetrante\.', 'Gorra de viejo cazador, de ala ancha para ocultar la mirada penetrante.'),
    (r'Esta\s+era\s+su\s+capucha\s+de\s+cazadora', 'Esta era su gorra de cazadora'),
    (r'la\s+reina\s+de\s+los\s+no\s+muertos', 'la reina inmortal'),
    (r'que\s+no\s+tienen\s+interés\s+en\s+historias\s+de', 'a quienes les encanta toda historia de'),
    (r'Grande\s+olvidado', 'Grande abandonado'),
    (r'Grandes\s+olvidados', 'Grandes abandonados'),
    (r'herrero\s+rúnico\s+de\s+Byrgenwerth', 'escriba de Byrgenwerth'),
    (r'gemas\s+de\s+sangre\s+abisales\s+tienen\s+efectos\s+que\s+influyen', 'gemas de sangre radiales tienen efectos que influyen'),
    (r'horrible\s+e\s+inoportuno\s+instinto', 'horrible e indeseado\ninstinto'),
    (r'y\s+"Marca\s+de\s+bestia"\s+es', 'y "Marca de garra" es'),
    (r'hizo\s+que\s+su\s+sueño\s+de\s+evolución\s+se\s+volviera\s+realidad\.', 'les trajo un sueño de evolución.'),
    (r'representa\s+corrientes\s+extendidas', 'evoca el hundirse en lo profundo'),
    (r'es,\s+por\s+supuesto,\s+el\s+objetivo\s+de\s+la\s+comunión\.', 'es, por supuesto, la búsqueda de la comunión.'),
    (r'escorias\s+para\s+su\s+Reina\s+a\s+sangre\s+fría,\s+en\s+especial\s+cazadores\.', 'escorias para su Reina en la sangre fría, en especial la de los cazadores.'),
    (r'significa\s+"cazador",\s+y\s+fue', 'significa "Cacería", y\nfue'),
    (r'del\s+juramento\s+de\s+"cazadores"\s+tiene\s+un\s+problema\s+con\s+la\s+sangre\.', 'del juramento de "Cacería" está, por ello mismo, ebrio de sangre.'),
    (r'Quizás,\s+el\s+creador\s+de\s+la\s+muñeca\s+haya\s+deseado\s+tener\s+una\s+amiga,\s+aunque\s+en\s+vano\.', 'Quizás sea lo que su creador\ndeseó para la muñeca, aunque en vano.'),
    (r'es\s+un\s+compañero\s+fiel\s+que', 'es un aliento silencioso que'),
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
    (10, 4010): 'Llave del Distrito de la Catedral superior',
    (20, 4114): 'Insignia de espada, símbolo de cazadores de la Iglesia.',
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
    (30, 10010184): 'Disparar el cañón',
    (30, 10012000): 'Garabatos: Busca la sangre pálida para consumar la cacería.',
    (30, 10012001): 'En la noche de cacería se cerró el gran puente hacia el Distrito de la Catedral.\nLa Iglesia de Sanación piensa abandonarnos,\ncomo quemó y abandonó Viejo Yharnam aquella noche de luna.',
    (30, 10012004): 'La araña de Byrgenwerth oculta todos los rituales,\ny también a nuestro maestro invisible.\nEs terrible. Mi cabeza no deja de temblar.',
    (30, 10012005): 'Heredero del rito secreto de la sangre, señor de la donación de sangre.\nColoca la mano en la cubierta sagrada del altar,\ny graba el proverbio del maestro Laurence en tu carne.',
    (30, 10012007): 'El Maestro Willem tenía razón.\nLa evolución indigna es la ruina del hombre.',
    (30, 10012011): 'Cuando la luna roja se acerca, el límite del hombre se difumina\ny aparecen los venerados Grandes.\nY tomaremos en brazos al infante.',
    (30, 10012012): 'La araña oculta todos los rituales. No los reveles.\nLa verdad del Conocimiento no necesita que nadie la comprenda.',
    (30, 10012013): 'El ritual de la pesadilla está unido al infante.\nBusca al infante. Haz cesar ese llanto.',
    (30, 10012014): 'Se rompió el secreto del ritual.\nBusca al infante de la pesadilla.',
    (30, 14000230): 'Entregar la cinta roja',
    (30, 14000280): 'Recibir tratamiento de sangre',
    (31, 12000006): 'Cacería',
    (200, 19001): 'En posesión',
    (200, 31090): 'Pot. envenenamiento lento/rápido\nagregado al ATQ y nivel en que el\nATQ aumenta contra semejantes\ny bestias severamente transformadas.',
    (200, 39001): 'Cantidad que llevas de este elemento.',
    (200, 115104): 'Alemán',
    (200, 115110): 'Polaco',
    (200, 402401): 'Nada destacable',
    (200, 402402): 'Sobreviviente de aldea',
    (200, 402409): 'No debió nacer',
    (200, 424100): 'Rasgos',
    (200, 425640): 'Tamaño de orificios',
    (201, 421115): 'Físico musculoso\ncon torso marcado',
    (204, 251008): 'Este elemento no puede\nguardarse en el almacenamiento',
}
# Dialogue (file 1) that loses or changes what the Japanese says: ((entries), text).
LATIN_LINES = (
    ((400104,), 'Para cazar bestias... y, ante todo, por tu propia voluntad,'),
    ((400105,), 'sírvete de mí, por favor.'),
    ((400700, 400750), 'Con el tiempo, muchos cazadores han visitado esta pesadilla.'),
    ((400802,), 'Pero... ¿aman los dioses a sus creaciones?'),
    ((400807, 400857), '¿No es así como un creador hace a sus creaciones?'),
    ((400900,), 'Buen cazador... Siento en ti algo que añoro...'),
    ((400901,), 'Los cazadores heredan, en verdad, la antigua voluntad...'),
    ((400950,), 'Buena cazadora... Siento en ti algo que añoro...'),
    ((401001,), 'Yo... no tengo nada en mí, no lo entiendo, pero...'),
    ((401002,), 'siento calidez... Es la primera vez que siento algo así...'),
    ((401702,), 'Aun así, mi cuerpo seguirá a tu servicio...'),
    ((401806,), '...y sea, un día, un recuerdo entrañable...'),
    ((402203,), 'Qué extraño...\nSi nunca hubo en mí grillete alguno.'),
    ((402401,), 'Pese a estar atrapado en el sueño, conservó su fuerza\ny al final vio el amanecer.'),
    ((402451,), 'Pese a estar atrapada en el sueño, conservó su fuerza\ny al final vio el amanecer.'),
    ((500002,), 'Me llamo... Gehrman, soy el consejero de los cazadores.'),
    ((500004,), 'Simplemente sal a matar bestias. A la larga, servirá a tu propósito.'),
    ((500051,), 'Bienvenida al sueño del cazador. Este será tu hogar por un tiempo.'),
    ((500203,), 'Un Santo Cáliz abre la tumba de los dioses, y su sangre nutre a los cazadores.'),
    ((500204,), '...Participa de la sagrada comunión...'),
    ((501200,), 'La Iglesia de Sanación y los ministros que pertenecen a ella...'),
    ((501501,), '¿Prenderle fuego al taller...?'),
    ((501701,), 'Ahora, entrégate a mi golpe de gracia.'),
    ((501704, 501754), '...de esta espantosa pesadilla de cazadores...'),
    ((501901,), 'Ya veo, algo te ha devorado a ti también. ¿La cacería, la sangre o la pesadilla?'),
    ((501902,), 'Bueno, da lo mismo.'),
    ((501903,), 'Encargarse de los que acaban así también es deber de un consejero.'),
    ((501904,), 'Conoce la cacería de Gehrman.'),
    ((502300,), '¿Qué? ¿Quieres liberarme?'),
    ((502700,), 'Aun así, la cacería es necesaria.'),
    ((502701,), 'Para que todos sigamos fingiendo que somos humanos.'),
    ((502703,), 'Aguardo la consumación de la medicina de sangre.'),
    ((700104,), 'Aun así, masacraron a toda mi gente y soy prisionera de esta máscara de hierro.'),
    ((700301,), 'Eres, entonces, un hereje entre los cazadores...'),
    ((700351,), 'Eres, entonces, una hereje entre los cazadores...'),
    ((701100,), 'Pariente de sangre, último de mi linaje.'),
    ((701150,), 'Pariente de sangre, última de mi linaje.'),
    ((701701,), 'Por ahora estamos bien. Pero, si fueras mi consorte...'),
    ((701702,), '...verías un futuro atroz.'),
    ((701801,), 'Ah, lo comprendo bien...'),
    ((701802,), 'Me hace feliz. Pero eres muy valioso para mí.'),
    ((701852,), 'Me hace feliz. Pero eres muy valiosa para mí.'),
    ((702800, 702850), 'Qué descaro el tuyo.'),
    ((900001,), 'He comprendido bien tu caso.'),
    ((900004, 900202), 'Pero hiciste bien en venir, y tienes suerte.'),
    ((900005, 900203), 'Solo la medicina de sangre de Yharnam, esta sangre especial...'),
    ((900006,), 'puede curar la enfermedad que tanto los atormenta.'),
    ((900204,), 'puede curar la enfermedad que tanto te atormenta.'),
    ((909201, 909251), 'Tal como lo supuse.\nEstás en la pesadilla, ¿no es así?'),
    ((909202,), 'Un sueño oscuro y húmedo al que yo nunca llegué, ¿verdad?'),
    ((909203,), '¿No es maravilloso...?'),
    ((909304,), 'Que esta vez el lodo oscuro y gentil nos llegue a todos por igual...'),
    ((909305,), 'Que Ebrietas despierte...'),
    ((1000204,), '...Redondos o inocentes, da igual...'),
    ((1009002,), '...Nacemos de la sangre, con ella nos hacemos hombres y por ella dejamos de serlo.'),
    ((1100004,), 'Si quieres impedirlo, ¡intenta atraparnos!'),
    ((1100005,), '¡Si es que puedes, dentro de un sueño!'),
    ((1100103,), '¡Las pesadillas dan vueltas y nunca terminan!'),
    ((1100202, 1100401), '¿No oyes nuestras plegarias?'),
    ((1100203,), 'Como alguna vez hiciste con Rom, la frívola...'),
    ((1100206,), '¡Oh, lago hundido en el lodo, ya invisible!'),
    ((1100207,), '¡Oh, cosmos!'),
    ((1200102,), 'Si tan solo quedaran sobrevivientes en su sano juicio...'),
    ((1200303, 1205303), 'Como sea, me alegra que alguien se haya salvado.'),
    ((1200504,), 'Puede que ya no quede nadie en su sano juicio en esta ciudad.'),
    ((1200510,), 'De verdad, es gracias a ti. Gracias.'),
    ((1201101,), 'Pero no debí hacerlo, supongo...'),
    ((1201302,), 'está muerto... Lo asesinaron...'),
    ((1205312,), 'está muerta... La asesinaron...'),
    ((1400010, 1400102, 1400204, 1400403, 1400453), 'Cuento contigo, por favor...'),
    ((1400203,), 'Así se convertirán en mis preciados pacientes.'),
    ((1400302,), 'El tratamiento va bien, ya está muy tranquilo. Me alegra muchísimo...'),
    ((1400305, 1400355, 1401204), 'Sigue ayudándome, por favor...'),
    ((1400503,), 'Si entiendes el sentido de lo que acabas de ver, ¿podrías dar media vuelta?'),
    ((1400704,), 'Hecho a medida. Después de todo, ya eres de los nuestros.'),
    ((1400705,), '¿No es así?'),
    ((1401000,), 'Dios, siento náuseas... ¿Has sentido eso?'),
    ((1401005,), 'Soy... tan feliz...'),
    ((1401500,), 'Qué decepción de hombre...'),
    ((1401502,), 'Por mí, muérete donde quieras...'),
    ((1409500,), 'Qué decepción de mujer...'),
    ((1500003,), '¡Todos se burlan de los viejos!'),
    ((1500005,), '¡Aléjate de la puerta de mi casa!'),
    ((1500101,), 'Los que insisten tanto son pura maldad.'),
    ((1500102,), 'No es asunto mío. Así que vete de una vez.'),
    ((1500303,), 'Se ve que, además de las piernas, tiene flojo el cerebro.'),
    ((1500403,), 'Una mujer que no es joven no trae más que problemas.'),
    ((1500703,), 'Serás forastero, pero al menos sabes reconocer a un hombre sabio.'),
    ((1500753,), 'Serás forastera, pero al menos sabes reconocer a un hombre sabio.'),
    ((1501405,), 'Sabe mejor que nadie que está sucia y podrida, y que todos la desprecian.'),
    ((1501406,), 'Sí, por eso dan miedo los celos de una mujer. Qué espanto.'),
    ((1501407,), 'Maldita mujerzuela, la que debería irse es ella...'),
    ((1501604,), 'No sé si ya vivía aquí o qué, pero no es más que una cucaracha...'),
    ((1501605,), '...y actúa como si fuera el dueño del lugar.'),
    ((1501607,), 'O quizá nos atrajo a todos aquí para... Bien podría ser.'),
    ((1509105,), 'Como está escrito en el buen libro: "La sangre no enferma ni distingue clases".'),
    ((1601104,), 'Ya sé, podemos convidarle de esto que tanto te gusta.'),
    ((1602301, 1602351), 'Siempre fuiste muy capaz.'),
    ((1700003, 1700053), 'Ay, gracias a dios, eres bastante normal... ¿Fuiste tú quien acabó con esa bestia horrible?'),
    ((1700301,), 'Estando solo, siempre falta algo...'),
    ((1700503,), 'Y además... todos guardan distancia y nadie se acerca a nadie.'),
    ((1700504, 1701001), 'Muy propio de Yharnam, un lugar realmente bueno...'),
    ((1701701,), 'Si a un cazador lo matan, no puede quejarse...'),
    ((1701751,), 'Si a una cazadora la matan, no puede quejarse...'),
    ((1800004,), 'Cuánta energía, en un momento así. Vuelve cuando amanezca, cariño.'),
    ((1800605,), 'Pero... ¿te desagrada una mujer que vende su sangre?'),
    ((1800703, 1801400), 'Entonces, te lo agradeceré cuando amanezca...'),
    ((1800704, 1801401), 'Si es que eso no te desagrada...'),
    ((1800901, 1802901), 'Lo siento, cariño. Tan pronto no puedo.'),
    ((1801102,), 'Me alegra que me desees.'),
    ((1801201,), 'Pero vuelve. Te estaré esperando.'),
    ((1802004,), 'Si te acercas demasiado, te vas a manchar.'),
    ((1802100,), 'No trabajo durante las cacerías, y además... si te acercas demasiado, te vas a manchar.'),
    ((1802703,), 'Es natural que pienses así...'),
    ((1803501,), '¿Ya no queda ningún lugar seguro en la ciudad?'),
    ((1803502,), 'Aquí también ha llegado más gente.'),
    ((1804000,), 'Oh, ¿qué es esto...? ¿Esto es mi...?'),
    ((1900003, 1900053), 'Habrás pasado dificultades. La gente de este pueblo es toda... sombría.'),
    ((1900004,), 'Estoy postrado y ya ni siquiera puedo ponerme en pie...'),
    ((1900104,), 'Al este de Yharnam, cruzando el valle, está el pueblo de la Iglesia de Sanación, conocido como el Distrito de la Catedral.'),
    ((1900304,), 'Hay un área, cómo decirlo, poco recomendable al sur del gran puente.'),
    ((1900502,), 'Ya no debe de ser algo que un forastero pueda saber...'),
    ((1900708,), 'Fui muy afortunado. A salvo de la plaga de las bestias.'),
    ((1901000,), '¿Eh? ¿Qué es esto?'),
    ((1901003, 1901053), 'No era mi intención pedirlo, pero tu amabilidad me alegra mucho.'),
    ((1901400, 1901450), 'Así que ya no estás en tu sano juicio.'),
    ((1901401, 1901451), 'Una pena. Ya eres otro miserable de Yharnam...'),
    ((2000101, 2000300), 'Mi mamá usa un prendedor con una joya muy roja.'),
    ((2000201,), 'Bueno, gra... gracias, señor cazador, por hablar, al menos.'),
    ((2000251,), 'Bueno, gracias, señorita cazadora, por hablar, al menos.'),
    ((2000900,), 'Sí, entiendo...'),
    ((2202502,), 'Ahora mismo, yo te...'),
    ((2202701,), 'Ahora mismo te salvaré...'),
    ((2300102,), '¡Por eso debo darte caza!'),
    ((2300150,), '...Eres una hábil cazadora.'),
    ((2300502,), 'No hay nada más horrible que cazar cazadores.'),
    ((2300503, 2300553), 'Pero recuerda una cosa...'),
    ((2300701,), 'Eres un verdadero cazador. ¡Por eso debo darte caza!'),
    ((2300751,), 'Eres una verdadera cazadora. ¡Por eso debo darte caza!'),
    ((2300801,), '¡Ya veo, un hombre digno de cazar personas!'),
    ((2300802,), '¡Ya veo, una mujer digna de cazar personas!'),
    ((2300901,), 'Los de corazón débil no deberían ser cazadores...'),
    ((2300902, 2300952), '¡Te daré caza!'),
    ((2301001,), 'Ven cuantas veces quieras. Cada vez te grabaré el dolor de la muerte.'),
    ((2301101,), 'Date cuenta pronto. Ya has enloquecido...'),
    ((2301508, 2301558), '...¡no es más que tu propia obsesión!'),
    ((2400003,), 'Sigo las enseñanzas del maestro Logarius y cazo Sangrevil.'),
    ((2400603,), 'Y los líderes de la vieja iglesia residen en la parte superior del Distrito de la Catedral.'),
    ((2401001,), 'Pero no todo se cumplió, y se volvió mártir: un lastre para nuestra salvación.'),
    ((2401106,), 'Y limpiemos estas calles manchadas.'),
    ((2401301,), 'Limpiemos estas calles manchadas.'),
    ((2401401,), '¡Aplasté, aplasté y aplasté a esta mujer impura hasta hacerla pulpa rosa!'),
    ((2401402,), '¡Ahí tienes, ramera!'),
    ((2401800,), 'La envidia de un cazador es algo horrible.'),
    ((2500201,), 'Por mucho miedo que tengas...'),
    ((2500401,), 'Esa es mi presa...'),
    ((2500805,), 'Pero lo que hay más adelante es mi presa.'),
    ((2501003,), 'Últimamente recuerdo mucho el pasado...'),
    ((2501007,), 'Eso es cosa de cazadores. Pero no es una carga que debas llevar tú.'),
    ((2501301,), 'Todos los cazadores se embriagan con la caza...'),
    ((2501304,), 'Ese es mi trabajo...'),
    ((2501701,), 'No muestres una imagen tan vergonzosa, como una bestia.'),
    ((2501702,), 'Acepta el golpe de gracia sin resistirte.'),
    ((2502006,), '¡Así acabaré con la pesadilla!'),
    ((2600000,), 'Obtengan la sangre sagrada.'),
    ((2600001,), 'A quienes anhelen la bendición y recen con fervor'),
    ((2600002,), 'se les concederá la comunión.'),
    ((2600003,), 'Se les concederá la comunión...'),
    ((2600004,), 'La secreta sangre sagrada.'),
    ((2600005,), 'La sed de sangre es lo único que nos sacia y nos calma. Obtengan la sangre sagrada.'),
    ((2600006,), 'Pero tengan cuidado.'),
    ((2600008, 11000202, 11100102), 'Las bestias blasfemas susurran mieles y llaman desde las profundidades.'),
    ((2600009,), 'Por eso, tengan cuidado.'),
    ((2600011, 11000205, 11100105), 'Si pierden el miedo, nadie los llorará.'),
    ((2700200,), 'Entonces, será mejor que des media vuelta.'),
    ((2700303,), 'No hacen falta los nuevos. El que no sabe, que siga sin saber.'),
    ((2800001,), 'Sigue tan obstinado como siempre.'),
    ((2800102,), 'Pero, ¿por qué solo tú...?'),
    ((2800203,), '¿Por qué solo tú...?'),
    ((2900002,), '...Pero es una lástima...'),
    ((2900004, 2900100), 'Tarde o temprano morirás y te pudrirás, o te ahogarás en sangre.'),
    ((2900007,), 'Visita la antigua iglesia oculta a la derecha de la Gran Catedral.'),
    ((2900008,), '...Es lo arcano; sin duda fortalecerá tu cacería...'),
    ((2900101,), 'Por eso, visita la antigua iglesia oculta a la derecha de la Gran Catedral.'),
    ((2900102,), '...es lo arcano; sin duda fortalecerá tu cacería...'),
    ((2900202, 2900252), 'Ten piedad del pobre bastardo...'),
    ((2900301,), 'Contemplar lo arcano es la dicha del hombre.'),
    ((2900302,), 'Así que qué suerte la tuya. Agradécemelo.'),
    ((2900303,), 'Un ser tan vil como tú jamás podría obtener algo así.'),
    ((2900401,), '¿Qué, todavía titubeas?'),
    ((2900402,), 'Total, es inútil. Avanza sin miedo y entrégate al destino.'),
    ((2900501,), 'Mira, un atajo.'),
    ((2900502,), 'Tendré la amabilidad de ayudarte.'),
    ((2900602,), '¡Ya viene lo arcano que tanto deseas!'),
    ((2900901, 2900951, 2901001, 2901051), 'Yo te revelé un secreto, y tú contemplaste lo arcano y ganaste poder.'),
    ((2900903, 2900953), 'Y si acaso te quise como sacrificio, eso quedó en mi corazón.'),
    ((2901004,), '¡Ji, ji, ji! ¡Ji, ji, ji, ji, ji!'),
    ((2901200, 2901250, 2901300, 2901350), 'Ah, eres tú.'),
    ((2901202,), 'Sobre cierto dios bondadoso y cómo hace alarde de su amor.'),
    ((2901304,), 'Pásate pronto a este lado...'),
    ((2901401,), 'Era un pobre bastardo... y quizá por eso halló salvación.'),
    ((2902100,), 'Eh, qué cruel eres...'),
    ((2902101, 2902151), 'Qué cruel... ¿No éramos amigos...?'),
    ((3200105,), 'Al menos así... podré rezar por ella.'),
    ((6000002,), 'Ay, qué asco, qué inmundicia.'),
    ((6700701,), '¡Hacerme oír una voz tan funesta!'),
    ((6700702,), 'No me hagas algo tan cruel...'),
    ((6900900,), '¿Oyes el canto del cementerio?'),
    ((10000101, 10000151), '¿Los viste? La bestia que fue un héroe\ny los pobres pacientes de la Iglesia.'),
    ((10000102, 10000152), '...Y los mataste...'),
    ((10000103,), 'No te culpo. Eran presos de la pesadilla; quizá también fue una salvación.'),
    ((10000301,), 'Las pesadillas y los secretos que guardan\nno son más que eso.'),
    ((10001002, 10001102), 'Por eso hace falta una muerte aterradora.'),
    ((10001003, 10001103), 'Una que te haga olvidar tu necia curiosidad.'),
    ((10200302,), '¿Son ustedes, como alguna vez deseé,\nlas honorables espadas de la Iglesia?'),
    ((10300007,), 'Por eso hay que exterminarlos a todos.\nLos cazadores de la Liga te ayudarán.'),
    ((10300407,), 'Nadie lo comprenderá. Por eso mismo amo a mis aliados.'),
    ((10300408,), 'No lo olvides jamás.'),
    ((10300701, 10300751), '¡El mundo del hombre es sucio y maravilloso!\n¡Hay alimañas por todas partes!'),
    ((10300802,), 'Pero no te quiebras; tienes los ojos de un cazador.'),
    ((10300852,), 'Pero no te quiebras; tienes los ojos de una cazadora.'),
    ((10301000, 10301050), 'Vaya, qué interesante.\n¿Te vuelves contra la Liga?'),
    ((10400001,), 'Menos mal, yo estoy igual.'),
    ((10400005,), 'Por eso, hazme caso y regresa antes de quedar atrapado.'),
    ((10400053,), 'Los has visto antes.\nCazadores errantes sin propósito, que babean como bestias.'),
    ((10400055,), 'Por eso, hazme caso y regresa antes de quedar atrapada.'),
    ((10400102,), 'Entonces ya eres digna estirpe de Byrgenwerth.'),
    ((10400106, 10400201), 'Más aún cuando el secreto es vergonzoso...'),
    ((10400504, 10400603), 'El haz engañoso y cegador que guió\na ese héroe.'),
    ((10400505, 10400604), '...Yo no lo querría...'),
    ((10401101,), '¿Te desagrada matar a una mujer?'),
    ((10401102, 10401152), 'Cuántos rodeos...'),
    ((10401302,), '...Fue el semillero de la pesadilla del cazador...'),
    ((10401304,), '...Aunque seamos descendientes de pecadores...'),
    ((10401305,), '...¿no damos lástima nosotros, los cazadores?...'),
    ((10401306,), '...Damos demasiada lástima...'),
    ((10401701, 10401751), 'Mataste en busca de secretos,\n¿y aun así te crees buena persona?'),
    ((10401800, 10401850), '...Así que esto era todo. Qué decepción...'),
    ((10401900,), '...Tú eres igual... un pobre hipócrita manchado de sangre.'),
    ((10401950,), '...Tú eres igual... una pobre hipócrita manchada de sangre.'),
    ((10500100,), 'Mmm. Mentiroso. Las mentiras inútiles serán tu perdición.'),
    ((10500150,), 'Mmm. Mentirosa. Las mentiras inútiles serán tu perdición.'),
    ((10500402,), 'Una muerte sin fin espera a los tontos que se acercan a los secretos,'),
    ((10500603, 10500653), '¿Vas a matarme para torcer el castigo de tu propia necedad?'),
    ((10500702,), 'Eso solo sumaría otra necedad.'),
    ((10600003,), 'Ayúdame a oír ese sonido húmedo;\nhace tanto que no lo oigo...'),
    ((10601002,), 'Por fin lo oía, pero el sonido se desvanece...'),
    ((10601100, 10601150), '¿Hola? ¿Eres tú? ¿Verdad que eres tú?'),
    ((10601104,), 'Si calla, seguro que volveré a ser...\nla pequeña que fui entonces...'),
    ((10601305,), 'Toma este amuleto. La Señora María me lo dio, pero es lo único que puedo ofrecerte\nademás de mi propia sangre.'),
    ((10601306,), 'Por favor, no me abandones... aún puedo ser útil...'),
    ((10601704,), 'Mi cabeza es una cabeza que es solo cabeza.\nPor eso necesito mi primer baño.'),
    ((10601801,), 'El sonido húmedo susurra; necesito mi primer baño.'),
    ((10601902,), 'Ah, ¡ahh! Esa es la forma.'),
    ((10601903,), 'Mi guía, vi tu voz. Claramente torcida y húmeda.'),
    ((10601907,), 'Incluso yo... que era tan pequeña...'),
    ((10700002,), 'Que reciban su castigo...\nLa ira de la Madre Kos...'),
    ((10700100,), 'Que reciban su castigo...'),
    ((10700201,), 'Que al fin llegue el hedor de Kos,\nel amor de una madre...'),
    ((10700300,), 'Los que maldicen, los que maldicen.\nPor muchos que haya, nunca bastan.'),
    ((10700301, 12000009, 12000509), 'La maldición y el mar no tienen fondo,\ny por eso todo llega.'),
    ((10700302,), 'Vamos, las maldiciones.\nLlora con ellos.'),
    ((10700400,), 'Vamos, las maldiciones.'),
    ((10700504,), 'No hay tiempo y el mar está lejos.\nAun así, ¿llegó el hedor, el amor de una madre?'),
    ((10700601,), 'La maldición y el mar no tienen fondo,\ny por eso todo lo acogen.'),
    ((11000200, 11100100), '...Pero tengan cuidado.'),
    ((11000203, 11100103), 'Ah, por eso, tengan cuidado.'),
    ((11000500,), 'Ah, por fin, siento cómo se derrite mi cabeza...'),
    ((11100401,), 'Poco a poco, ¿me volveré un huevo?'),
    ((11100502,), 'Resuena, desde la profundidad de mi interior...'),
    ((12000003, 12000503), 'Duelen las escamas, el lamento de Kos.'),
    ((12000013, 12000513), 'Somos el llamado, la muerte de Kos.'),
)
LATIN_TEXTS.update(((1, entry), text) for entries, text in LATIN_LINES for entry in entries)

# Interface texts (menu.msgbnd.dcx): longer than their box, which cuts them, or saying something else.
LATIN_MENU = {
    (200, 112010): 'Ajustar hasta que el hombre se vea y la bestia no.',
    (200, 114001): 'Nombre de jugadores',
    (200, 114000): 'Región de búsqueda',
    (200, 113007): 'Vibración del control',
    (200, 10401): 'Aguante',  # Endurance: "Energía" is stamina's name
    (201, 269003): 'Buscar el repique de una Campana siniestra para ser adversario',
    (201, 302000): 'Seleccionar jugador del que separarse.',
    (201, 402407): 'Retoño de una familia respetable\ncon fe en su linaje.',
    (201, 402408): 'Sufriste terribles privaciones, pero\nahora confías en tu propósito.',
    (202, 150002): 'Cambiar en 10',
    (204, 110000): '¿Salir del juego y volver al menú de título?',
    (204, 251001): '¿Almacenar\n<?itemName?>?',
    (204, 251003): '¿Almacenar todo\n<?itemName?>?',
    (204, 251011): '¿Tomar\n<?itemName?>?',
    (204, 251013): '¿Tomar todo\n<?itemName?>?',
    (204, 401204): 'Error al comprobar el inicio de sesión.',
    (204, 402020): 'El nombre contiene lenguaje inapropiado\ny no se puede usar.\n\nEscribe otro nombre.',
    (204, 406020): 'Instalación del juego incompleta. \nNo se pueden cargar los datos guardados creados\n'
                   'con el juego instalado por completo.',
    (204, 406021): 'Instalación del juego incompleta. \nNo se pueden cargar los datos guardados.',
}
LATIN_TEXTS.update(LATIN_MENU)


def latin_text(text):
    for pattern, replacement in LATIN_FIXES:
        text = pattern.sub(replacement, text)
    return text


def fixed_texts(archive, fix):
    """A .msgbnd.dcx with its texts passed through fix(file id, entry, text); None if none changes."""
    bnd = unpack_dcx(archive)
    replace = {}
    for _, offset, length, file_id in bnd4_files(bnd):
        body = bnd[offset:offset + length]
        strings = read_fmg(body)
        fixed = {i: text and fix(file_id, i, text) for i, text in strings.items()}
        if fixed != strings:
            replace[file_id] = write_fmg(body, fixed)
    return pack_dcx(archive, rebuild_bnd4(bnd, replace)) if replace else None


def latin_texts(archive):
    """A spaar .msgbnd.dcx without its English leftovers and errors; None if it has none."""
    return fixed_texts(archive, lambda file_id, i, text: LATIN_TEXTS.get((file_id, i)) or latin_text(text))


def text_fixes():
    """{text folder: {(file, entry): text}} from text_fixes.json; {} without it."""
    try:
        data = json.loads(FIXES_FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return {folder: {tuple(map(int, key.split(':'))): text for text, keys in texts.items() for key in keys}
            for folder, texts in data.items()}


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
    fixes = text_fixes()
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
            elif language in fixes:
                texts = fixes[language]
                archive = fixed_texts(archive, lambda f, i, text: texts.get((f, i), text)) or archive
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
    for script in (here / 'bbsc_kit_texts.py', here / 'fromsoft_files.py', TEXTS_FILE, FIXES_FILE):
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
    p.add_argument('--bbsc', default='0', help='1: Seamless co-op is on (BBSC shows its own texts; only the corrected texts are made)')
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
