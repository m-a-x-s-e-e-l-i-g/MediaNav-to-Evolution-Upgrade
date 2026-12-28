# Compatibility and historical reports

## MAXmade scope

- Original first-generation MediaNav hardware, originally running 4.x; minimum starting version **4.0.3**.
- The same hardware already converted to **7.0.5.MD** is included.
- Factory MediaNav Evolution and later hardware are unsupported by this full package.
- Old conversion reports do not establish MAXmade installation/runtime compatibility.

## USB sticks for installation

Use FAT32 and put only `upgrade.lgu` at the root of the stick. The earlier **64 MB–4 GB** recommendation was a starting point. Successful installations with larger sticks rule out a universal 4 GB ceiling. A stick that plays music may still fail to trigger an update.

| Capacity | Installation reports |
| --- | --- |
| 1 GB | Worked for [a Clio owner after a 16 GB stick failed](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/108#issuecomment-7962800937) and for the Sandero owner below. |
| 4 GB | [A Logan MCV owner installed MAX33](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/71) using a 4 GB FAT32 stick. |
| 8 GB | [One owner reported success](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/108#issuecomment-7966289502). [The maintainer’s 8 GB stick failed](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/108#issuecomment-7968113714). |
| 16 GB | [One owner used 16 GB for every update](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/108#issuecomment-8000339626). [Another unit did not detect the update](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/108#issuecomment-7968477078). |
| 32 GB | [Asked about in #108](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/108), with no confirmed installation result in that thread. |

If you have both 16 GB and 32 GB available, try the 16 GB stick first. If the normal interface shows no update prompt, [check the file and installed version](../README.md#no-update-dialog), then try a different stick, preferably 1–4 GB. **Once an update starts, keep power and USB connected through all restarts.**

## MAXmade owner reports

These reports cover individual vehicles and upgrade paths. Check the [release notes](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/latest) for the current package.

- **2013 Dacia** — 4.1.0 → MAX33 → MAX42. [The owner confirmed](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/64#issuecomment-7843594709) that MP3 playback, the Next button and folder navigation worked again on MAX42.

- **2015 Dacia Logan MCV** — 4.0.3 → MAX33 → MAX43. [TerpC confirmed](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/81#issuecomment-7892240553) that the redesigned Home screen loads normally, the moon turns off the display, both themes survive a full restart and Bluetooth media works. This route did not test a direct upgrade from 4.x to MAX43.
- **2015 Renault Sandero Stepway (Brazil)** — 4.0.3 → base conversion → first repository release → MAX33. [The owner reported](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/65) working Bluetooth artwork with a Samsung S21 and YouTube Music.
- **2014 Dacia Logan MCV (France)** — 4.0.6 → MAX33 using a 4 GB FAT32 stick. [The owner reported](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/71) one radio code prompt and confirmed the new interface, Bluetooth music and clock.
- **2015 Renault Sandero (base)** — original 2013 unit, 4.0.3 → MAX33 using a 1 GB FAT32 stick. [The owner reported](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/discussions/21#discussioncomment-20034829) a radio code prompt, working radio, Bluetooth audio and calls, more reliable Bluetooth connections and playback from a USB drive larger than 4 GB.

## Original conversion reports

These reports came from the former 7.0.5.MD guide:

- **4.1.0:** Renault Clio IV, 2012 model; [issue #7](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/7) contains a warning.
- **4.0.7:** reported working.
- **4.0.6:** 2014 Renault Clio IV.
- **4.0.5:** reported by [dgm1g15 in issue #2](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/2).
- **4.0.3:** reported working.
- **6.0.3MD:** described as expected to work, not a confirmed result.

## Older downgrade instructions

- The old conversion guide described a separate removal LGU for returning to 4.0.6.
- That procedure was not checked for MAXmade. Restoring applications alone does not reverse a full OS/boot/MCU update.
- The original instructions remain in [Git history](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/d20347b8faebd1d54fea403a1ad36af462d67ee0/Upgrade_705MD_FavreMod/README.md#downgrade).
- Current installation, backup, CE/DBoot and MICOM instructions stay in the [main guide](../README.md).
