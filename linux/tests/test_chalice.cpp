// SPDX-FileCopyrightText: Copyright 2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later
#include "bbnet20/bbsc/core/bbsc_chalice.h"

#include <cassert>

using namespace Core::Bloodborne::Chalice;

int main() {
    // Bytes read from the running game: altars 1, 3 and 5 current.
    assert(PickedAltar(0x04, 0x10) == 1);
    assert(PickedAltar(0x01, 0x10) == 3);
    assert(PickedAltar(0x00, 0x50) == 5);
    assert(PickedAltar(0x08, 0x00) == 0 && PickedAltar(0x00, 0x20) == 6);
    assert(!PickedAltar(0x00, 0x1F) && !PickedAltar(0x0C, 0x00)); // none, two

    assert(AltarKey(12'900, 0) == 14'000 && AltarKey(RecordViewKey + 5, 6) == 94'605);
    assert(IsViewKey(12'900) && IsViewKey(52'909) && IsViewKey(92'905));
    assert(!IsViewKey(12'899) && !IsViewKey(12'910) && !IsViewKey(22'900) && !IsViewKey(94'000));
    assert(IsAltarItemKey(54'000) && IsAltarItemKey(54'609));
    assert(!IsAltarItemKey(54'010) && !IsAltarItemKey(54'700) && !IsAltarItemKey(14'000));

    using Record = std::array<std::uint8_t, 8>;
    assert(NamesDungeon(Record{0x1D, 0x35, 0x00, 0x25}) && NamesDungeon(Record{0x1D, 0x0A, 0x00, 0x00}));
    assert(!NamesDungeon(Record{0xFF, 0xFF, 0xFF, 0xFF})); // no ritual
    assert(!NamesDungeon(Record{0x1D, 0x35, 0x00, 100}) && !NamesDungeon(Record{0x1D, 0x33, 0x00, 0x00}));
    assert(!NamesDungeon(std::array<std::uint8_t, 4>{0x1D, 0x35, 0x00, 0x25})); // cut short
}
