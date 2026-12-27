# MAX62 automatic clock test for [issue #80](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/80)

This local test build is for supported first-generation MediaNav units already running MAXmade and starting normally. It includes the MAX59 manual correction and clock logging. It does not include the separate MAX60 Bluetooth or MAX61 recovery experiments.

If Home and Map already agree after the profile change, keep the working setup. The most useful test is on an affected unit that still has its original Android profile. Leave `\Storage Card4\NNG\SYS.TXT` as it is. No desktop access or MICOM Test is needed.

## Before installing

1. Read the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility). Factory Evolution and newer units are unsupported. Have your backup and radio code ready. Do not start another update while an installation is pending.
2. Park the vehicle. This is a full update that replaces the bundled navigation archive. Copy only `upgrade.lgu` to the root of a FAT32 USB stick. Check that the offered version is **7.0.6.MAX62**. Keep the stick inserted and power stable through all restarts. Interrupting the update can leave the unit unusable.
3. Check **Settings → System → System version** after startup. Use a separate FAT32 USB stick without an update file for logging.

## Compare Home and Map

1. Park outside with a clear view of the sky. Enable **Settings → System → Debugging** and wait for **Logging active**.
2. Choose **Clock/Units → Time Setting → Automatic → OK**. This clears any saved manual correction. Open Map and wait for a valid position. Compare Map, Home and the dashboard with a known local clock. Check again after two minutes.
3. Leave the logging stick inserted and Debugging on. Let the unit shut down fully. Start normally, check logging and repeat the comparison after GPS lock. Verify that navigation and guidance audio still work.
4. Turn Debugging off and wait for logging to stop. On a PC, run the included decoder with Python 3, replacing E with the USB drive letter.

```powershell
python .\decode_clock.py "E:\MAXmade\logs" > clock-report.txt
```

Look for `device=android` and `Navigation lookup Win32`, followed by accepted navigation zone and system time writes. A report of `provider=inherited` means SYS.TXT leaves the choice to the bundled configuration. The lookup shows what navigation actually chose. UTC+3 should give a bias of −180 minutes. Check the local reading after the write and after restart. A successful dispatch alone is inconclusive.

If Home is still wrong, record the readings and your time zone. Share only the decoded report if needed. Full logs can contain private information. **Manual → OK** with the correct local time remains available as a fallback.
