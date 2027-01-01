"""NeoFantasy artwork, drawn from code. Every picture keeps the size the player expects."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "jetbrains-mono"
WIDTH, HEIGHT = 240, 320
GOLD = (238, 190, 92)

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


GEM, LIGHT = (16, 144, 90), (190, 246, 214)  # emerald, and the tint of light parts


def font(size, bold=True):
    return ImageFont.truetype(FONTS / f"JetBrainsMono-{'Bold' if bold else 'Medium'}.ttf", size)


def mix(first, second, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second))


NIGHT, DEEP, MOSS = (mix((2, 5, 7), GEM, amount) for amount in (0.03, 0.14, 0.32))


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
        draw.point((x, y), mix(DEEP, LIGHT, dice.uniform(0.3, 1)))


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
    image, draw = sky(NIGHT, mix(NIGHT, GEM, 0.42))
    stars(draw, 110, 210, 7)
    draw.ellipse((150, 96, 206, 152), mix(LIGHT, GOLD, 0.25))
    for x, y, size in ((164, 110, 9), (182, 126, 12), (170, 134, 5)):
        draw.ellipse((x, y, x + size, y + size), mix(LIGHT, GEM, 0.2))
    ridge(draw, 238, 40, mix(NIGHT, GEM, 0.3), 3)
    wall = mix(NIGHT, GEM, 0.09)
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
                color = LIGHT if age == 0 else mix(NIGHT, GEM, strength)
                draw_rune(draw, dice.randrange(len(RUNES)), 5 + column * 16, 3 + row * 15, 1.6,
                          color)
    return image


def dragon():
    image, draw = sky(NIGHT, mix(NIGHT, GEM, 0.5))
    stars(draw, 90, 180, 19)
    for band in range(3):
        for x in range(WIDTH):
            y = 104 + band * 20 + 12 * math.sin(x / 34 + band * 1.7)
            for step in range(22):
                at = (x, int(y) + step)
                image.putpixel(at, mix(image.getpixel(at), GEM, 0.45 * (1 - step / 22)))
    body = mix(NIGHT, GEM, 0.07)
    draw.polygon(((116, 168), (60, 132), (22, 142), (44, 152), (40, 168), (64, 164), (72, 180),
                  (92, 172), (108, 186)), body)
    draw.polygon(((126, 168), (178, 126), (220, 130), (198, 144), (206, 160), (180, 158),
                  (174, 176), (152, 170), (134, 186)), body)
    draw.polygon(((112, 170), (120, 150), (134, 142), (150, 146), (140, 152), (132, 160),
                  (134, 186), (124, 206), (104, 222), (82, 226), (102, 212), (112, 194)), body)
    draw.point((139, 147), GOLD)
    ridge(draw, 244, 44, mix(NIGHT, GEM, 0.27), 5)
    ridge(draw, 276, 30, mix(NIGHT, GEM, 0.15), 8)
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
        draw_rune(draw, index % len(RUNES), x - 4, y - 6, 2, LIGHT if index % 3 == 0 else GEM)
    draw.ellipse((78, 74, 162, 158), outline=GEM)
    draw.polygon(((120, 84), (150, 116), (120, 148), (90, 116)), DEEP, LIGHT)
    draw_rune(draw, 3, 112, 101, 5, LIGHT, 3)
    centered(draw, 200, "NeoFantasy", font(28), LIGHT)
    centered(draw, 240, "the bards are waking", font(12, False), GEM)
    return image


def farewell():
    """A crescent moon. The player writes its own line below it."""
    back = (0, 0, 0)
    image = Image.new("RGB", (WIDTH, HEIGHT), back)
    draw = ImageDraw.Draw(image)
    draw.ellipse((92, 114, 148, 170), LIGHT)
    draw.ellipse((108, 106, 160, 158), back)
    for x, y in ((136, 122), (150, 138), (130, 142)):
        draw.line((x - 2, y, x + 2, y), GOLD)
        draw.line((x, y - 2, x, y + 2), GOLD)
    return image


def potion(level):
    """The charging screen: a flask filled in quarters, from 0 to 4."""
    scale = 4
    image = Image.new("RGB", (WIDTH * scale, HEIGHT * scale), "black")
    draw = ImageDraw.Draw(image)

    def at(*points):
        return [value * scale for value in points]

    bulb, neck = (84, 128, 156, 200), (110, 98, 130, 136)
    draw.ellipse(at(*bulb), LIGHT)
    draw.rectangle(at(*neck), LIGHT)
    draw.rounded_rectangle(at(105, 94, 135, 101), 3 * scale, LIGHT)
    draw.rectangle(at(112, 86, 128, 94), GOLD)
    draw.ellipse(at(87, 131, 153, 197), DEEP)
    draw.rectangle(at(113, 101, 127, 136), DEEP)
    if level:
        top = 197 - 66 * (0.12 + 0.88 * level / 4)
        liquid = Image.new("L", image.size, 0)
        mask = ImageDraw.Draw(liquid)
        mask.ellipse(at(89, 133, 151, 195), 255)
        mask.rectangle(at(0, 0, WIDTH, top), 0)
        image.paste(Image.new("RGB", image.size, GEM), (0, 0), liquid)
        surface = 31 ** 2 - (top - 164) ** 2
        half = math.sqrt(surface) if surface > 0 else 0
        if half > 4:
            draw.line(at(120 - half + 2, top, 120 + half - 2, top), LIGHT, 2 * scale)
        for x, y, size in ((106, 184, 5), (126, 176, 4), (116, 160, 6), (134, 156, 4)):
            if y > top + 4:
                draw.ellipse(at(x, y, x + size, y + size), mix(GEM, LIGHT, 0.6))
    draw.arc(at(93, 137, 147, 191), 150, 205, mix(DEEP, LIGHT, 0.6), 2 * scale)
    return image.resize((WIDTH, HEIGHT), Image.LANCZOS)


def spinner(frame, back, ink):
    """One frame of the loading animation: runes take turns while a spark circles them."""
    scale = 4
    image = Image.new("RGB", (24 * scale, 24 * scale), back)
    draw = ImageDraw.Draw(image)
    draw_rune(draw, frame % 8, 8.5 * scale, 6.8 * scale, 1.75 * scale, ink, 2 * scale)
    for step in range(5):
        angle = (frame % 8 - step * 0.6) * math.tau / 8
        x, y = (12 + 10 * math.sin(angle)) * scale, (12 - 10 * math.cos(angle)) * scale
        size = (1.6 - step * 0.2) * scale
        draw.ellipse((x - size, y - size, x + size, y + size), mix(GEM, back, step / 5))
    return image.resize((24, 24), Image.LANCZOS)


def clock_digit(text, width, height, color):
    """A lock screen digit, as colours and a mask of the pixels that are drawn."""
    scale = 4
    glyph = Image.new("L", (width * scale, height * scale), 0)
    face = font(36 * scale)
    left, top, right, bottom = face.getbbox(text)
    ImageDraw.Draw(glyph).text(((width * scale - right - left) / 2,
                                (height * scale - bottom - top) / 2), text, 255, face)
    alpha = np.asarray(glyph.resize((width, height), Image.LANCZOS)) / 255.0
    edge = np.array((33, 36, 33))
    rgb = edge + (np.array(color) - edge) * alpha[..., None]
    return rgb.astype(np.uint8), alpha > 0.25


def cover(size):
    image = Image.new("RGB", (size, size), DEEP)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, size - 1, size - 1), outline=GEM)
    draw.rectangle((5, 5, size - 6, size - 6), outline=MOSS)
    for index in range(7):
        draw_rune(draw, index, 14 + index * (size - 30) / 6, 13, 1.5, MOSS)
        draw_rune(draw, index + 2, 14 + index * (size - 30) / 6, size - 23, 1.5, MOSS)
    middle = size // 2
    draw.ellipse((middle - 23, middle - 2, middle + 11, middle + 34), outline=LIGHT, width=2)
    draw.ellipse((middle - 11, middle + 10, middle - 1, middle + 20), outline=GOLD, width=2)
    draw.line((middle + 2, middle + 4, middle + 26, middle - 30), LIGHT, 5)
    draw.line((middle + 23, middle - 32, middle + 32, middle - 26), GOLD, 4)
    return image


SCRIPT = (  # letters of an invented script, 4 x 5, in the manner of old Javanese inscriptions
    "###. #..# #.## #... .##.", ".##. #..# ..## .#.. ####", "#.#. #.#. #.## #..# .##.",
    "#### ...# .### .#.. .###", ".#.. #.#. #.#. #.## .#.#", "##.# .#.# .#.# .#.# ..#.",
    "..## .#.. ###. #.#. #.##", "#..# #..# .### ...# ###.", ".### #... ###. #.#. .#.#",
)


def inscription(image, outline, seed, light=1.0):
    """A standing stone with lines of carved script. The outline goes around it."""
    dice = random.Random(seed)
    big = Image.new("L", (WIDTH * 4, HEIGHT * 4))
    ImageDraw.Draw(big).polygon([(x * 4, y * 4) for x, y in outline], 255)
    shape = np.asarray(big.resize((WIDTH, HEIGHT), Image.BOX)) / 255
    left, right = min(x for x, _ in outline), max(x for x, _ in outline)
    top, bottom = min(y for _, y in outline), max(y for _, y in outline)
    solid = shape > 0.5
    padded = np.pad(solid, 4)

    def moved(x, y):
        return padded[4 - y:4 - y + HEIGHT, 4 - x:4 - x + WIDTH]

    inside = moved(3, 0) & moved(-3, 0) & moved(0, 4) & moved(0, -4)
    grain = np.random.default_rng(seed).normal(0, 1, (HEIGHT, WIDTH))
    grain = (grain + np.roll(grain, 1, 1) + np.roll(grain, 1, 0)) / 3
    rows, columns = np.mgrid[:HEIGHT, :WIDTH]
    shade = 1 - 0.45 * (rows - top) / (bottom - top) - 0.25 * (columns - left) / (right - left)
    stone = np.array(mix((34, 42, 40), GEM, 0.1)) * (shade + 0.1 * grain)[..., None] * light
    stone[solid & ~(moved(1, 0) & moved(0, 1))] = np.array(mix((84, 98, 92), GEM, 0.15)) * light
    stone[solid & ~(moved(-1, 0) & moved(0, -1))] = np.array((8, 13, 12)) * light
    carved = np.zeros((HEIGHT, WIDTH), bool)
    for y in range(round(top) + 6, round(bottom) - 6, 7):
        for x in range(round(left) + 4, round(right) - 5, 5):
            if dice.random() < 0.12:  # worn away
                continue
            for row, dots in enumerate(dice.choice(SCRIPT).split()):
                for column, dot in enumerate(dots):
                    carved[y + row, x + column] |= dot == "#"
    worn = np.clip(0.85 + 0.25 * grain, 0.5, 1)[..., None]
    ink = np.array(mix((96, 112, 104), GEM, 0.45)) * worn * light
    stone = np.where((carved & inside)[..., None], ink, stone)
    below = np.array(image, float)
    for x, y in ((-3, 0), (3, 0), (0, -3), (-2, -2), (2, -2), (-1, 0), (1, 0), (0, -1)):
        below[moved(x, y)] *= 0.72  # its shadow on the stones behind
    mixed = below + (stone - below) * shape[..., None]
    image.paste(Image.fromarray(np.clip(mixed, 0, 255).astype(np.uint8)))


def crack(draw, *points):
    draw.line(points, (4, 8, 7))
    draw.line([(x + 1, y) for x, y in points], (62, 76, 70))


def now_playing(place, size):
    """Now Playing without a song's cover: the cover in a stone frame among old inscriptions."""
    image = Image.new("RGB", (WIDTH, HEIGHT), "black")
    ground = 156
    # Behind: two tall stones. In front: a pointed one, a broken one and two boulders.
    inscription(image, [(3, ground), (4, 42), (7, 36), (13, 32), (20, 32), (26, 36), (29, 42),
                        (30, ground)], 3, 0.55)
    inscription(image, [(210, ground), (211, 40), (215, 35), (221, 37), (225, 33), (231, 38),
                        (236, 36), (237, ground)], 4, 0.55)
    inscription(image, [(22, ground), (20, 76), (26, 74), (31, 71), (36, 63), (41, 71), (46, 74),
                        (52, 76), (50, ground)], 5)
    inscription(image, [(189, ground), (187, 66), (192, 58), (199, 61), (204, 54), (211, 63),
                        (217, 72), (216, ground)], 6)
    inscription(image, [(1, ground), (1, 134), (5, 125), (13, 121), (22, 123), (28, 131),
                        (30, ground)], 7, 0.9)
    inscription(image, [(207, ground), (209, 130), (215, 120), (225, 117), (234, 122), (238, 132),
                        (238, ground)], 9, 0.9)
    draw = ImageDraw.Draw(image)
    crack(draw, (45, 76), (42, 84), (44, 90), (39, 99))
    crack(draw, (190, 92), (196, 97), (195, 104), (201, 110))
    crack(draw, (12, 34), (15, 43), (12, 50))
    dice = random.Random(2)
    for side in (range(0, 55), range(185, WIDTH)):
        for x in side:
            draw.line((x, ground - dice.choice((0, 0, 1, 1, 2, 4)), x, ground + 1),
                      mix((0, 0, 0), GEM, dice.uniform(0.12, 0.34)))
    x, y = place
    draw.rectangle((x - 1, y - 1, x + size, y + size), None, mix((70, 84, 78), GEM, 0.2))
    image.paste(cover(size), place)
    return image


ICONS = {  # 16 x 16, drawn on a grid: lines, filled polygons and dots
    "song": ("line 6 12 6 2 13 2 13 10", "line 6 5 13 5", "oval 2 10 6 14", "oval 9 8 13 12"),
    "person": ("fill 8 1 12 5 11 8 5 8 4 5", "fill 2 15 4 10 12 10 14 15"),
    "book": ("line 8 4 5 2 1 2 1 13 5 13 8 15 11 13 15 13 15 2 11 2 8 4 8 15", "line 3 5 6 6",
             "line 3 8 6 9", "line 10 6 13 5", "line 10 9 13 8"),
    "realm": ("fill 1 14 6 4 11 14", "line 8 8 11 3 15 14 11 14", "oval 1 1 4 4"),
    "chest": ("line 1 6 3 2 13 2 15 6 15 14 1 14 1 6 15 6", "fill 7 5 9 5 9 9 7 9"),
    "star": ("fill 8 1 10 6 15 6 11 9 13 14 8 11 3 14 5 9 1 6 6 6",),
    "play": ("fill 4 2 13 8 4 14",),
    "gear": ("oval 3 3 12 12", "clear 6 6 9 9", "line 7 0 7 3", "line 8 0 8 3", "line 7 12 7 15",
             "line 8 12 8 15", "line 0 7 3 7", "line 0 8 3 8", "line 12 7 15 7", "line 12 8 15 8",
             "line 2 2 4 4", "line 13 13 11 11", "line 13 2 11 4", "line 2 13 4 11"),
    "loop": ("line 2 8 2 4 12 4", "fill 11 1 15 4 11 7", "line 13 7 13 11 3 11",
             "fill 4 8 0 11 4 14"),
    "horn": ("fill 1 6 4 6 9 2 9 13 4 9 1 9", "line 12 5 13 7 13 8 12 10"),
    "bindrune": ("line 7 1 7 14", "line 8 1 8 14", "line 8 1 12 5 3 11", "line 8 14 12 10 3 4"),
    "lens": ("ring 1 1 10 10", "line 9 9 14 14", "line 10 9 15 14"),
    "scales": ("line 7 1 7 14", "line 8 1 8 14", "line 2 3 13 3", "line 2 3 0 9 5 9 2 3",
               "line 13 3 10 9 15 9 13 3", "line 4 14 11 14"),
    "bars": ("fill 1 9 3 9 3 14 1 14", "fill 5 4 7 4 7 14 5 14", "fill 9 7 11 7 11 14 9 14",
             "fill 13 1 15 1 15 14 13 14"),
    "flame": ("fill 8 1 12 7 13 11 10 15 5 15 2 11 4 6 6 8", "clear 7 11 8 14"),
    "castle": ("fill 2 5 13 5 13 14 2 14", "fill 1 2 3 2 3 6 1 6", "fill 6 2 9 2 9 6 6 6",
               "fill 12 2 14 2 14 6 12 6", "clear 7 10 8 14"),
    "hourglass": ("line 2 1 13 1", "line 2 14 13 14", "line 3 2 3 4 7 8 3 12 3 14",
                  "line 12 2 12 4 8 8 12 12 12 14", "fill 5 4 10 4 8 7 7 7", "fill 5 13 8 10 10 13"),
    "moon": ("oval 2 2 13 13", "clear 6 0 15 9"),
    "sun": ("oval 4 4 11 11", "line 7 0 7 2", "line 8 0 8 2", "line 7 13 7 15", "line 8 13 8 15",
            "line 0 7 2 7", "line 0 8 2 8", "line 13 7 15 7", "line 13 8 15 8", "line 2 2 3 3",
            "line 12 12 13 13", "line 13 2 12 3", "line 2 13 3 12"),
    "bolt": ("fill 9 0 3 9 7 9 6 15 12 6 8 6",),
    "shield": ("line 2 2 8 1 13 2 13 8 8 14 2 8 2 2", "fill 7 3 7 12 4 8 4 4"),
    "asleep": ("ring 2 2 13 13",),
    "lit": ("ring 2 2 13 13", "oval 5 5 10 10"),
}


def icon_rows(name):
    """A small picture in one colour, as 16 rows of 16 bits."""
    image = Image.new("1", (16, 16))
    draw = ImageDraw.Draw(image)
    for stroke in ICONS[name]:
        kind, *points = stroke.split()
        points = list(map(int, points))
        if kind == "line":
            draw.line(points, 1)
        elif kind in ("oval", "clear"):
            draw.ellipse(points, int(kind == "oval"))
        elif kind == "ring":
            draw.ellipse(points, outline=1)
        else:
            draw.polygon(points, 1)
    return [sum(1 << x for x, on in enumerate(row) if on) for row in np.asarray(image)]


def panel(width, height):
    """The ground of a message: a dark tablet with a double edge and a rune in each corner."""
    image = Image.new("RGB", (width, height), NIGHT)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width - 1, height - 1), outline=GEM)
    draw.rectangle((3, 3, width - 4, height - 4), outline=MOSS)
    for number, (x, y) in enumerate(((9, 8), (width - 16, 8), (9, height - 18),
                                     (width - 16, height - 18))):
        draw_rune(draw, number * 2, x, y, 1.6, GEM)
    return image


def message():
    """A short message. The player writes up to two lines in the lower half."""
    image = panel(128, 128)
    draw = ImageDraw.Draw(image)
    draw.ellipse((43, 16, 84, 57), DEEP, GEM)
    draw_rune(draw, 7, 56, 24, 4.2, LIGHT, 2)
    return image


def question():
    """A question with two buttons. The player draws those on top."""
    image = panel(200, 224)
    draw = ImageDraw.Draw(image)
    for number in range(5):
        draw_rune(draw, number + 2, 50 + number * 23, 24, 2.2, GEM if number % 2 else LIGHT)
    return image


def low_battery(original):
    """The official battery, on our own ground."""
    image = panel(200, 224)
    left, top, right, bottom = 68, 94, 136, 128
    part = original[top:bottom, left:right]
    grey = (part.max(-1).astype(int) < 48)[..., None]
    image.paste(Image.fromarray(np.where(grey, np.array(NIGHT, np.uint8), part)), (left, top))
    return image


def button(chosen):
    image = Image.new("RGB", (152, 40), NIGHT)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 151, 39), GEM if chosen else DEEP, LIGHT if chosen else MOSS)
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
    draw.rounded_rectangle((75, 4, 164, 123), 5, outline=GEM, width=2)
    return sheet


def as_array(image):
    return np.asarray(image.convert("RGB"))
