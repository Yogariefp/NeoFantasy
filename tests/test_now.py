"""Runs Now Playing in the emulator. Needs stock/DP3_V137.img."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import now  # noqa: E402
from emulator import LOCKED, REDRAW, SELECT, SONG_MEMORY, Player  # noqa: E402
from test_cover import jpeg, mp3  # noqa: E402

STOCK = ROOT / "stock" / "DP3_V137.img"
POPUP, TITLE_LINE, POSITION = 0x030247C4, 0x03024804, SONG_MEMORY + 4
WHEEL_ON, WHEEL_BACK = 0x40000200, 0x40000400
SEND, POST = 0x03088540, 0x0306723C  # a command to the music, a message to the screen
CONTROL, PAGE, SEEKING = 0x0302314A, 0x0302314B, 0x030247EA
COVER = slice(31, 155), slice(58, 182)
BAR = slice(238, 246), slice(12, 228)
BOUND = 25_000_000  # instructions: half of the official first step with a cover


class NowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.build(STOCK)

    def open(self, title="Title", artist="Artist", file="a.mp3", song=None, playing=True, **options):
        player = Player(self.data)
        player.play(title, artist=artist, file=file, song=song, playing=playing)
        player.open_now(**options)
        player.run_now(300)
        return player

    @staticmethod
    def pixels(player):
        return np.asarray(player.screen()).astype(int)

    def filled(self, player):
        row = self.pixels(player)[BAR][4]
        return int((row.max(-1) > 100).nonzero()[0].max()) + 1 if row.max() > 100 else 0

    def test_title_comes_from_the_tags(self):
        for title, file, expected in (
                ("Still Dr. Dre", "02 still.flac", "Still Dr. Dre"), ("夜光前夜", "a.mp3", "夜光前夜"),
                ("", "03. Runes.flac", "03. Runes"), ("", "Runes.mp3", "Runes"), ("", "x", "x"),
                ("T" * 127, "a.mp3", "T" * 127), ("", "F" * 127, "F" * 127)):
            self.assertEqual(self.open(title, file=file).read_text(TITLE_LINE), expected)

    def test_bar_follows_the_song(self):
        for share in (0, 0.25, 0.5, 1):
            player = self.open(length=200_000, position=int(200_000 * share))
            self.assertLess(abs(self.filled(player) - 216 * share), 5, share)

    def test_inscriptions_are_there_at_once_and_dimmer_than_the_runes_on_home(self):
        walls = slice(now.ART_TOP, 156), slice(0, 54)  # not the corners of the frame
        player = Player(self.data)
        player.play("Title", artist="Artist")
        player.open_now(length=200_000, position=0)
        player.run_now(10)
        first = self.pixels(player)[walls]
        later = self.pixels(self.open(length=200_000, position=190_000))[walls]
        self.assertTrue(np.array_equal(first, later))
        self.assertGreater((first.max(-1) > 20).sum(), 200)
        home = Player(self.data)
        home.open_home(1)
        home.run(300)
        self.assertLess(first.max(), 0.7 * self.pixels(home)[walls].max())

    def test_cover_is_complete_after_a_few_steps(self):
        player = Player(self.data)
        player.play("T", artist="A", song=mp3(jpeg((200, 40, 40), 1000)), file="a.mp3")
        player.open_now()
        for _ in range(5):
            player.run_now(10)
        self.assertLess(abs(self.pixels(player)[COVER] - (200, 40, 40)).max(), 28)
        self.assertEqual(player.open_files, 0)

    def test_odd_songs_do_no_harm(self):
        for options in ({"length": 0}, {"length": 1}, {"length": 5000, "position": 900_000},
                        {"length": 0xFFFFFF00, "position": 0xFFFFF000}, {"codec": 77},
                        {"rate": 0, "bits": 0, "kbps": 0}, {"codec": 9, "rate": 11_289_600}):
            self.open(title="", artist="", file="", **options)

    def test_cover_is_shown_and_its_file_closed(self):
        player = self.open(song=mp3(jpeg((200, 40, 40))))
        player.run_now(600)
        self.assertLess(abs(self.pixels(player)[COVER] - (200, 40, 40)).max(), 28)
        self.assertEqual((player.open_files, player.raised), (0, 0))

    def test_no_cover_shows_the_lute_again(self):
        lute = self.pixels(self.open())[COVER]
        player = self.open(song=mp3(jpeg((200, 40, 40))))
        player.run_now(600)
        player.song = mp3()
        player.post(0x3A)
        player.run_now(300)
        self.assertTrue(np.array_equal(self.pixels(player)[COVER], lute))
        self.assertEqual((player.open_files, player.raised), (0, 0))

    def test_changing_songs_while_reading_a_cover_closes_the_file(self):
        player = self.open(song=mp3(jpeg((40, 40, 200), 1500)))
        for _ in range(4):
            player.post(0x3A)
            player.run_now(50)
        self.assertLessEqual(player.open_files, 1)
        player.run_now(2500)
        self.assertEqual((player.open_files, player.raised), (0, 0))

    def test_nothing_is_drawn_over_the_lock_or_a_message(self):
        for cover_up in (lambda player: player.post(LOCKED),
                         lambda player: player.writer("I")(POPUP, 0x03005658)):
            player = self.open(song=mp3(jpeg((40, 40, 200), 1500)))
            before = self.pixels(player)
            cover_up(player)
            player.post(0x3A)
            player.run_now(600)
            self.assertTrue(np.array_equal(self.pixels(player), before))
            self.assertEqual((player.open_files, player.raised), (0, 0))

    def test_every_control_can_be_chosen(self):
        player, seen = self.open(), set()
        for control in range(8):
            player.writer("B")(CONTROL, control)
            player.post(0x43)
            player.run_now(10)
            seen.add(self.pixels(player)[275:307].tobytes())
        self.assertEqual(len(seen), 8)

    def test_wheel_goes_through_all_seven_controls(self):
        player, seen = self.open(playing=False), []
        player.writer("B")(CONTROL, 1)
        for button in [WHEEL_ON] * 8 + [WHEEL_BACK] * 8:
            player.press_now(button)
            player.run_now(10)
            seen.append(player.read(CONTROL, "B"))
            self.assertEqual(player.read(PAGE, "B"), 0)
            row = self.pixels(player)[275:307]
            green = (row[..., 1] > 100) & (row[..., 0] < 40)  # the circle of the chosen one
            circle = green.sum(0) >= 8
            self.assertLess(abs(np.flatnonzero(circle).mean() - (34 * seen[-1] - 16.5)), 4)
        self.assertEqual(seen, [2, 3, 4, 5, 6, 7, 7, 7, 6, 5, 4, 3, 2, 1, 1, 1])

    def test_each_control_does_the_same_as_in_the_official_firmware(self):
        official = {1: 7, 2: 8, 3: 2, 4: 3, 5: 4, 6: 9, 7: 10}
        stock = STOCK.read_bytes()
        for playing in (True, False):
            results = []
            for control, before in official.items():
                pair = []
                for data, number in ((self.data, control), (stock, before)):
                    player, calls = Player(data), []
                    player.play("Title", playing=playing)
                    player.open_now()
                    for address in (SEND, POST):
                        player.replace(address, lambda a, b, *_, where=address: calls.append(
                            (where, a, b if where == SEND else 0)) or 0)
                    player.writer("B")(CONTROL, number)
                    player.writer("B")(PAGE, int(data is stock and number > 5))
                    player.press_now(SELECT)
                    pair.append((calls, bytes(player.cpu.mem_read(0x030232A0, 0x80))))
                self.assertEqual(*pair, control)
                results.append(repr(pair[0]))
            self.assertEqual(len(set(results)), 7)  # and each does something else

    def test_seeking_moves_the_bar_with_the_official_wheel_code(self):
        player = self.open(length=200_000, position=50_000)
        player.writer("B")(CONTROL, 0)
        player.writer("B")(SEEKING, 6)
        player.writer("I")(0x03004410, player.read(0x03023298))
        for address, value in ((0x03004408, 0), (0x0300440C, 0), (0x03004414, 50_000)):
            player.writer("I")(address, value)
        before = self.filled(player)
        player.press_now(0x40000200)  # on by 16 seconds
        player.run_now(10)
        self.assertGreater(self.filled(player), before + 10)

    def test_lyrics_follow_the_song(self):
        lines = ["One", "Two goes on for so long that it needs more than a single line", "Three"]
        player = self.open(view=1, lyrics=lines, position=9_000)
        first = self.pixels(player)[30:158]
        player.run_now(1500)
        second = self.pixels(player)[30:158]
        self.assertFalse(np.array_equal(first, second))
        self.assertGreater(first.max(), 200)

    def test_views_without_lyrics_and_with_file_details(self):
        self.assertGreater(self.pixels(self.open(view=1))[84:100].max(), 100)
        player = Player(self.data)
        player.replace(0x0305943E, lambda *_: 31 << 20)  # the size of the file
        player.play("Title", artist="Artist")
        player.open_now(view=2, album="Album")
        player.run_now(100)
        self.assertGreater(self.pixels(player)[87:180].max(), 200)

    def test_one_step_is_never_long(self):
        player = Player(self.data)
        player.play("T" * 60, artist="A" * 60, song=mp3(jpeg((40, 90, 200), 1600)), file="a.mp3")
        player.open_now(album="B" * 60)
        slowest = max(player.count(lambda: player.run_now(10)) for _ in range(60))
        self.assertLess(slowest, BOUND)

    def test_redraw_gives_the_same_picture(self):
        player = self.open(position=60_000, playing=False)
        before = self.pixels(player)
        player.post(REDRAW)
        player.run_now(300)
        player.writer("I")(POSITION, 60_300)
        player.run_now(10)
        changed = (self.pixels(player) != before).any(-1)
        changed[BAR[0].start - 3:270] = False  # the time goes on
        self.assertFalse(changed.any())


if __name__ == "__main__":
    unittest.main()
