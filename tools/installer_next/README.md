# Pending installation recovery for issue #111

These installers cannot change a MAX57 transaction already in progress. Never substitute individual binaries into an interrupted installation. The installed worker verifies the recovery program and its own staged copy.

## MAX63 automatic restart

MAX63 adds one automatic restart attempt before the MAX61 fallback. It uses the same stable MAX57 payload and excludes the separate MAX62 clock experiment. Only the final DBoot replacement timeout (phase 2) or a persistent DBoot sharing violation during verification (phase 3) enters this path. Transient locks still have 15 seconds to clear.

The worker checks the latest journal slot, pending receipt, internal stage, boot files, free space and updater state. It verifies the staged DBoot and the phase 2 temporary file. In phase 3 it rewinds a partial DBoot verification to block zero. It writes, flushes and reads back MAX63-restart.used before calling the named Windows CE Reboot state via COREDLL ordinal 1582 with zero flags. It keeps the parent waiting and never requests a forced or cold reboot.

MAXboot.flag must be present and StartWinCE absent. On restart the existing ROM path launches Recovery.exe, which sees MXV63-repair.pending and starts InstallResume.exe with -MAX63Resume. A new transaction clears the restart token before creating its pending receipt. An existing token, even a torn one, prevents a second request. If CE refuses or returns without rebooting, the normal timeout fallback applies. Failed restart prerequisites pause installation.

    ./tools/installer_next/check.ps1 -Workspace <workspace> -Stage max63-issue111-01 -Release63 -PriorDelivery <max57-stable-delivery> -Output <new-delivery-directory>

The restart tests execute the MIPS worker with simulated CE calls, stop at the reboot request and run the ROM recovery path and new worker session against retained files. Hardware testing must still establish whether the power manager accepts the request and whether storage and startup behave as simulated.

## MAX61 behavior

- In the recovery menu, NO starts ROM Explorer directly during an installation or when the old MD DBoot was retained. If Explorer cannot start, the menu remains available. Other boots still use the normal DBoot desktop path for CE setup and shortcuts.
- During replacement, the worker verifies the new temporary file first. After 20 polling intervals it can post one WM_CLOSE to a single full-path DBoot process. The installed file must match the reviewed 40,960-byte 7.0.5 MD image, and the window class, title and owner PID must match. A bare process name, duplicate, different file or failed read disables the request.
- A successful post still requires a new process scan and normal replacement checks. The worker does not force DBoot to exit or reboot the device. Phase 3 read errors retain the ordinary retry path.
- The MD window procedure at 0x175b8 forwards WM_CLOSE to DefWindowProcW. On WM_DESTROY it calls cleanup at 0x11000 and posts quit. The test simulates OS dispatch of WM_DESTROY separately.

## Skipping replacement

When the replacement timeout reaches the fallback, the worker offers to keep DBoot only if it can read and verify the original 7.0.5 MD executable. The default NO pauses with the temporary file, journal and pending receipt intact. YES finishes the update with the old DBoot. The next startup will continue to use that version. This choice does not schedule another replacement attempt.

The worker checks the old image again after the prompt, saves a package-specific choice on Storage Card3, then removes only the temporary candidate. It rechecks the old image during verification and before publishing the version. Every other target retains its normal verification requirements. The choice survives a restart and is cleared before a fresh transaction. The completion log records which DBoot was kept.

## Run offline

Use the MAX57 stable build workspace with its existing MAX31 ROM fixtures, extracted MD files, compiler, linker and Python dependencies. Pick a fresh directory name.

    ./tools/installer_next/check.ps1 -Workspace <workspace> -Stage issue111-test2

The script compiles test executables under MAXT1, verifies the native updater and menu, tests MD migration at the final journal item, and runs the full application worker suite. No release package is produced. The fixture starts from the published MAX57 payload with the application transaction rebuilt in its own namespace. All files before the simulated final item are already present.

For a new release, use prepare(destination, revision) from prepare.py to generate the installer sources in a fresh directory, then run that release's own full build and verification. The frozen MAX57 builder remains unchanged.

## Before distribution

Test on recoverable hardware. Check whether CE reports the full path, permits reading the running image and dispatches the close request. Test both answers, including a full normal startup and a Windows CE round trip after YES. The legacy executable lacks the newer startup marker handling. Verify the desktop and touch input from a fresh recovery boot, including USB visibility without DBoot initialization. Confirm that NO stays recoverable and a full start resumes without replaying settings migration. The offline checks do not establish any of these hardware behaviors.

## Reproduce 7.0.6.MAX61

Use the MAX57 stable workspace with build/max57-stable-video-01, its earlier build inputs and the extracted MD application set. The MAX57 delivery directory contains the matching notices, lock and SnurkPlayer source. From this checkout run the following command with fresh output paths.

    ./tools/installer_next/check.ps1 -Workspace <workspace> -Stage max61-issue111-01 -Release61 -PriorDelivery <max57-stable-delivery> -Output <new-delivery-directory>

The release path checks the original LGU, rebuilds the menu, updater and worker, updates the diagnostics header and version, and compares two extractions against the expected manifest. It runs both snapshot-based failure cases and complete application migrations from MD and MAX57 with simulated Windows CE calls. It does not publish or write to a unit.
