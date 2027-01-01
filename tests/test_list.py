"""Runs the library menu, its lists and the folders in the emulator. Needs stock/DP3_V137.img."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import artwork  # noqa: E402
import build  # noqa: E402
from emulator import (LOCKED, SELECT, UC_ARM_REG_R0, UC_ARM_REG_R1,  # noqa: E402
                      UC_ARM_REG_R2, UC_ARM_REG_R3, WHEEL_DOWN, WHEEL_UP, Player)

STOCK = ROOT / "stock" / "DP3_V137.img"
BACK, LIST_POPUP, ALL_ROWS = 0x40000040, 0x030247DC, 0x163
TOMES = {0: [f"Tome {number} of the Elder Grove and beyond"[:12 + 4 * number] for number in range(12)],
         1: ["Rootsong", "The Green Between", "A ballad with a name that is far too long", "夜光前夜"]}
BARDS = {0: ["Brannoch", "Fen"], 1: ["Ember Throne", "Runebound"], 2: ["One", "Two"]}


class ListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.build(STOCK)

    def open(self, kind=3, entries=TOMES):
        player = Player(self.data)
        player.open_list(kind, entries.__getitem__)
        player.keep_library([(1, 1, "One"), (1, 2, "Two")], [])
        player.run_list(20)
        return player

    def press(self, player, button, times=1):
        for _ in range(times):
            player.press_list(button)
            player.run_list()

    @staticmethod
    def pixels(player):
        return np.asarray(player.screen()).astype(int)

    def chosen(self, player):
        rows = self.pixels(player)[45:320:40, 3]
        return np.flatnonzero(abs(rows - artwork.GEM).max(-1) < 9).tolist()

    def assert_same_after_redraw(self, player):
        before = self.pixels(player)
        player.cpu.mem_write(0x030065A8, bytes(240 * 240 * 2))
        player.post(0x162)
        player.run_list()
        self.assertTrue(np.array_equal(self.pixels(player), before))

    def test_wheel_moves_through_the_whole_list_and_back(self):
        player = self.open()
        self.assertEqual(self.chosen(player), [0])
        for step in range(1, 12):
            self.press(player, WHEEL_DOWN)
            self.assertEqual(self.chosen(player), [min(step, 6)])
            self.assert_same_after_redraw(player)
        for step in range(10, -1, -1):
            self.press(player, WHEEL_UP)
            self.assertEqual(self.chosen(player), [max(step - 5, 0)])
            self.assert_same_after_redraw(player)

    def test_opening_an_album_shows_its_name_and_its_songs(self):
        player = self.open()
        self.press(player, WHEEL_DOWN)
        heading = self.pixels(player)[23:39]
        self.press(player, SELECT)
        self.assertFalse(np.array_equal(self.pixels(player)[23:39], heading))
        self.assertEqual(self.chosen(player), [0])
        self.assertEqual(self.pixels(player)[40 + 4 * 40:].max(), 0)  # four songs
        self.press(player, BACK)
        self.assertTrue(np.array_equal(self.pixels(player)[23:39], heading))

    def test_albums_of_an_artist_start_with_play_all(self):
        player = self.open(2, BARDS)
        self.press(player, SELECT)
        self.assertGreater(self.pixels(player)[40 + 2 * 40:160].max(), 0)  # two albums and one more
        self.assertEqual(self.pixels(player)[160:].max(), 0)
        self.press(player, WHEEL_DOWN)
        self.press(player, SELECT)
        self.assertEqual(self.pixels(player)[120:].max(), 0)

    def test_heading_and_place_do_not_touch(self):
        for count in (1, 9, 10, 99, 100, 999, 1500):
            player = self.open(3, {0: ["One"], 1: ["Song"] * count})
            player.entries = {0: ["W" * 60], 1: ["Song"] * count}.__getitem__
            self.press(player, SELECT)
            heading = self.pixels(player)[23:39]
            heading[:, :11 + 16] = 0  # the green ~/ before the name
            green = np.flatnonzero((abs(heading - artwork.GEM).max(-1) < 9).any(0))
            white = np.flatnonzero((heading.min(-1) > 180).any(0))
            self.assertLess(white.max() + 3, green.min(), count)
            self.assertLess(green.max(), 232)

    def test_place_is_never_cut(self):
        for number, count in ((45, 67), (1, 9), (10, 10), (99, 100), (100, 1000), (1500, 1500)):
            player = self.open(1, {0: ["Song"] * count})
            player.writer("H")(0x03024F84, number - 1)
            player.post(ALL_ROWS)
            player.run_list()
            heading = self.pixels(player)[23:39]  # the place is green, the name white
            shown = ((heading.max(-1) > 60) & (heading[..., 0] < heading[..., 1] / 2)).any(0)
            shown[:11 + 16] = False  # the green ~/ before the name
            gaps = np.diff(np.flatnonzero(shown)) > 1
            wide = Player(self.data)  # the same text in a box with room to spare
            wide.play("x", file="a.mp3")
            text = f"{number}/{count}"
            wide.write_text(0x031E2000, text)
            wide.writer("H")(0x0302385C, int(build.accent()))
            wide.cpu.mem_write(0x031E3000, np.array([10, 23, 229, 38], "<i2").tobytes())
            wide.cpu.reg_write(UC_ARM_REG_R1, 0x031E3000)
            wide.cpu.reg_write(UC_ARM_REG_R2, 0x031E2000)
            wide.cpu.reg_write(UC_ARM_REG_R3, 1)
            wide.call(0x0306316E, 1)
            wide.call(0x0306314A, 2)
            wide.cpu.reg_write(UC_ARM_REG_R1, 0x031E3000)
            wide.cpu.reg_write(UC_ARM_REG_R2, 0x031E2000)
            wide.cpu.reg_write(UC_ARM_REG_R3, 1)
            wide.call(0x03062CEE, 0x031E3000)
            full = (self.pixels(wide)[23:39].max(-1) > 60).any(0)
            self.assertTrue(np.array_equal(shown, full), text)
            self.assertTrue(gaps.any())

    def test_treasures_show_titles_from_the_library(self):
        songs = [(7, number, f"Title {number}") for number in range(20)] + [(9, 3, ""), (9, 4, "03. Runes.flac")]
        player = Player(self.data)
        player.open_list(7, {0: [f"{number:02} file" for number in range(10)]}.__getitem__)
        player.keep_library(songs, [4, 19, 20, 21, *range(5, 11)])
        player.run_list()

        def names():
            node, found = player.read(0x03024F94), []
            for _ in range(7):
                found.append(player.read_text(node + 12))
                node = player.read(node + 4)
            return found

        self.assertEqual(names()[:4], ["Title 4", "Title 19", "02 file", "03. Runes"])
        self.press(player, WHEEL_DOWN, 9)
        self.assertEqual(names()[-1], "Title 10")
        self.assert_same_after_redraw(player)

    def test_every_letter_takes_the_same_room(self):
        player = Player(self.data)
        player.call(0x0306314A, 2)
        for word in ("illl", "WWWW", "Aj0:", "ÄÿŁ€", "Жфия", "Ωλος"):
            player.write_text(0x031E3000, word)
            player.call(0x0306295A, 0x031E3000)
            self.assertEqual(player.cpu.reg_read(UC_ARM_REG_R0), 32, word)

    def test_every_kind_of_list_opens(self):
        for kind in (1, 2, 3, 4, 7):
            self.assertEqual(self.chosen(self.open(kind, {0: ["One", "Two"]})), [0], kind)

    def test_empty_list_says_so(self):
        player = self.open(1, {0: []})
        self.assertEqual(self.chosen(player), [])
        self.assertGreater(self.pixels(player)[150:166].max(), 200)

    def test_long_names_scroll_only_while_chosen(self):
        player = self.open()
        self.press(player, SELECT)
        self.press(player, WHEEL_DOWN, 2)
        row = self.pixels(player)[121:159]
        player.run_list(3000)
        self.assertFalse(np.array_equal(self.pixels(player)[121:159], row))
        self.press(player, WHEEL_DOWN)
        before = self.pixels(player)
        player.run_list(1000)
        self.assertTrue(np.array_equal(self.pixels(player), before))

    def test_nothing_is_drawn_over_the_lock_or_a_message(self):
        for cover_up in (lambda player: player.post(LOCKED),
                         lambda player: player.writer("I")(LIST_POPUP, 0x03005658)):
            player = self.open()
            before = self.pixels(player)
            cover_up(player)
            player.post(ALL_ROWS)
            player.cpu.mem_write(0x030065A8, bytes(240 * 100 * 2))
            blank = self.pixels(player)
            player.run_list(50)
            self.assertTrue(np.array_equal(self.pixels(player), blank))
            self.assertFalse(np.array_equal(before, blank))

    def test_library_menu_shows_all_seven_entries(self):
        player = Player(self.data)
        for chosen in range(6):
            player.open_menu(chosen)
            player.run_menu()
            self.assertEqual(self.chosen(player), [chosen])
            rows = self.pixels(player)[40:320].reshape(7, 40, 240, 3)
            self.assertTrue((rows.max((1, 2, 3)) > 200).all())

    def test_folders(self):
        names = ["Bards/", "Old tomes/", *(f"{number:02}. Song.flac" for number in range(9))]
        player = Player(self.data)
        for chosen, first in ((0, 0), (1, 0), (8, 4), (10, 4)):
            player.open_folder(names, chosen, first)
            player.run_folder()
            self.assertEqual(self.chosen(player), [chosen - first])

    def test_one_step_is_never_long(self):
        player = Player(self.data)
        player.open_list(3, TOMES.__getitem__)
        self.assertLess(player.count(player.run_list), 15_000_000)  # official: 8 million


if __name__ == "__main__":
    unittest.main()
