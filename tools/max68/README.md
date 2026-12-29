# MAX68 | Bluetooth hands-free recovery after reconnect

Experimental test package for issue [#86](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/86). The source package is the published MAX60 image, pinned by SHA-256 in `build.py`. The update uses a separate MAX68 installation journal. The firmware keeps the MAX60 automatic reconnect schedule and the MAX51 AVRCP changes. It does not import unrelated later prerelease changes.

## Reproduction and change

A simulated successful hands-free indication (0x3040101) sets the flags at +0x614 and +0x618. A nested paired-list callback (0x4010702) with count zero cleared both at 0x1216c8 and 0x1216d0 in MAX60. The outer handler could then set the profile bit at +0x10 despite the cleared connection status. The MAX60 control in `test_handsfree.py` reproduces this sequence. A failed database read and a successful zero-count acknowledgement are different cases.

MAX68 scopes the protection to the synchronous list request at 0x11f9a8 and the same coordinator. The zero-count callback still retires its previous list, invalidates the active record and performs automatic scan cleanup. It skips the two connection resets while hands-free remains confirmed. An ordinary empty notification outside this scope still resets the original state.

The handler makes at most one extra logical list request following a zero-count acknowledgement. The native IPC wrapper retains its own transport retry. There is no new timer or sleep. The second response must identify one active hands-free record at the head of the refreshed list and match a previously paired address. Missing, ambiguous or inconsistent results take the native invalid-acknowledgement path. Manual selection, cancellation or loss of the connection during the refresh supersedes the pending success. MAX60's original cancellation handlers still receive the original arguments.

## Rebuild and verification

Run from this repository. Set `$MediaNavWorkspace` to the external research workspace with the original build records, MAX60 image and extracted inputs, PC packaging utilities, MIPS compiler, Python libraries and offline fixtures. The recipe uses the sibling MAX57 installer templates and MAX60 reconnect code. OEM inputs are external. Use a fresh stage and delivery folder.

```powershell
& ./tools/max68/rebuild.ps1 -Workspace $MediaNavWorkspace -Stage build/max68-rebuild -Output build/max68-rebuild-delivery
```

The test ZIP contains the full update, English and Italian test plans, checksums, license files and verification reports. Keep the corresponding SnurkPlayer source archive alongside it for distribution.

The MIPS tests simulate transport, database and CE events. They exercise the phonebook file selection path with synthetic devices and missing files. They cannot establish why the Redmi failed in the car, actual event ordering, availability of a live PBAP session, contact import, call quality, storage durability or user-visible icons. A second empty list intentionally leaves the phonebook unavailable. No permission prompts, contact data or Bluetooth pairing records are modified by the added code.
