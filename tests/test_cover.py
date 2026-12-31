"""Reads song covers on the home screen with the official decoder. Needs stock/DP3_V137.img."""
import io
import struct
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
from emulator import LOCKED, REDRAW, SELECT, Player  # noqa: E402

STOCK = ROOT / "stock" / "DP3_V137.img"
LEFT, TOP, SIZE = 58, 31, 124
CLOSE_POINTER, LIBRARY_SONGS = 0x030247DC, 0x030232CA


def jpeg(color, size=300, height=None, **options):
    file = io.BytesIO()
    Image.new("RGB", (size, height or size), color).save(file, "JPEG", **options)
    return file.getvalue()


def mp3(cover=None):
    frame = b""
    if cover is not None:
        body = b"\0image/jpeg\0\x03\0" + cover
        frame = b"APIC" + struct.pack(">I", len(body)) + b"\0\0" + body
    length = bytes(len(frame) >> shift & 127 for shift in (21, 14, 7, 0))
    return b"ID3\x03\0\0" + length + frame + b"\xff\xfb\x90\0" * 2000


class CoverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.build(STOCK)
        cls.lute = cls.area(cls.home())

    @classmethod
    def home(cls, song=None, wait=700, **options):
        player = Player(cls.data)
        player.open_home(1)
        if song is not None:
            player.play("Fate", song=song, file="a.mp3", **options)
        player.run(wait)
        return player

    @staticmethod
    def area(player):
        return np.asarray(player.screen())[TOP:TOP + SIZE, LEFT:LEFT + SIZE].astype(int)

    def assert_color(self, player, color):
        self.assertLess(abs(self.area(player) - color).max(), 28)  # the decoder rounds colours

    def assert_closed(self, player):
        self.assertEqual((player.open_files, player.raised), (0, 0))

    def test_covers_of_many_sizes_fill_the_frame(self):
        for size in (64, 300, 600, 1400):
            player = self.home(mp3(jpeg((200, 40, 90), size)))
            self.assert_color(player, (200, 40, 90))
            self.assert_closed(player)

    def test_covers_that_are_not_square_stay_inside_the_frame(self):
        outside = np.ones((320, 240), bool)
        outside[28:156] = False  # the rain moves here
        outside[158:180] = False  # and the quote here
        for width, height in ((600, 400), (400, 600), (900, 200)):
            player = self.home(mp3(jpeg((200, 40, 90), width, height)))
            lit = self.area(player)[..., 0] > 150
            rows, columns = np.flatnonzero(lit.any(1)), np.flatnonzero(lit.any(0))
            self.assertLessEqual(abs(rows[0] - (SIZE - 1 - rows[-1])), 2, (width, height))
            self.assertTrue(len(columns) > 60)
            plain = np.asarray(self.home(mp3()).screen())
            self.assertTrue(np.array_equal(np.asarray(player.screen())[outside], plain[outside]))
            self.assert_closed(player)

    def test_songs_without_a_usable_cover_show_the_lute(self):
        whole = jpeg((200, 40, 90))
        for song in (mp3(), mp3(b"not a picture" * 50), mp3(b""), b"", whole[:1]):
            player = self.home(song)
            self.assertTrue(np.array_equal(self.area(player), self.lute))
            self.assert_closed(player)

    def test_a_broken_cover_does_no_harm(self):
        cover = jpeg((200, 40, 90))
        for song in (mp3(cover)[:400], mp3(cover[:len(cover) // 2])[:-8000]):
            player = self.home(song, wait=2000)
            self.assert_closed(player)

    def test_the_next_song_replaces_the_cover(self):
        player = self.home(mp3(jpeg((200, 40, 90))))
        player.play("Mead", song=mp3(jpeg((30, 90, 220))), entry=6)
        player.run(700)
        self.assert_color(player, (30, 90, 220))
        player.play("Hush", song=mp3(), entry=7)
        player.run(700)
        self.assertTrue(np.array_equal(self.area(player), self.lute))

    def test_a_redraw_reads_the_cover_again(self):
        player = self.home(mp3(jpeg((200, 40, 90))))
        player.post(REDRAW)
        player.run(10)
        player.writer("I")(0x03023CF8 + REDRAW // 32 * 4, 0)
        player.run(700)
        self.assert_color(player, (200, 40, 90))

    def test_leaving_in_the_middle_closes_the_song(self):
        def close(player):
            player.call(player.read(CLOSE_POINTER) & ~1)

        def lock(player):
            player.post(LOCKED)
            player.run(20)

        def select(player):
            player.writer("H")(LIBRARY_SONGS, 10)
            player.press(SELECT)

        for leave in (close, lock, select):
            player = self.home(mp3(jpeg((200, 40, 90))), wait=20)
            self.assertEqual((player.open_files, player.raised), (1, 1))
            leave(player)
            self.assert_closed(player)


if __name__ == "__main__":
    unittest.main()
