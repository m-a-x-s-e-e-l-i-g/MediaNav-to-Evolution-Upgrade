**MAXmade 7.0.6.MAX62** tests a fix for Home showing UTC while Map shows local time on units with a leftover Android navigation profile. If both clocks already agree, keep your working setup.

Thanks to [@bbezcioglu](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/80#issuecomment-8099604415) for finding that switching to the `lge_ulc` profile restored both Automatic and Manual on his Clio, and for sharing the logs and configuration.

### What changed

- The bundled Android profile now uses the same Windows CE clock synchronizer as `lge_ulc` by default. This lets navigation pass the local time offset to the system clock. MAX62 leaves your `SYS.TXT` untouched. Explicit overrides can still affect synchronization.
- Clock diagnostics now recognize Android profiles and scan files up to 3,584 bytes. The old 2,048-byte limit applied only to the diagnostic scan.
- MAX62 builds on MAX59 and keeps its manual clock correction. The separate MAX60 Bluetooth and MAX61 recovery experiments are excluded. The [MICOM Test restart](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/53) remains under investigation.

### Install and test

This is a full firmware update for supported first-generation MediaNav units already running MAXmade and starting normally. **Factory MediaNav Evolution and newer units are unsupported.** Read the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility) first. Have your backup and radio code ready. Do not start another update while an installation is pending. Interrupting the update can leave the unit unusable.

Download **maxmade-7.0.6.MAX62.zip** for the firmware, [test guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX62/releases/7.0.6.MAX62/TEST-PLAN.md) and clock log decoder. The standalone **upgrade.lgu** is identical. With the vehicle parked, copy only `upgrade.lgu` to the root of a FAT32 USB stick. Confirm the offered version is **7.0.6.MAX62** and keep power stable and the stick inserted through all installation restarts.

### Verification

**In-car confirmation is pending.** [Offline checks](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX62/releases/7.0.6.MAX62/VERIFICATION.json) verified all 1,922 firmware files. Only `config/devices/android.ini` changed inside the navigation archive. The simulated upgrade preserved the existing `SYS.TXT`. The remaining test is whether Home and Map agree after GPS lock and a full restart on an affected unit.

Checksums and the matching SnurkPlayer source are attached.
