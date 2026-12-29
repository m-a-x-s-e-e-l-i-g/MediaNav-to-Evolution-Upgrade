# MAXmade 7.0.6.MAX68 | Hands-free test for [#86](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/86)

Thank you for testing MAX60 on your Clio Sporter with the Redmi 13C. Your last photo confirmed the installed version. This full experimental update keeps the MAX60 automatic reconnect changes and MAX51 music control recovery. It has only been tested offline.

When the hands-free connection succeeds, MediaNav asks for the list of paired phones. If the reply is empty, MAX68 keeps the hands-free status during that check and asks once more. If it cannot identify a known active phone on the second attempt, it skips opening a phonebook. We do not yet know whether this caused the missing icons on your unit.

## Before installing

- Only for this test on a normally starting first-generation MediaNav running **7.0.6.MAX60**. Do not install on factory Evolution or newer hardware, or during a pending installation. Read the [compatibility and backup instructions](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility). Have your backup and radio code ready. A failed update can leave the unit unusable.
- While parked with stable power, extract the ZIP on a computer. Copy only `upgrade.lgu` to the root of a FAT32 USB stick. Confirm the offered version is **7.0.6.MAX68**. Keep the USB stick connected and power stable through all restarts and verification. Check **Settings → System → System version** before removing the stick.
- If the recovery menu or an error appears again, keep power and USB connected, note the exact screen and ask for help before proceeding. Do not swap packages, force a restart or repeat the update.

## Try it while parked

Keep the same pairing and phone name. Leave calls and media enabled. No USB logs are needed.

1. **Keep contacts and call history off.** Start with Bluetooth already on. After the phone connects, check the signal and battery icons, open Phone, try a call and check music and Next. Turn Bluetooth off and on again on the Redmi. Repeat the checks.
2. **Try a late connection.** After a full shutdown, start with Bluetooth off. Switch it on 30 seconds after Home appears. Repeat after another full shutdown with a four-minute delay. Let it connect automatically. Note whether the icons and Phone buttons stay available. Disconnect deliberately in MediaNav and check that it stays disconnected for three minutes.
3. **Optional, only if you are comfortable sharing contacts with your car.** If the phone allows this without deleting the pairing, enable contact and call-history sharing. The car may store a local copy. Reconnect, wait for sync and check whether contacts and recent calls open. Repeat after two full shutdowns. Try one incoming and one outgoing call while parked. You can skip this step entirely and keep sharing off.

If the problem returns, check whether music still works and whether a call actually uses the car speakers and microphone. Try one manual reconnect and tell us what it restores. Stop if the wrong phonebook appears. No need to rename your phone, remove the pairing or reset MediaNav.

## Short reply on [#86](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/86)

Please include the installed version, number of successful reconnects out of attempts, sharing on/off, whether the icons, calls and music worked, and whether contacts and history opened if tested. Please keep names, numbers, screenshots of contacts and raw logs private.
