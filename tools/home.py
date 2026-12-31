"""Compile the NeoFantasy home screen and add it to the official home module.

The new code goes after the official module in memory, past the space where the updater loads its
flash writer. One jump at the start of the official drawing function leads to it.
"""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import artwork
from dapimage import to_565

FIRMWARE = Path(__file__).resolve().parents[1] / "firmware"
HOME_MODULE = 21
OFFICIAL_PAINT, OFFICIAL_START = 0x0307DD50, bytes.fromhex("2de9f04f")
CODE_START, CODE_END = 0x0307E960, 0x03080B54
COVER = 100  # an unused 1x1 placeholder in the official file
COVER_SIZE = 124
RUNE_SIZE, RUNE_HEIGHT = (9, 14), 14
RAIN_LEVELS = 6


def rune_rows(rune):
    glyph = Image.new("1", RUNE_SIZE)
    artwork.draw_rune(ImageDraw.Draw(glyph), rune, 0, 0, 2, 1)
    return [sum(1 << x for x, on in enumerate(row) if on) for row in np.asarray(glyph)]


def rain_colors():
    trail = [artwork.mix((0, 0, 0), artwork.GEM, 1 - 0.85 * level / (RAIN_LEVELS - 2))
             for level in range(RAIN_LEVELS - 1)]
    return [int(to_565(np.array(color))) for color in (artwork.LIGHT, *trail)]


def art_header():
    runes = ",\n    ".join("{" + ", ".join(map(hex, rune_rows(rune))) + "}"
                           for rune in range(len(artwork.RUNES)))
    return f"""/* Written by tools/home.py. */
#include <stdint.h>
enum {{ RUNE_COUNT = {len(artwork.RUNES)}, RUNE_HEIGHT = {RUNE_HEIGHT}, RAIN_LEVELS = {RAIN_LEVELS},
       COVER = {COVER} }};
static const uint16_t runes[RUNE_COUNT][RUNE_HEIGHT] = {{
    {runes}}};
static const uint16_t rain_colors[RAIN_LEVELS] = {{{", ".join(map(hex, rain_colors()))}}};
"""


def compile_home():
    """Return the code for CODE_START and the address of paint_home."""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "art.h").write_text(art_header())
        output = folder / "home.elf"
        subprocess.run(
            [sys.executable, "-m", "ziglang", "cc", "-target", "thumb-freestanding-eabi",
             "-mcpu=cortex_m3", "-Os", "-std=c11", "-Wall", "-Wextra", "-Werror", "-ffreestanding",
             "-fno-sanitize=all", "-fno-stack-protector", "-fno-unwind-tables", "-nostdlib",
             "-I", str(folder), "-I", str(FIRMWARE), f"-Wl,-T,{FIRMWARE / 'home.ld'}",
             "-Wl,-e,paint_home", "-o", str(output), str(FIRMWARE / "home.c")], check=True)
        elf = output.read_bytes()
    entry, headers = struct.unpack_from("<II", elf, 24)
    size, count = struct.unpack_from("<HH", elf, 42)
    code = bytearray()
    for number in range(count):
        kind, offset, address, _, stored, length = struct.unpack_from("<6I", elf,
                                                                      headers + size * number)
        if kind != 1 or not length:
            continue
        if stored != length or address < CODE_START:
            raise ValueError("the home code must be stored in full")
        code = code.ljust(address - CODE_START, b"\0") + elf[offset:offset + stored]
    if CODE_START + len(code) > CODE_END:
        raise ValueError(f"the home code is {CODE_START + len(code) - CODE_END} bytes too long")
    return bytes(code), entry & ~1


def jump(source, target):
    """A Thumb-2 B.W instruction."""
    distance = target - source - 4
    sign = distance >> 31 & 1
    j1, j2 = (1 ^ (distance >> bit & 1) ^ sign for bit in (23, 22))
    return struct.pack("<HH", 0xF000 | sign << 10 | distance >> 12 & 0x3FF,
                       0x9000 | j1 << 13 | j2 << 11 | distance >> 1 & 0x7FF)


def add_home(image):
    offset, address, length = image.module(HOME_MODULE)
    module = bytearray(image.data[offset:offset + length])
    paint = OFFICIAL_PAINT - address
    if module[paint:paint + 4] != OFFICIAL_START or address + length > CODE_START:
        raise ValueError("unexpected home module")
    code, entry = compile_home()
    module[paint:paint + 4] = jump(OFFICIAL_PAINT, entry)
    image.move_module(HOME_MODULE, bytes(module).ljust(CODE_START - address, b"\0") + code)
    image.replace_placeholder(COVER, to_565(artwork.as_array(artwork.cover(COVER_SIZE))))
    return len(code)
