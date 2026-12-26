# MAX61 installer test for issue #111

**Only install on a supported first-generation MediaNav that already starts normally. If any earlier update is pending, leave its USB connected and do not load this package.** MAX61 has its own recovery files. It cannot replace a running MAX57 installer or restore a previous MD system.

## Before the update

- Check compatibility in the project README. Factory MediaNav Evolution and newer units are unsupported.
- Park safely, back up your files and settings, and have your radio code ready. Make sure the unit has stable power throughout the update. A failed installation can leave the unit unusable.
- Note your starting version. Use a FAT32 USB drive with only upgrade.lgu at the root. Start in the normal MediaNav interface. Proceed only if offered 7.0.6.MAX61. Keep power and USB connected through all restarts. Never force a downgrade.

## What to watch for

1. Allow the application copy and verification steps to finish. DBoot is the final application target. If its existing file matches the release, no replacement is needed.
2. If the original 7.0.5 MD DBoot is still running, the installer may request a normal close. It checks again before trying to replace the file.
3. After the replacement timeout, a prompt may offer to keep the verified MD DBoot. YES keeps the older startup helper and continues verifying the rest of the update. The newer DBoot features will be absent. NO pauses with the files saved. This choice applies only to that prompt. In the separate recovery menu, YES resumes the update and NO opens Windows CE.
4. If the installer pauses, photograph the full screen with the phase, error and file path. Do not remove the USB drive, delete files or interrupt power. An unknown, damaged or unreadable DBoot cannot be skipped.
5. On success, check Settings → System → System version for 7.0.6.MAX61 before removing the USB drive. Confirm that the normal interface returns on the next full startup.

Please report your starting and final versions, whether the skip prompt appeared, what you chose and what happened at the next startup in [issue #111](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/111). Keep private files and radio codes out of screenshots.
