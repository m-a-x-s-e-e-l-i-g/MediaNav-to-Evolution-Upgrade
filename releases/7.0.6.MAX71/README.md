Open **Settings → System → page 2 → Windows CE** and confirm with **OK**. Tap **Back to MediaNav** at the top of the desktop to return to the running interface without rebooting. Debugging can stay off. The DBoot gesture is unchanged.

This is an experimental full update for [#116](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/116), intended for a normally starting first-generation MediaNav (MN1) running **7.0.6.MAX68**. It retains MAX68’s Bluetooth changes. [MAX57](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX57) remains the stable release.

[Download MAX71 ZIP](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/download/7.0.6.MAX71/maxmade-7.0.6.MAX71.zip) · [Test plan](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX71/releases/7.0.6.MAX71/TEST-PLAN.md) · [Checksums](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX71/releases/7.0.6.MAX71/SHA256SUMS.txt)

### Before installing

Read the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility) and have your radio code ready. Do not install on factory Evolution or newer hardware, or while an update is pending. A failed update or changes to Windows CE system files can leave the unit unusable.

While parked with stable power, copy only `upgrade.lgu` to the root of a FAT32 USB stick. The standalone file and the one in the ZIP are identical. Confirm that the offered version is **7.0.6.MAX71**. Keep the stick connected through all restarts and verification. Check **Settings → System → System version** before removing it.

### What needs testing

All [625 offline checks](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX71/releases/7.0.6.MAX71/VERIFICATION.json) passed, including 59 desktop and Settings checks. All 1,923 packaged files were verified. Installation, touch response and window behavior still need confirmation on an MN1.

Please try **Cancel** first, then open the desktop and return twice. Check that the taskbar clears and MediaNav responds normally. Explorer may remain running in the background. Please share your results on [#116](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/116).
