"""NeoFantasy artwork, drawn from code. Every picture keeps the size the player expects."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "jetbrains-mono"
WIDTH, HEIGHT = 240, 320
NIGHT, DEEP, MOSS = (3, 9, 9), (6, 26, 24), (12, 54, 44)
EMERALD, MINT, GOLD = (16, 144, 90), (190, 246, 214), (238, 190, 92)

# Each rune is a list of strokes on a 4 x 6 grid.
RUNES = (
    ((0, 0, 0, 6), (0, 1, 4, 0), (0, 3, 4, 2)),
    ((0, 0, 0, 6), (0, 0, 4, 2), (4, 2, 4, 6)),
    ((0, 0, 0, 6), (0, 2, 3, 3), (3, 3, 0, 4)),
    ((0, 0, 0, 6), (0, 0, 3, 1), (3, 1, 0, 3), (0, 3, 4, 6)),
    ((4, 0, 0, 3), (0, 3, 4, 6)),
    ((0, 0, 4, 6), (4, 0, 0, 6)),
    ((0, 0, 0, 6), (4, 0, 4, 6), (0, 2, 4, 4)),
    ((2, 0, 2, 6), (2, 0, 0, 2), (2, 0, 4, 2)),
    ((2, 0, 4, 2), (4, 2, 2, 4), (2, 4, 0, 2), (0, 2, 2, 0), (2, 4, 0, 6), (2, 4, 4, 6)),
)


def font(size, bold=True):
    return ImageFont.truetype(FONTS / f"JetBrainsMono-{'Bold' if bold else 'Medium'}.ttf", size)


def mix(first, second, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second))


def draw_rune(draw, rune, x, y, scale, color, width=1):
    for x0, y0, x1, y1 in RUNES[rune]:
        draw.line((x + x0 * scale, y + y0 * scale, x + x1 * scale, y + y1 * scale), color, width)


def sky(top, bottom):
    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        draw.line((0, y, WIDTH, y), mix(top, bottom, y / HEIGHT))
    return image, draw


def stars(draw, count, bottom, seed):
    dice = random.Random(seed)
    for _ in range(count):
        x, y = dice.randrange(WIDTH), dice.randrange(bottom)
        draw.point((x, y), mix(DEEP, MINT, dice.uniform(0.3, 1)))


def ridge(draw, base, height, color, seed):
    dice = random.Random(seed)
    phases = [(dice.uniform(0, 6.3), dice.uniform(0.6, 1.4) * (step + 1)) for step in range(5)]
    points = [(0, HEIGHT)]
    for x in range(WIDTH + 1):
        wave = sum(math.sin(phase + x / WIDTH * 6.3 * speed) / (step + 1)
                   for step, (phase, speed) in enumerate(phases))
        points.append((x, base - height * wave / 2))
    draw.polygon(points + [(WIDTH, HEIGHT)], color)


def tower(draw, x, top, width, bottom, color, light):
    draw.rectangle((x, top, x + width, bottom), color)
    for left in range(x - 2, x + width + 1, 6):
        draw.rectangle((left, top - 5, left + 3, top), color)
    draw.rectangle((x + width // 2 - 1, top + 12, x + width // 2 + 1, top + 18), light)


def spire(draw, x, top, width, bottom, color, light):
    draw.rectangle((x, top, x + width, bottom), color)
    middle = x + width / 2
    draw.polygon(((x - 4, top), (middle, top - width * 1.6), (x + width + 4, top)), color)
    draw.rectangle((middle - 1, top + 10, middle + 1, top + 16), light)


def castle():
    image, draw = sky(NIGHT, (14, 66, 56))
    stars(draw, 110, 210, 7)
    draw.ellipse((150, 96, 206, 152), mix(MINT, GOLD, 0.25))
    for x, y, size in ((164, 110, 9), (182, 126, 12), (170, 134, 5)):
        draw.ellipse((x, y, x + size, y + size), mix(MINT, EMERALD, 0.2))
    ridge(draw, 238, 40, (10, 48, 42), 3)
    wall = (4, 20, 19)
    draw.rectangle((62, 226, 178, 280), wall)
    for left in range(62, 178, 10):
        draw.rectangle((left, 220, left + 5, 226), wall)
    spire(draw, 108, 176, 26, 280, wall, GOLD)
    spire(draw, 76, 204, 16, 280, wall, GOLD)
    tower(draw, 148, 200, 20, 280, wall, GOLD)
    draw.pieslice((110, 244, 132, 276), 180, 360, GOLD)
    draw.rectangle((110, 260, 132, 280), GOLD)
    ridge(draw, 278, 16, NIGHT, 11)
    return image


def rune_rain():
    image = Image.new("RGB", (WIDTH, HEIGHT), NIGHT)
    draw = ImageDraw.Draw(image)
    dice = random.Random(42)
    for column in range(15):
        head, length = dice.randrange(6, 26), dice.randrange(6, 15)
        for row in range(22):
            age = head - row
            if 0 <= age < length:
                strength = 1 - age / length
                color = MINT if age == 0 else mix(NIGHT, EMERALD, strength)
                draw_rune(draw, dice.randrange(len(RUNES)), 5 + column * 16, 3 + row * 15, 1.6,
                          color)
    return image


def dragon():
    image, draw = sky((4, 14, 20), (18, 78, 60))
    stars(draw, 90, 180, 19)
    for band in range(3):
        for x in range(WIDTH):
            y = 104 + band * 20 + 12 * math.sin(x / 34 + band * 1.7)
            for step in range(22):
                at = (x, int(y) + step)
                image.putpixel(at, mix(image.getpixel(at), EMERALD, 0.45 * (1 - step / 22)))
    body = (3, 16, 18)
    draw.polygon(((116, 168), (60, 132), (22, 142), (44, 152), (40, 168), (64, 164), (72, 180),
                  (92, 172), (108, 186)), body)
    draw.polygon(((126, 168), (178, 126), (220, 130), (198, 144), (206, 160), (180, 158),
                  (174, 176), (152, 170), (134, 186)), body)
    draw.polygon(((112, 170), (120, 150), (134, 142), (150, 146), (140, 152), (132, 160),
                  (134, 186), (124, 206), (104, 222), (82, 226), (102, 212), (112, 194)), body)
    draw.point((139, 147), GOLD)
    ridge(draw, 244, 44, (8, 42, 38), 5)
    ridge(draw, 276, 30, (5, 26, 26), 8)
    ridge(draw, 304, 14, NIGHT, 21)
    return image


def centered(draw, y, text, face, color):
    draw.text(((WIDTH - draw.textlength(text, face)) / 2, y), text, color, face)


def boot():
    image = Image.new("RGB", (WIDTH, HEIGHT), "black")
    draw = ImageDraw.Draw(image)
    for index in range(12):
        angle = index * math.tau / 12
        x, y = 120 + 56 * math.sin(angle), 116 - 56 * math.cos(angle)
        draw_rune(draw, index % len(RUNES), x - 4, y - 6, 2, MINT if index % 3 == 0 else EMERALD)
    draw.ellipse((78, 74, 162, 158), outline=EMERALD)
    draw.polygon(((120, 84), (150, 116), (120, 148), (90, 116)), DEEP, MINT)
    draw_rune(draw, 3, 112, 101, 5, MINT, 3)
    centered(draw, 200, "NeoFantasy", font(28), MINT)
    centered(draw, 240, "the bards are waking", font(12, False), EMERALD)
    return image


def cover(size):
    image = Image.new("RGB", (size, size), DEEP)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, size - 1, size - 1), outline=EMERALD)
    draw.rectangle((5, 5, size - 6, size - 6), outline=MOSS)
    for index in range(7):
        draw_rune(draw, index, 14 + index * (size - 30) / 6, 13, 1.5, MOSS)
        draw_rune(draw, index + 2, 14 + index * (size - 30) / 6, size - 23, 1.5, MOSS)
    middle = size // 2
    draw.ellipse((middle - 23, middle - 2, middle + 11, middle + 34), outline=MINT, width=2)
    draw.ellipse((middle - 11, middle + 10, middle - 1, middle + 20), outline=GOLD, width=2)
    draw.line((middle + 2, middle + 4, middle + 26, middle - 30), MINT, 5)
    draw.line((middle + 23, middle - 32, middle + 32, middle - 26), GOLD, 4)
    return image


def wallpaper_picker(index, original, wallpapers):
    """The picker shows the chosen card in a frame, with its neighbours on both sides."""
    sheet = Image.new("RGB", (WIDTH, 128), "black")
    draw = ImageDraw.Draw(sheet)
    if index < 2:
        source = Image.fromarray(original)
        box = (90, 40, 150, 90) if index == 0 else (12, 40, 54, 90)
        sheet.paste(source.crop(box), box[:2])
    for number, wallpaper in enumerate(wallpapers, 1):
        x = 75 + (number - index) * 121
        if -90 < x < WIDTH:
            sheet.paste(wallpaper.resize((90, 120), Image.LANCZOS), (x, 4))
    draw.rounded_rectangle((75, 4, 164, 123), 5, outline=EMERALD, width=2)
    return sheet


def as_array(image):
    return np.asarray(image.convert("RGB"))
