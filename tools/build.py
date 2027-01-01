"""Build the NeoFantasy update image from the official DAP Neo V1.37 image.

    python tools/build.py stock/DP3_V137.img release
"""
import argparse
import hashlib
import struct
from pathlib import Path

import numpy as np

import artwork
from dapimage import DapImage, to_565, to_rgb
from font import LETTER_KIND, SAME_WIDTH, add_font, add_letters
from home import add_home
from lists import add_lists
from lock import add_lock, with_sleeping_ring
from names import LANGUAGES
from now import ONE_ROW, add_now
from settings import add_bluetooth, add_settings

SLOT_BYTES, SLOT_TEXT = 258, 58
KEY = 0xF800  # shown as transparent
VERSION, RELEASE = 225, "1.0"
BUILD_DATE = (0x2027, 0x0101)
SHARED_PARTS = (0, 5, 11, *range(38, 40), 125, 126)
DARK_PARTS = tuple(range(129, 293))
# Battery pictures keep their warning colours.
BATTERIES = (137, *range(145, 155))
WALLPAPERS, PICKER = (2, 3, 4), (12, 13, 14, 15)
CHARGING = (6, 7, 8, 9, 10)
CLOCK, CLOCK_ACCENT = tuple(range(16, 27)), tuple(range(27, 38))
SPINNER = tuple(range(209, 218))
BOOT, FAREWELL = 127, 128
MESSAGE, QUESTION, LOW_BATTERY, BUTTONS = 193, 203, 137, (135, 136)
# Now Playing and its controls stood on dark grey. Now they stand on black.
ON_BLACK, GREY = (*range(155, 182), 220), 0x10A2
# movw r0, #colour: the accent of the dark theme.
ACCENT_CODE = {0x3EC9C: 0xF220}
# The two places that choose the theme: reading the saved settings, and the settings menu.
# (module, address, official code, new code)
DARK_ONLY = ((1, 0x0307E214, "94f8d802", "002000bf"),  # movs r0, #0; nop
             (32, 0x0307E868, "84f8d852", "aff30080"))  # nop.w
# The official library reads the title tag, then stores the file name as the title instead.
# The new code stores the file name only if there is no title. Albums are still sorted by file name.
LIBRARY_TITLES = (
    # Clear the tags before asking whether the file opened, not after. Otherwise a file that
    # can't be opened would get whatever was in memory as its title.
    (38, 0x0307EE54, "0098401c1cd00df114094ff4ab614846d5f7ffff",
     "0df114094ff4ab614846d6f702f80098401c15d0"),
    # This loop prepared sort keys that are always replaced later, so its place is free:
    #   if (title[0] <= ' ') copy_memory(title, file_name, 256);
    #   title[127] = 0;
    (38, 0x0307EEE8, "0020302233f81010002907bf04eb4001a1f8082504eb400cacf80815401c0428f0d3",
     "b4f80001202806d84ff48072214604f58070d5f79bff0020a4f8fe0105ab302200bf"),
    # No longer copy the file name over the title: nop.w three times, then nop.
    (38, 0x0307EF52, "4ff48072214604f58070d5f76aff", "aff30080aff30080aff3008000bf"))


def movw(register, value):
    first = 0xF240 | value >> 12 | (value >> 11 & 1) << 10
    return struct.pack("<HH", first, (value >> 8 & 7) << 12 | register << 8 | value & 0xFF)


def accent():
    return int(to_565(np.array(artwork.GEM)))


def rename_menus(image):
    table = image.text_offset
    for language, names in LANGUAGES.items():
        block = table + image.word(table + 2 + 4 * language)
        for entry, (old, new) in names.items():
            start = block + entry * SLOT_BYTES + SLOT_TEXT
            end = start + SLOT_BYTES - SLOT_TEXT
            current = image.data[start:end].decode("utf-16-le").split("\0")[0]
            if current != old:
                raise ValueError(f"text {entry} is {current!r}, expected {old!r}")
            image.data[start:end] = new.encode("utf-16-le").ljust(end - start, b"\0")


def recolor(pixels):
    """Turn orange into emerald and tint light greys. Dark fills must stay as they are."""
    rgb = to_rgb(pixels).astype(np.float64)
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    key = pixels == KEY
    light = rgb.max(-1) / 255
    grey = rgb.max(-1) - rgb.min(-1) < 24
    orange = (red > 60) & (red > green * 1.35) & (blue < green * 0.8 + 12) & ~key
    result = rgb.copy()
    # Edges of orange shapes blend to white or to the dark background, so mix the same way.
    whiteness = (blue / np.maximum(red, 1))[..., None]
    result[orange] = (light[..., None] * ((1 - whiteness) * np.array(artwork.GEM)
                                          + whiteness * 255))[orange]
    soft = grey & (light > 0.35) & ~key
    result[soft] = (light[..., None] * np.array(artwork.LIGHT) / max(artwork.LIGHT) * 255)[soft]
    output = to_565(np.clip(result, 0, 255).astype(np.uint8))
    output[output == KEY] = KEY + 1
    untouched = key | ~(orange | soft)
    output[untouched] = pixels[untouched]
    return output


def paint(image):
    def put(index, picture):
        image.set_pixels(index, to_565(artwork.as_array(picture)))

    for index in SHARED_PARTS + DARK_PARTS:
        if index not in BATTERIES and image.pictures[index].width > 1:
            image.set_pixels(index, recolor(image.pixels(index)))

    wallpapers = [with_sleeping_ring(wallpaper) for wallpaper in
                  (artwork.castle(), artwork.rune_rain(), artwork.dragon())]
    for index, wallpaper in zip(WALLPAPERS, wallpapers):
        put(index, wallpaper)
    for number, index in enumerate(PICKER):
        put(index, artwork.wallpaper_picker(number, to_rgb(image.pixels(index)), wallpapers))

    put(BOOT, artwork.boot())
    put(FAREWELL, artwork.farewell())
    put(MESSAGE, artwork.message())
    put(QUESTION, artwork.question())
    put(LOW_BATTERY, artwork.low_battery(to_rgb(image.pixels(LOW_BATTERY))))
    for chosen, index in enumerate(BUTTONS):
        put(index, artwork.button(chosen))
    for level, index in enumerate(CHARGING):
        put(index, artwork.potion(level))
    for frame, index in enumerate(SPINNER):
        put(index, artwork.spinner(frame, tuple(map(int, to_rgb(image.pixels(index))[0, 0])),
                                   artwork.LIGHT))
    for indexes, color in ((CLOCK, artwork.LIGHT), (CLOCK_ACCENT, artwork.GEM)):
        for text, index in zip("0123456789:", indexes):
            picture = image.pictures[index]
            rgb, drawn = artwork.clock_digit(text, picture.width, picture.height, color)
            image.set_pixels(index, np.where(drawn, to_565(rgb), KEY).astype(np.uint16))
    for index in ON_BLACK:
        pixels = image.pixels(index)
        pixels[pixels == GREY] = 0
        image.set_pixels(index, pixels)


def set_accent(image):
    for offset, stock_color in ACCENT_CODE.items():
        if image.data[offset:offset + 4] != movw(0, stock_color):
            raise ValueError(f"unexpected code at {offset:#x}")
        image.data[offset:offset + 4] = movw(0, accent())


def change_code(image, changes):
    for module, address, old, new in changes:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        offset, start, _ = image.module(module)
        offset += address - start
        if len(old) != len(new) or image.data[offset:offset + len(old)] != old:
            raise ValueError(f"unexpected code at {address:#x}")
        image.data[offset:offset + len(old)] = new


def build(stock_path):
    image = DapImage.open_stock(stock_path)
    rename_menus(image)
    paint(image)
    set_accent(image)
    change_code(image, DARK_ONLY + LIBRARY_TITLES + SAME_WIDTH + LETTER_KIND + ONE_ROW)
    add_font(image)
    add_home(image)
    add_lock(image)
    add_letters(image)
    add_now(image)
    add_lists(image)
    add_settings(image, f"{RELEASE} (V{VERSION})")
    add_bluetooth(image)
    struct.pack_into("<HH", image.data, 0, *BUILD_DATE)
    data = image.finish()
    if not DapImage(data).is_valid():
        raise ValueError("the finished image failed its own check")
    return data


def main():
    parser = argparse.ArgumentParser(description="Build a NeoFantasy update image.")
    parser.add_argument("stock", type=Path, help="the official V1.37 update file")
    parser.add_argument("folder", type=Path, help="where to save the result")
    options = parser.parse_args()
    data = build(options.stock)
    options.folder.mkdir(parents=True, exist_ok=True)
    output = options.folder / f"DP3_V{VERSION}.IMG"
    output.write_bytes(data)
    checksum = f"{hashlib.sha256(data).hexdigest()}  {output.name}\n"
    (options.folder / "SHA256SUMS.txt").write_text(checksum, newline="\n")
    print(checksum, end="")


if __name__ == "__main__":
    main()
