# MAX64 audio and installer test

**Hardware testing is pending.** Use only on a recoverable, supported first-generation MediaNav that starts normally. If an earlier installation is pending, leave its USB connected and do not load this build. Follow the [test plan](TEST-PLAN.md).

## Audio after startup

In [issue #10](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/10), some owners recovered a missing speaker by opening or changing balance. The native audio setters can show the requested value even when communication times out. The actual state of the speaker outputs after an update remains unconfirmed.

MAX64 uses the existing periodic MICOM exchange to reapply balance, fader, bass, midrange and treble once per MicomManager startup. It spreads the commands across separate ticks, rereads the current values, skips invalid or inconsistent values and limits retries. It preserves the native audio menu and supports additional [diagnostic events](../../tools/installer_next/README.md). Bluetooth call processing and speaker routing are unchanged. Please report distorted calls separately from a missing channel on FM or USB.

## Recovery during installation

MAX64 includes the [MAX63 recovery behavior](../7.0.6.MAX63/README.md) for [issue #111](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/111). After a persistent DBoot lock, the installer checks that it can resume before requesting one normal Windows CE restart. Recovery should continue from internal storage without a tap. A repeat lock cannot request another automatic restart during the same transaction. The installer never silently skips DBoot.

## Verification

See the [offline test results](VERIFICATION.json) and [checksums](SHA256SUMS.txt). The audio tests execute the packaged MIPS code with simulated Windows CE and transport responses. They cannot establish actual amplifier state or call quality. The installation tests simulate the restart and recovery handoff. A real device must still demonstrate the power transition and storage persistence.
