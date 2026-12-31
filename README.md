# NeoFantasy

A fantasy makeover for the Fosi Audio DAP Neo, built on Fosi Audio's official firmware V1.37.

NeoFantasy changes how the player looks and speaks. Playback, Bluetooth, USB and the updater are Fosi Audio's own code.

- **A new look:** emerald and mint colours in the dark theme, a rune circle at start-up, and a lute cover for music without artwork.
- **Three lock screen wallpapers:** a castle at night, falling runes and a dragon under the aurora.
- **Fantasy names in English:** artists are Bards, albums are Tomes, genres are Realms, playlists are Scrolls and favorites are Treasures.

> **Status: not tested on a player yet.** Installing modified firmware can leave a player unable to start. This is an independent project, not a Fosi Audio release.

## Screenshots

These pictures come straight from the built update file. They are not photos of a running player.

| Start-up | Castle | Falling runes | Dragon | Default cover |
|:---:|:---:|:---:|:---:|:---:|
| ![Start-up screen](docs/screenshots/boot.png) | ![Castle wallpaper](docs/screenshots/castle.png) | ![Falling runes wallpaper](docs/screenshots/rune-rain.png) | ![Dragon wallpaper](docs/screenshots/dragon.png) | ![Default album cover](docs/screenshots/default-cover.png) |

| Wallpaper picker | Playback controls |
|:---:|:---:|
| ![Wallpaper picker](docs/screenshots/wallpaper-picker.png) | ![Playback controls](docs/screenshots/controls.png) |

## Fantasy names

| Official | NeoFantasy |
|---|---|
| My Music | My Ballads |
| Now Playing | Now Singing |
| All Songs | All Ballads |
| Select Artist | Bards |
| Play Album | Tomes |
| Genres | Realms |
| Playlists | Scrolls |
| Folder | Vaults |
| My Favorite | Treasures |

The full list is in [`tools/names.py`](tools/names.py).

## Build

You need Python 3 and the official V1.37 update file, saved as `stock/DP3_V137.img`. It belongs to Fosi Audio, so it isn't included here.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python tools/build.py stock/DP3_V137.img build/DP3_V201.IMG
.venv\Scripts\python tests/test_build.py
```

To install the result, see [INSTALL.md](INSTALL.md).

## Source code

All of NeoFantasy's own source code is in [`tools/`](tools), with its checks in [`tests/`](tests). It is a Python program that edits the official firmware file. Fosi Audio's firmware source code isn't public, so there is no C code for the player here.

| File | Purpose |
|---|---|
| `tools/dapimage.py` | Reads the update file: header, text table, pictures and checksum |
| `tools/names.py` | The fantasy names |
| `tools/artwork.py` | Draws the boot screen, wallpapers and cover |
| `tools/build.py` | Applies the names, artwork and colours, then writes the image |
| `tools/contact_sheet.py` | Shows every picture in an image, for checking |
| `tools/screenshots.py` | Saves the pictures shown above |
| `tests/test_build.py` | Checks the finished image |

The only change to program code is the dark theme's accent colour, a constant set in two places.

## Credits

- **Fosi Audio:** the official DAP Neo firmware this project modifies.
- **[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono)** (SIL Open Font License 1.1): lettering on the boot screen.
- **NumPy and Pillow:** used by the build tools.

The concept began as an earlier version of NeoFantasy based on NeoPod and EchoPod. This version is a new project and contains none of their code. That earlier work did help in understanding the update file.

AI coding tools were used to write the code and draw the artwork.
