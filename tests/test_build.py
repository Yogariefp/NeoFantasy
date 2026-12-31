"""Checks on a finished image. They need the official file at stock/DP3_V137.img."""
import struct
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
from dapimage import HEADER, DapImage, crc32  # noqa: E402
from names import NAMES  # noqa: E402

STOCK = ROOT / "stock" / "DP3_V137.img"


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stock = DapImage.open_stock(STOCK)
        cls.data = build.build(STOCK)
        cls.image = DapImage(cls.data)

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
        text = self.image.text_offset
        block = text + self.image.word(text + 2 + 4 * build.ENGLISH)
        for entry in NAMES:
            end = block + (entry + 1) * build.SLOT_BYTES
            allowed[end - build.SLOT_BYTES + build.SLOT_TEXT:end] = True
        for index in (*build.SHARED_PARTS, *build.DARK_PARTS, *build.WALLPAPERS, *build.PICKER,
                      build.BOOT):
            picture = self.image.pictures[index]
            allowed[picture.offset:picture.offset + picture.size] = True
        changed = np.frombuffer(self.data, np.uint8) != np.frombuffer(self.stock.data, np.uint8)
        self.assertEqual(np.flatnonzero(changed & ~allowed).tolist(), [])

    def test_transparent_areas_stay_the_same(self):
        for index in (*build.SHARED_PARTS, *build.DARK_PARTS):
            before, after = self.stock.pixels(index), self.image.pixels(index)
            self.assertTrue(np.array_equal(before == build.KEY, after == build.KEY), index)

    def test_accent_instruction_encodes_the_colour(self):
        self.assertEqual(build.movw(0, build.STOCK_ACCENT).hex(), "4ff22020")
        first, second = struct.unpack("<HH", build.movw(0, build.ACCENT))
        value = (first & 15) << 12 | (first >> 10 & 1) << 11 | (second >> 12 & 7) << 8 | second & 255
        self.assertEqual((value, second >> 8 & 15), (build.ACCENT, 0))

    def test_new_names_are_not_much_longer(self):
        for old, new in NAMES.values():
            self.assertLessEqual(len(new), len(old) + 4, new)


if __name__ == "__main__":
    unittest.main()
