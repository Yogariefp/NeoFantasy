"""Compile the NeoFantasy Now Playing and put it in place of the official drawing functions."""
import numpy as np

import artwork
from compiler import compile_c, jump
from dapimage import to_565
from home import COVER_SIZE

NOW_MODULE = 27
OFFICIAL_PAINT, OFFICIAL_START = 0x0307EF4E, bytes.fromhex("2de9f04f")
# Only the official painter used the code in these places.
PLACES = ((0x0307E234, 0x0307E3F0), (0x0307E72C, 0x0307E7C0), (0x0307E8A4, 0x0307E986),
          (0x0307EF4E, 0x0307F1E0), (0x0307F1E8, 0x0307FB3A))
BACKGROUND, LIT_RUNES, TIME_DIGITS = 138, 108, 221  # 108: an unused 1x1 placeholder
COVER_LEFT, COVER_TOP = 58, 31
RUNE_TOP, RUNE_WIDTH, RUNE_HEIGHT, RUNE_ROWS = 30, 9, 14, 9
RUNE_COLUMNS = (4, 23, 42, 189, 208, 227)


def picture(lit):
    rows = [RUNE_TOP + RUNE_HEIGHT * row for row in range(RUNE_ROWS)]
    return to_565(artwork.as_array(artwork.now_playing(lit, RUNE_COLUMNS, rows,
                                                       (COVER_LEFT, COVER_TOP), COVER_SIZE)))


def add_now(image):
    header = f"""/* Written by tools/now.py. */
#include <stdint.h>
enum {{ BACKGROUND = {BACKGROUND}, LIT_RUNES = {LIT_RUNES}, TIME_DIGITS = {TIME_DIGITS},
       COVER_LEFT = {COVER_LEFT}, COVER_TOP = {COVER_TOP}, COVER_SIZE = {COVER_SIZE},
       RUNE_TOP = {RUNE_TOP}, RUNE_WIDTH = {RUNE_WIDTH}, RUNE_HEIGHT = {RUNE_HEIGHT},
       RUNE_ROWS = {RUNE_ROWS}, RUNE_COLUMNS = {len(RUNE_COLUMNS)},
       DIM_COLOR = {int(to_565(np.array(artwork.DEEP)))} }};
"""
    parts, entry = compile_c("now", "paint_now", header)
    offset, address, _ = image.module(NOW_MODULE)

    def place(where):
        return offset + where - address

    if image.data[place(OFFICIAL_PAINT):place(OFFICIAL_PAINT) + 4] != OFFICIAL_START:
        raise ValueError("unexpected Now Playing module")
    for start, code in parts.items():
        if not any(first <= start and start + len(code) <= end for first, end in PLACES):
            raise ValueError("the Now Playing code does not fit")
        image.data[place(start):place(start) + len(code)] = code
    image.data[place(OFFICIAL_PAINT):place(OFFICIAL_PAINT) + 4] = jump(OFFICIAL_PAINT, entry)
    image.set_pixels(BACKGROUND, picture(False))
    bottom = RUNE_TOP + RUNE_HEIGHT * RUNE_ROWS
    image.replace_placeholder(LIT_RUNES, picture(True)[:bottom])
    return {hex(start): len(code) for start, code in parts.items()}
