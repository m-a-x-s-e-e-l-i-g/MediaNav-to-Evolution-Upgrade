# MediaNav MAXmade 7.0.6.MAX57

**MAXmade 7.0.6.MAX57** is a full update for supported first-generation Renault and Dacia MediaNav units. It includes [SnurkPlayer v0.3.0](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer/releases/tag/v0.3.0) and the Bluetooth and installer improvements from MAX51.

### Play video from USB

1. While parked, put a short MP4, MKV or AVI and a playable MP3 in the same folder. The stock music browser may hide folders containing only video.
2. Open **Media → USB → List**, browse to the folder and tap the movie. Video uses the existing USB list. You won't see a separate Video source.
3. Tap the picture for pause, seek and ±10 seconds. Tap the red **X** to return to MediaNav. Longer videos offer Resume when you reopen them.

**Video is experimental.** The original hardware is slow and can skip pictures or stutter. Try H.264 Baseline at 320 × 192 or 400 × 240, 12 fps, with AAC-LC or MP3 audio. A compatible container alone doesn't guarantee playback.

**Use video only while parked.** There is no motion lockout. Camera and phone interruption behaviour needs more testing. Close the player before driving.

### Subtitles and audio

For `Film.mp4`, put `Film.nl.srt` and `Film.en.srt` alongside the movie. **CC** cycles through UTF-8 subtitle files and Off. A plain `Film.srt` takes priority. The numbered language button selects the soundtrack independently. Embedded subtitles are unsupported.

Video with sound worked on a first-generation unit running the MAX57 test build. The public build adds a dedicated caption area, language selection and a faster path to try when display scaling is slow. These final changes were tested in emulation. Real-world performance still needs feedback.

[Player screenshots and format limits](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer#screenshots) · [Report playback issues](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer/issues) · [Contribute to the player](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer/pulls)

### Install

Read the [compatibility and backup guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility) first. **Factory MediaNav Evolution and newer units are unsupported.** Have backups and your radio code ready. Losing power or interrupting the update can leave the unit unusable.

Download **upgrade.lgu** or extract **maxmade-7.0.6.MAX57.zip** for the same firmware, test plan, verification report and notices. Copy only `upgrade.lgu` to the root of a FAT32 USB stick. Confirm the offered version is **7.0.6.MAX57**. Keep power and USB connected through all restarts. Confirm the version under **Settings → System → System version**. A private MAX57 tester may already show this version and skip the update. Do not force a downgrade.

The optional **MAX57-USB-video-tests.zip** goes on a separate stick. Extract it and try `10 Tracks.mkv` with its two SRT files. The matching [SnurkPlayer source](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer/releases/download/v0.3.0/SnurkPlayer-source.zip) is also available on the release page.

### Verification

All **1,561 offline checks** passed. Two extraction methods verified all 1,922 files. The extracted player matched the published SnurkPlayer executable byte for byte. Ten samples played to the end with simulated Windows CE calls. These checks do not establish frame rates on the unit.

**SHA-256**

- `upgrade.lgu` — `f40cf03907fa748fc885599cb8c9547f0c025e89afce30ae3fc27f60781dc668`
- `maxmade-7.0.6.MAX57.zip` — `61b55c52dfcdd773f44d8c2a606ef17feec3d22970bb8819fe2d6701115852f8`
