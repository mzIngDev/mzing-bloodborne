// SPDX-License-Identifier: GPL-2.0-or-later
// bbport: the port's own FSR 3.1 frame generation passes ("FSR 3.1 improved", as on Linux).
#pragma once

namespace FfxShaders {
/// Before the FFX portable frame generation context is made: its pipelines take the port's passes.
void Install();
} // namespace FfxShaders
