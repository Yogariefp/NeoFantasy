"""Runs the new home screen inside the emulator. Needs the official file at stock/DP3_V137.img."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
from emulator import HOME_CHOSEN, SELECT, WHEEL_DOWN, WHEEL_UP, Player  # noqa: E402

HOME_POPUP = 0x030247C4
OPEN_HOME, OPEN_WINDOW, SETTINGS_WINDOW = 0x0307D164, 0x03067452, 10
SPARE = 0x03036000  # free memory
STOCK = ROOT / "stock" / "DP3_V137.img"


class HomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.build(STOCK)

    def open(self, chosen=0):
        player = Player(self.data)
        player.open_home(chosen)
        player.run(300)
        return player

    def part(self, player, top, bottom):
        return np.asarray(player.screen())[top:bottom]

    def chosen_row(self, player):
        """Which visible menu row has the accent colour."""
        rows = [row for row in range(5)
                if self.part(player, 183 + 27 * row, 184 + 27 * row)[0, 2].any()]
        self.assertEqual(len(rows), 1)
        return rows[0]

    def test_wheel_reaches_every_entry_and_back(self):
        player = self.open()
        for step in range(1, 10):
            player.press(WHEEL_DOWN)
            player.run(30)
            self.assertEqual(player.read(HOME_CHOSEN, "H"), min(step, 6))
            self.assertEqual(self.chosen_row(player), min(step, 4))
        for step in range(1, 10):
            player.press(WHEEL_UP)
            player.run(30)
            self.assertEqual(player.read(HOME_CHOSEN, "H"), max(6 - step, 0))
        self.assertEqual(self.chosen_row(player), 0)

    def test_scrolling_gives_the_same_menu_as_opening_there(self):
        player = self.open()
        for _ in range(6):
            player.press(WHEEL_DOWN)
            player.run(20)
        opened = self.open(6)
        self.assertTrue(np.array_equal(self.part(player, 181, 320), self.part(opened, 181, 320)))

    def test_quote_is_typed_letter_by_letter(self):
        player, widths = self.open(), []
        for _ in range(12):
            player.run(110)
            lit = self.part(player, 160, 176).any((0, 2))
            widths.append(int(np.flatnonzero(lit).max()))
        self.assertGreater(widths[-1], widths[0] + 60)
        self.assertLess(max(widths), 239)

    def test_typing_does_not_make_letters_bolder(self):
        player = self.open()
        player.play("i" * 24)  # the title is typed like a quote
        player.run(4000)
        line = self.part(player, 160, 176)
        cells = [line[:, left:left + 8] for left in range(8 + 2 * 8, 8 + 20 * 8, 8)]
        self.assertTrue(cells[0].any())
        for cell in cells:
            self.assertTrue(np.array_equal(cell, cells[0]))

    def test_rain_moves_and_stays_beside_the_cover(self):
        player = self.open()
        before = self.part(player, 30, 156).copy()
        player.run(1000)
        moved = (before != self.part(player, 30, 156)).any((0, 2))
        self.assertTrue(moved[:52].any() and moved[186:].any())
        self.assertFalse(moved[58:182].any())

    def test_song_titles_of_any_kind_fit(self):
        for title in ("A", "夜光前夜", "W" * 127, "", "Vivarium " * 14):
            player = self.open()
            player.play(title)
            player.run(3000)
            self.assertFalse(self.part(player, 158, 180)[:, 236:].any(), title)

    def test_home_shows_the_title_then_the_artist(self):
        def words(player):
            return self.part(player, 158, 180).tobytes()

        pictures = []
        for title, artist, file in (("Fate", "Bard", "x.mp3"), ("Fate", "Owl", "y.mp3"),
                                    ("", "Bard", "Fate"), ("Mead", "Bard", "x.mp3")):
            player = self.open()
            player.play(title, artist=artist, file=file)
            player.run(400)
            pictures.append(words(player))
        self.assertEqual(pictures[0], pictures[1])  # the title comes first
        self.assertEqual(pictures[0], pictures[2])  # no title: the file name
        self.assertNotEqual(pictures[0], pictures[3])

    def test_select_opens_the_entry_at_once(self):
        for entry in range(7):
            self.assertEqual(self.open(entry).select(), 0, entry)

    def test_settings_take_the_place_of_the_book_reader(self):
        texts = [Player(self.data)]
        texts[0].open_home()
        texts = [texts[0].read(0x030247E6 + 8 * entry, "H") for entry in range(7)]
        self.assertEqual(texts, [80, 81, 85, 82, 83, 4, 149])
        player, windows = self.open(6), []
        player.replace(OPEN_WINDOW, lambda window, *_: windows.append(window) or 0)
        player.press(SELECT)
        self.assertEqual(windows, [SETTINGS_WINDOW])

    def test_coming_back_chooses_the_entry_that_was_open(self):
        for before, now in ((0, 0), (5, 5), (6, 6), (7, 6), (8, 0), (255, 0)):
            player = self.open()
            player.writer("B")(SPARE, before)
            player.call(OPEN_HOME, SPARE)
            player.run(100)
            self.assertEqual(player.read(HOME_CHOSEN, "H"), now)

    def test_nothing_is_drawn_over_an_official_message(self):
        player = self.open()
        player.writer("I")(HOME_POPUP, 0x03005658)
        before = player.screen().tobytes()
        player.run(2000)
        self.assertEqual(before, player.screen().tobytes())

    def test_a_long_stay_keeps_everything_in_place(self):
        player = self.open()
        frame = self.part(player, 181, 320).copy()
        player.play("Fate")
        player.run(40_000, step=30)
        self.assertTrue(np.array_equal(frame, self.part(player, 181, 320)))


if __name__ == "__main__":
    unittest.main()
