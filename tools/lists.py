"""Compile the NeoFantasy lists and add them to the three official modules that show lists."""
import struct

import numpy as np

import artwork
from compiler import compile_c, jump
from dapimage import to_565

# module: (official drawing function, its first bytes)
LISTS = {22: 0x0307D950, 23: 0x0307E5C2, 31: 0x0307E8F2}
OFFICIAL_START = bytes.fromhex("2de9")  # push.w
CODE_START, CODE_END = 0x0307EE50, 0x03080B54


ICONS = ("song", "person", "book", "realm", "chest", "star", "play")


def rows_header(names):
    """The icons and colours that firmware/rows.h needs."""
    icons = [artwork.icon_rows(name) for name in names]
    rows = ",\n    ".join("{" + ", ".join(map(hex, icon)) + "}" for icon in icons)
    line = artwork.mix((0, 0, 0), artwork.GEM, 0.25)
    return f"""/* Written by tools/lists.py. */
#include <stdint.h>
enum {{ {", ".join(name.upper() for name in names)} }};
enum {{ LINE_COLOR = {int(to_565(np.array(line)))} }};
static const uint16_t icons[][16] = {{
    {rows}}};
"""


def add_lists(image):
    parts, _ = compile_c("list", "paint_list", rows_header(ICONS))
    (start, code), = parts.items()
    if start != CODE_START or start + len(code) > CODE_END:
        raise ValueError("the list code does not fit")
    for (number, paint), entry in zip(LISTS.items(), struct.unpack_from("<3I", code)):
        offset, address, length = image.module(number)
        module = bytearray(image.data[offset:offset + length])
        place = paint - address
        if module[place:place + 2] != OFFICIAL_START or address + length > CODE_START:
            raise ValueError(f"unexpected list module {number}")
        module[place:place + 4] = jump(paint, entry & ~1)
        image.move_module(number, bytes(module.ljust(start - address, b"\0") + code))
    return len(code)
