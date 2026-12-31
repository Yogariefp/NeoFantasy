# NeoFantasy

A fantasy makeover for the Fosi Audio DAP Neo, built on Fosi Audio's official firmware V1.37.

NeoFantasy changes how the player looks and speaks. Playback, Bluetooth, USB and the updater are Fosi Audio's own code.

- **A new look:** emerald and mint colours in the dark theme, a rune circle at start-up, and a lute cover for music without artwork.
- **Three lock screen wallpapers:** a castle at night, falling runes and a dragon under the aurora.
- **Fantasy names in English:** artists are Bards, albums are Tomes, genres are Realms, playlists are Scrolls and favorites are Treasures.

> **Status: not tested on a player yet.** Installing modified firmware can leave a player unable to start. This is an independent project, not a Fosi Audio release.

## Build

You need Python 3 and the official V1.37 update file, saved as `stock/DP3_V137.img`. It belongs to Fosi Audio, so it isn't included here.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python tools/build.py stock/DP3_V137.img build/DP3_V201.IMG
.venv\Scripts\python tests/test_build.py
```

To install the result, see [INSTALL.md](INSTALL.md).

## How it works

| File | Purpose |
|---|---|
| `tools/dapimage.py` | Reads the update file: header, text table, pictures and checksum |
| `tools/names.py` | The fantasy names |
| `tools/artwork.py` | Draws the boot screen, wallpapers and cover |
| `tools/build.py` | Applies the names, artwork and colours, then writes the image |
| `tools/contact_sheet.py` | Shows every picture in an image, for checking |

The only change to program code is the dark theme's accent colour, a constant set in two places.

## Credits

- **Fosi Audio:** the official DAP Neo firmware this project modifies.
- **[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono)** (SIL Open Font License 1.1): lettering on the boot screen.
- **NumPy and Pillow:** used by the build tools.

The concept began as an earlier version of NeoFantasy based on NeoPod and EchoPod. This version is a new project and contains none of their code. That earlier work did help in understanding the update file.

AI coding tools were used to write the code and draw the artwork.
