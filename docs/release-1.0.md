# NeoFantasy 1.0

A fantasy makeover for the Fosi Audio DAP Neo, built on the official firmware V1.37. **It installs by copying one file.** You need no drivers, flash tool or recovery mode.

## What you get

- **Home:** falling runes, quotes typed letter by letter, the cover of the current song, and a menu with only music and settings
- **Lock screen:** turn the wheel to light the runes and open the gate, with three wallpapers
- **Now Playing:** the cover among carved stones, inspired by Javanese *prasasti*, with all seven buttons in one row
- **Library:** song titles from the files' tags instead of file names, including Japanese titles
- **Settings:** every menu shows its present value
- **Look:** one dark emerald theme, a smooth terminal font, and new artwork for start-up, charging and power-off
- **Names:** fantasy menu names in English and Indonesian

## Install

1. Download [DP3_V225.IMG](https://github.com/Yogariefp/NeoFantasy/raw/main/release/DP3_V225.IMG) and [SHA256SUMS.txt](https://github.com/Yogariefp/NeoFantasy/raw/main/release/SHA256SUMS.txt), and compare the checksum.
2. Follow the [install guide](https://github.com/Yogariefp/NeoFantasy/blob/v1.0/INSTALL.md).
3. Afterwards, run **Rebuild the archive** once, so that songs show their titles.

SHA-256: `d1efe7de865e50829bb20c930a471f3fc1db6742a9850fd8ae4956b037433892`

## Good to know

- An earlier build (V222) runs on one real player. The newest Now Playing changes have been tested only in an emulator.
- PNG and progressive JPEG covers are not shown.
- Old MP3 files with Shift-JIS tags need the menu language set to Japanese.
- The player must be running Fosi Audio's official firmware or an earlier NeoFantasy, not NeoPod.
- Installing modified firmware is at your own risk. Keep the official update file so that you can go back.

This is an independent project, not a Fosi Audio release. The official firmware belongs to Fosi Audio. NeoFantasy's own code and artwork are under the MIT licence. The font is [JetBrains Mono](https://github.com/Yogariefp/NeoFantasy/blob/v1.0/assets/fonts/jetbrains-mono/OFL.txt) (SIL Open Font License 1.1).
