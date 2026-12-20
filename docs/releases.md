# Releases

## Download

- [7.0.6.MAX43](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX43) — current main release. Fixes the stock interface on units with an M0 or missing profile. [Confirmed on a 2015 Dacia Logan MCV](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/81#issuecomment-7892240553).

- [7.0.6.MAX42](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX42) — previous release with startup settings, USB playback and resume, Android artwork and Driving Eco². 329 offline checks passed; MAX42 in-car validation is pending.

- [7.0.6.MAX33](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX33) — previous; resumable application installation and explicit repair. **Hardware validation is unconfirmed.** Owner authorized normal publication on 22 October 2026; 185 offline checks and full package verification passed.

- [7.0.6.MAX32](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX32) — previous; iPhone final-packet fix from emstoica, who reports Spotify/Apple Music artwork working. Complete MAX32 maintainer car validation remains pending.

- [7.0.6.MAX31](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX31) — previous; DBoot/CE false-recovery correction. Owner authorized publication on 20 October 2026; MAX31 car testing and the quick CE reboot result remain pending.
- [7.0.6.MAX30](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX30) — previous; owner upgraded from MAX26 and initially reported normal operation. A false recovery prompt and quick CE reboot were subsequently reported during DBoot use. iPhone artwork remains untested.
- [7.0.6.MAX18](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX18) — previous; owner tested in the car and approved publication on 13 October 2026.
- [7.0.6.MAX15](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX15) — previous; owner installed and confirmed Bluetooth album art works.
- [7.0.6.MAX10](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX10) — historical release; its original artwork failure record is retained.
- [7.0.6.MAX04](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/tag/7.0.6.MAX04)
- Download **`upgrade.lgu`** for installation. MAX43 also retains the corrected tester ZIP containing the identical LGU, test plan and checksums.
- The [main guide](../README.md) explains compatibility, preparation and installation.
- MAX30 installation/general operation and MAX15 working artwork are reported by the owner on the [documented test device](test-device.md). MAX33 retains the contributor-reported MAX32 iPhone fix; MAX33 hardware testing, DBoot quick reboot, intermittent cover loss, recovery faults, broader compatibility and rollback remain open. See [MAX33 limits](../releases/7.0.6.MAX33/README.md#scope-and-limits). Historical feedback is preserved.

## Build and verify

1. Start from the complete previous release. Preserve every member unless a change is explicitly reviewed.
2. Apply hash-guarded code edits and approved native artwork. Keep navigation unchanged unless separately scoped.
3. Run the relevant instruction/loader, layout, resource and behavior checks on the written files.
4. Pack the entire payload with the pinned Windows PC `dir2lgu.exe`, profile `m1`, and the new version.
5. Independently decode the LGU; verify header/version, XOR/CRC, ZIP integrity and every member's size/hash.
6. Round-trip with the independently pinned PC `lgu2dir.exe` and compare all files.
7. Commit the recipe, complete member manifest, checksum, release notes and evidence; review them in a PR.
8. Tag the reviewed commit and upload only the complete `upgrade.lgu` to GitHub Releases. Verify the uploaded SHA256.

## Packing tools

- [LGU-file-tools](https://github.com/m-a-x-s-e-e-l-i-g/LGU-file-tools), pinned in [provenance.json](../analysis/provenance.json).
- Place local PC tools in ignored `tools/vendor/lgu-favremod/`.
- `dir2lgu.exe` SHA256: `d8424c16f6832a4f7b1e474e815fee5120cf5041d2d498dbafb030272ec1c9b0`.
- `lgu2dir.exe` SHA256: `89e1731808f3912bcfd40f0ef0dafddf1c04cdb16fc3cb4e7e6be44a0c16f54f`.
- The original packing/verification implementation is [build_review_update.py](../tools/build_review_update.py); it also needs the pinned upstream XOR header in `sources/MediaNavMods/pc/lgutool/lgu2dir/xorArray.h`.
- [build_cumulative_maxmade_update.py](../releases/7.0.6.MAX04/build-sources/build_cumulative_maxmade_update.py) records the original MAX04 integration and packaging process.
- Container bytes can vary when repacking. Payload reproduction must match all member hashes; an unchanged official download must match its published LGU checksum.

## Release records

- [MAX43 notes and in-car results](../releases/7.0.6.MAX43/README.md)
- [MAX43 verification](../releases/7.0.6.MAX43/VERIFICATION.json) · [File comparison with MAX42](../releases/7.0.6.MAX43/member-plan.json)
- [MAX42 notes, credits and hardware status](../releases/7.0.6.MAX42/README.md)
- [MAX42 comparison with MAX33](../releases/7.0.6.MAX42/public-baseline-comparison.json)
- [MAX42 verification](../releases/7.0.6.MAX42/VERIFICATION.json)

- [MAX33 notes and unconfirmed hardware status](../releases/7.0.6.MAX33/README.md)
- [MAX33 full manifest](../releases/7.0.6.MAX33/build-manifest.json)
- [MAX33 comparison with MAX32](../releases/7.0.6.MAX33/public-baseline-comparison.json)
- [MAX33 source pins](../releases/7.0.6.MAX33/source-manifest.json)
- [MAX33 owner release authorization and device status](../releases/7.0.6.MAX33/device-status.json)

- [MAX32 notes and evidence](../releases/7.0.6.MAX32/README.md)
- [MAX32 full manifest](../releases/7.0.6.MAX32/build-manifest.json)
- [MAX32 comparison with MAX31](../releases/7.0.6.MAX32/public-baseline-comparison.json)
- [MAX32 source pins](../releases/7.0.6.MAX32/source-manifest.json)
- [MAX32 device status](../releases/7.0.6.MAX32/device-status.json)

- [MAX31 notes and pending car validation](../releases/7.0.6.MAX31/README.md)
- [MAX31 complete build manifest](../releases/7.0.6.MAX31/build-manifest.json)
- [MAX31 comparison with MAX30](../releases/7.0.6.MAX31/public-baseline-comparison.json)
- [MAX31 frozen source manifest](../releases/7.0.6.MAX31/source-manifest.json)
- [MAX31 release authorization and device status](../releases/7.0.6.MAX31/device-status.json)

- [MAX30 notes and device feedback](../releases/7.0.6.MAX30/README.md)
- [MAX30 full build manifest](../releases/7.0.6.MAX30/build-manifest.json)
- [MAX30 comparison with the public MAX18 baseline](../releases/7.0.6.MAX30/public-baseline-comparison.json)
- [MAX30 frozen source manifest](../releases/7.0.6.MAX30/source-manifest.json)
- [MAX30 device status and pending checks](../releases/7.0.6.MAX30/device-status.json)

- [MAX18 notes and device feedback](../releases/7.0.6.MAX18/README.md)
- [MAX18 complete build manifest](../releases/7.0.6.MAX18/build-manifest.json)
- [MAX18 cumulative edit plan and Nav addition](../src/patches/max18.json)
- [MAX18 exact source snapshots](../releases/7.0.6.MAX18/source-manifest.json)

- [MAX15 notes and device feedback](../releases/7.0.6.MAX15/README.md)
- [MAX15 complete build manifest](../releases/7.0.6.MAX15/build-manifest.json)
- [MAX15 cumulative edit plan](../src/patches/max15.json)
- [MAX15 exact source dependencies](../releases/7.0.6.MAX15/source-manifest.json)

- [MAX10 notes and device feedback](../releases/7.0.6.MAX10/README.md)
- [MAX10 complete build manifest](../releases/7.0.6.MAX10/build-manifest.json)
- [MAX10 cumulative edit plan](../src/patches/max10.json)
- [MAX10 code source snapshots](../releases/7.0.6.MAX10/source-manifest.json)

- [MAX04 notes and screenshots](../releases/7.0.6.MAX04/README.md)
- [Complete build manifest](../releases/7.0.6.MAX04/build-manifest.json)
- [Staging manifest](../releases/7.0.6.MAX04/staging-manifest.json)
- [Integration and retained-fix proof](../releases/7.0.6.MAX04/integration-proof.json)
- [Checksum](../releases/7.0.6.MAX04/SHA256SUMS.txt)

Keep hardware results separate from offline fixture results. Default to a prerelease until the intended device installation/runtime has been checked. An explicit owner instruction can authorize a normal release before that test; preserve the pending physical status prominently, as for MAX31.
