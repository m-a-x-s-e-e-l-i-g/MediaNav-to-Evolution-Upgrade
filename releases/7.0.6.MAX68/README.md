**Experimental update for [hands-free reconnection on the Clio Sporter with the Redmi 13C (#86)](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/86).** This test is intended for a supported first-generation MediaNav running **7.0.6.MAX60** that starts normally. [MAX57](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX57) remains the stable release.

[Download MAX68 ZIP](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/download/7.0.6.MAX68/maxmade-7.0.6.MAX68.zip) · [Istruzioni in italiano](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX68/releases/7.0.6.MAX68/PROVA-IT.md) · [English test plan](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX68/releases/7.0.6.MAX68/TEST-PLAN.md)

### What changes

We reproduced a case offline where MediaNav marked a hands-free connection as disconnected immediately after it succeeded. An empty list of paired phones triggered the change. This could explain the missing icons and greyed-out Phone buttons. We still need to confirm the cause in the car.

MAX68 keeps the hands-free status during that check and requests the list once more. If the second response cannot identify a known active phone, MediaNav skips opening a phonebook. The update retains [MAX60 automatic reconnection when Bluetooth starts late](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/85) and MAX51 music control recovery. It uses MAX60 as its base and excludes the separate MAX61–67 experiments.

### Before installing

Read the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility) and have your radio code ready. Factory Evolution and newer units are unsupported. Do not start a new update while a previous installation is pending. A failed update can leave the unit unusable.

While parked, copy only `upgrade.lgu` to the root of a FAT32 USB stick. The standalone file and the one in the ZIP are identical. Confirm that the offered version is **7.0.6.MAX68**. Keep power stable and USB connected through all restarts. Confirm the installed version under **Settings → System → System version** before removing the stick.

### Verification

All [565 offline checks](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX68/releases/7.0.6.MAX68/VERIFICATION.json) passed, including 181 hands-free checks, 63 reconnect checks and a simulated application update from MAX60. Two extraction methods verified all 1,922 files. In-car installation, call routing and live phonebook sync remain unverified.

Contact sharing is optional. Please report results on [#86](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/86) without names, phone numbers or raw logs.
