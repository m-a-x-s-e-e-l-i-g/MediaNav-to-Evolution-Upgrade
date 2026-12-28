# MAX64 test plan for issues #10 and #111

**This is an experimental full update for a recoverable, supported first-generation MediaNav that starts normally. If an earlier installation is pending, keep its USB connected and do not load this package.** There has been no physical test of the audio changes or automatic restart.

## Before installing

- Check compatibility in the project README. Factory MediaNav Evolution and newer units are unsupported. A failed installation can leave the unit unusable.
- With the car parked, record the starting version and existing balance, fader, bass, midrange and treble. Compare the left and right sides on FM or USB with the sound you hear on a hands-free call. Note distortion separately from the number of speakers.
- Back up files and settings, have the radio code ready and provide stable power. Put only upgrade.lgu at the root of a FAT32 USB drive. Start from the normal MediaNav interface. Confirm that the offered version is 7.0.6.MAX64. Never force a downgrade.

## During installation

1. Keep power and USB connected throughout. A normal installation can finish without a recovery restart.
2. If “Waiting for DBoot” appears, allow the installer to work without touching the screen. It waits up to 15 seconds and may ask the original MD program to close.
3. If DBoot stays locked and the recovery checks pass, expect one automatic restart request and continued installation from internal storage. Let file verification finish.
4. If CE refuses or the lock returns, there is no second automatic restart attempt. At replacement, YES may keep a verified original MD DBoot without the newer features. NO pauses. If a prompt appears or progress stops, record the message and elapsed time. Keep power and USB connected and do not delete any files.
5. After completion, confirm 7.0.6.MAX64 under Settings → System → System version before removing the drive.

## After a full startup

1. **Listen before opening the sound settings.** Start FM or a familiar USB track at moderate volume. Listen for changes over the first 15 seconds. Note whether either side is missing at first and whether it returns by itself.
2. Compare a hands-free call at a comfortable call volume. Record which speaker plays, whether speech is distorted on your end, and whether the other person hears distortion.
3. Check all five stored settings against the originals. If one side is still missing, move balance by one step, restore the original value and press OK. Record whether FM or USB and calls change separately.
4. Check again after a normal full shutdown and startup. If debugging was already enabled, look for module 4 events 410–414 and 420–424. Share only relevant rows, after removing any private information.

Report audio results in [#10](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/10) and any installer behavior in [#111](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/111). Include starting and final versions and the vehicle model and year.
