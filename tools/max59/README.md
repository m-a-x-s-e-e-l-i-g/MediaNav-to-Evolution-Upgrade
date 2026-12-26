# Issue #80 · Trace automatic time on MAX59

This private build keeps [the MAX58 manual correction](../max58/README.md) unchanged and instruments the original automatic path. See the [parked vehicle test](TEST-PLAN.md). The root cause of the three-hour difference on the reporter's unit is still open.

## What to look for

- Compare SYS.TXT with the actual provider lookup. The packaged lge_ulc device profile selects WIN32_OS_TIME_SYNCHRONIZER. The project configuration enables regional time-zone sync. An absent override does not prove which profile loaded.
- If the provider is empty, the dispatch can report success without writing to Windows CE. If Win32 is selected, compare its input with the expected bias. The convention for UTC+3 is −180 minutes. Check the zone call before the time call. A rejected zone setter skips SetSystemTime.
- Check the UTC and local readings after the calls. If the time is correct initially, look for a later MicomManager call that changes it. Windows base bias can differ from the effective bias in daylight time. The two clock reads are consecutive and can straddle a minute.
- If CE stays correct while Home is wrong, investigate the Home display and refresh path. Missing records alone cannot identify the cause. The queue is bounded, other writers are possible, and a snapshot only captures the latest value of each event while the mapping exists.

## Implementation

- `diag.py` pins three MAX58 input hashes and verifies the call instructions. It adds code in zeroed MAXmade diagnostic space, appends function rows, regenerates relocation blocks and updates PE checksums. No new imports. The native setters run once. Their result and last error are restored after sampling.
- Navigation hooks the provider lookup at 0x63fe44, dispatch at 0x63ff74 and Win32 setters at 0x21e444 and 0x21e454. MicomManager hooks its zone, UTC and local setters at 0x254f4, 0x255b8 and 0x2567c. The probes add no clock writes.
- CmnDll retains the latest numeric observation per event at offset 0x22800 in the existing 0x23000-byte shared mapping. Live events use the existing queue. The USB worker replays snapshots when a log opens and every 60 seconds during active logging. Replay records have separate IDs to prevent counting them as live writes. Several related events can come from different attempts.
- The worker opens `\Storage Card4\NNG\SYS.TXT` read-only with sharing. It reads at most 2,049 bytes, skips parsing above 2,048 and clears the temporary buffer. The parser recognizes common ASCII-compatible and UTF-16LE syntax, optional BOMs, comments and quoted values. It flags long lines, duplicate clock keys and malformed input. The scanner only interprets the listed settings.
- Module 59 uses event 1099 for SYS.TXT status and flags, 1100 for provider, 1101 for dispatch, and 1102–1106 for setter inputs and errors. Add 10 for CE base bias and state or 20 for paired UTC and local readings. Add 100 for a retained value or 200 for its uptime and sequence. The PC decoder only prints recognized numeric records. Existing debug messages from other features may contain private information.

## Rebuild and verification

Run `./rebuild.ps1 -Workspace <path-to-MAXmade-development-workspace>` with fresh output directories. This overlay requires the local MAX58 stage at `build/max58-clock-03`, previous installer fixtures, the MAX57 player notices and source, the MAX42 startup tests, existing PE and LGU tools, Zig, WSL MIPS linker, Python with pefile, pyelftools and Unicorn. Use Python with assertions enabled.

The test suite exercises compiled MIPS instructions with simulated CE calls, including the original debug queue. The installer, startup, manual clock and package integrity suites run separately. These checks cannot verify the CE loader, GPS timing, power loss on actual flash or behavior on the affected car. The build remains private pending hardware testing.
