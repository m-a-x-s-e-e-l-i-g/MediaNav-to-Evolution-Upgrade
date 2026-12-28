# MAX63 installer test for issue #111

**Use only on a supported first-generation MediaNav that starts normally. If an earlier update is pending, leave its USB connected and do not load this build.** MAX63 cannot take over an older installation. The automatic restart has yet to be tested on a physical unit.

## What happens when DBoot stays locked

The installer allows 15 seconds for the lock to clear. During replacement it can request a normal close from the verified 7.0.5 MD DBoot. If the file remains blocked during replacement or verification, MAX63 checks the saved progress, boot path, internal installation files and updater state. It records the attempt and requests one normal Windows CE restart. Recovery should then resume the installation from internal storage without a tap.

If the lock returns or the request fails, the installer cannot request a second automatic restart in that transaction. At the replacement step it may offer to keep the verified MD executable. It never silently skips the file. If it cannot confirm the prerequisites for a restart, it pauses.

## Test build

Follow the [hardware test plan](TEST-PLAN.md). Keep power and USB connected through all restarts. The expected version is 7.0.6.MAX63. This build uses stable MAX57 and the MAX61 installer changes. The separate MAX62 clock experiment is excluded.

All [240 offline checks](VERIFICATION.json) passed, including the 7.0.5 MD application set after initial handoff, the stable MAX57 application set, simulated power request failures and a second lock after restart. The tests execute MIPS code with simulated Windows CE calls and accelerated bulk hashes. Physical power management and persistence across a real reboot still require hardware testing.

Both extraction checks verified 1,922 files. The 1,917 unchanged files include DBoot, the kernel and the MCU payload. See [SHA-256 checksums](SHA256SUMS.txt) for the full installer, ZIP and matching player source.
