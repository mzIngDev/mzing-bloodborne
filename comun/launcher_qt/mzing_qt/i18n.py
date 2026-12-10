# SPDX-License-Identifier: GPL-2.0-or-later
"""The shared launcher's texts: written in English, looked up per language (the key is the English
text). Missing ones: on Windows the port's own tables (bbport_lang, 13 languages), else English.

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
    if backend.platform == 'windows' and LANG != 'en':
        try:
            import bbport_lang
            _port_table = bbport_lang.table(LANG)
        except (ImportError, ValueError):
            _port_table = None


def tr(text):
    if not text or LANG == 'en':
        return text
    found = TABLES.get(LANG, {}).get(text) or (_port_table or {}).get(text)
    if found:
        return found
    log = os.environ.get('MZING_I18N_MISSING')
    if log and text not in _missing:
        _missing.add(text)
        with open(log, 'a', encoding='utf-8') as out:
            out.write(repr(text) + '\n')
    return text


from .i18n_es import ES  # noqa: E402

TABLES = {'es': ES}
