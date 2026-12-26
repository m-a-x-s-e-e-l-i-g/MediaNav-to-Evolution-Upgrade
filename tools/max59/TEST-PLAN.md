# MAX59 · Automatic clock test for issue #80

Diagnostic prerelease for supported first-generation MediaNav units already running MAXmade. This is a full firmware update. In-car testing is pending. This build includes the manual clock workaround developed in MAX58. Automatic time can still be wrong.

## Install

1. Check the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility). Factory Evolution and newer units are unsupported. Have your backup and radio code ready. Interrupting an installation can leave the unit unusable.
2. With the vehicle parked, copy only `upgrade.lgu` to the root of a FAT32 USB stick. Verify that the offered version is **7.0.6.MAX59**. Keep power stable and leave the stick inserted through all installation restarts.
3. After normal startup confirm **Settings → System → System version** shows 7.0.6.MAX59. Use a separate FAT32 stick without an update file for logging.

## Reproduce the difference

1. With the vehicle parked and a clear view of the sky, insert the logging stick. Set **Settings → System → Debugging** to **On** and wait for **Logging active**. The unit checks `\Storage Card4\NNG\SYS.TXT` automatically. Leave the file as it is.
2. Choose **Settings → System → Clock/Units → Time Setting → Automatic → OK**. This clears a saved manual correction. Open Map and wait for a valid position. Note the local time, time zone and what Map, Home and the dashboard show. Repeat after two minutes.
3. Leave Debugging on and the logging stick inserted. Shut down normally and let the unit power off fully. Restart normally, check logging is active, then repeat the Map and Home comparison. Allow at least two minutes after the position is valid.
4. Switch Debugging off and wait for logging to stop before removing the stick. No MICOM Test, DBoot or reset is needed.

## Read the result

On a computer with Python 3, open the extracted ZIP folder and run the following command. Replace E with the USB drive letter.

```powershell
python .\decode_clock.py "E:\MAXmade\logs" > clock-report.txt
```

Share the clock report and the three observed times. Keep the full logs private as they can include unrelated system messages. The clock report shows time readings, settings categories and numeric status codes. The SYS.TXT check never writes the file or includes its text in the report.

For UTC+3 the expected Windows bias is **−180 minutes**. An accepted zone change followed by UTC 15:33 and local 18:33 shows the correct offset at that instant. A later MicomManager write followed by local 15:33 would help explain why Home reverts. A snapshot is the last observed value for one event, with its original uptime. Repeated snapshots do not imply repeated writes.

After the test you can use **Manual**, enter the correct local time and press **OK** to restore the MAX58 workaround.
