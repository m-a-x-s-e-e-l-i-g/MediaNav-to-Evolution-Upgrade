# Which MediaNav version am I running?

Open **Settings → System → System version** to identify the installed MAXmade release. For example, `7.0.6.MAX30` identifies MAX30. The application reads [`\Storage Card\System\Version_Info.txt`](../analysis/decompiled/705md/AppMain.exe/decompiled.c#L103443). This is the version to compare with the download and include in a bug report.

The same unit can show **`F/W Ver: 4.0.6.0413(C2)`** in the detailed panel. This identifies the firmware reported for the MICOM, a separate microcontroller. Both readings can be correct. The 4.x number alone tells you neither which MAXmade release is installed nor whether the update failed.

## Detailed version fields

For component troubleshooting, start from System version and follow [steps 1–2 for the keypad](../README.md#accessing-the-micom-test-menu). Enter `1111` and press OK. This opens the version panel without enabling service test mode or entering MICOM Test. For routine update checks, the normal System version is sufficient.

The [version panel code](../analysis/decompiled/705md/AppMain.exe/decompiled.c#L12671-L12708) reads the following registry values under `HKEY_LOCAL_MACHINE\LGE\SystemInfo`, except for the built-in application stamp.

| Panel label | What it identifies | Source |
| --- | --- | --- |
| F/W Ver | MICOM firmware | `VerMicomFW`, [reported by MicomManager](../analysis/decompiled/705md/MicomManager.exe/decompiled.c#L8724) |
| B/L Ver | Bootloader | `Bootversion` |
| S/W Ver | AppMain build stamp | Built-in date and build number, displayed as `02.16.17195` in the examined 7.0.5.MD code |
| OS Ver | Operating system | `OSVersion2` |
| Blue Ver | Bluetooth software | `VerBlue` |
| Navi Ver | Navigation software | `NaviVersion` |
| DAB Ver | DAB manager and firmware, when DAB is present | `DAB Mgr Version` followed by `DAB FW Version` in parentheses |

## What the update includes

| Package examined | MICOM identity in `upgrade/firmware.hex` |
| --- | --- |
| Official 4.1.0 | `4.1.0.0414(C2)` |
| 7.0.5.MD, MAX30, MAX42, MAX57 and MAX64 | `4.0.6.0413(C2)` |

The listed MAXmade packages carry the same MICOM file as the 7.0.5.MD conversion. A full update can therefore replace a newer MICOM image with an older one while upgrading the application software. The [Clio owner in #76](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/76) saw the expected MICOM identity after MAX30. Without a pre-update F/W reading we cannot tell whether that particular unit changed MICOM versions. [The Logan report in #74](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/74) describes testing both images on first-generation hardware.

**Keep using the [hardware compatibility guidance](compatibility.md#maxmade-scope).** Neither the 4.x component number nor a 7.x software version identifies the hardware generation on its own. Leave the packaged files intact. A difference between these readings is no reason to flash a separate MICOM file or reinstall the update.

## When the installer requests a MICOM update

After [successful extraction](../analysis/decompiled/705md/UpgradeManager.exe/decompiled.c#L2475-L2479), the native installer enters the firmware stage. If it finds the MICOM manager window, it [requests an update](../analysis/decompiled/705md/UpgradeManager.exe/decompiled.c#L3510-L3514). The [handler for command 199 with parameter `0x1234`](../analysis/decompiled/705md/MicomManager.exe/decompiled.c#L10159-L10175) selects `\Storage Card3\upgrade\firmware.hex`. The [transfer routine](../analysis/micom-update-transport.md) loads the image and sends selected blocks to the controller. The request and the bundled version alone cannot prove which writes completed on a specific unit.

The later [application installation and resume step](installer-resume33.md) does not reflash MICOM. To check for an actual component change, record both System version and F/W Ver before and after the full installation.
