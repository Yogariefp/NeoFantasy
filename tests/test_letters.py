"""Draws letters in the emulator and compares every pixel. Needs stock/DP3_V137.img."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import font  # noqa: E402
from emulator import SCREEN, SCREEN_BOTTOM, SCREEN_TOP, Player  # noqa: E402

STOCK = ROOT / "stock" / "DP3_V137.img"
SET_MODE, SET_FONT, DRAW_LETTER, INK, PEN = 0x0306316E, 0x0306314A, 0x03062582, 0x0302385C, 0x03023870
OPAQUE, TRANSPARENT, SWAPPED = 2, 1, 0
COLORS = 0xFFFF, 0x1234


def channels(colors):
    colors = np.asarray(colors, int)
    return np.stack([colors >> 11, colors >> 5 & 63, colors & 31], -1)


class LetterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.official = build.build(STOCK), STOCK.read_bytes()
        cls.letters = font.draw_letters()
        cls.ground = np.random.default_rng(1).integers(0, 0x10000, (320, 240), dtype=np.uint16)

    def draw(self, text, left, top, mode, data=None):
        """The screen after drawing on a colourful ground, and where the next letter would go."""
        player = Player(data or self.data)
        number = player.read(SCREEN, "H")
        upper, lower = SCREEN_TOP + number * 115200, SCREEN_BOTTOM + number * 38400
        player.cpu.mem_write(upper, self.ground[:240].tobytes())
        player.cpu.mem_write(lower, self.ground[240:].tobytes())
        player.writer("I")(SCREEN + 8, 0)  # let it draw
        player.call(SET_FONT, 2)
        player.call(SET_MODE, mode)
        half = player.writer("H")
        half(INK, COLORS[0])
        half(INK + 2, COLORS[1])
        half(PEN, left)
        half(PEN + 2, top)
        for letter in text:
            player.call(DRAW_LETTER, ord(letter))
        pixels = bytes(player.cpu.mem_read(upper, 115200)) + bytes(player.cpu.mem_read(lower, 38400))
        return np.frombuffer(pixels, np.uint16).reshape(320, 240), player.read(PEN, "H")

    def test_every_pixel_has_its_shade(self):
        for mode in (OPAQUE, TRANSPARENT, SWAPPED):
            for text, left, top in (("Ag@i", 20, 100), ("Жéß", 3, 232), ("Q|_W", 207, 303)):
                screen, pen = self.draw(text, left, top, mode)
                shades = np.hstack([self.letters[ord(letter)] for letter in text])
                place = slice(top, top + 16), slice(left, left + shades.shape[1])
                ink, ground = COLORS
                if mode == SWAPPED:
                    shades = 3 - shades
                if mode == TRANSPARENT:
                    ground = self.ground[place]
                part = np.array([0, 10, 21, 32])[shades][..., None]
                expected = (channels(ink) * part + channels(ground) * (32 - part)) // 32
                self.assertTrue(np.array_equal(channels(screen[place]), expected), (text, mode))
                outside = np.ones((320, 240), bool)
                outside[place] = False
                self.assertTrue(np.array_equal(screen[outside], self.ground[outside]))
                self.assertEqual(pen, left + shades.shape[1])

    def test_other_scripts_look_exactly_as_in_the_official_firmware(self):
        for mode in (OPAQUE, TRANSPARENT, SWAPPED):
            for text in ("夜光", "한글", "かな", "שלום", "ไทย", "ʔ"):
                ours, pen = self.draw(text, 30, 230, mode)
                theirs, official_pen = self.draw(text, 30, 230, mode, self.official)
                self.assertEqual(pen, official_pen)
                self.assertTrue(np.array_equal(ours, theirs), (text, mode))


if __name__ == "__main__":
    unittest.main()
