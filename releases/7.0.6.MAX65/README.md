# MAX65 native USB audio

**Experimental full firmware for supported first-generation MediaNav units.** MAX65 adds FLAC, AAC and M4A to the native USB player. The new playback path has passed offline tests and still needs testing in a car. See [issue #84](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/84) to report results.

### Before installing

Check [hardware and starting version compatibility](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX65/README.md#compatibility) and read the [test plan](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX65/releases/7.0.6.MAX65/TEST-PLAN.md). Factory Evolution and newer units are unsupported. Use a recoverable unit that starts normally. If an earlier installation is pending, leave its USB connected and finish it first. A failed installation can leave the unit unusable.

Back up files and settings and have the radio code ready. Download [upgrade.lgu](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/download/7.0.6.MAX65/upgrade.lgu) or extract the identical file from `maxmade-7.0.6.MAX65.zip`. Place only `upgrade.lgu` at the root of a FAT32 drive. Confirm version **7.0.6.MAX65** and keep power stable and USB connected through all restarts.

### Native USB playback

- **FLAC** in `.flac` files.
- **AAC-LC** in `.aac` files with ADTS framing or ordinary unencrypted, non-fragmented `.m4a` files.
- Mono or stereo, up to 48 kHz, with 16-bit PCM output. FLAC and M4A include title, artist, album and embedded cover extraction.
- MP3 and WMA keep the existing playback path. Ogg Vorbis, ALAC, HE-AAC, protected files and multichannel audio are unsupported.

`MaxAudio.dll` reuses SnurkPlayer's decoders within the USB manager. The test plan lists file size, duration and frame limits. MAX65 also retains MAX64's audio settings changes and one controlled restart attempt if DBoot stays locked during installation.

### Verification

[267 offline checks passed](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX65/releases/7.0.6.MAX65/VERIFICATION.json), including 10 USB audio cases. The tests execute MIPS code with simulated Windows CE services. Please check real-time playback, controls, track changes, metadata display and resume after shutdown on hardware. The release includes checksums and source archives for MaxAudio and SnurkPlayer.

`upgrade.lgu` SHA-256 `aeb6f852d2e78a1de7896899c953c32092b7dc8876dc2c27d6a5eeb6aeb618e0`
