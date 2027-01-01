"""Put the Terminus terminal font in the place of the official letters.

The official font has 33 bytes for each character: 16 rows of 16 pixels, then the width + 0x80.
"""
import struct
from pathlib import Path

TERMINUS = Path(__file__).resolve().parents[1] / "assets/fonts/terminus/ter-u16b.bdf"
FONT_POINTER, GLYPH_BYTES, ROWS, WIDTH = 0x80, 33, 16, 8
LOWER = 1  # rows, so that the letters stand nearer the line of the official ones
# Latin, Greek and Cyrillic letters with their accents, and punctuation. Other scripts stay.
REPLACED = (*range(0x20, 0x7F), *range(0xA0, 0x300), *range(0x370, 0x530),
            *range(0x1E00, 0x1F00), *range(0x2010, 0x2027), *range(0x20A0, 0x20C0))
# The official code measures the letters A to Z to set them close together. Two branches that
# skip this for other characters now always skip it, so all letters are equally wide.
SAME_WIDTH = ((0, 0x0306263A, "03d8", "03e0"), (0, 0x0306282C, "03d8", "03e0"))


def read_bdf(path):
    """{character: 16 rows of 8 pixels}"""
    glyphs, code, rows = {}, None, None
    for line in path.read_text(encoding="ascii").splitlines():
        word, _, rest = line.partition(" ")
        if word == "ENCODING":
            code = int(rest)
        elif word == "BBX" and rest != "8 16 0 -4":
            raise ValueError(f"character {code:#x} has an unexpected size")
        elif word == "BITMAP":
            rows = []
        elif word == "ENDCHAR":
            glyphs[code], rows = rows, None
        elif rows is not None:
            rows.append(int(line, 16))
    return glyphs


def add_font(image):
    start = image.word(FONT_POINTER)
    glyphs = read_bdf(TERMINUS)
    for code in REPLACED:
        if code not in glyphs:
            continue
        rows = glyphs[code]
        # A few accents use the top row and a few tails the bottom one: don't cut those tails.
        lower = 0 if rows[-LOWER:] != [0] * LOWER else LOWER
        rows = ([0] * lower + rows)[:ROWS]
        glyph = b"".join(struct.pack(">H", row << 8) for row in rows) + bytes([0x80 + WIDTH])
        place = start + GLYPH_BYTES * code
        image.data[place:place + GLYPH_BYTES] = glyph
