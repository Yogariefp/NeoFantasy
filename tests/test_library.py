"""Lets the official library scanner read songs in the emulator. Needs stock/DP3_V137.img."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
from emulator import Player  # noqa: E402

STOCK = ROOT / "stock" / "DP3_V137.img"
LOAD_ENCODINGS, JAPANESE = 0x0305488C, 4
NAME, TITLE, ARTIST, ALBUM, GENRE, SORT_KEY = 0x300, 0x400, 0x500, 0x600, 0x700, slice(0x14, 0x2C)


def mp3(encoding="utf-16", **tags):
    frames = b""
    for name, text in tags.items():
        body = {"utf-16": b"\1", "shift-jis": b"\0"}[encoding] + text.encode(encoding)
        frames += name.encode() + struct.pack(">I", len(body)) + b"\0\0" + body
    length = bytes(len(frames) >> shift & 127 for shift in (21, 14, 7, 0))
    return b"ID3\x03\0\0" + length + frames + b"\xff\xfb\x90\0" * 2000


def flac(**tags):
    def block(kind, body):
        return bytes([kind]) + struct.pack(">I", len(body))[1:] + body

    comments = [f"{name}={text}".encode() for name, text in tags.items()]
    body = struct.pack("<I", 4) + b"test" + struct.pack("<I", len(comments))
    body += b"".join(struct.pack("<I", len(comment)) + comment for comment in comments)
    info = struct.pack(">HH", 4096, 4096) + bytes(6) + bytes.fromhex("0ac442f000000000") + bytes(16)
    return b"fLaC" + block(0, info) + block(0x84, body) + bytes(4000)


def text(record, place):
    return record[place:place + 256].decode("utf-16-le", "replace").split("\0")[0]


class LibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.build(STOCK)
        cls.official = STOCK.read_bytes()

    def scan(self, name, song, official=False, language=2):
        player = Player(self.official if official else self.data, language)
        player.call(LOAD_ENCODINGS)
        return player.add_to_library(name, song)

    def test_library_keeps_the_title_from_the_tags(self):
        for name, song in (
                ("01_01.mp3", mp3(TIT2="Rootsong", TPE1="Brannoch", TALB="Elder Grove")),
                ("01_01.flac", flac(TITLE="Rootsong", ARTIST="Brannoch", ALBUM="Elder Grove"))):
            record = self.scan(name, song)
            self.assertEqual([text(record, place) for place in (NAME, TITLE, ARTIST, ALBUM)],
                             [name, "Rootsong", "Brannoch", "Elder Grove"])

    def test_japanese_titles(self):
        title, artist = "夜に駆ける", "優里ﾊﾛｰ"
        for name, song, language in (
                ("01.mp3", mp3(TIT2=title, TPE1=artist), 2),
                ("01.flac", flac(TITLE=title, ARTIST=artist), 2),
                ("01.mp3", mp3("shift-jis", TIT2=title, TPE1=artist), JAPANESE)):
            record = self.scan(name, song, language=language)
            self.assertEqual((text(record, TITLE), text(record, ARTIST)), (title, artist))

    def test_only_the_title_differs_from_the_official_library(self):
        for name, song in (("01_02.mp3", mp3(TIT2="夜光前夜", TPE1="Fen", TALB="One", TCON="Folk")),
                           ("01_02.flac", flac(TITLE="Runes", ALBUM="One", GENRE="Folk"))):
            old, new = self.scan(name, song, official=True), self.scan(name, song)
            self.assertEqual(text(old, TITLE), name)  # the reason for this change
            self.assertNotEqual(text(new, TITLE), name)
            self.assertEqual((old[:TITLE], old[ARTIST:]), (new[:TITLE], new[ARTIST:]))

    def test_songs_stay_in_the_order_of_their_files_in_an_album(self):
        keys = [self.scan(f"01_0{number}.mp3", mp3(TIT2=title))[SORT_KEY]
                for number, title in enumerate(("Zephyr", "Moss", "Ash"), 1)]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(set(keys)), 3)

    def test_file_name_is_kept_without_a_title(self):
        for song in (mp3(), mp3(TPE1="Fen"), mp3(TIT2=""), mp3(TIT2="  "), flac(ARTIST="Fen")):
            name = "01_03.flac" if song[:1] == b"f" else "01_03.mp3"
            self.assertEqual(text(self.scan(name, song), TITLE), name)

    def test_a_file_that_does_not_open_gets_its_name_and_no_other_text(self):
        record = self.scan("01_04.mp3", None)
        self.assertEqual([text(record, place) for place in (TITLE, ARTIST, ALBUM, GENRE)],
                         ["01_04.mp3", "", "", ""])

    def test_long_titles_end_before_the_artist(self):
        for name, title in (("a.flac", "T" * 300), ("n" * 130 + ".flac", "")):
            record = self.scan(name, flac(TITLE=title, ARTIST="Fen"))
            self.assertLessEqual(len(text(record, TITLE)), 127)
            self.assertEqual(record[ARTIST - 2:ARTIST], b"\0\0")
            self.assertEqual(text(record, ARTIST), "Fen")


if __name__ == "__main__":
    unittest.main()
