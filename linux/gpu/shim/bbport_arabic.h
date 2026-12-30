// SPDX-License-Identifier: GPL-2.0-or-later
// Arabic for Dear ImGui, which draws one glyph per character from left to right: the letters
// become their joined forms (Unicode's presentation forms, which DejaVu Sans has) and every line
// is laid out right to left, with its Latin words, numbers and printf fields left to right.
#pragma once

#include <algorithm>
#include <string>
#include <string_view>

namespace BbArabic {

inline bool IsArabic(char32_t c) {
    return (c >= 0x600 && c < 0x700) || (c >= 0xfe80 && c <= 0xfefc);
}

/// The isolated form of U+0621..U+064A (final, initial and medial follow it), and whether the
/// letter joins the next one.
struct Letter {
    char16_t isolated;
    bool joins_next;
};
inline Letter LetterOf(char32_t c) {
    static constexpr Letter table[] = {
        {0xfe80, false}, {0xfe81, false}, {0xfe83, false}, {0xfe85, false}, {0xfe87, false}, {0xfe89, true},
        {0xfe8d, false}, {0xfe8f, true},  {0xfe93, false}, {0xfe95, true},  {0xfe99, true},  {0xfe9d, true},
        {0xfea1, true},  {0xfea5, true},  {0xfea9, false}, {0xfeab, false}, {0xfead, false}, {0xfeaf, false},
        {0xfeb1, true},  {0xfeb5, true},  {0xfeb9, true},  {0xfebd, true},  {0xfec1, true},  {0xfec5, true},
        {0xfec9, true},  {0xfecd, true},  {0, false},      {0, false},      {0, false},      {0, false},
        {0, false},      {0, false},      {0xfed1, true},  {0xfed5, true},  {0xfed9, true},  {0xfedd, true},
        {0xfee1, true},  {0xfee5, true},  {0xfee9, true},  {0xfeed, false}, {0xfeef, false}, {0xfef1, true}};
    return c >= 0x621 && c <= 0x64a ? table[c - 0x621] : Letter{0, false};
}

inline std::u32string Shape(std::u32string text) {
    std::erase_if(text, [](char32_t c) { return c >= 0x64b && c <= 0x652; }); // vowel marks: no room
    std::u32string out;
    bool joined = false; // the letter before joins this one
    for (std::size_t i = 0; i < text.size(); ++i) {
        const Letter letter = LetterOf(text[i]);
        if (!letter.isolated) {
            out.push_back(text[i]);
            joined = false;
            continue;
        }
        const bool joins_before = joined && letter.isolated != 0xfe80; // the hamza joins nothing
        const char32_t next = i + 1 < text.size() ? text[i + 1] : 0;
        if (text[i] == 0x644 && (next == 0x622 || next == 0x623 || next == 0x625 || next == 0x627)) {
            const char32_t lam_alef = next == 0x622 ? 0xfef5 : next == 0x623 ? 0xfef7 : next == 0x625 ? 0xfef9 : 0xfefb;
            out.push_back(lam_alef + (joins_before ? 1 : 0));
            joined = false;
            ++i;
            continue;
        }
        const bool joins_next = letter.joins_next && LetterOf(next).isolated && next != 0x621;
        out.push_back(letter.isolated + (joins_before ? 1 : 0) + (joins_next ? 2 : 0));
        joined = joins_next;
    }
    return out;
}

/// One line from its reading order to the order it is drawn in.
inline std::u32string Reorder(const std::u32string& line) {
    const auto word = [](char32_t c) {
        return (c >= '0' && c <= '9') || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || c == '%' || c == '_';
    };
    std::u32string out;
    for (std::size_t end = line.size(); end > 0;) {
        // What follows is drawn first. A run of Latin text keeps its order.
        std::size_t last = end - 1;
        if (line[last] == ')') { // "Native AA (DLAA)": the bracket belongs to the run it opened in
            const std::size_t open = line.rfind(U'(', last);
            if (open != std::u32string::npos && open > 1 && last > open + 1 && word(line[last - 1]) && word(line[open - 2]) &&
                std::none_of(line.begin() + open, line.begin() + last, IsArabic)) {
                --last;
            }
        }
        if (word(line[last])) {
            std::size_t begin = last, scan = last;
            while (scan > 0 && !IsArabic(line[scan - 1])) {
                if (word(line[--scan])) {
                    begin = scan;
                }
            }
            if (begin > 0 && line[begin - 1] == '-' && (begin == 1 || !word(line[begin - 2]))) {
                --begin; // a sign
            }
            out.append(line, begin, end - begin);
            end = begin;
            continue;
        }
        const char32_t c = line[--end];
        out.push_back(c == '(' ? U')' : c == ')' ? U'(' : c);
    }
    return out;
}

/// The text ready to be drawn. Lines are broken here (a line broken by ImGui would start with the
/// end of the sentence); an ImGui id ("###id") stays at the end.
inline std::string Visual(std::string_view utf8, std::size_t columns = 52) {
    const std::size_t id = std::min(utf8.find("##"), utf8.size());
    std::u32string text;
    for (std::size_t i = 0; i < id;) {
        const unsigned char c = utf8[i++];
        const int more = c >= 0xf0 ? 3 : c >= 0xe0 ? 2 : c >= 0xc0 ? 1 : 0;
        char32_t code = more ? c & (0x3f >> more) : c;
        for (int k = 0; k < more && i < id; ++k) {
            code = code << 6 | (utf8[i++] & 0x3f);
        }
        text.push_back(code);
    }
    if (std::none_of(text.begin(), text.end(), IsArabic)) {
        return std::string(utf8);
    }
    text = Shape(std::move(text));
    // Spaces at the start part it from the text it is added to.
    std::u32string drawn(std::min(text.find_first_not_of(U' '), text.size()), U' ');
    text.erase(0, drawn.size());
    while (text.size() > columns + 8) {
        std::size_t cut = text.rfind(U' ', columns);
        if (cut == std::u32string::npos || cut == 0) {
            break;
        }
        drawn += Reorder(text.substr(0, cut)) + U'\n';
        text.erase(0, cut + 1);
    }
    drawn += Reorder(text);
    std::string out;
    for (const char32_t c : drawn) {
        if (c < 0x80) {
            out.push_back(char(c));
        } else if (c < 0x800) {
            out += {char(0xc0 | c >> 6), char(0x80 | (c & 0x3f))};
        } else {
            out += {char(0xe0 | c >> 12), char(0x80 | (c >> 6 & 0x3f)), char(0x80 | (c & 0x3f))};
        }
    }
    return out.append(utf8.substr(id));
}

} // namespace BbArabic
