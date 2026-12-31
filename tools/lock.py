"""The unlocking runes: their pictures, and the code that replaces the official lock screen."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import artwork
from compiler import compile_c
from dapimage import to_565

KEY = 0xF800
CENTER_X, CENTER_Y, RADIUS, HALF_BAND = 120, 196, 74, 17
SEAL_RADIUS = 31
RUNES, STEPS, SMOOTH = 12, 6, 4
RING_PART, SEAL = 101, 107  # unused 1x1 placeholders in the official file
PAINT, PAINT_END = 0x03065B62, 0x03065FD4
PAINT_START = bytes.fromhex("2de9f04f")
SHARED_WORDS = 0x03065E20, 0x03065E28  # read by the function before
# The wheel code opens the lock at once after six steps. Now lock.c does it, after the animation.
OFFICIAL_UNLOCK, NEVER = (0x03061C4A, bytes.fromhex("10d3")), bytes.fromhex("10e0")


def _distance():
    y, x = np.mgrid[:artwork.HEIGHT, :artwork.WIDTH]
    return np.hypot(x + 0.5 - CENTER_X, y + 0.5 - CENTER_Y), \
        (np.degrees(np.arctan2(y + 0.5 - CENTER_Y, x + 0.5 - CENTER_X)) + 90) % 360


def ring(awake):
    """The whole ring on a dark ground, asleep or awake."""
    size = artwork.WIDTH * SMOOTH, artwork.HEIGHT * SMOOTH
    picture = Image.new("RGB", size, artwork.NIGHT)
    draw = ImageDraw.Draw(picture)
    dim = artwork.mix(artwork.NIGHT, artwork.GEM, 0.6)
    line, rune = (artwork.GEM, artwork.LIGHT) if awake else (dim, dim)

    def circle(radius, color, width):
        draw.ellipse([(center + side * radius) * SMOOTH for side in (-1, 1)
                      for center in (CENTER_X, CENTER_Y)], outline=color, width=width)

    for radius in (RADIUS + HALF_BAND - 1, RADIUS - HALF_BAND + 1):
        circle(radius, line, 2 * SMOOTH if awake else SMOOTH)
    for number in range(RUNES):
        angle = math.tau * (number + 0.5) / RUNES - math.pi / 2
        x, y = CENTER_X + RADIUS * math.cos(angle), CENTER_Y + RADIUS * math.sin(angle)
        artwork.draw_rune(draw, number % len(artwork.RUNES), (x - 5) * SMOOTH, (y - 8) * SMOOTH,
                          2.6 * SMOOTH, rune, 2 * SMOOTH)
    seal = artwork.GOLD if awake else dim
    circle(SEAL_RADIUS - 2, seal, 2 * SMOOTH)
    artwork.draw_rune(draw, 3, (CENTER_X - 9) * SMOOTH, (CENTER_Y - 14) * SMOOTH, 4.6 * SMOOTH,
                      seal, 3 * SMOOTH)
    picture = picture.resize((artwork.WIDTH, artwork.HEIGHT), Image.LANCZOS)
    if awake:
        glow = picture.filter(ImageFilter.GaussianBlur(4))
        picture = Image.fromarray(np.maximum(np.asarray(picture),
                                             (np.asarray(glow) * 0.8).astype(np.uint8)))
    return np.asarray(picture)


def _shapes():
    distance, angle = _distance()
    band = abs(distance - RADIUS) <= HALF_BAND
    parts = [band & (angle // (360 / STEPS) == part) for part in range(STEPS)]
    return parts, distance <= SEAL_RADIUS


def with_sleeping_ring(wallpaper):
    """Carve the sleeping ring into a wallpaper."""
    parts, seal = _shapes()
    picture = artwork.as_array(wallpaper).copy()
    shape = np.any(parts, axis=0) | seal
    picture[shape] = ring(False)[shape]
    return Image.fromarray(picture)


def _cut(picture, shape):
    rows, columns = np.flatnonzero(shape.any(1)), np.flatnonzero(shape.any(0))
    box = slice(rows[0], rows[-1] + 1), slice(columns[0], columns[-1] + 1)
    pixels = to_565(picture[box])
    pixels[pixels == KEY] = KEY + 1
    return np.where(shape[box], pixels, KEY).astype(np.uint16), int(columns[0]), int(rows[0])


def add_lock(image):
    awake, (parts, seal) = ring(True), _shapes()
    cuts = [_cut(awake, shape) for shape in (*parts, seal)]
    for number, (pixels, _, _) in enumerate(cuts):
        image.replace_placeholder(RING_PART + number, pixels)
    outer = RADIUS + HALF_BAND
    header = f"""/* Written by tools/lock.py. */
#include <stdint.h>
enum {{ RING_PART = {RING_PART}, SEAL = {SEAL}, SEAL_LEFT = {cuts[-1][1]}, SEAL_TOP = {cuts[-1][2]},
       RING_LEFT = {CENTER_X - outer}, RING_TOP = {CENTER_Y - outer}, RING_SIZE = {2 * outer},
       SEAL_LIGHT = {int(to_565(np.array(artwork.LIGHT)))} }};
static const uint8_t part_left[] = {{{", ".join(str(cut[1]) for cut in cuts[:-1])}}};
static const uint8_t part_top[] = {{{", ".join(str(cut[2]) for cut in cuts[:-1])}}};
"""
    code, entry = compile_c("lock", "paint_lock", header)
    offset, address, _ = image.module(0)

    def place(where):
        return offset + where - address

    if entry != PAINT + 2 or min(code) != PAINT + 2 or image.data[place(PAINT):place(PAINT) + 4] != PAINT_START:
        raise ValueError("unexpected lock screen code")
    for start, part in code.items():
        end = start + len(part)
        if start < PAINT or end > PAINT_END or start < SHARED_WORDS[1] and end > SHARED_WORDS[0]:
            raise ValueError("the lock screen code does not fit")
        image.data[place(start):place(end)] = part
    image.data[place(PAINT):place(PAINT) + 2] = bytes.fromhex("00bf")  # nop: the C code starts at + 2
    where, official = OFFICIAL_UNLOCK
    if image.data[place(where):place(where) + 2] != official:
        raise ValueError("unexpected wheel code")
    image.data[place(where):place(where) + 2] = NEVER
    return {hex(start): len(part) for start, part in code.items()}
