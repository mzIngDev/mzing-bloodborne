# SPDX-License-Identifier: GPL-2.0-or-later
"""The shared launcher's texts: written in English, looked up per language (the key is the English
text) in one table per language, the same in both ports. Missing ones: the port's own tables, else English.

MZING_I18N_MISSING=<file>: the texts shown without a translation are appended there (to find them)."""
import os

LANG = 'en'
_port_table = None
_missing = set()


def setup(backend):
    """The launcher's language: its setting (ui_language), else the system's, as the port finds it."""
    global LANG, _port_table
    chosen = str(backend.app.get('ui_language') or '')
    if not chosen:
        if backend.platform == 'linux':
            import bbport_i18n
            chosen = bbport_i18n.system_language()
        else:
            chosen = backend.port.windows_language()
    LANG = chosen.split('_')[0].lower() or 'en'
    if backend.platform == 'linux':
        import bbport_i18n
        if LANG in TABLES:  # the port has no table for ar, ja, ko, pl and tr: its messages come from this one
            bbport_i18n.TRANSLATIONS.setdefault(chosen, {
                russian: TABLES[LANG][english] for russian, english in bbport_i18n.EN.items()
                if english in TABLES[LANG]})
        bbport_i18n.set_language(chosen)  # the port's own texts (monitor and GPU names) in the same one
        _port_table = linux_table(chosen) if LANG != 'en' else None
    if backend.platform == 'windows':
        backend.port.LANG = LANG  # the port's own texts (the hardware check, the settings for this PC) in the same one
    if backend.platform == 'windows' and LANG != 'en':
        try:
            import bbport_lang
            _port_table = bbport_lang.table(LANG)
        except (ImportError, ValueError):
            _port_table = None


def linux_table(chosen):
    """The Linux port's launcher texts (bbport_i18n: Russian keys, an English table, one per
    language) as English -> `chosen`; None without that language."""
    import bbport_i18n
    russian_english = bbport_i18n.EN
    if chosen.split('_')[0].lower() == 'ru':
        return {english: russian for russian, english in russian_english.items()}
    tables = bbport_i18n.TRANSLATIONS
    table = tables.get(chosen) or next((t for code, t in tables.items()
                                        if code.split('_')[0] == chosen.split('_')[0].lower()), None)
    if not table:
        return None
    return {english: table[russian] for russian, english in russian_english.items() if russian in table}


def tr(text):
    if not text or LANG == 'en':
        return text
    found = TABLES.get(LANG, {}).get(text) or (_port_table or {}).get(text)
    if found:
        # Arabic that starts with a Latin name or a number still reads from the right (RIGHT-TO-LEFT MARK).
        return '\u200f' + found if LANG == 'ar' else found
    log = os.environ.get('MZING_I18N_MISSING')
    if log and text not in _missing:
        _missing.add(text)
        with open(log, 'a', encoding='utf-8') as out:
            out.write(repr(text) + '\n')
    return text


from .i18n_ar import AR  # noqa: E402
from .i18n_de import DE  # noqa: E402
from .i18n_es import ES  # noqa: E402
from .i18n_fr import FR  # noqa: E402
from .i18n_it import IT  # noqa: E402
from .i18n_ja import JA  # noqa: E402
from .i18n_ko import KO  # noqa: E402
from .i18n_pl import PL  # noqa: E402
from .i18n_pt import PT  # noqa: E402
from .i18n_ru import RU  # noqa: E402
from .i18n_tr import TR  # noqa: E402
from .i18n_zh import ZH  # noqa: E402

TABLES = {'ar': AR, 'de': DE, 'es': ES, 'fr': FR, 'it': IT, 'ja': JA, 'ko': KO, 'pl': PL, 'pt': PT, 'ru': RU,
          'tr': TR, 'zh': ZH}
