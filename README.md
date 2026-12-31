# NeoFantasy

A fantasy makeover for the Fosi Audio DAP Neo, built on Fosi Audio's official firmware V1.37.

NeoFantasy changes how the player looks and speaks, and adds its own home screen. Playback, Bluetooth, USB and the updater are Fosi Audio's own code.

- **A living home screen:** runes rain behind the cover, and a quote types itself letter by letter. The quotes change when music plays or pauses, and take turns with the song title from the file's tags.
- **One dark emerald theme:** the same green runs through the menus, the wallpapers and the artwork. The light theme is switched off.
- **Three lock screen wallpapers:** a castle at night, falling runes and a dragon under the aurora, with new clock digits.
- **A charging potion:** the flask fills up as the battery charges.
- **Rune animations and artwork:** a rune circle at start-up, runes while loading, a crescent moon at power-off, and a lute cover for music without artwork.
- **Fantasy names in English and Indonesian:** artists are Bards or Pujangga, albums are Tomes or Kitab, and playlists are Scrolls or Gulungan.

> **Status:** version 201 (artwork and names only) was installed on one player by copying the file to its internal storage, and runs with no problems reported. Version 210 adds the new home screen. It passes its tests in an emulator but **has not run on a player yet**. Not every feature has been checked one by one. Installing modified firmware can leave a player unable to start. This is an independent project, not a Fosi Audio release.

## Screenshots

The home screen was drawn by an emulator running the firmware code. The other pictures come straight from the update file. None are photos of a running player.

![Home screen with rune rain and a typed quote](docs/screenshots/home.gif)

| Start-up | Castle | Falling runes | Dragon | Default cover |
|:---:|:---:|:---:|:---:|:---:|
| ![Start-up screen](docs/screenshots/boot.png) | ![Castle wallpaper](docs/screenshots/castle.png) | ![Falling runes wallpaper](docs/screenshots/rune-rain.png) | ![Dragon wallpaper](docs/screenshots/dragon.png) | ![Default album cover](docs/screenshots/default-cover.png) |

| Wallpaper picker | Playback controls |
|:---:|:---:|
| ![Wallpaper picker](docs/screenshots/wallpaper-picker.png) | ![Playback controls](docs/screenshots/controls.png) |

| Charging | Lock screen clock | Loading |
|:---:|:---:|:---:|
| ![Charging potion at five levels](docs/screenshots/charging.png) | ![Clock digits](docs/screenshots/clock.png) | ![Rune loading animation](docs/screenshots/loading.gif) |

## Fantasy names

| Official | English | Indonesian |
|---|---|---|
| My Music | My Ballads | Kidungku |
| Now Playing | Now Singing | Sedang berkidung |
| All Songs | All Ballads | Semua kidung |
| Select Artist | Bards | Pujangga |
| Play Album | Tomes | Kitab |
| Genres | Realms | Negeri |
| Playlists | Scrolls | Gulungan |
| Folder | Vaults | Peti |
| My Favorite | Treasures | Pusaka |

The full list is in [`tools/names.py`](tools/names.py).

## Build

You need Python 3 and the official V1.37 update file, saved as `stock/DP3_V137.img`. It belongs to Fosi Audio, so it isn't included here.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python tools/build.py stock/DP3_V137.img release
.venv\Scripts\python tests/test_build.py
.venv\Scripts\python tests/test_home.py
```

This writes `release/DP3_V210.IMG` and its checksum, `release/SHA256SUMS.txt`. The number is the NeoFantasy version.

To install the result, see [INSTALL.md](INSTALL.md).

## Source code

NeoFantasy's own source code is in [`firmware/`](firmware) (C, runs on the player) and [`tools/`](tools) (Python, edits the official file), with checks in [`tests/`](tests). Fosi Audio's firmware source code isn't public, so the C code calls functions found by studying the official file.

| File | Purpose |
|---|---|
| `firmware/home.c` | The home screen |
| `firmware/fosi.h` | The official functions and variables it uses |
| `tools/home.py` | Compiles the home screen and adds it to the official home module |
| `tools/emulator.py` | Runs the home screen on a computer |
| `tools/dapimage.py` | Reads and changes the update file: header, texts, pictures, modules and checksum |
| `tools/names.py` | The fantasy names |
| `tools/artwork.py` | Draws the screens, wallpapers, flask, clock digits and cover |
| `tools/build.py` | Applies the names, artwork and colours, then writes the image |
| `tools/contact_sheet.py` | Shows every picture in an image, for checking |
| `tools/screenshots.py` | Saves the pictures shown above |
| `tests/test_build.py` | Checks the finished image |
| `tests/test_home.py` | Checks the home screen in the emulator |

Official code is changed in five places: the accent colour (two constants), the theme choice (two instructions) and one jump to the new home screen.

## Credits

- **Fosi Audio:** the official DAP Neo firmware this project modifies.
- **[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono)** (SIL Open Font License 1.1): lettering on the boot screen.
- **NumPy, Pillow, Zig and Unicorn Engine:** used to build and test. None of their code is in the update file.

The concept began as an earlier version of NeoFantasy based on NeoPod and EchoPod. This version is a new project and contains none of their code. That earlier work did help in understanding the update file. The quotes and the home screen layout (cover size, quote bar and timing) follow the earlier NeoFantasy.

AI coding tools were used to write the code and draw the artwork.
