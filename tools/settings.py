"""Compile the NeoFantasy settings and Bluetooth list and add them to their official modules."""
import struct

import numpy as np

import artwork
from compiler import compile_c, jump
from dapimage import to_565
from lists import rows_header

SETTINGS_MODULE, BLUETOOTH_MODULE = 32, 81
PAINT_SETTINGS, PAINT_PAGE, PAINT_DEVICES = 0x0307D292, 0x0307F544, 0x0307D4A2
PAGE_POINTER = 0x030247F0  # where the module's data holds the address of PAINT_PAGE
OFFICIAL_START = bytes.fromhex("2de9")  # push.w
FREE_END = 0x03080B54  # the tag reader begins here
# Only the official drawing functions used the code in these places. The last one is past the end.
SETTINGS_PLACES = ((0x0307D2F8, 0x0307D7B8), (0x0307F014, 0x0307F354), (0x0307F35C, 0x0307FA48),
                   (0x030804AC, FREE_END))
BLUETOOTH_PLACES = ((0x0307E7F0, FREE_END),)
SETTINGS_ICONS = ("song", "book", "realm", "chest", "gear", "loop", "horn", "bindrune", "lens",
                  "scales", "bars", "flame", "castle", "hourglass", "moon", "sun", "bolt", "shield",
                  "asleep", "lit")


def put_parts(image, number, parts, places, jumps):
    """Store a module again with our code in these places and with jumps to it."""
    offset, address, length = image.module(number)
    module = bytearray(image.data[offset:offset + length])
    for start, code in parts.items():
        if not any(first <= start and start + len(code) <= end for first, end in places):
            raise ValueError(f"the code for module {number} does not fit")
        end = start - address + len(code)
        module.extend(bytes(max(0, end - len(module))))
        module[start - address:end] = code
    for paint, entry in jumps:
        place = paint - address
        if image.data[offset + place:offset + place + 2] != OFFICIAL_START:
            raise ValueError(f"unexpected code in module {number}")
        module[place:place + 4] = jump(paint, entry & ~1)
    image.move_module(number, bytes(module))


def add_settings(image, version):
    header = rows_header(SETTINGS_ICONS) + f"""
#define NEOFANTASY_VERSION "V{version}"
enum {{ DIM_COLOR = {int(to_565(np.array(artwork.DEEP)))} }};
"""
    parts, _ = compile_c("settings", "paint_settings", header)
    settings, page = struct.unpack_from("<2I", parts[SETTINGS_PLACES[-1][0]])
    put_parts(image, SETTINGS_MODULE, parts, SETTINGS_PLACES, [(PAINT_SETTINGS, settings)])
    # The code for the pages takes the place of the official function, so there is no jump to it.
    place = image.module_data(SETTINGS_MODULE, PAGE_POINTER)
    if image.word(place) != PAINT_PAGE | 1:
        raise ValueError("unexpected settings module")
    struct.pack_into("<I", image.data, place, page)


def add_bluetooth(image):
    parts, entry = compile_c("bluetooth", "paint_devices", rows_header(("bindrune",)))
    put_parts(image, BLUETOOTH_MODULE, parts, BLUETOOTH_PLACES, [(PAINT_DEVICES, entry)])
