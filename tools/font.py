"""Put JetBrains Mono in the place of the official letters, with smooth edges.

The official font has 33 bytes for each character: 16 rows of 16 pixels that are on or off, then
the width + 0x80. Our letters are 8 pixels wide and use the same 32 bytes for four shades. The
width 0x10 marks them for firmware/letter.c; the official code takes it as 8 pixels.
"""
import struct
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from compiler import compile_c

LETTERS = Path(__file__).resolve().parents[1] / "assets/fonts/jetbrains-mono/JetBrainsMono-Medium.ttf"
SIZE, BASELINE = 13, 13  # pixels; rows above the line the letters stand on
FONT_POINTER, GLYPH_BYTES, ROWS, WIDTH, SMOOTH = 0x80, 33, 16, 8, 0x10
# Latin, Greek and Cyrillic letters with their accents, and punctuation. Other scripts stay.
REPLACED = (*range(0x20, 0x7F), *range(0xA0, 0x300), *range(0x370, 0x530),
            *range(0x1E00, 0x1F00), *range(0x2010, 0x2027), *range(0x20A0, 0x20C0))
# Japanese characters that the official font leaves blank, and the ones it has that look the same.
# Half-width katakana become full-width ones. The two voice marks would otherwise be combining.
COPIED = {code: ord(unicodedata.normalize("NFKC", chr(code))) for code in range(0xFF61, 0xFF9E)}
COPIED |= {0xFF9E: 0x309B, 0xFF9F: 0x309C, 0x301C: 0xFF5E, 0x2212: 0xFF0D}
# The official code measures the letters A to Z to set them close together. Two branches that
# skip this for other characters now always skip it, so all letters are equally wide.
SAME_WIDTH = ((0, 0x0306263A, "03d8", "03e0"), (0, 0x0306282C, "03d8", "03e0"))
# Letters are drawn as bitmaps of kind 2, which only letter.c knows, no longer of kind 1.
LETTER_KIND = ((0, 0x030626F8, "0120", "0220"),  # movs r0, #2
               (0, 0x03063362, "012822d0", "022822d9"))  # cmp r0, #2; bls
PLACES = ((0x030633AC, 0x03063444), (0x03063E06, 0x03063E5E), (0x03065DE8, 0x03065E20))


def _missing(font):
    """How the font draws a character that it doesn't have."""
    return bytes(font.getmask("\uffff"))


def draw_letters():
    """{character: 16 rows of 8 shades from 0 to 3}"""
    font, letters = ImageFont.truetype(str(LETTERS), SIZE), {}
    missing = _missing(font)
    for code in REPLACED:
        if bytes(font.getmask(chr(code))) == missing:
            continue
        picture = Image.new("L", (WIDTH, ROWS))
        ImageDraw.Draw(picture).text((0, BASELINE), chr(code), 255, font, anchor="ls")
        letters[code] = np.rint(np.asarray(picture) / 255 * 3).astype(int)
    return letters


def add_font(image):
    start = image.word(FONT_POINTER)
    for code in range(0x10000):  # a few official characters have our mark; 0x88 is as wide
        if image.data[start + GLYPH_BYTES * code + 32] == SMOOTH:
            image.data[start + GLYPH_BYTES * code + 32] = 0x80 + WIDTH
    for code, same in COPIED.items():
        target, source = (start + GLYPH_BYTES * number for number in (code, same))
        if any(image.data[target:target + 32]) or not any(image.data[source:source + 32]):
            raise ValueError(f"unexpected character {code:#x} or {same:#x}")
        image.data[target:target + GLYPH_BYTES] = image.data[source:source + GLYPH_BYTES]
    for code, shades in draw_letters().items():
        rows = (sum(int(shade) << 14 - 2 * column for column, shade in enumerate(row))
                for row in shades)
        place = start + GLYPH_BYTES * code
        image.data[place:place + GLYPH_BYTES] = struct.pack(">16HB", *rows, SMOOTH)


def add_letters(image):
    """Add the code that draws them. The lock screen must be in place already."""
    parts, entry = compile_c("letter", "enter_letter", "")
    if entry != PLACES[0][0] or sorted(parts) != [start for start, _ in PLACES]:
        raise ValueError("unexpected letter code")
    offset, address, _ = image.module(0)
    for start, end in PLACES:
        if start + len(parts[start]) > end:
            raise ValueError("the letter code does not fit")
        image.data[offset + start - address:offset + start - address + len(parts[start])] = parts[start]
