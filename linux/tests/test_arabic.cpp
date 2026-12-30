// SPDX-License-Identifier: GPL-2.0-or-later
// bbport_arabic.h: joined letters, right to left, Latin words and printf fields left to right.
#include "gpu/shim/bbport_menu_i18n.h"

#include <cassert>
#include <cstdio>

int main() {
    using BbArabic::Visual;
    assert(Visual("Native AA (DLAA)") == "Native AA (DLAA)");
    assert(Visual("إغلاق") == "\uFED5\uFEFC\uFECF\uFE87"); // lam-alef is one glyph
    assert(Visual("نموذج FSR 4") == "FSR 4 \uFE9D\uFEAB\uFEEE\uFEE4\uFEE7");
    assert(Visual("أقل (1)") == "(1) \uFEDE\uFED7\uFE83");
    assert(Visual("الأعلى (-2)").starts_with("(-2) "));
    assert(Visual("ب FSR (AA)").starts_with("FSR (AA) "));
    assert(Visual("ب (x%.1f, %dx%d)").starts_with("(x%.1f, %dx%d) "));
    assert(Visual("ب###id") == "\uFE8F###id");
    assert(Visual("  ب %u MB") == "  %u MB \uFE8F");
    // Broken into lines in reading order: the first line has the first word.
    std::string text = "اب";
    for (int i = 0; i < 30; ++i) text += " كلمة";
    const std::string lines = Visual(text);
    assert(lines.substr(0, lines.find('\n')).ends_with("\uFE8F\uFE8D"));
    // The menu's own way in.
    using L = BbSettings::MenuLanguage;
    assert(BbSettings::MenuTranslation(L::Arabic, "Close") == Visual("إغلاق"));
    assert(std::string(BbSettings::MenuTranslation(L::Korean, "Close")) == "닫기");
    std::puts("ARABIC_PASS");
}
