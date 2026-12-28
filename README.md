# MediaNav MAXmade

Upgrade a **first-generation Renault or Dacia MediaNav** to Evolution software with one USB update. MAXmade adds a redesigned interface, Bluetooth and USB playback improvements, and access to Windows CE.

[Check compatibility](#compatibility) · [Download upgrade.lgu](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/latest/download/upgrade.lgu) · [Latest release notes and checksums](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/latest) · [Installation](#before-you-start)

| Home | Media |
| --- | --- |
| ![MAXmade home screen](assets/ui/max04/home-after.jpg) | ![MAXmade media player](assets/ui/max04/media-after.jpg) |

## What changes

- **Display.** Choose Light or Dark in **Settings → Display**. Tap the moon on Home to turn off the screen without changing your theme.
- **Startup.** In **Settings → System → page 2**, choose Last source or Main menu and set how long the unit waits for USB storage.
- **Bluetooth.** Save up to eight phones, connect one at a time and see album art from supported devices. Bluetooth playback has less audio delay.
- **USB music.** Resume your last track and playback position. The player also improves track changes, shuffle, repeat, playlists, tags and artwork.
- **USB video.** While parked, open **Media → USB → List** and tap an MP4, MKV or AVI file. [SnurkPlayer](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer#screenshots) adds touch controls, resume, audio tracks and external SRT subtitles. Keep a playable MP3 in the same folder. Playback is experimental and can stutter. There is no motion lockout. Close the player with the red X before driving.
- **Navigation.** Open Navigation or Map without the recurring warning. The update includes the fix for the “File corruption detected” error.
- **Backups and diagnostics.** [Open Windows CE with DBoot](#access-windows-ce-with-dboot) to back up files. Enable Debugging in System Settings to save logs to USB.
- **Installation and recovery.** The English-language updater verifies copied files and can resume interrupted application installation. Recovery depends on where the update stopped.

## Compatibility

**Check your unit before downloading.** Open **Settings → System → System version** and compare it with the [supported starting versions](docs/compatibility.md#maxmade-scope). This update is for first-generation MediaNav hardware, including units already converted to Evolution software. You can install MAXmade directly on a supported original unit.

**Factory MediaNav Evolution and later hardware are unsupported.** Model and year alone cannot identify your unit.

| Model | Model years |
| --- | --- |
| Renault Clio IV | 2012–2015 |
| Renault Captur I | 2013–2014 |
| Renault Master III | 2012–2014 |
| Dacia Logan MCV | 2014–2015 |
| Renault Sandero (base) | 2015 |
| Renault Sandero Stepway (Brazil) | 2015 |

See the [owner reports](docs/compatibility.md#maxmade-owner-reports) for tested vehicles and upgrade paths. The [original conversion reports](docs/compatibility.md#original-conversion-reports) cover earlier software.

## Requirements

- A compatible first-generation MediaNav.
- Your [radio unlock code](Radio_Code.md).
- A FAT32 USB stick with enough free space for `upgrade.lgu`. Prefer **1–4 GB** if available. Owners have also installed updates using **8 GB and 16 GB** sticks, with mixed results. See [USB stick sizes and owner reports](docs/compatibility.md#usb-sticks-for-installation).

## Before you start

**Review the [open issues](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues) and [latest release notes](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/latest) first.** This update replaces system software and applications. A failed update can leave the unit unusable. Recovery and rollback are unverified.

1. Record the installed version under **Settings → System → System version** and keep your [radio unlock code](Radio_Code.md) handy.
2. Back up your unit if possible. Write down your vehicle settings and radio presets because the update can replace them.
3. Prepare the FAT32 USB stick. Formatting erases the stick, so copy anything you need off it first.
4. Download [upgrade.lgu](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/latest/download/upgrade.lgu). Note the version and compare the file’s SHA-256 with the checksum for `upgrade.lgu` on the [release page](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/latest).
5. Copy only `upgrade.lgu` to the root of the stick, keeping the filename unchanged. Safely eject the stick.

## Install MAXmade

1. Start the engine and wait for the normal MediaNav interface.
2. Insert the USB stick. Check that the offered version matches the release you downloaded. If the prompt is missing or the version differs, [check the download and USB stick](#no-update-dialog) before proceeding.
3. Press **Update**.
4. **Keep the engine running and the USB stick connected through every restart.** The first 100% screen can be followed by application installation and verification. Temporary Arabic text may appear.
5. Enter your radio code if prompted.
6. When the normal interface returns, open **Settings → System → System version**. Confirm that it matches the downloaded release before removing the USB stick.

**Seeing two different versions?** The normal System version identifies the MAXmade release. The detailed panel’s `F/W Ver` identifies the MICOM microcontroller. [How to read the version fields](docs/versions.md).

## Access Windows CE with DBoot

**Windows CE** is the desktop underneath the normal MediaNav interface. **DBoot** lets you open it to copy files and make backups. Use it after installation is complete and the update USB has been removed.

1. Start from a **full boot** and watch the Renault/Dacia logo. Waking from standby can skip this screen.
2. When the **DBOOT** message appears, swipe horizontally across **more than half the screen's width** in one continuous movement. Either direction works.
3. Press **OK** in the Windows CE prompt; **Annuler** cancels it.
4. Wait for the restart into the Windows CE desktop.

The boot-screen gesture window lasts about **five seconds**. If you miss it, retry on the next full boot. If the text never appears, check that DBoot is installed and the unit is not merely resuming from standby. Swiping in the normal interface depends on the installed `dboot.ini` configuration.

To return to MediaNav, double-tap **Redemarrer** and confirm. **Redemarrer WinCE** opens the prompt for another CE restart. The CE boot choice is one-time.

### USB and backup locations in CE

The USB mount is normally **MD**, under **My Device**. If it is missing, try **Start > Programs > USB PHY On**, then reconnect the stick and reopen My Device. The four **Storage Card** volumes are internal storage.

- Applications: `\Storage Card\System\Blue.exe` and `\Storage Card\System\AppMain.exe`.
- Bluetooth pairing database: `\Storage Card2\DATA\BLUE\sc_db.db`.

Copy backups from the unit to USB/PC and check that the copied files are readable.

## Accessing the MICOM Test menu

1. Go to Settings > System > System version.
2. Follow the image and press the screen at points 1 to 5.

   <img width="403" height="265" alt="MediaNav system version screen showing the five points to press in order" src="https://github.com/user-attachments/assets/f8df3f4a-0242-4a53-8714-a166f1137a21?raw=1" />

3. If test mode is currently Off, enter `0362` and press OK to enable it. **This code toggles test mode**: entering it again turns test mode Off.
4. Enter `3748` and press OK to request the MICOM service screen through its power-state transition.

### Service codes

Enter these codes in the keypad opened by steps 1–2 above. Service test mode is separate from the **Debugging** setting used for USB logging in diagnostic builds.

| Code | Requires test mode | Function traced in the firmware |
| --- | --- | --- |
| `0362` | No | Toggles test mode On/Off. It does not always enable it. |
| `3746` | Yes | Directly requests the service-tool window. |
| `3748` | Yes | Requests power state 2, which leads to a separate service-screen path. |
| `1111` | No | Opens [detailed component versions](docs/versions.md#detailed-version-fields). |
| `6971` | Yes | Closes the main MediaNav application and starts Windows Explorer on the Windows CE desktop. |

**`3746` and `3748` select different paths; they are not interchangeable entry codes.** The `3740`–`3749` family sends its final digit to Micom as a command selector. The effects of all remaining selectors have not been fully established, so they are not listed as instructions here.

These meanings come from firmware analysis; behavior on every supported unit has not been confirmed. If MICOM blanks the screen or restarts the radio, record the exact entry sequence and see [the open MICOM/RVC issue](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/53). Switching codes is not a confirmed fix for that problem.

**`DSI_Config` requests CAN configuration; it is not a general Save button.** The RVC control sends its own configuration command when toggled. On the reported failure path, the old interface can show the changed state even when the command fails, so an On label alone does not confirm that the setting was applied or retained after restart.

## Troubleshooting

### No update dialog

Check that the unit recognizes the FAT32 stick and that `upgrade.lgu` is at its root. Look for an accidental double extension such as `upgrade.lgu.lgu`. The updater may skip a release if the installed version is equal or newer. If no update has started, try a different [FAT32 stick](docs/compatibility.md#usb-sticks-for-installation). If the problem persists, report both versions and the stick’s capacity.

### Returning to an older version

Returning from MAXmade to an older version has not been tested. The updater may refuse an older version number, and copying back the apps alone does not undo the full system update. The [compatibility notes](docs/compatibility.md#older-downgrade-instructions) explain the historical procedure and its limits.

## Release details

See the [latest release](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/latest) for changes and download checksums. The [release archive](docs/releases.md#release-records) contains verification reports, known limitations and earlier builds.

## Development

| Start here | Contents |
| --- | --- |
| [Developer guide](docs/development.md) | Setup, repository layout and full-payload reproduction |
| [Source and tools](tools/README.md) | Patch code, verification fixtures, Ghidra exports and UI generators |
| [Research index](docs/research.md) | How the applications, Bluetooth, USB, updater and platform work |
| [Decompiled source](docs/source-index.md) | Address-linked C exports and module metadata |
| [Release workflow](docs/releases.md) | Full LGU builds, checks and GitHub Releases |

## Credits

MAXmade builds on the original **FavreMod** conversion, DBoot and the included navigation corruption fix. Original contributors retain credit. Special thanks to [KwidTechsolutions](https://www.youtube.com/@KwidTechsolutions1).

Thanks to [emstoica](https://github.com/emstoica) for the iPhone artwork fix and to [gotta91](https://github.com/gotta91), [darknessguto-wq](https://github.com/darknessguto-wq), [mulhollandmartin-arch](https://github.com/mulhollandmartin-arch) and [TerpC](https://github.com/TerpC) for in-car testing and feedback.

[Provenance and credits](docs/provenance.md) records the original sources and tool versions. The old standalone packages remain in Git history. GitHub Releases hosts the complete update.
