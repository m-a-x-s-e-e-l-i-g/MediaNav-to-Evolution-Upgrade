# MAX66 • Native Ogg Vorbis playback • Issue #84

Experimental full firmware with SnurkPlayer and a fixed-point Vorbis decoder. **No physical unit has been tested.** Only use a recoverable, supported first-generation MediaNav that starts normally. [Check compatibility](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility) before installing. Factory Evolution and newer units are unsupported. A failed installation can leave the unit unusable.

## Installation

If another installation is pending, leave its USB connected and finish it first. Park the car, back up files and settings, have the radio code ready and maintain stable power. Place only `upgrade.lgu` at the root of a FAT32 drive. Confirm 7.0.6.MAX66 before accepting. Keep power and USB connected through all restarts. Confirm the installed version before removing the drive.

## Requested checks for #84

For a quick check, extract MAX66-USB-Vorbis-tests.zip onto a separate music stick. Start at low volume with balance centered. Expect two seconds of noise on the left, two on the right, two on both sides, then four seconds of mono noise in the second file.

1. Use a separate music stick. Make one folder with just two Ogg Vorbis tracks, one `.ogg` and one `.oga`. Make another with Vorbis, MP3, WMA, FLAC, AAC and M4A. Check if both folders and all tracks appear in the USB list and in playlists.
2. Play a full 44.1 kHz stereo track, then a 48 kHz track. Listen for gaps, distortion, startup delay and missing channels. Check title, album, artist and the embedded front cover.
3. Seek forward and backward in a longer track, pause and resume, try the steering-wheel controls, let one track end, and switch between formats. Test shuffle, repeat and returning to USB after switching sources and after a normal shutdown.
4. Check whether phone calls and navigation prompts interrupt and restore the sound correctly. Check video playback and exit, too.
5. Please report the starting version, codec, sample rate, channels and track length in [issue #84](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/84). If playback fails, include the action, elapsed time, any message and whether the next track played.

## Limits

Use one Vorbis audio stream per file, mono or stereo, 8 to 48 kHz, under 2 GiB. Output is 16-bit PCM. The first MiB is inspected for comments, including JPEG or PNG front art in METADATA_BLOCK_PICTURE. Ogg is a container. Opus, Speex, Ogg FLAC, chained and multiplexed streams are outside this test. An unsupported file with an Ogg extension can still appear in the list. The USB manager checks the stream at playback time.

The offline tests simulate Windows CE services and waveOut. Only hardware can confirm real-time playback, sound routing, display and saved playback position.
