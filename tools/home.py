"""Compile the NeoFantasy home screen and add it to the official home module.

The new code goes after the official module in memory, past the space where the updater loads its
flash writer. Two jumps lead to it: one from the official drawing function, one where it reads buttons.
"""
import struct

import numpy as np
from PIL import Image, ImageDraw

import artwork
from compiler import compile_c, jump
from dapimage import to_565

HOME_MODULE = 21
OFFICIAL_PAINT, OFFICIAL_START = 0x0307DD50, bytes.fromhex("2de9f04f")
READ_BUTTON, OFFICIAL_READ = 0x0307DACA, jump(0x0307DACA, 0x03061B16, call=True)
CODE_START, CODE_END = 0x0307E960, 0x03080B54
COVER = 100  # an unused 1x1 placeholder in the official file
COVER_SIZE = 124
RUNE_SIZE, RUNE_HEIGHT = (9, 14), 14
RAIN_LEVELS = 6
PAGE_BANDS = 6


def rune_rows(rune):
    glyph = Image.new("1", RUNE_SIZE)
    artwork.draw_rune(ImageDraw.Draw(glyph), rune, 0, 0, 2, 1)
    return [sum(1 << x for x, on in enumerate(row) if on) for row in np.asarray(glyph)]


def rain_colors():
    trail = [artwork.mix((0, 0, 0), artwork.GEM, 1 - 0.85 * level / (RAIN_LEVELS - 2))
             for level in range(RAIN_LEVELS - 1)]
    return [int(to_565(np.array(color))) for color in (artwork.LIGHT, *trail)]


def page_colors():
    """Across the turning page: a bright edge, then the paper bending into shadow."""
    paper = artwork.mix((8, 20, 14), artwork.GEM, 0.55)
    shades = [artwork.LIGHT, *(artwork.mix(paper, (0, 0, 0), band * 0.17)
                               for band in range(PAGE_BANDS - 1))]
    return [int(to_565(np.array(color))) for color in shades]


def art_header():
    runes = ",\n    ".join("{" + ", ".join(map(hex, rune_rows(rune))) + "}"
                           for rune in range(len(artwork.RUNES)))
    return f"""/* Written by tools/home.py. */
#include <stdint.h>
enum {{ RUNE_COUNT = {len(artwork.RUNES)}, RUNE_HEIGHT = {RUNE_HEIGHT}, RAIN_LEVELS = {RAIN_LEVELS},
       COVER = {COVER}, PAGE_BANDS = {PAGE_BANDS},
       PAGE_INK = {int(to_565(np.array(artwork.mix(artwork.NIGHT, artwork.GEM, 0.25))))} }};
static const uint16_t page_colors[PAGE_BANDS] = {{{", ".join(map(hex, page_colors()))}}};
static const uint16_t runes[RUNE_COUNT][RUNE_HEIGHT] = {{
    {runes}}};
static const uint16_t rain_colors[RAIN_LEVELS] = {{{", ".join(map(hex, rain_colors()))}}};
"""


def add_home(image):
    offset, address, length = image.module(HOME_MODULE)
    module = bytearray(image.data[offset:offset + length])
    paint = OFFICIAL_PAINT - address
    if module[paint:paint + 4] != OFFICIAL_START or address + length > CODE_START:
        raise ValueError("unexpected home module")
    parts, _ = compile_c("home", "paint_home", art_header())
    paint_home, next_button = struct.unpack_from("<II", parts[CODE_START])
    if min(parts) < CODE_START or max(start + len(code) for start, code in parts.items()) > CODE_END:
        raise ValueError("the home code does not fit")
    module[paint:paint + 4] = jump(OFFICIAL_PAINT, paint_home & ~1)
    read = READ_BUTTON - address
    if module[read:read + 4] != OFFICIAL_READ:
        raise ValueError("unexpected home button code")
    module[read:read + 4] = jump(READ_BUTTON, next_button & ~1, call=True)
    for start, code in sorted(parts.items()):
        module = module.ljust(start - address, b"\0") + code
    image.move_module(HOME_MODULE, bytes(module))
    image.replace_placeholder(COVER, to_565(artwork.as_array(artwork.cover(COVER_SIZE))))
