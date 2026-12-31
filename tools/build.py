"""Build the NeoFantasy update image from the official DAP Neo V1.37 image.

    python tools/build.py stock/DP3_V137.img build/DP3_V201.IMG
"""
import hashlib
import struct
import sys
from pathlib import Path

import numpy as np

import artwork
from dapimage import DapImage, to_565, to_rgb
from names import NAMES

ENGLISH = 2
SLOT_BYTES, SLOT_TEXT = 258, 58
KEY = 0xF800  # shown as transparent
STOCK_ACCENT = 0xF220
ACCENT = int(to_565(np.array(artwork.EMERALD)))
BUILD_DATE = (0x2026, 0x1231)
DARK_PARTS = range(129, 293)
SHARED_PARTS = tuple(range(0, 1)) + (5, 11) + tuple(range(16, 40)) + (125, 126, 128)
BATTERIES = range(145, 155)
WALLPAPERS, PICKER = (2, 3, 4), (12, 13, 14, 15)
BOOT, ALBUM = 127, 138
ALBUM_SQUARE = (22, 35, 146)
# movw r0, #0xF220: the dark theme's accent, set at start-up and again when the theme changes.
ACCENT_CODE = (0x3EC9C, 0x3F63C)


def movw(register, value):
    first = 0xF240 | value >> 12 | (value >> 11 & 1) << 10
    return struct.pack("<HH", first, (value >> 8 & 7) << 12 | register << 8 | value & 0xFF)


def rename_menus(image):
    table = image.text_offset
    block = table + image.word(table + 2 + 4 * ENGLISH)
    for entry, (old, new) in NAMES.items():
        start = block + entry * SLOT_BYTES + SLOT_TEXT
        end = start + SLOT_BYTES - SLOT_TEXT
        current = image.data[start:end].decode("utf-16-le").split("\0")[0]
        if current != old:
            raise ValueError(f"text {entry} is {current!r}, expected {old!r}")
        image.data[start:end] = new.encode("utf-16-le").ljust(end - start, b"\0")


def recolor(pixels):
    """Turn orange into emerald and light greys into mint. Dark fills must stay as they are."""
    rgb = to_rgb(pixels).astype(np.float64)
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    key = pixels == KEY
    light = rgb.max(-1) / 255
    grey = rgb.max(-1) - rgb.min(-1) < 24
    orange = (red > 60) & (red > green * 1.35) & (blue < green * 0.8 + 12) & ~key
    result = rgb.copy()
    # Edges of orange shapes blend to white or to the dark background, so mix the same way.
    whiteness = (blue / np.maximum(red, 1))[..., None]
    result[orange] = (light[..., None] * ((1 - whiteness) * np.array(artwork.EMERALD)
                                          + whiteness * 255))[orange]
    soft = grey & (light > 0.35) & ~key
    result[soft] = (light[..., None] * np.array(artwork.MINT) / max(artwork.MINT) * 255)[soft]
    output = to_565(np.clip(result, 0, 255).astype(np.uint8))
    output[output == KEY] = KEY + 1
    untouched = key | ~(orange | soft)
    output[untouched] = pixels[untouched]
    return output


def paint(image):
    for index in (*SHARED_PARTS, *DARK_PARTS):
        if index not in BATTERIES and image.pictures[index].width > 1:
            image.set_pixels(index, recolor(image.pixels(index)))
    wallpapers = (artwork.castle(), artwork.rune_rain(), artwork.dragon())
    for index, wallpaper in zip(WALLPAPERS, wallpapers):
        image.set_pixels(index, to_565(artwork.as_array(wallpaper)))
    for number, index in enumerate(PICKER):
        sheet = artwork.wallpaper_picker(number, to_rgb(image.pixels(index)), wallpapers)
        image.set_pixels(index, to_565(artwork.as_array(sheet)))
    image.set_pixels(BOOT, to_565(artwork.as_array(artwork.boot())))
    x, y, size = ALBUM_SQUARE
    album = image.pixels(ALBUM)
    album[y:y + size, x:x + size] = to_565(artwork.as_array(artwork.cover(size)))
    image.set_pixels(ALBUM, album)


def set_accent(image):
    for offset in ACCENT_CODE:
        if image.data[offset:offset + 4] != movw(0, STOCK_ACCENT):
            raise ValueError(f"unexpected code at {offset:#x}")
        image.data[offset:offset + 4] = movw(0, ACCENT)


def build(stock_path):
    image = DapImage.open_stock(stock_path)
    rename_menus(image)
    paint(image)
    set_accent(image)
    struct.pack_into("<HH", image.data, 0, *BUILD_DATE)
    data = image.finish()
    if not DapImage(data).is_valid():
        raise ValueError("the finished image failed its own check")
    return data


def main():
    stock, output = map(Path, sys.argv[1:3])
    data = build(stock)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    print(f"{output}  {len(data)} bytes  SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
