# NeoFantasy

A fantasy makeover for the Fosi Audio DAP Neo, built on Fosi Audio's official firmware V1.37.

NeoFantasy changes how the player looks and speaks, and adds its own home and lock screens. Playback, Bluetooth, USB and the updater are Fosi Audio's own code.

- **A living home screen:** runes rain behind the cover, and a quote types itself letter by letter. The quotes change when music plays or pauses, and take turns with the song title and the artist from the file's tags.
- **Unlocking runes:** each wheel step wakes two runes of a ring. When all twelve glow, the seal lights up and the gate opens.
- **Now Playing among old inscriptions:** weathered stones with carved script stand on both sides of the cover, like a collection of Javanese *prasasti*. The script is invented. Below it are the title, artist, album and format, and a bar of blocks. All seven buttons are in one row: play mode, favourite, previous, play, next, lyrics and file details.
- **Lists like tomes:** the library, albums, artists, songs and folders share one look, with icons, the name of the opened album or artist as the heading, and the place in the list. Headings are written like folders in a terminal: `~/Tomes`.
- **Settings at a glance:** every menu has icons and shows its present value, so the equalizer, gain or sleep timer can be read without opening it. The pages for balance, date, time, wallpaper and version, and the list of Bluetooth devices, share the same look.
- **Messages on rune tablets:** questions, short messages and the low battery warning.
- **Song covers on home:** the cover of the song that is playing takes the place of the lute. The lute stays for songs without a cover. The official decoder reads ordinary JPEG covers, but not PNG or progressive JPEG.
- **Titles from the tags:** Now Playing and every song list in the library show the song's title instead of its file name. The official library reads the title but then stores the file name over it; NeoFantasy keeps the title. Songs in an album stay in the order of their files. Treasures (favourites) look up their titles in the library, when it holds up to 1500 songs. Files without a title still show their name. Folders show file names.
- **Only music:** the e-book reader is gone from the home menu.
- **Terminal letters:** menus, titles and quotes are set in JetBrains Mono, in which every letter is equally wide. Its edges are smooth, which the official firmware cannot draw. It covers Latin, Greek and Cyrillic letters. Other scripts, such as Chinese, Japanese, Korean, Thai, Arabic and Hebrew, keep the official font.
- **Japanese titles:** all kana and standard kanji can be shown, now also half-width katakana and the wave dash, which the official font leaves blank. Old MP3 files with Shift-JIS tags are read correctly while the menu language is Japanese.
- **One dark emerald theme:** the same green runs through the menus, the wallpapers and the artwork. The light theme is switched off.
- **Three lock screen wallpapers:** a castle at night, falling runes and a dragon under the aurora, with new clock digits.
- **A charging potion:** the flask fills up as the battery charges.
- **Rune animations and artwork:** a rune circle at start-up, runes while loading, a crescent moon at power-off, and a lute cover for music without artwork.
- **Fantasy names in English and Indonesian:** artists are Bards or Pujangga, albums are Tomes or Kitab, and playlists are Scrolls or Gulungan.

> **Download:** [DP3_V225.IMG](https://github.com/Yogariefp/NeoFantasy/raw/main/release/DP3_V225.IMG) ([checksum](https://github.com/Yogariefp/NeoFantasy/raw/main/release/SHA256SUMS.txt)). Copy it to the player by following the [install guide](INSTALL.md).
>
> **Status:** NeoFantasy 1.0 (file `DP3_V225.IMG`). Version 222 runs on one real player, and no problems have been found so far. The changes since then are the carved stones and the single row of buttons on Now Playing, and the version page. They pass their tests in an emulator but **have not been confirmed on a player yet**, and not every feature has been checked one by one. Installing modified firmware can leave a player unable to start. This is an independent project, not a Fosi Audio release.

## Screenshots

The home and lock screens, Now Playing, the lists and the settings were drawn by an emulator running the firmware code, with made-up songs and devices. The other pictures come straight from the update file. None are photos of a running player.

| Home | Home with music | Unlocking |
|:---:|:---:|:---:|
| ![Home screen with rune rain and a typed quote](docs/screenshots/home.gif) | ![Home screen with a song cover](docs/screenshots/home-playing.png) | ![Runes light up and the gate opens](docs/screenshots/unlock.gif) |

| Now Playing | Library | Tomes | A tome |
|:---:|:---:|:---:|:---:|
| ![Now Playing with carved stones beside the cover](docs/screenshots/now-playing.png) | ![Library menu with icons](docs/screenshots/library.png) | ![List of albums](docs/screenshots/tomes.png) | ![Songs of one album](docs/screenshots/tome.png) |

| Settings | Equalizer | Balance | Bluetooth |
|:---:|:---:|:---:|:---:|
| ![Settings with icons and values](docs/screenshots/settings.png) | ![Equalizer presets](docs/screenshots/equalizer.png) | ![Channel balance](docs/screenshots/balance.png) | ![Bluetooth devices](docs/screenshots/bluetooth.png) |

| Japanese titles | Japanese song playing |
|:---:|:---:|
| ![Song list with Japanese titles](docs/screenshots/japanese-songs.png) | ![Now Playing with a Japanese title, artist and album](docs/screenshots/japanese-now-playing.png) |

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
.venv\Scripts\python tests/test_lock.py
.venv\Scripts\python tests/test_cover.py
.venv\Scripts\python tests/test_now.py
.venv\Scripts\python tests/test_list.py
.venv\Scripts\python tests/test_settings.py
.venv\Scripts\python tests/test_library.py
.venv\Scripts\python tests/test_letters.py
```

This writes `release/DP3_V225.IMG` and its checksum, `release/SHA256SUMS.txt`. The player uses the number to find the newest file. NeoFantasy 1.0 is number 225.

To install the result, see [INSTALL.md](INSTALL.md).

## Source code

NeoFantasy's own source code is in [`firmware/`](firmware) (C, runs on the player) and [`tools/`](tools) (Python, edits the official file), with checks in [`tests/`](tests). Fosi Audio's firmware source code isn't public, so the C code calls functions found by studying the official file.

| File | Purpose |
|---|---|
| `firmware/home.c` | The home screen |
| `firmware/letter.c` | Draws letters with smooth edges |
| `firmware/lock.c` | The lock screen and the unlocking runes |
| `firmware/now.c` | Now Playing |
| `firmware/list.c` | The library menu, its lists and the folders |
| `firmware/settings.c` | The settings and their pages |
| `firmware/bluetooth.c` | The list of Bluetooth devices |
| `firmware/rows.h` | The heading and rows that all lists share |
| `firmware/fosi.h`, `firmware/fosi.ld` | The official functions and variables they use |
| `tools/home.py` | Compiles the home screen and adds it to the official home module |
| `tools/lock.py` | Draws the runes and puts the lock screen in place of the official one |
| `tools/now.py` | Puts Now Playing in place of the official one |
| `tools/lists.py` | Compiles the lists and adds them to the three official list modules |
| `tools/settings.py` | Compiles the settings and the Bluetooth list and adds them to their official modules |
| `tools/compiler.py` | Compiles the C code |
| `tools/emulator.py` | Runs the new screens on a computer |
| `tools/dapimage.py` | Reads and changes the update file: header, texts, pictures, modules and checksum |
| `tools/font.py` | Puts the terminal font in the place of the official letters |
| `tools/names.py` | The fantasy names |
| `tools/artwork.py` | Draws the screens, wallpapers, flask, clock digits and cover |
| `tools/build.py` | Applies the names, artwork and colours, then writes the image |
| `tools/contact_sheet.py` | Shows every picture in an image, for checking |
| `tools/screenshots.py` | Saves the pictures shown above |
| `tests/test_build.py` | Checks the finished image |
| `tests/test_home.py`, `tests/test_lock.py`, `tests/test_cover.py`, `tests/test_now.py`, `tests/test_list.py`, `tests/test_settings.py` | Check the new screens and the song covers in the emulator |
| `tests/test_letters.py` | Draws letters in the emulator and compares every pixel |
| `tests/test_library.py` | Lets the official library scanner read songs and checks the titles it stores |

Official code is changed in these places: the accent colour (one constant), the theme choice (two instructions), the titles the library stores (three short places), the letter spacing (two instructions), the function that draws letters, one jump to the new home screen and the function called when it closes, one jump in each of the three list modules and the Bluetooth module, the home menu without the e-book reader (one menu entry and four short places), the order of the buttons on Now Playing (14 numbers), the wheel check that ends the lock (one instruction), and the drawing functions of the lock screen, Now Playing and the settings, which are replaced.

## Licence

NeoFantasy's own code and artwork are under the [MIT licence](LICENSE). It does not cover Fosi Audio's firmware, which belongs to Fosi Audio, or JetBrains Mono, which has its own licence.

## Credits

- **Fosi Audio:** the official DAP Neo firmware this project modifies.
- **[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono)** (SIL Open Font License 1.1): the letters in menus, titles and quotes, and on the boot screen. The licence is in [`assets/fonts/jetbrains-mono/`](assets/fonts/jetbrains-mono/OFL.txt).
- **NumPy, Pillow, Zig and Unicorn Engine:** used to build and test. None of their code is in the update file.

The concept began as an earlier version of NeoFantasy based on NeoPod and EchoPod. This version is a new project and contains none of their code. That earlier work did help in understanding the update file. The quotes, the home screen layout (cover size, quote bar and timing) and the idea for Now Playing follow the earlier NeoFantasy.

AI coding tools were used to write the code and draw the artwork.
