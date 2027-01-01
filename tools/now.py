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
BACKGROUND, TIME_DIGITS = 138, 221
CONTROL_ROW, SECOND_ROW = 155, 156
# The official controls are 1 to 5 on one page and 6 to 10 on another. Now all are in one row:
# 1 play mode, 2 favourite, 3 previous, 4 play, 5 next, 6 lyrics, 7 details.
ONE_ROW = (
    (21, 0x0307D168, "0321", "0421"),  # start with play
    (27, 0x03080130, "052a", "072a"),  # the wheel stops at 7
    (27, 0x03080134, "0520", "0720"),
    (27, 0x030801F4, "052a", "072a"),
    (27, 0x030803D0, "0128", "0b28"),  # leave the page: the player has a button for it
    (27, 0x030803D4, "0228", "0328"),
    (27, 0x030803DA, "0328", "0428"),
    (27, 0x030803DE, "0428", "0528"),
    (27, 0x030803E4, "0528", "0c28"),  # the two arrows between the pages
    (27, 0x030803E8, "0628", "0d28"),
    (27, 0x030803EC, "0728", "0128"),
    (27, 0x030803F4, "0828", "0228"),
    (27, 0x030803F8, "0928", "0628"),
    (27, 0x030803FC, "0a28", "0728"))
COVER_LEFT, COVER_TOP = 58, 31
ART_TOP = 30


def picture():
    return to_565(artwork.as_array(artwork.now_playing((COVER_LEFT, COVER_TOP), COVER_SIZE)))


def control_row(image):
    """The quiet buttons, moved from the two official rows into one."""
    row = np.zeros((32, 240), np.uint16)
    for place, (index, left) in enumerate(((SECOND_ROW, 54), (SECOND_ROW, 104), (CONTROL_ROW, 54),
                                           (CONTROL_ROW, 104), (CONTROL_ROW, 154),
                                           (SECOND_ROW, 154), (SECOND_ROW, 204))):
        start = 2 + 34 * place
        row[:, start:start + 32] = image.pixels(index)[:, left:left + 32]
    return row


def add_now(image):
    header = f"""/* Written by tools/now.py. */
#include <stdint.h>
enum {{ BACKGROUND = {BACKGROUND}, TIME_DIGITS = {TIME_DIGITS},
       CONTROL_ROW = {CONTROL_ROW},
       COVER_LEFT = {COVER_LEFT}, COVER_TOP = {COVER_TOP}, COVER_SIZE = {COVER_SIZE},
       ART_TOP = {ART_TOP},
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
    image.set_pixels(BACKGROUND, picture())
    image.set_pixels(CONTROL_ROW, control_row(image))
    return {hex(start): len(code) for start, code in parts.items()}
