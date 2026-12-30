#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright 2026 bbport contributors
# SPDX-License-Identifier: GPL-2.0-or-later
# Starts the Bloodborne launcher (Qt). With Python, PySide6, and the PyGObject, GTK 4 and libadwaita its
# port module loads, it runs directly; otherwise through nix-shell (launcher/shell.nix).
here=$(cd -- "$(dirname -- "$0")" && pwd)
cmd=(python3 "$here/bbport_launcher.py" "$@")
if python3 -c 'import gi; gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1"); import PySide6.QtWidgets' 2>/dev/null; then
    exec "${cmd[@]}"
fi
printf -v quoted '%q ' "${cmd[@]}"
exec nix-shell "$here/shell.nix" --run "$quoted"
