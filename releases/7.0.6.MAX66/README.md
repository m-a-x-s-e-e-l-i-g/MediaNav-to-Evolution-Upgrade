# MAX66 native Ogg Vorbis playback

**MAX66 adds Ogg Vorbis to the native USB music player.** This experimental full firmware is for supported first-generation MediaNav units. Playback still needs testing on physical hardware. Please report results in [issue #84](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/84).

[Download upgrade.lgu](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/download/7.0.6.MAX66/upgrade.lgu) · [Vorbis test tracks](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/download/7.0.6.MAX66/MAX66-USB-Vorbis-tests.zip) · [Test plan](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX66/releases/7.0.6.MAX66/TEST-PLAN.md)

### Before installing

Check [hardware and starting version compatibility](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX66/README.md#compatibility). Factory Evolution and newer units are unsupported. Use a recoverable unit that starts normally. If an earlier installation is pending, leave its USB connected and finish it first. A failed installation can leave the unit unusable.

Park the car, back up files and settings and have the radio code ready. Put only `upgrade.lgu` at the root of a FAT32 drive. The firmware ZIP contains the same file. Confirm **7.0.6.MAX66** before accepting the update. Keep power stable and USB connected through all restarts. Confirm the installed version before removing the drive.

### Native USB playback

- Select Vorbis tracks directly from the USB list or a playlist. Use a single Vorbis stream in an `.ogg` or `.oga` file under 2 GiB, mono or stereo, 8–48 kHz. Output is 16-bit PCM.
- The player reads Vorbis comments in the first MiB, including title, artist, album, genre and embedded JPEG or PNG front covers in `METADATA_BLOCK_PICTURE`.
- Ogg files containing Opus, Speex, FLAC, chained or multiplexed streams may appear in the list but are unsupported.
- MAX65's FLAC and AAC-LC support (ADTS `.aac` and unencrypted, non-fragmented `.m4a`) remains available. MP3 and WMA keep their existing playback paths.

MaxAudio uses the fixed-point Tremor decoder and libogg for Vorbis. The build now selects the latest stable SnurkPlayer release for audio and video and records the exact version in the [build manifest](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX66/releases/7.0.6.MAX66/snurkplayer.lock.json). MAX66 uses v0.3.0.

### Quick playback test

After installation, extract the test ZIP onto a separate music stick. Start at low volume with the balance centered. Play the first track in order. You should hear two seconds of noise on the left, two on the right, then two on both sides. The second track should play four seconds of centered mono noise. Please also try a full song and check for gaps, seeking, track changes, artwork and resume after shutdown.

[278 offline checks passed](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/blob/7.0.6.MAX66/releases/7.0.6.MAX66/VERIFICATION.json), including 20 USB audio cases. These checks simulate Windows CE services and audio output. Real-time performance, sound routing and display still need confirmation in a car. Checksums and source archives for MaxAudio and SnurkPlayer are included below.

`upgrade.lgu` SHA-256 `b4813979760e0f0ae0096a5daa26a0f3d24f16fb6573e34974809e0abc51746d`
