**Already in recovery with an earlier update pending? Do not insert this build or replace the USB files.** The active installer must finish its own transaction. See [issue #111](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/111) for the MAX57 recovery steps. This package cannot restore 7.0.5 MD.

## MAX61 installer test

This is a full prerelease for supported first-generation MediaNav units that start normally. It builds on stable MAX57 and focuses on the DBoot file lock seen when moving from 7.0.5 MD. The clock and Bluetooth experiments from MAX58–60 are excluded. Testing on a physical head unit is still pending.

### What changes

- If DBoot is busy during replacement, the installer waits for it to exit. When it can identify the exact 7.0.5 MD executable, process path and window owner, it sends one normal close request and checks again. It never forces DBoot to exit.
- If replacement is still blocked after 15 seconds, the installer offers to keep the original DBoot only when it can verify that file. **YES** keeps the older startup helper and continues the update. **NO** pauses and saves progress. This choice survives a restart. No other file can be skipped. An unreadable file or a failure during final verification still pauses installation.
- In the separate **MediaNav recovery** menu, **NO** opens Windows CE directly during a pending installation or when MD DBoot was retained. This avoids launching the old updater again.

### Installation

Read the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility) and [test plan](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX61/releases/7.0.6.MAX61/TEST-PLAN.md) first. Factory MediaNav Evolution and newer units are unsupported. Have backups and your radio code ready. Losing power during installation can leave the unit unusable.

From a normally running system, use the standalone **upgrade.lgu** or the identical file inside **maxmade-7.0.6.MAX61.zip**. Copy only upgrade.lgu to the root of a FAT32 USB drive. Confirm the offered version is **7.0.6.MAX61**. Keep power stable and USB connected through all restarts. Confirm the version under Settings → System → System version before removing the drive.

### Verification

Two extraction methods verified all 1,922 files. Compared with MAX57, 1,917 are unchanged, including DBoot, the kernel and MCU payload. The changes are the installer, recovery menu, updater, diagnostics version label and system version.

All [219 offline checks](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX61/releases/7.0.6.MAX61/VERIFICATION.json) passed. These include the original 7.0.5 MD and stable MAX57 application sets after initial handoff, the skip choice, interrupted recovery and file verification with simulated Windows CE calls. They do not prove physical installation or recovery on a particular unit.

SHA-256 for upgrade.lgu is 07e41b098b946fc93f9ca8cec961b52226d359c31aff850d20ba4a6f1ff572e7. Full checksums and the matching SnurkPlayer source are attached.
