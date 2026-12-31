# MAXmade 7.0.6.MAX71 | Windows CE shortcut

Experimental prerelease for [issue #116](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/116). This full firmware update is based on MAX68. Desktop switching and installation have only been tested offline. A failed firmware update or changes to system files can leave the unit unusable.

## Before installing

- The target for this test is a normally starting first-generation MediaNav (MN1) on 7.0.6.MAX68. Check [compatibility and backup instructions](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility) and have your radio code available. Do not use this on a factory Evolution or newer model, during a pending update or as a recovery image.
- While parked with stable power, extract the ZIP on a computer. Copy only `upgrade.lgu` to the root of a FAT32 USB stick. Check the version offered is **7.0.6.MAX71**. Keep the stick connected and power stable throughout the update, restarts and verification. Check **Settings → System → System version** before removing the stick.
- If an error or recovery menu appears during installation, keep power and USB connected. Record the screen and seek help before proceeding. Avoid forced restarts and repeated updates.

## Try the shortcut

1. After installation is complete and the update stick is removed, open **Settings → System → page 2 → Windows CE**. The button should appear to the right of Debugging. It works with debugging off.
2. First choose **Cancel**. Check that Settings remains usable and no desktop opens.
3. Tap **Windows CE** again and select **OK**. Wait for Explorer. Check that the desktop, taskbar and **Back to MediaNav** at the top center are visible. Open a folder for a read-only check. Avoid changing files, the registry or running processes.
4. Tap **Back to MediaNav**. Confirm that the existing MediaNav interface responds, the return button is gone and the taskbar does not cover the bottom controls. If a folder is still in front, try the return button again.
5. Repeat once and check that there is only one return button. Check Debugging, Startup and USB wait still work, restoring their original values. Check the next normal startup. DBoot remains available through its usual boot gesture.

Please record the installed version, theme, whether Eco is present, and the first step that behaves differently. If the desktop does not open or the return button is missing, stay parked and photograph the screen. Avoid editing boot files or killing processes.
