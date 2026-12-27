# MAX62 Android clock compatibility

The [MAX59 report](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/80#issuecomment-8098416336) shows four live dispatches with a valid −180 minute bias, an empty provider and no observed navigation setters. The [reporter restored both clock modes](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/80#issuecomment-8099604415) by replacing a 2,286-byte Android SYS.TXT with a short `lge_ulc` configuration. Several settings changed together. The old 2,048-byte diagnostic limit only explained the missing scan.

MAX62 adds the same `IOS_TIME_SYNCHRONIZER` default as `lge_ulc.ini` to the existing `[modules]` section of `config/devices/android.ini` in the pinned MediaNav `data.zip`. This lets navigation supply its own regional bias and UTC to the native Win32 provider. The installer leaves SYS.TXT alone. Explicit provider or sync overrides may still prevent clock writes. External navigation packages with their own configuration are outside this test.

The [MAX59 build recipe](../max59/README.md) still defaults to MAX59. For MAX62 use the same dependencies plus the verified MAX59 stage at `build/max59-clock-01`. From the development workspace, use fresh paths and Python with assertions enabled.

```powershell
./sources/MediaNav-clock-profile/tools/max59/rebuild.ps1 -Workspace (Get-Location).Path -Revision 62 -Stage build/max62-clock-test -Output build/max62-clock-delivery
```

The scanner reads up to 3,585 bytes, rejects oversize input, wipes its scratch buffer and logs only categories. Module 59 remains compatible with existing numeric records. The included decoder distinguishes Android and reports which size limit applied.

`test_profile.py` compares all 1,921 archive entries, exercises compiled scanner instructions and checks an installer transition with a custom SYS.TXT. It accepts a local 2,286-byte reproduction as an optional second argument after the stage. The synthetic fixture keeps user data out of the repository. The native dispatch tests exercise both empty and Win32 providers with simulated CE calls. They do not execute iGO’s full configuration loader. Follow the [parked test](TEST-PLAN.md) to verify provider selection and persistence on hardware.
