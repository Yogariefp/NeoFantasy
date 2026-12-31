"""Draw numbered overviews of every picture in an image: contact_sheet.py IMAGE OUTPUT_FOLDER"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from dapimage import DapImage, to_rgb


def main():
    image = DapImage(Path(sys.argv[1]).read_bytes())
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    big = [p for p in image.pictures if p.width >= 200 and p.height >= 200]
    small = [p for p in image.pictures if p not in big]
    for name, group, cell, columns, rows in (("screens", big, (124, 176), 12, 5),
                                             ("parts", small, (124, 76), 12, 11)):
        for page in range(0, len(group), columns * rows):
            sheet = Image.new("RGB", (cell[0] * columns, cell[1] * rows), (90, 60, 110))
            draw = ImageDraw.Draw(sheet)
            for slot, picture in enumerate(group[page:page + columns * rows]):
                x, y = slot % columns * cell[0], slot // columns * cell[1]
                pixels = image.pixels(picture.index)
                draw.text((x + 2, y), f"{picture.index} {picture.width}x{picture.height}", "white")
                if pixels is not None:
                    tile = Image.fromarray(to_rgb(pixels))
                    tile.thumbnail((cell[0] - 4, cell[1] - 14))
                    sheet.paste(tile, (x + 2, y + 12))
            sheet.save(folder / f"{name}-{page // (columns * rows)}.png")


if __name__ == "__main__":
    main()
