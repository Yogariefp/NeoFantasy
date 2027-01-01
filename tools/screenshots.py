"""Save the README pictures: screenshots.py IMAGE OUTPUT_FOLDER

The home and lock screens, Now Playing and the lists come from the emulator, the rest from the pictures stored in the update file.
None are photos of a running player.
"""
import io
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import build
from dapimage import DapImage, to_rgb
from emulator import LOCKED, SELECT, WHEEL_DOWN, Player

TOMES = {0: ["Ashes of the North", "Ember Throne", "Moonlit Keep", "Runebound",
             "Songs of the Elder Grove", "Tides", "Wyrm of the West", "Zenith"],
         1: ["Rootsong", "The Green Between", "Mushroom Ring Waltz", "Elder Grove", "Fawn and Fern"]}
JAPANESE = ["夜の森のうた", "月あかりの城", "ルーンの目覚め", "竜と星の約束", "風の旅人 (Live)", "ﾘｭｰﾄの調べ",
            "さくら〜春の門〜"]
SCREENS = {"boot": 127, "castle": 2, "rune-rain": 3, "dragon": 4, "default-cover": 100}
PICKER = (12, 13, 14, 15)
ICONS = (164, 158, 159, 160, 181, 170, 165, 166, 167, 171, 172, 173)
GAP = 8


def main():
    image = DapImage(Path(sys.argv[1]).read_bytes())
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)

    def picture(index):
        pixels = image.pixels(index)
        return Image.fromarray(to_rgb(np.where(pixels == build.KEY, 0, pixels).astype(np.uint16)))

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

    charging = Image.new("RGB", (5 * 88, 136))
    for level, index in enumerate(build.CHARGING):
        charging.paste(picture(index).crop((76, 76, 164, 212)), (level * 88, 0))
    charging.save(folder / "charging.png")

    clock = Image.new("RGB", (23 * 4 + 11, 40))
    left = 0
    for index in (build.CLOCK[2], build.CLOCK[1], build.CLOCK[10], build.CLOCK[4], build.CLOCK[7]):
        clock.paste(picture(index), (left, 0))
        left += image.pictures[index].width
    clock.resize((clock.width * 2, clock.height * 2), Image.NEAREST).save(folder / "clock.png")

    frames = [picture(index).resize((96, 96), Image.NEAREST) for index in build.SPINNER[:8]]
    frames[0].save(folder / "loading.gif", save_all=True, append_images=frames[1:], duration=120,
                   loop=0)

    player = Player(bytes(image.data))
    player.open_home()
    player.run(200)
    scene = []
    for moment in range(56):
        player.run(120)
        if moment in (40, 44, 48):
            player.press(WHEEL_DOWN)
        scene.append(player.screen().quantize(64))
    scene[36].convert("RGB").save(folder / "home.png")
    scene[0].save(folder / "home.gif", save_all=True, append_images=scene[1:], duration=120, loop=0)

    cover = io.BytesIO()  # our own castle stands in for a song's cover
    picture(2).crop((0, 30, 240, 270)).save(cover, "JPEG", quality=92)
    frame = b"\0image/jpeg\0\x03\0" + cover.getvalue()
    frame = b"APIC" + struct.pack(">I", len(frame)) + b"\0\0" + frame
    length = bytes(len(frame) >> shift & 127 for shift in (21, 14, 7, 0))
    song = b"ID3\x03\0\0" + length + frame + b"\xff\xfb\x90\0" * 2000
    player = Player(bytes(image.data))
    player.open_home()
    player.play("The Green Between", artist="Oakhart & Thistle", song=song, file="a.mp3")
    player.run(1600)
    player.screen().save(folder / "home-playing.png")
    player.open_now(album="Songs of the Elder Grove", position=69_000)
    player.writer("H")(0x03023904, 4)  # a full battery
    player.run_now(900)
    player.screen().save(folder / "now-playing.png")

    player.open_menu(3)
    player.run_menu()
    player.screen().save(folder / "library.png")
    player.open_list(3, TOMES.__getitem__)
    for _ in range(4):
        player.press_list(WHEEL_DOWN)
        player.run_list()
    player.screen().save(folder / "tomes.png")
    player.press_list(SELECT)
    player.run_list()
    player.screen().save(folder / "tome.png")

    player = Player(bytes(image.data))
    player.writer("H")(0x03023904, 4)
    player.open_list(1, {0: JAPANESE}.__getitem__)
    player.run_list()
    player.press_list(WHEEL_DOWN)
    player.run_list()
    player.screen().save(folder / "japanese-songs.png")
    player = Player(bytes(image.data))
    player.open_home()
    player.play(JAPANESE[1], artist="森の吟遊詩人", song=song, file="01_02.mp3")
    player.open_now(album="ルーンの書", position=69_000)
    player.writer("H")(0x03023904, 4)
    player.run_now(900)
    player.screen().save(folder / "japanese-now-playing.png")

    def settings(name, *buttons):
        player = Player(bytes(image.data))
        player.writer("H")(0x03023904, 4)
        player.open_settings()
        for button in buttons:
            player.press_settings(button)
        player.screen().save(folder / f"{name}.png")
        return player

    system = (WHEEL_DOWN, SELECT)
    settings("settings", *system, *[WHEEL_DOWN] * 3)
    settings("equalizer", *system, *[WHEEL_DOWN] * 3, SELECT, WHEEL_DOWN, WHEEL_DOWN)
    player = settings("balance", *system, WHEEL_DOWN, WHEEL_DOWN, SELECT, *[WHEEL_DOWN] * 4)
    player.open_devices(["Ember Buds", "Hearth Speaker", "Traveller's Lute"], chosen=2)
    player.run_devices(30)
    player.screen().save(folder / "bluetooth.png")

    player = Player(bytes(image.data))
    player.lock()
    player.run_locked(30)
    scene, times = [player.screen()], [900]
    for _ in range(6):
        player.run_locked(20, turns=1)
        scene.append(player.screen())
        times.append(160)
    scene[4].save(folder / "lock.png")
    while player.has(LOCKED):
        player.run_locked(20)
        scene.append(player.screen())
        times.append(40)
    save(scene, folder / "unlock.gif", times[:-1] + [700])


def save(scene, path, times):
    scene = [frame.quantize(96) for frame in scene]
    scene[0].save(path, save_all=True, append_images=scene[1:], duration=times, loop=0)


if __name__ == "__main__":
    main()
