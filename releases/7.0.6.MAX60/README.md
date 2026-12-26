**MAXmade 7.0.6.MAX60** is a test release for [Bluetooth reconnection after startup (#85)](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/85). It is a full update based on stable MAX57 for supported first-generation MediaNav units. In-car testing is pending. This build does not include the experimental clock changes from MAX58 and MAX59.

### When the phone becomes available late

If MediaNav starts while Bluetooth is off on your phone, the original connection scan can finish before you turn Bluetooth back on. MAX60 gives the first phone in the paired list up to five more chances to connect. The first retry comes 15 seconds after the scan ends. Further retries wait 30, 60, 120 and 180 seconds after a failed attempt. An unanswered request does not start another overlapping attempt.

Connection, manual selection or cancellation stops the pending retries. Before sending a request, MediaNav checks that the target phone and list size are unchanged and that no phone or audio connection is already active.

### The short-stop fix from MAX51

This build also includes the [MAX51 fix](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX51) for a problem seen after a quick stop for fuel. The phone reconnects, but the player shows **No title**, the cover stays blank and Next or Play/Pause stops working. If the media-control connection (AVRCP) fails with `0x81a`, MediaNav retries that connection for the same phone after 2, 5 and 10 seconds. It discards missed button presses. Cover art still depends on the phone and app.

### Install and test

Read the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility) first. **Factory MediaNav Evolution and newer units are unsupported.** Have your backups and radio code ready. An interrupted update can leave the unit unusable.

Download **maxmade-7.0.6.MAX60.zip** for the firmware and test plan, or use the identical standalone **upgrade.lgu**. While parked, copy only `upgrade.lgu` to the root of a FAT32 USB drive. Confirm the offered version is **7.0.6.MAX60**. Keep power stable and the USB drive connected through all installation restarts.

Follow the [test plan](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX60/releases/7.0.6.MAX60/TEST-PLAN.md) and report results on [#85](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/85). Please keep raw logs private.

### Verification

Two extraction methods verified all 1,922 files. All [383 offline checks](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX60/releases/7.0.6.MAX60/VERIFICATION.json) passed, including 63 Bluetooth checks and a simulated application update from MAX30 after the initial installer handoff. Real radio timing and installation on the affected unit remain unverified. Checksums and matching SnurkPlayer source are attached.
