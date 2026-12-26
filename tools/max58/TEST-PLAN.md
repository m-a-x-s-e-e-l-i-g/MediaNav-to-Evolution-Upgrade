# MAX58 · Manual clock test for issue #80

Private test build for a supported first-generation MediaNav running MAXmade. Car testing is pending. This is a complete firmware update. It includes the MAX57 player and the earlier startup settings.

## Before installing

Check the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility). Factory Evolution and newer units are unsupported. Have your backup and radio code ready. A failed or interrupted installation can leave the unit unusable.

1. With the vehicle parked, copy only `upgrade.lgu` to the root of a FAT32 USB stick. Verify the offered version is **7.0.6.MAX58**.
2. Maintain stable power and leave the stick inserted through all installation restarts. Wait for normal startup and confirm **Settings → System → System version** shows 7.0.6.MAX58 before removing it.

## Set the clock once

1. Open **Map** and wait for a valid position and the correct local time. If Map is wrong, stop here.
2. Open **Settings → System → Clock/Units → Time Setting → Manual**. Enter the current local time and press **OK**. Do this once even if Manual was already selected.
3. Return to **Home**. Compare Home and Map now and after the next minute. Both should match your local time.
4. Shut the unit down normally and allow it to power off fully. Restart without using the DBoot gesture. Check that Manual remains selected and compare both clocks once the time has synchronized.

The correction follows the running UTC clock. It applies only in Manual mode. Repeat the setting after a time-zone or daylight-saving change. To turn the correction off, choose **Automatic → OK**. The original three-hour gap may return in Automatic.

If the test fails, please note which step failed, the actual local time, the Home and Map readings, and whether Manual stayed selected. No MICOM Test, Windows CE changes or factory reset are needed. Keep your radio code private.
