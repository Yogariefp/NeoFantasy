"""Runs the new home screen inside the emulator. Needs the official file at stock/DP3_V137.img."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from unicorn import UC_HOOK_CODE  # noqa: E402

import build  # noqa: E402
from emulator import HOME_CHOSEN, LOCKED, OPEN_ENTRY, SELECT, WHEEL_DOWN, WHEEL_UP, Player  # noqa: E402

LIBRARY_SONGS, HOME_POPUP = 0x030232CA, 0x030247C4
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
            self.assertEqual(player.read(HOME_CHOSEN, "H"), min(step, 7))
            self.assertEqual(self.chosen_row(player), min(step, 4))
        for step in range(1, 10):
            player.press(WHEEL_UP)
            player.run(30)
            self.assertEqual(player.read(HOME_CHOSEN, "H"), max(7 - step, 0))
        self.assertEqual(self.chosen_row(player), 0)

    def test_scrolling_gives_the_same_menu_as_opening_there(self):
        player = self.open()
        for _ in range(7):
            player.press(WHEEL_DOWN)
            player.run(20)
        opened = self.open(7)
        self.assertTrue(np.array_equal(self.part(player, 181, 320), self.part(opened, 181, 320)))

    def test_quote_is_typed_letter_by_letter(self):
        player, widths = self.open(), []
        for _ in range(12):
            player.run(70)
            lit = self.part(player, 160, 176).any((0, 2))
            widths.append(int(np.flatnonzero(lit).max()))
        self.assertGreater(widths[-1], widths[0] + 60)
        self.assertLess(max(widths), 239)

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

    def test_now_playing_uses_the_title_from_the_tags(self):
        player = Player(self.data)
        for title, file, expected in (
                ("Still Dr. Dre", "02 still.flac", "Still Dr. Dre"), ("夜光前夜", "a.mp3", "夜光前夜"),
                ("", "03. Runes.flac", "03. Runes"), ("", "Runes.mp3", "Runes"),
                ("T" * 126, "a.mp3", "T" * 126)):
            player.play(title, file=file)
            self.assertEqual(player.now_playing_line(), expected)
        stock = Player(STOCK.read_bytes())
        stock.play("Title", file="Runes.mp3")
        self.assertEqual(stock.now_playing_line(), "Runes")

    def test_select_turns_a_page_and_then_opens_the_entry(self):
        for entry in range(1, 8):
            player = self.open(entry)
            player.writer("H")(LIBRARY_SONGS, 10)
            waited = player.select()
            self.assertIsNotNone(waited, entry)
            self.assertTrue(100 <= waited <= 200, waited)

    def test_entries_that_only_show_a_message_do_not_turn_a_page(self):
        for entry in range(0, 5):  # no music open, no songs in the library
            self.assertEqual(self.open(entry).select(), 0, entry)

    def test_home_comes_back_if_the_entry_does_not_open(self):
        player = self.open(1)
        menu = self.part(player, 181, 320).copy()
        player.writer("H")(LIBRARY_SONGS, 10)
        player.select()
        player.run(50)
        self.assertTrue(np.array_equal(menu, self.part(player, 181, 320)))

    def test_locking_stops_the_page(self):
        player = self.open(6)
        player.press(SELECT)
        player.run(50)
        player.post(LOCKED)
        opened = []
        player.cpu.hook_add(UC_HOOK_CODE, lambda *_: opened.append(1), begin=OPEN_ENTRY,
                            end=OPEN_ENTRY)
        for _ in range(40):
            player.run(10)
            player.press(0)
        self.assertEqual(opened, [])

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
