"""Save the README pictures from a finished image: screenshots.py IMAGE OUTPUT_FOLDER

These are the pictures stored in the update file, not photos of a running player.
"""
import sys
from pathlib import Path

from PIL import Image

from dapimage import DapImage, to_rgb

SCREENS = {"boot": 127, "castle": 2, "rune-rain": 3, "dragon": 4, "default-cover": 138}
PICKER = (12, 13, 14, 15)
ICONS = (157, 158, 159, 160, 161, 163, 165, 166, 167, 171, 172, 173)
GAP = 8


def main():
    image = DapImage(Path(sys.argv[1]).read_bytes())
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)

    def picture(index):
        return Image.fromarray(to_rgb(image.pixels(index)))

    for name, index in SCREENS.items():
        picture(index).save(folder / f"{name}.png")

    picker = Image.new("RGB", (240 * 2 + GAP, 128 * 2 + GAP), (24, 24, 24))
    for slot, index in enumerate(PICKER):
        picker.paste(picture(index), (slot % 2 * (240 + GAP), slot // 2 * (128 + GAP)))
    picker.save(folder / "wallpaper-picker.png")

    icons = Image.new("RGB", (6 * 40 + GAP, 2 * 40 + GAP), (16, 20, 16))
    for slot, index in enumerate(ICONS):
        icons.paste(picture(index), (GAP + slot % 6 * 40, GAP + slot // 6 * 40))
    icons.resize((icons.width * 2, icons.height * 2), Image.NEAREST).save(folder / "controls.png")


if __name__ == "__main__":
    main()
