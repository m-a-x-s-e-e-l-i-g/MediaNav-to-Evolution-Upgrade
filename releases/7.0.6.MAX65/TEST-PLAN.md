# MAX65 • Native USB audio • Issue #84

**Experimental full firmware for supported first-generation MediaNav units only.** No physical unit has been tested. A failed installation can leave the unit unusable. Check compatibility in the project README first. Exclude factory Evolution and newer systems. If another installation is pending, leave its USB connected and finish that installation first.

## Installation

Park the car, back up files and settings, have the radio code ready and maintain stable power. Use a recoverable unit that starts normally. Place only `upgrade.lgu` at the root of a FAT32 drive. Confirm the offered version is 7.0.6.MAX65. Never force a downgrade.

Keep power and USB connected. MAX65 retains MAX64's sound settings changes and one automatic restart attempt when DBoot stays locked and recovery checks pass. Allow the installation to resume. If a prompt appears, YES may retain an identified original MD DBoot with fewer features. NO pauses. Record any error and elapsed time. Leave the USB connected if installation stalls. Confirm MAX65 in System version after completion.

## USB checks after installation

1. Use a separate music stick. Include a folder with only FLAC, AAC and M4A, a mixed folder with MP3 and WMA, and a playlist. Check that both folders are listed. Test mixed-case extensions.
2. Start with short 16-bit FLAC and AAC-LC files at 44.1 or 48 kHz, mono and stereo. Try a complete track in each format. Compare title, artist, album and embedded front cover for FLAC and M4A. ADTS uses the original ID3 path.
3. Check play, pause in the middle of a track, resume, seek both ways, next, previous, repeat, shuffle, automatic advance, steering-wheel controls and returning to USB after switching sources. Verify the saved position after a normal shutdown.
4. Check for audio during a phone call or navigation prompt, missing channels, gaps, startup delay and distortion. Confirm MP3 and WMA after each new format. Check MAX64 balance, fader and EQ after a cold start.
5. Try a truncated file and an ALAC M4A. Record whether the unit advances, displays an error or stalls. Record the file properties, sequence of actions, elapsed time and diagnostic logs for failures.

## Scope and limits

MaxAudio.dll reuses SnurkPlayer's fixed-point decoder build through a private MgrUSB adapter. File extensions select candidates. Supported inputs are native FLAC, ADTS AAC-LC and ordinary unencrypted, non-fragmented M4A with AAC-LC. Output is 16-bit PCM, one or two channels, up to 48 kHz. ALAC, HE-AAC, protected content and multichannel audio are outside the test scope. Files must be under 2 GiB. FLAC needs a known sample count and blocks of at most 16,384 samples. AAC has a maximum of 262,144 packets, roughly 93 minutes at 48 kHz. Long ADTS tracks can exceed the five-second opening timeout on slow USB drives.

The MIPS tests simulate CE services, waveOut and thread scheduling. They check the native scanner hooks, playlist classification, playback interface, PCM, seeking, tag and cover extraction, end event and graph cleanup. Real-time decoding, display, device routing and interaction with the full vehicle interface still need hardware tests.

## Rebuilding the audio provider

MaxAudio-source.zip includes the adapter under GPL-3.0 and the pinned SnurkPlayer sources. Extract SnurkPlayer-source.zip into its own folder and follow its README to build the bundled decoder libraries and player. Keep build/out. Set SNURKPLAYER to the absolute path of that folder and ZIG to Zig 0.13.0. With Python, pefile, pyelftools and mipsel-linux-gnu-ld available, run `python -B audio65.py out --dll-only`. On Windows the link step uses Ubuntu in WSL. The full firmware build also requires the local MAX57 build workspace, MAX64 migration fixture and the installer tooling. The firmware and the adapter are separate artifacts.
