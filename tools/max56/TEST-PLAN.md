# MAXmade 7.0.6.MAX56 - USB video prerelease

This build launches SnurkPlayer from **Media → USB → Files**. Its exact version and hashes are recorded in snurkplayer.lock.json. The firmware replaces the existing MaxVideo.exe in place. The player runs offline. No separate installation is required.

**Use a stationary bench unit or a safely parked vehicle only.** This prototype has no motion lockout. Real audio routing, reverse-camera priority, phone interruptions, playback speed and memory use have yet to be verified. Close the player before driving. Keep this prerelease private.

## Sound and playback comparison

Use the original test stick with the existing MAXmade logs directory. Start with low volume. Play 00 Audio.mp3 in the stock player, confirm the speakers work, then pause it. Open 03 Music AAC.mp4 and 04 Music MP3.mp4. Check for sound, compare the beat to the tiles and note any picture skips. Avoid changing sources until you have closed the player with X. Verify native music and mute still work afterwards.

MAX56 requests the native USB playback audio path on launch when USB is active and system mute is off. SnurkPlayer tries PCM device 0 with a wave mapper fallback. During sustained delays it temporarily displays a softer image at the same screen size. Exit normally after each clip so SnurkPlayer can write its counters to the existing MAXmade logs directory. Look for snurk-*.txt and the media start entry in the unit debug log.


Use the same 45-second 01 Tracks.mp4 and 02 Tracks.mkv and their SRT files from the MAX55 test. Leave the bar visible for four seconds. Check whether moving video obscures the buttons, then hide the controls and check the bottom of the picture. Compare motion and the white flashes against the audio pulses. Test CC and switching tracks.

## Install

1. Use a supported first-generation MediaNav only. Factory Evolution and newer units are unsupported. Check the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility), make backups and have your radio code ready. A failed or interrupted flash can leave the unit unusable.
2. Copy only `upgrade.lgu` from the firmware ZIP to the root of a FAT32 USB stick. Confirm the offered version reads **7.0.6.MAX56**. Maintain stable power and leave the stick inserted through all restarts.
3. Check **Settings → System → System version** for 7.0.6.MAX56 before removing the update stick. A normal downgrade to MAX55 has not been verified.

## Test video on a separate stick

Extract **MAX56-USB-video-tests.zip** to the root of a second FAT32 stick. Leave all files together under `Video`. The MP3 makes the folder discoverable by the original music browser. Let USB indexing finish, pause any music, then open **Media → USB → Files → Video**. Check all pages of the list. Native music rows appear first.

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

Each video lasts eight seconds. Clips 01 through 09 run at 12 fps except clip 07 at 25 fps. Optional clip 10 runs at 4 fps. Let the first finish, then open a second video and tap the picture to show the controls. Tap the red X to exit. Early versions without controls exit on the first tap. Confirm the list returns and ordinary audio still works. If a clip fails, record its name, any error text, whether picture or sound started, and whether a tap returned to the list.

For personal clips, start with 400×240 H.264 in MP4, 8-bit 4:2:0 and stereo AAC-LC or MP3. Files up to 1280×720 are accepted for experimental playback. The player decodes the original image before scaling it. It can skip late pictures while keeping the audio running. A 60 fps input can display about 30 frames per second at most. Video-only folders, rotation metadata, HEVC and fragmented MP4 remain outside the test profile.

## Player releases with MKV support

Keep 10 Tracks.mkv and 10 Tracks.srt together. The test video is H.264 at 160 by 96 pixels with two FLAC audio tracks. Check that Files lists only the movie, then play it while parked. Tap the picture and toggle CC. The caption should appear above the controls. Tap the track code to alternate between NLD (pulses) and ENG (a continuous higher tone). Check pause, seek and exit. On a drive that can store large movies, verify seeking past 2 GiB and switching tracks near the end. Use the head unit for volume.
