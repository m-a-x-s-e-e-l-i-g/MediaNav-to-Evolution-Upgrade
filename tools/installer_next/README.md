# Pending installation recovery for issue #111

This is a candidate for a future installer. It cannot change a MAX57 transaction already in progress. Never substitute individual binaries into an interrupted installation. The installed worker verifies the recovery program and its own staged copy.

## What changes

- During a pending installation, choosing NO starts the ROM Explorer directly. If Explorer cannot start, the menu remains available. Outside an installation, the normal DBoot desktop path still handles CE setup and shortcuts.
- During replacement, the worker verifies the new temporary file first. After 20 polling intervals it can post one WM_CLOSE to a single full-path DBoot process. The installed file must match the reviewed 40,960-byte 7.0.5 MD image, and the window class, title and owner PID must match. A bare process name, duplicate, different file or failed read disables the request.
- A successful post still requires a new process scan and normal replacement checks. A timeout preserves the existing progress journal, temporary file and pending receipt. The worker does not force DBoot to exit or reboot the device. Phase 3 read errors retain the ordinary retry path.
- The MD window procedure at 0x175b8 forwards WM_CLOSE to DefWindowProcW. On WM_DESTROY it calls cleanup at 0x11000 and posts quit. The test simulates OS dispatch of WM_DESTROY separately.

## Run offline

Use the MAX57 stable build workspace with its existing MAX31 ROM fixtures, extracted MD files, compiler, linker and Python dependencies. Pick a fresh directory name.

    ./tools/installer_next/check.ps1 -Workspace <workspace> -Stage issue111-test2

The script compiles test executables under MAXT1, verifies the native updater and menu, tests MD migration at the final journal item, and runs the full application worker suite. No release package is produced. The fixture starts from the published MAX57 payload with the application transaction rebuilt in its own namespace. All files before the simulated final item are already present.

For a new release, use prepare(destination, revision) from prepare.py to generate the installer sources in a fresh directory, then run that release's own full build and verification. The frozen MAX57 builder remains unchanged.

## Before distribution

Test on recoverable hardware. Check whether CE reports the full path, permits reading the running image and dispatches the close request. Verify the desktop and touch input from a fresh recovery boot, including USB visibility without DBoot initialization. Confirm that a refused request stays recoverable and a full start resumes without replaying settings migration. The offline checks do not establish any of these hardware behaviors.
