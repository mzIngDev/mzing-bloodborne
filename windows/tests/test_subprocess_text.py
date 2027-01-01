#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Every program's answer read as text survives letters the PC's code page lacks: without errors= or encoding=,
Python gives None for that answer, and the launcher never learned the graphics card (a folder like "Игра Łódź")."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = [ROOT / 'windows' / 'run.py', *(ROOT / 'windows' / 'launcher').glob('*.py'),
         *(ROOT / 'windows' / 'scripts').rglob('*.py'), *(ROOT / 'comun' / 'launcher_qt' / 'mzing_qt').glob('*.py')]
bad = [f'{path.relative_to(ROOT)}:{node.lineno}' for path in FILES
       for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))) if isinstance(node, ast.Call)
       for names in [{keyword.arg for keyword in node.keywords}]
       if 'text' in names and ast.unparse(node.func).startswith('subprocess.') and not names & {'errors', 'encoding'}]
assert not bad, bad
print('OK')
