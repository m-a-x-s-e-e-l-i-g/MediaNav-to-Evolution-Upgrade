# MAXmade 7.0.6.MAX57 with SnurkPlayer

This release launches SnurkPlayer v0.3.0 from **Media → USB → List**. Some languages or themes may call this view Files. No separate installation is required.

**Use video only while safely parked or on a bench.** The player has no motion lockout. Close it before driving. Check that the normal MediaNav interface returns. Camera and phone interruption behaviour needs more testing.

A MAX57 test unit played video with audio. The public player adds subtitle language selection, keeps video redraws out of the caption area and changes scaling on slow displays. These changes have been tested in emulation. Real playback can still stutter or skip pictures.

## Playing your videos

1. Put a short MP4, MKV or AVI file and a playable MP3 in the same folder on a FAT32 USB drive. The stock music browser may hide folders containing only video. Try H.264 Baseline at 320 × 192 or 400 × 240, 12 fps, with AAC-LC or MP3 audio. Large or high-frame-rate movies can overwhelm the processor.
2. Open **Media → USB → List**, browse to the folder and tap the movie. Tap the picture for controls. Use the timeline, ±10 seconds and pause. The red X exits. Volume stays with the head unit.
3. Put UTF-8 subtitles beside the video, for example `Film.mp4`, `Film.nl.srt` and `Film.en.srt`. Tap CC to cycle subtitle files and Off. Plain `Film.srt` takes priority. The separate numbered language button selects audio tracks. Embedded subtitles are unsupported.
4. To report playback issues, include the format, resolution, frame rate and audio codec. With an existing `MAXmade/logs` folder, look for a `snurk-*.txt` report after closing the movie. The inherited media-start log line still says MAX56. Check the system version and diagnostics header for MAX57.

See [SnurkPlayer](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer) for screenshots, format limits, source and feedback.

## Install

1. Use a supported first-generation MediaNav only. Factory Evolution and newer units are unsupported. Check the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility), make backups and have your radio code ready. A failed or interrupted flash can leave the unit unusable.
2. Copy only `upgrade.lgu` from the firmware ZIP to the root of a FAT32 USB stick. Confirm the offered version reads **7.0.6.MAX57**. Maintain stable power and leave the stick inserted through all restarts.
3. Check **Settings → System → System version** for 7.0.6.MAX57 before removing the update stick. A unit already running a private MAX57 build may skip the same version. Do not force a downgrade.

## Test video on a separate stick

Extract **MAX57-USB-video-tests.zip** to the root of a second FAT32 stick. Leave all files together under `Video`. The MP3 makes the folder discoverable by the original music browser. Let USB indexing finish, pause any music, then open **Media → USB → List → Video**. Check all pages of the list. Native music rows appear first.

| File | Expected result |
|---|---|
| 01 Silent.mp4 | H.264 Baseline at 320×192. Moving pattern without sound. |
| 02 Sound.mp4 | H.264 Baseline at 400×240. A short AAC stereo tone should coincide with the white bar each second. |
| 03 Full.mp4 | H.264 High at 800×480 with the same audio cue. Check for stutter, drift or dropped frames. |
| 04 JPEG.avi | Silent Motion JPEG at 320×192. Try this as a control if MP4 fails. |
| 05 MP3.mp4 | H.264 with MP3 and a 90 kHz video clock. Compare sync with clip 02. |
| 06 Xvid.avi | Silent MPEG-4 Part 2. Compare motion with clip 02. |
| 07 MPEG2 FLAC.mp4 | MPEG-2 with lossless stereo audio at 25 fps. Watch for dropped frames. |
| 08 AAC 24k.mp4 | H.264 with 24 kHz AAC-LC. Check the pitch and synchronization. |
| 09 HD.mp4 | Experimental 1280×720 H.264 downscaled to 800×450. Test last. Stop if the unit struggles. |
| 00 Audio.mp3 | The stock audio player should open and play the test tones. Pause before testing a video. |

Each video lasts eight seconds. Clips 01 through 09 run at 12 fps except clip 07 at 25 fps. Optional clip 10 runs at 4 fps. Let the first finish, then open a second video and tap the picture to show the controls. Tap the red X to exit. Confirm the list returns and ordinary audio still works. If a clip fails, record its name, any error text, whether picture or sound started, and whether a tap returned to the list.

For personal clips, start with 400×240 H.264 in MP4, 8-bit 4:2:0 and stereo AAC-LC or MP3. Files up to 1280×720 are accepted for experimental playback. The player decodes the original image before scaling it. It can skip late pictures while keeping the audio running. A 60 fps input can display about 30 frames per second at most. Video-only folders, rotation metadata, HEVC and fragmented MP4 remain outside the test profile.

## Player releases with MKV support

Keep 10 Tracks.mkv, 10 Tracks.nl.srt and 10 Tracks.en.srt together. The test video is H.264 at 160 by 96 pixels with two FLAC audio tracks. Check that the browser lists only the movie, then play it while parked. Tap the picture and cycle CC between languages and Off. The caption should appear above the controls. Tap the track code to alternate between NLD (pulses) and ENG (a continuous higher tone). Check pause, seek and exit. On a drive that can store large movies, verify seeking past 2 GiB and switching tracks near the end. Use the head unit for volume.
