# Install NeoFantasy

These steps install NeoFantasy 1.0, the file `DP3_V225.IMG`. You copy one file to internal storage and need no extra tools. Earlier versions, up to version 222, were installed this way on one player. Version 1.0 itself **has not been confirmed on a player yet**.

## Before you start

- The player must be running Fosi Audio's official firmware or an earlier NeoFantasy. This method does not work from custom firmware such as NeoPod: restore the official firmware through recovery mode first.
- Charge the battery and back up your files.
- Keep the official update file, so you can go back.
- Download [DP3_V225.IMG](https://github.com/Yogariefp/NeoFantasy/raw/main/release/DP3_V225.IMG) and [SHA256SUMS.txt](https://github.com/Yogariefp/NeoFantasy/raw/main/release/SHA256SUMS.txt).
- Check the download. In PowerShell, run `Get-FileHash DP3_V225.IMG` and compare the result with `SHA256SUMS.txt`. If they differ, don't install the file.

## Install

1. Connect the player to your computer and choose **USB Data Copy**.
2. Open the player's **internal storage**, not the microSD card.
   If the computer shows only the microSD card, stop here. Installing from the microSD card is not supported by the start-up update check found in V1.37.
3. Delete any other `DP3_V###.IMG` or `RKNANOFW.IMG` file there. The player picks the highest number.
4. Copy `DP3_V225.IMG` to the top level, not into a folder.
5. Eject the player safely and unplug it.
6. Turn the player off and on. Leave it alone until the update finishes.
7. For the fantasy names, choose **English** or **BahasaIndonesia**.
8. Open **The Archive** and choose **Rebuild the archive** (**Arsip** and **Susun ulang arsip** in Indonesian). Songs that were added before version 217 show their file names until you do this.

## Go back to the official firmware

Delete the NeoFantasy file from internal storage if it is still there, then copy the official file the same way. If the player doesn't start, use recovery mode to install the official file.
