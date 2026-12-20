# MediaNav MAXmade 7.0.6.MAX43

## What's new since MAX42

MAX43 fixes the stock blue header and orange tiles that some first-generation MediaNav units showed at startup ([#81](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/81)). Units reporting M0 or a missing UI profile now load the MAXmade home screen without test codes.

- Choose **Light** or **Dark** in **Settings → Display**. Your choice survives a full shutdown and restart.
- Tap the **moon** on Home to turn off the screen. Waking it keeps the same theme.

Thanks to **@TerpC** for tracking down the missing profile settings and [confirming all four checks](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/81#issuecomment-7892240553) on a 2015 Dacia Logan MCV upgraded from 4.0.3 to MAX33 and then MAX43. Bluetooth media also worked on that car.

## Download and installation

Download **[upgrade.lgu](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/download/7.0.6.MAX43/upgrade.lgu)** and follow the [first-generation MediaNav installation guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#before-you-start).

Already installed the **corrected MAX43 prerelease**? You have the same firmware. The first MAX43 test package used the same version number. If you downloaded it before the correction, compare the SHA-256 below before using it. The corrected tester ZIP remains available with the original test plan and build report.

## Verification

All 403 offline checks passed. MAX43 retains all 1,921 files from MAX42, with 1,915 byte-identical. The in-car report covers one vehicle.

- **upgrade.lgu** SHA-256 `ab34fa08f4cf469316cf959e81d203ce4489e67c5af7429e5706d5ab2bdf6f29`
- **maxmade-7.0.6.MAX43.zip** SHA-256 `ff6c4ffb7f9eee034550068112946d0ccd813e767cb9f234abdcfb02d202305d`

## Scope and limits

The [test plan](TEST-PLAN.md) and [verification report](VERIFICATION.json) record the build before community testing. The later Logan MCV report confirms the interface fix on that vehicle. Other vehicles, direct upgrades from 4.x, rollback and recovery still need separate testing.

The [file inventory](member-plan.json) compares MAX43 with [MAX42](../7.0.6.MAX42/README.md). The [theme checks](theme-verification.json) cover layout selection, standby and theme persistence. See [SHA256SUMS.txt](SHA256SUMS.txt) for both downloads.
