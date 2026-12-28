# {{FIRMWARE}} with SnurkPlayer {{PLAYER}}

**Experimental full firmware.** The automated checks use simulated Windows CE services. Real-time decoding, sound routing and startup still need hardware testing.

## Before installation

Check [hardware and version compatibility](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility). Use only a recoverable, supported first-generation unit that starts normally. Factory Evolution and newer hardware are unsupported. If an earlier installation is pending, leave its USB connected and finish it first. A failed installation can leave the unit unusable.

Park the car, back up your files and settings, have the radio code ready and maintain stable power. Put only `upgrade.lgu` at the root of a FAT32 drive. Confirm {{FIRMWARE}} before accepting. Keep power and USB connected through all restarts. Confirm the installed version before removing the drive.

## Playback checks while parked

1. On a separate music stick, check a folder with only FLAC, AAC and M4A. Try mono and stereo at 44.1 and 48 kHz. Use AAC-LC in ADTS or unprotected M4A. Check album art, title and artist on FLAC and M4A.
2. Check uninterrupted playback, pause, seek, track advance, repeat, shuffle, steering-wheel controls and position after a normal shutdown. Switch to MP3 and WMA and back.
3. Start a known compatible MP4, MKV and AVI from the USB list. Check sound, lip sync, seeking, exit and returning to music. Check audio interruption and recovery during a call or navigation prompt.
4. Report the starting version, file format, codec, sample rate, symptoms and steps to reproduce. Include the versions above. The package records both installed binary hashes in `VERIFICATION.json` and the player source and release digests in `snurkplayer.lock.json`.
