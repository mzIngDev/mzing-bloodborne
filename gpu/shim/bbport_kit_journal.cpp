// SPDX-FileCopyrightText: Copyright 2026 bbport contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// bbport-pc: the journal BBSC keeps of what its hunter's kit takes out of a character (the online module's
// bloodborne_re.cpp, TickBbscDuelBellGive), one file per character save:
// <user>/bbsc/kit-journal/<user id>-<slot>.txt. From the Linux port's games/bloodborne_kit_restore.cpp, whose
// restore (the vanilla bells back when BBSC is off) reads it; the restore itself is not ported yet.

#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <mutex>
#include <string>
#include <system_error>

extern "C" const char* runtime_file_user_dir(void);
extern "C" int runtime_savedata_active_slot(char* dir, size_t size);

namespace {

std::mutex journal_mutex;

/// The character save the game uses, and its journal; false before the game opened one.
bool ActiveSave(std::filesystem::path* save_dir, std::filesystem::path* journal) {
    char dir[1024];
    const int slot = runtime_savedata_active_slot(dir, sizeof(dir));
    if (slot < 0 || !dir[0]) {
        return false;
    }
    // <user>/savedata/<user id>/CUSA00207/SPRJ0005: the user id names the journal with the slot.
    const std::filesystem::path folder{dir};
    std::string user = folder.parent_path().parent_path().filename().string();
    if (user.empty()) {
        user = "save";
    }
    if (save_dir) {
        *save_dir = folder;
    }
    if (journal) {
        *journal = std::filesystem::path{runtime_file_user_dir()} / "bbsc" / "kit-journal" /
                   (user + "-" + std::to_string(slot) + ".txt");
    }
    return true;
}

bool AppendJournal(const std::string& line) {
    std::filesystem::path save_dir, journal;
    if (!ActiveSave(&save_dir, &journal)) {
        std::printf("BBSC kit journal: no character save open yet - not recorded: %s\n", line.c_str());
        return false;
    }
    std::scoped_lock lock{journal_mutex};
    std::error_code ec;
    std::filesystem::create_directories(journal.parent_path(), ec);
    const bool fresh = !std::filesystem::exists(journal, ec);
    std::ofstream out{journal, std::ios::app};
    if (fresh) {
        out << "# What BBSC took out of the character in " << save_dir.string()
            << " (bbport: given back when BBSC is off)\n";
    }
    out << line << '\n';
    out.flush();
    if (!out) {
        std::printf("BBSC kit journal: could not write %s\n", journal.string().c_str());
        return false;
    }
    return true;
}

} // namespace

extern "C" void bbport_kit_journal_reset(void) {
    std::filesystem::path journal;
    if (!ActiveSave(nullptr, &journal)) {
        return;
    }
    std::error_code ec;
    if (std::filesystem::remove(journal, ec)) {
        std::printf("BBSC kit journal: a new kit - the old journal %s is dropped\n", journal.string().c_str());
    }
}

extern "C" void bbport_kit_journal_item(std::uint32_t goods, std::int32_t count, int storage) {
    AppendJournal("item " + std::to_string(goods) + ' ' + std::to_string(count) + ' ' +
                  (storage ? "storage" : "carried"));
}

extern "C" void bbport_kit_journal_flag(std::uint32_t flag) {
    AppendJournal("flag " + std::to_string(flag));
}
