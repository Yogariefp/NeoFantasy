"""Checks on a finished image. They need the official file at stock/DP3_V137.img."""
import struct
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import artwork  # noqa: E402
import build  # noqa: E402
import font  # noqa: E402
import home  # noqa: E402
import lists  # noqa: E402
import lock  # noqa: E402
import now  # noqa: E402
import settings  # noqa: E402
from dapimage import HEADER, DapImage, crc32, to_rgb  # noqa: E402
from names import LANGUAGES  # noqa: E402

STOCK = ROOT / "stock" / "DP3_V137.img"


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stock = DapImage.open_stock(STOCK)
        cls.data = build.build(STOCK)
        cls.image = DapImage(cls.data)
        cls.painted = {*build.SHARED_PARTS, *build.DARK_PARTS,
                       *build.WALLPAPERS, *build.PICKER, *build.CHARGING, *build.CLOCK,
                       *build.CLOCK_ACCENT, build.BOOT, build.FAREWELL} - set(build.BATTERIES) | {
                           build.LOW_BATTERY}

    def test_checksum_matches_the_official_file(self):
        self.assertEqual(crc32(self.stock.data[:-4]), self.stock.word(len(self.stock.data) - 4))

    def test_image_meets_the_rules_of_the_official_updater(self):
        self.assertEqual(self.data[0x1F8:0x200], b"RKnanoFW")
        copy = struct.unpack_from("<I", self.data, 0x1F4)[0]
        self.assertEqual(self.data[:HEADER], self.data[copy:copy + HEADER])
        self.assertEqual(len(self.data), len(self.stock.data))

    def test_only_the_intended_bytes_change(self):
        allowed = np.zeros(len(self.data), bool)
        allowed[0:4] = allowed[-4:] = True
        allowed[self.image.copy_offset:self.image.copy_offset + 4] = True
        for offset in build.ACCENT_CODE:
            allowed[offset:offset + 4] = True
        first = self.stock.word(font.FONT_POINTER)
        for code in (*font.REPLACED, *font.COPIED):
            allowed[first + 33 * code:first + 33 * code + 33] = True
        for code in range(0x10000):
            if self.stock.data[first + 33 * code + 32] == font.SMOOTH:
                allowed[first + 33 * code + 32] = True
        offset, start, _ = self.stock.module(0)
        for place, end in font.PLACES:
            allowed[offset + place - start:offset + end - start] = True
        data, address = struct.unpack_from("<II", self.data, 0x208 + 32 * home.HOME_MODULE + 12)
        pointer = data - self.image.word(0x200) + 0x200 + home.CLOSE_POINTER - address
        allowed[pointer:pointer + 4] = True
        books = self.stock.module_data(home.HOME_MODULE, home.MENU + 8 * home.BOOKS)
        allowed[books:books + 8] = True
        text = self.image.text_offset
        for language, names in LANGUAGES.items():
            block = text + self.image.word(text + 2 + 4 * language)
            for entry in names:
                end = block + (entry + 1) * build.SLOT_BYTES
                allowed[end - build.SLOT_BYTES + build.SLOT_TEXT:end] = True
        for module, address, _, new in build.DARK_ONLY + build.LIBRARY_TITLES + font.SAME_WIDTH + font.LETTER_KIND + now.ONE_ROW:
            offset, start, _ = self.stock.module(module)
            first = offset + address - start
            allowed[first:first + len(new) // 2] = True
        for module in (home.HOME_MODULE, *lists.LISTS, settings.SETTINGS_MODULE,
                       settings.BLUETOOTH_MODULE):
            allowed[0x208 + 32 * module:0x208 + 32 * module + 12] = True
        first = self.stock.module_data(settings.SETTINGS_MODULE, settings.PAGE_POINTER)
        allowed[first:first + 4] = True
        offset, start, _ = self.stock.module(now.NOW_MODULE)
        for first, end in now.PLACES:
            allowed[offset + first - start:offset + end - start] = True
        for index in (home.COVER, *range(lock.RING_PART, lock.SEAL + 1)):
            entry = self.image.picture_offset + 32 + 16 * index
            allowed[entry:entry + 16] = True
        offset, start, _ = self.stock.module(0)
        for first, end in ((lock.PAINT, lock.SHARED_WORDS[0]), (lock.SHARED_WORDS[1], lock.PAINT_END),
                           (lock.OFFICIAL_UNLOCK[0], lock.OFFICIAL_UNLOCK[0] + 2)):
            allowed[offset + first - start:offset + end - start] = True
        allowed[slice(*self.stock.free_space())] = True
        for index in self.painted:
            picture = self.image.pictures[index]
            allowed[picture.offset:picture.offset + picture.size] = True
        changed = np.frombuffer(self.data, np.uint8) != np.frombuffer(self.stock.data, np.uint8)
        self.assertEqual(np.flatnonzero(changed & ~allowed).tolist(), [])

    def test_transparent_areas_stay_the_same(self):
        for index in self.painted - {*build.CLOCK, *build.CLOCK_ACCENT, build.MESSAGE,
                                     build.QUESTION, build.LOW_BATTERY}:
            before, after = self.stock.pixels(index), self.image.pixels(index)
            self.assertTrue(np.array_equal(before == build.KEY, after == build.KEY), index)

    def test_clock_digits_keep_a_transparent_background(self):
        for index in (*build.CLOCK, *build.CLOCK_ACCENT):
            pixels = self.image.pixels(index)
            self.assertEqual(int(pixels[0, 0]), build.KEY, index)
            self.assertTrue((pixels != build.KEY).any(), index)

    def test_accent_instruction_encodes_the_colour(self):
        self.assertEqual(build.movw(0, 0xF220).hex(), "4ff22020")
        color = build.accent()
        self.assertNotEqual(color, build.KEY)
        first, second = struct.unpack("<HH", build.movw(0, color))
        value = ((first & 15) << 12 | (first >> 10 & 1) << 11 | (second >> 12 & 7) << 8
                 | second & 255)
        self.assertEqual((value, second >> 8 & 15), (color, 0))

    def test_letters_are_stored_with_their_shades(self):
        first, letters = self.image.word(font.FONT_POINTER), font.draw_letters()
        self.assertTrue(set(range(0x21, 0x7F)) <= set(letters))
        for code, shades in letters.items():
            glyph = self.data[first + 33 * code:first + 33 * code + 33]
            stored = [[glyph[2 * row + column // 4] >> 6 - 2 * (column % 4) & 3
                       for column in range(8)] for row in range(16)]
            self.assertEqual(stored, shades.tolist(), hex(code))
            self.assertEqual(glyph[32], font.SMOOTH)
        marked = {code for code in range(0x10000) if self.data[first + 33 * code + 32] == font.SMOOTH}
        self.assertEqual(marked, set(letters))  # no official letter is taken for one of ours

    def test_every_japanese_character_can_be_shown(self):
        first = self.image.word(font.FONT_POINTER)
        japanese = {chr(code) for code in range(0xFF61, 0xFFA0)} | set("〜−")
        for row in range(0xA1, 0xFF):  # the standard set, JIS X 0208
            for cell in range(0xA1, 0xFF):
                japanese |= set(bytes([row, cell]).decode("euc_jp", "ignore"))
        self.assertGreater(len(japanese), 6900)
        blank = [letter for letter in japanese - {"\u3000"}
                 if not any(self.data[first + 33 * ord(letter):first + 33 * ord(letter) + 32])]
        self.assertEqual(blank, [])

    def test_charging_flask_fills_up(self):
        gem = np.array(artwork.GEM)
        filled = []
        for index in build.CHARGING:
            distance = np.abs(to_rgb(self.image.pixels(index)).astype(int) - gem).max(-1)
            filled.append(int((distance < 12).sum()))
        self.assertEqual(filled, sorted(set(filled)))

    def test_updater_keeps_its_memory_and_writes_the_new_code(self):
        offset, address, length = self.image.module(home.HOME_MODULE)
        _, writer, writer_length = self.stock.module(8)
        module = self.image.data[offset:offset + length]
        self.assertFalse(any(module[writer - address:home.CODE_START - address]))
        self.assertLessEqual(writer + writer_length, home.CODE_START)
        self.assertLessEqual(address + length, home.CODE_END)
        written = (self.image.copy_offset + 0x104000) & 0xFFF00000  # as in the official updater
        self.assertEqual(written, len(self.data) - 4)
        self.assertLessEqual(self.image.used_until or offset + length, written)

    def test_only_the_jump_and_the_menu_change_in_the_official_home_module(self):
        old, address, length = self.stock.module(home.HOME_MODULE)
        new = self.image.module(home.HOME_MODULE)[0]
        changed = [i for i in range(length) if self.stock.data[old + i] != self.data[new + i]]
        paint = home.OFFICIAL_PAINT - address
        menu = {where - address + i for where in home.WITHOUT_BOOKS for i in range(2)}
        menu |= {where - address for number, where, *_ in now.ONE_ROW if number == home.HOME_MODULE}
        menu.add(home.OPENERS - address + home.BOOKS)
        self.assertTrue(changed and set(changed) <= set(range(paint, paint + 4)) | menu)

    def test_only_the_jump_changes_in_the_official_list_modules(self):
        for number, paint in lists.LISTS.items():
            old, address, length = self.stock.module(number)
            new, _, longer = self.image.module(number)
            changed = {i for i in range(length) if self.stock.data[old + i] != self.data[new + i]}
            self.assertTrue(changed and changed <= set(range(paint - address, paint - address + 4)))
            self.assertLessEqual(address + longer, lists.CODE_END)

    def test_list_code_stays_clear_of_every_module_that_loads_beside_it(self):
        for number in (24, 25, 26):  # the library list loads these
            _, address, length = self.stock.module(number)
            self.assertLessEqual(address + length, lists.CODE_START)

    def test_new_names_are_not_much_longer(self):
        for names in LANGUAGES.values():
            for old, new in names.values():
                self.assertLessEqual(len(new), len(old) + 4, new)


if __name__ == "__main__":
    unittest.main()
