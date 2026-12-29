# SPDX-FileCopyrightText: Copyright 2026 bbport contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""Availability of the FSR 4.1.1 model required by a selected output/preset."""
from pathlib import Path
from bbport_i18n import tr


def fsr412_problem(directory: Path) -> str | None:
    """None when one of FSR 4.1.2's models (INT8 RDNA2, INT8 Lite) is built."""
    built = [directory / model / "t1080_m0" / "initializer.bin" for model in ("navi2", "lite")]
    if any(path.is_file() for path in built):
        return None
    return tr("Нет или повреждён файл {}").format("navi2/t1080_m0/initializer.bin")


def fsr411_problem(directory: Path, output: str, preset: int) -> str | None:
    w, h = map(int, output.split("x"))
    model = ("t2160" if w > 1920 or h > 1080 else "t1080") + ("_m1" if preset == 4 else "_m0")
    passes = ["spd", "prepass", "pass0_post"]
    for i in range(1, 13):
        passes.extend([f"pass{i}", f"pass{i}_post"])
    passes.extend(["postpass", "rcas"])
    for name in passes:
        path = directory / model / (name + ".spv")
        if not path.is_file() or path.stat().st_size < 20 or path.stat().st_size % 4:
            return tr("Нет или повреждён файл {}").format(f"{model}/{name}.spv")
    path = directory / model / "initializer.bin"
    if not path.is_file() or path.stat().st_size != 131072:
        return tr("Нет или повреждён файл {}").format(f"{model}/initializer.bin")
    return None
