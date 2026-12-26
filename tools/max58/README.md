# Issue #80 · Keep the manual Home clock running

This overlay builds a private 7.0.6.MAX58 test image on the published MAX57 base. See [the in-car test](TEST-PLAN.md). Nothing in this directory is a new stable release.

## Evidence and scope

The [MAX42 recording](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/80#issuecomment-7890070658) shows the cluster at 18:33, Home at 15:33, Map at 18:33 and Home again at 15:33. The startup log contains navigation parameter 1000, which selects automatic time. The recording did not include a Manual OK action. It establishes the difference between clocks, but it does not identify which component lost the automatic offset.

AppMain reads CE local time for the clock and the editor. Its manual navigation startup branch at 0xe3fa8 also writes that reading to Manual_Time_Hour and Manual_Time_Minute before sending command 1002. If CE still shows UTC, startup can therefore reapply the wrong time. MicomManager restores the mode from MgrSys.cfg. MAX58 keeps the native mode and message exchange.

## Change

- Input AppMain SHA-256 is `434cb200694835cba2479caa132b1976e9f5692c6475b508f04035e4a9e48bb4`. The patched image is `0537c38abcc99239ecb7c010811986f8b55d9577a4b40f6431f941272103c9c2`.
- At 0xcd08c, call the original mode writer. After a successful Manual OK, calculate (entered minutes − UTC minutes) modulo 1440. Each confirmation replaces the correction. Automatic OK clears it. A failed mode write disables correction for that session.
- Persist a tagged DWORD and its complement in `\Storage Card3\MAXClock.bin`. Read the record once when the native mode is 2. A short, oversized, malformed or missing record leaves the original clock in use. A failed file write can leave a session-only correction or the old file on disk. Check for `MAX58 clock save failed` in debugging output.
- Wrap only 0x150d4 and 0x1534c for the Home clock, 0xccd50 and 0xccee8 for the editor, 0xcd000 for the OK comparison and 0xe3fa8 for manual navigation startup. Use COREDLL ordinal 25 to calculate the running hour and minute from UTC. This avoids applying the correction twice when CE local time catches up. Preserve CE date, seconds, milliseconds, 12/24-hour formatting and unrelated consumers. A missing system object, other mode, UTC year before 2010 or invalid UTC hour/minute falls back to native time.
- The correction assumes valid UTC. It cannot track a time-zone or daylight-saving change automatically. It does not repair the GPS receiver, change the CE clock, patch navigation or address the MICOM Test restart.

## Rebuild and verification

Run `./rebuild.ps1 -Workspace <path-to-MAXmade-development-workspace>` from this folder. This is an incremental recipe. It uses the parent tools/max57 sources, the MAX57 stable delivery, prior build records and MAX55/56 deliveries for regression testing, local MAX42 startup tools, the existing PE and LGU toolchain, Zig and the WSL Ubuntu MIPS linker. Use a fresh stage and delivery folder for each run.

The recipe creates a separate MAX58 installation transaction with its own journals, scratch files, completion receipt and hashes. The generated installer filenames retain the MAX57 template names. The verified image includes all 1,922 paths, with 1,916 byte-identical to MAX57. The changed files are AppMain, the CmnDll diagnostics label, the version file and the three installer components.

The tests run written MIPS instructions at the original and a relocated base. CE calls, storage, IPC boundaries and drawing services are simulated. The native digit selector, mode write, clock reads and navigation startup writes run in the emulator. The restart fixture discards the registry and cache, retains the settings file and simulates restoration of the native manual mode. Tests also cover all 1,440 minutes, UTC rollover, positive and negative offsets, control state, installer handoff and recovery. No physical unit, CE loader or actual loss of power has been tested.
