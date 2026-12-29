# MAXmade firmware build and verification

## MAX67 MICOM TEST

Revision 67 uses the stable MAX57 applications with the MAX63 installer path and the MICOM panel patch. Use a fresh stage and delivery directory with the original MAX57 delivery.

    ./tools/installer_next/check.ps1 -Workspace <workspace> -Stage max67-issue53-01 -Revision 67 -PriorDelivery <max57-stable-delivery> -Output <new-delivery-directory>

The [MAX67 notes](../../releases/7.0.6.MAX67/README.md) document timing, readback and testing limits.

## Current USB audio and video

Run the following command from the repository root in the Windows maintainer workspace. Use the intended two-digit firmware revision and a fresh stage and output directory. The delivery step uses `releases/7.0.6.MAX<revision>/TEST-PLAN.md` when available. Otherwise it fills in the [media test plan](PLAYER-TEST-PLAN.md) with the actual firmware and player versions. The example uses 66 as a local build number.

    ./tools/installer_next/check.ps1 -Workspace <workspace> -Stage media-66-01 -Revision 66 -Output <new-delivery-directory>

The current build needs the MAX57 base, MAX64 and MAX65 migration fixtures, authenticated GitHub CLI access, Ubuntu under WSL with the SnurkPlayer build dependencies, and the workspace Zig 0.13.0 compiler. The original `-Release65` switch remains available. MAX61, MAX63 and MAX64 are historical installer builds with the original MAX57 video-only payload.

Each current build selects [one stable SnurkPlayer release](../../docs/snurkplayer.md#new-maxmade-builds) for video and native USB audio. The builder ignores local SnurkPlayer checkouts and previous decoder objects. Build logs are under `build/<stage>/snurkplayer/decoder-build.log`. Packaging checks the selected binaries in the extracted LGU. Delivery checks the matching sources and license notices and includes both hashes in the verification report.

To reproduce a past media build, pass `-PlayerLock <path-to-snurkplayer.lock.json>`. Add `-PlayerCache <directory>` for offline use with the original `SnurkPlayer-wince-mips.zip` and `SnurkPlayer-source.zip`. Only use these options for a deliberate replay. The cache is never a fallback for failed release lookup. Use the corresponding MAXmade source revision for historical builds.

    python tools/test_snurkplayer.py

## MAX66 and later • Ogg Vorbis

The native USB scanner recognizes `.ogg` and `.oga`. MaxAudio uses [Tremor and libogg](vorbis/README.md) for a single Vorbis stream at 8–48 kHz in mono or stereo. Other codecs inside Ogg, including Opus, are unsupported. The stable SnurkPlayer selection still runs for every new build. The separate Xiph archives, their hashes and their license texts accompany the adapter.

Generate a music-only test stick with the following command and extract the resulting ZIP to the root of a FAT32 drive. The two tracks contain low-level synthetic noise with separate left, right, both and mono segments. See the [MAX66 test plan](../../releases/7.0.6.MAX66/TEST-PLAN.md) for the in-car checks.

    python tools/installer_next/vorbis_samples.py MAX66-USB-Vorbis-tests

## MAX64 audio and automatic restart

MAX64 combines the MAX63 recovery changes with an audio change in MicomManager.exe. Use the same workspace and dependencies as MAX63, including the original 7.0.5 MD image and the existing MAX24 diagnostic builder. The builder first reproduces the pinned MAX57 MicomManager byte for byte.

    ./tools/installer_next/check.ps1 -Workspace <workspace> -Stage max64-issue10-02 -Release64 -PriorDelivery <max57-stable-delivery> -Output <new-delivery-directory>

The original setters update the saved settings and UI mirror before calling SendCommandEx at 0x15158. After three 100 ms event waits the caller can continue without confirmation. MAX64 monitors only the five setter calls and the existing one-second window timer at 0x25fd4. The timer sends the original manager 1 command 0xff first. A successful wait permits one additional manager 5 command per eligible tick. The first successful tick arms the five controls once per MicomManager process, the next tick delays sending, and the next five eligible ticks send them. A failed replay can use one more send group after a pause. A later failed menu command queues one delayed send for that control.

Each delayed send checks the current saved value against the UI copy and the native range 123–133. It sends directly from a temporary byte, without calling a setter or persisting a preference. Audio edits, the diagnostic centering interval and command test mode suspend replay. The code uses the existing module 4 diagnostic interface when enabled.

| Control | MICOM command | Original send failure | Delayed result |
|---|---|---|---|
| Balance | 0x20 | 410 | 420 |
| Fader | 0x21 | 411 | 421 |
| Bass | 0x22 | 412 | 422 |
| Midrange | 0x23 | 413 | 423 |
| Treble | 0x24 | 414 | 424 |

Result 0 means no successful wait, 1 means the native wait succeeded and 2 means invalid or inconsistent values prevented a delayed send. A successful event wait cannot confirm the physical speaker output. The tests execute the MIPS timer handler and preference paths with simulated CE functions and transport. See the [MAX64 hardware test plan](../../releases/7.0.6.MAX64/TEST-PLAN.md).

## Installer scope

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
