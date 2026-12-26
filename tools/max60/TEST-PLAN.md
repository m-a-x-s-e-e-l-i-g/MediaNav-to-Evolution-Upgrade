# MAXmade 7.0.6.MAX60 | Bluetooth reconnection test for #85

Hi @domenicopietro77-source, thank you for offering to test this on your Clio.

This full test update is based on MAX57 for the original first-generation MediaNav. It keeps the MAX51 Bluetooth playback fix. It adds delayed reconnection attempts when the first paired phone was unavailable at startup. The firmware has passed offline checks. The timing and actual connection on your Redmi 13C still need testing in the car.

## Before installing
- Read the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility). Factory MediaNav Evolution and newer units are unsupported. Have your backups and radio code ready. An interrupted update can leave the unit unusable.
- Park the car and ensure stable power. Extract the ZIP and copy only `upgrade.lgu` to the root of a FAT32 USB drive. Confirm the offered version is `7.0.6.MAX60` before accepting. Keep power and USB connected through all restarts until the update finishes. Check **Settings → System → System version**.
- If the update is refused or reports an error, stop and note the exact message. Do not force a downgrade. Use a separate USB drive without firmware files for logging.

## Try the same pairing in three starts
Keep your existing pairing, device name and permissions. Connect the Redmi manually once if needed so it is the last phone used. Keep other paired phones out of range. Do all tests while parked and allow the unit to shut down fully between starts.

1. **Phone first.** Enable Bluetooth on the Redmi before starting MediaNav. Check that the normal automatic connection still works.
2. **Phone slightly late.** Start with Bluetooth off on the phone. Enable it 30 seconds after the home screen appears. Leave the phone and MediaNav untouched for up to three minutes.
3. **Phone several minutes late.** Repeat, this time enabling Bluetooth four minutes after the home screen appears. Allow up to four more minutes. Repeat this test once if possible.

The delays are 15, 30, 60, 120 and 180 seconds, starting after the original device scan or the previous failed attempt. They do not run from ignition. The unit stops after five extra attempts. An unanswered request will not trigger repeated overlapping attempts.

For each start, note when you enabled Bluetooth, when the phone icons appeared, whether music and Next worked, and whether manual selection was needed. If automatic connection fails, try selecting the phone manually and report the result. A connection can succeed while the home screen stays visible.

After a successful connection, deliberately disconnect the phone from MediaNav and leave Bluetooth enabled. Check that it stays disconnected for three minutes. Please mention any unexpected connection, call interruption or missing phone controls. Phonebook issues are tracked separately in #86.

## Optional diagnostics
On a separate writable USB drive, enable **Settings → System → page 2 → Debugging** before the tests. Wait for **Logging active** and check it resumes after each restart. After testing, switch Debugging off, wait for **Logging off**, then shut down normally. The files are in `MAXmade/logs/`. The relevant lines contain `[MAX60] BT`. Keep raw logs private as other messages can include personal information. A short report on [#85](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/85) is enough to start.
