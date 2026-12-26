**MAXmade 7.0.6.MAX59** is a diagnostic prerelease for [the three-hour clock difference in #80](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/80). It’s a full update for supported first-generation Renault and Dacia MediaNav units already running MAXmade. The automatic clock issue is still under investigation. In-car testing is pending.

### What changed

- In Automatic mode, the new diagnostics trace the navigation time provider, the requested time-zone offset, Windows CE’s response and subsequent clock changes by MicomManager.
- When USB logging is active, MAX59 automatically checks `\Storage Card4\NNG\SYS.TXT` for the device profile and time-sync overrides. It leaves the file untouched and records only status codes and setting categories.
- In Manual mode, setting the correct local time and pressing **OK** saves a correction that follows the UTC clock. You may need to set it again after changing time zones or daylight saving time. Choosing **Automatic → OK** clears the correction.

### Install and test

Read the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility) first. **Factory MediaNav Evolution and newer units are unsupported.** Have a backup and your radio code ready. Losing power or interrupting the update can leave the unit unusable.

Download **maxmade-7.0.6.MAX59.zip** for the firmware, test guide and clock log decoder. The standalone **upgrade.lgu** is identical. With the vehicle parked, copy only `upgrade.lgu` to the root of a FAT32 USB stick. Confirm the offered version is **7.0.6.MAX59**. Keep power stable and the stick inserted through all installation restarts.

Follow the [clock test guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX59/releases/7.0.6.MAX59/TEST-PLAN.md) using a separate USB stick. Please share the decoded clock log and the Home, Map and dashboard readings on [#80](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/80). Full debug logs can contain unrelated personal information. No MICOM Test, DBoot or manual edits to SYS.TXT are needed.

### Verification

Both extraction methods verified all 1,922 files. The [offline checks](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX59/releases/7.0.6.MAX59/VERIFICATION.json) covered simulated navigation sync, rejected clock writes, SYS.TXT parsing, log capture, manual time, startup and installation recovery. See **SHA256SUMS.txt** for file checksums. The matching SnurkPlayer source is attached.
