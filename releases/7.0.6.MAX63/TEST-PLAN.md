# MAX63 automatic resume test for issue #111

**Use only on a recoverable, supported first-generation MediaNav that starts normally. If an earlier installation is pending, keep its USB connected and do not load this package.** MAX63 cannot take over a MAX57 or MAX61 installation. The automatic restart has only been simulated.

## Before starting

- Check compatibility in the project README. Factory MediaNav Evolution and newer units are unsupported. A failed installation can leave the unit unusable.
- Back up files and settings, have the radio code ready and provide stable power. Record the starting version.
- Put only upgrade.lgu at the root of a FAT32 USB drive. Start from the normal MediaNav interface. Confirm that the offered version is 7.0.6.MAX63. Never force a downgrade.

## Observe the update

1. Keep power and USB connected through all restarts. Let the application copy and verification finish. If DBoot already matches, the installer can finish without a recovery restart.
2. If the screen shows “Waiting for DBoot”, leave it alone. The installer waits up to 15 seconds and may ask the original MD program to close.
3. If DBoot remains locked and recovery checks pass, expect “Restarting to resume automatically”. Watch for a full restart and automatic continuation without touching the screen. The installer may then spend time verifying all application files.
4. If CE refuses the restart or the lock returns, there is no second automatic restart attempt. A replacement prompt may offer YES to keep the verified original MD DBoot without the newer features. NO pauses. If a prompt appears or progress stops, photograph the entire screen and record the elapsed time. Do not disconnect power, remove the USB drive or delete files.
5. After a successful update, confirm 7.0.6.MAX63 under Settings → System → System version before removing USB. Check that the normal interface and touch controls work on the next full startup.

Report the starting and final versions, whether the unit restarted automatically, whether any input was needed and the last visible message in [issue #111](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/111). Keep private files and radio codes out of screenshots.
