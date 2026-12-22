// SPDX-FileCopyrightText: Copyright 2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later
//
// The Chalice Dungeon of a ritual altar as the game keeps it in its event flags. Which flags hold it,
// the record's first bytes and the map folders are Yharnam Together's findings
// (github.com/Amanises-Yharnam-Together/BBSC-Yharnam-Together, bloodborne_altar.h, GPL-2.0-or-later).
//
// Altar k (0-6) keeps its dungeon's record in flags 94k00000-94k05999: 750 bytes, six flag groups.
// The record starts 1D, key (depth * 10 + area), variant, layout, and names the map
// m29_<key>_<variant>_00. The dungeon's state (doors, lamps, bosses, items) is in 14k0xxxx, 54k0xxxx and
// 74k0xxxx. Flags 1290xxxx, 5290xxxx, 7290xxxx and 9290xxxx are the game's view of the current altar's,
// the one flags 9020-9026 name.
#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <span>

namespace Core::Bloodborne::Chalice {

inline constexpr std::uint32_t Area = 29;
inline constexpr std::int32_t AltarCount = 7;
inline constexpr std::size_t RecordGroups = 6; // groups of 125 bytes: the 750-byte record
inline constexpr std::uint32_t RecordViewKey = 92900;
inline constexpr std::uint32_t PickGroupKey = 9;

// Whether flag group `key` (flag / 1000) is part of the current altar's view.
constexpr bool IsViewKey(std::uint32_t key) {
    const std::uint32_t kind = key / 10'000;
    return (kind == 1 || kind == 5 || kind == 7 || kind == 9) && key % 10'000 >= 2900 &&
           key % 10'000 < 2910;
}
// The altar's own group behind a view group (12900 -> 14k00).
constexpr std::uint32_t AltarKey(std::uint32_t view_key, std::int32_t altar) {
    return view_key + (11 + static_cast<std::uint32_t>(altar)) * 100;
}
// Whether `key` is one of an altar's item pickup groups (54k00-54k09).
constexpr bool IsAltarItemKey(std::uint32_t key) {
    return key >= 54'000 && key < 54'000 + AltarCount * 100 && key % 100 < 10;
}

struct MapFolder {
    std::uint8_t key;
    std::uint8_t variant;
    std::uint8_t last_layout;
};
inline constexpr std::array<MapFolder, 33> MapFolders{{
    {10, 0, 99},  {10, 90, 1}, {20, 0, 99},  {20, 90, 1},  {21, 0, 99},  {21, 90, 0},  {30, 0, 99},
    {30, 20, 99}, {30, 90, 1}, {31, 0, 99},  {31, 20, 99}, {31, 90, 0},  {40, 10, 99}, {40, 11, 99},
    {40, 90, 1},  {42, 0, 99}, {42, 1, 99},  {42, 90, 1},  {50, 0, 99},  {50, 1, 99},  {50, 20, 99},
    {50, 21, 99}, {50, 90, 1}, {52, 0, 99},  {52, 1, 99},  {52, 20, 99}, {52, 21, 99}, {52, 90, 1},
    {53, 0, 99},  {53, 1, 99}, {53, 20, 99}, {53, 21, 99}, {53, 90, 1},
}};

// Whether a record names a dungeon of the game's files: loading any other crashes the game.
inline bool NamesDungeon(std::span<const std::uint8_t> record) {
    return record.size() >= 8 && record[0] == Area &&
           std::ranges::any_of(MapFolders, [&](const MapFolder& folder) {
               return folder.key == record[1] && folder.variant == record[2] &&
                      record[3] <= folder.last_layout;
           });
}

// The altar flags 9020-9026 name, when exactly one is on. Group 9 holds them, bits from the top of each
// byte: 9020-9023 in byte 2, the rest in byte 3.
constexpr std::optional<std::int32_t> PickedAltar(std::uint8_t byte2, std::uint8_t byte3) {
    const std::uint32_t bits = static_cast<std::uint32_t>(byte2 & 0x0F) << 3 | byte3 >> 5;
    for (std::int32_t altar = 0; altar < AltarCount; ++altar) {
        if (bits == 1u << (AltarCount - 1 - altar)) {
            return altar;
        }
    }
    return std::nullopt;
}

} // namespace Core::Bloodborne::Chalice
