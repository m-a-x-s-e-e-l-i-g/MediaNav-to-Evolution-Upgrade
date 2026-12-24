# SnurkPlayer in MAXmade

The player, its codec builds and emulator comparisons live in the separate [SnurkPlayer repository](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer). MAXmade owns USB discovery, launch and firmware installation. End users need only the complete firmware package. The unit does not download player updates or contact GitHub.

## Playing a movie

While parked, open **Media → USB → List** and select a compatible MP4, MKV or AVI. Put a playable MP3 in the same folder to help the stock music browser discover it. Try a short 320 × 192 H.264 Baseline video at 12 fps with AAC-LC or MP3 audio. High resolutions and frame rates can overwhelm the first-generation processor.

Tap the picture for controls and the red X to exit. There is no motion lockout. Close video before driving. For `Film.mp4`, copy `Film.en.srt` and `Film.nl.srt` into the same folder and tap CC to cycle subtitle languages and Off. The adjacent numbered button changes the audio track.

See [screenshots and format support](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer#screenshots). Please report playback issues in [SnurkPlayer](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer/issues) with your file format, codec, resolution, frame rate and symptoms. Report browser and installation problems in MAXmade.

## Preparing a MAX57 build

The Windows maintainer workspace must include the earlier local MAX51 browser input, MAX56 stage, installer build tools, CE fixtures and Python dependencies. Use a fresh workspace for each candidate. The overlay contains source only. The public checkout alone cannot build a firmware image.

    python tools/prepare_max57.py "C:\path\to\MediaNav workspace"

Run the printed rebuild.ps1 with the authenticated GitHub CLI. Without arguments the script resolves the latest published stable release at build time. An absent, inaccessible or incompatible release stops the build. The MAX57 release requires a stable player. A versioned lock and both original player archives allow an offline rebuild.

The resolver validates both GitHub asset digests, the target architecture, launch API, matching source digest, executable and decoder test reports. The firmware contains SnurkPlayer.exe under the existing MaxVideo.exe path to replace the previous player in place. The round-trip extraction must contain those exact bytes. The browser continues to send one UTF-16 USB path and recognizes AVI, MP4 and MKV.

Publish the matching source archive and notices alongside any approved firmware release. Keep experimental builds private. Do not silently change a published image when SnurkPlayer changes. Use the next firmware revision for the next update.

## Reproducing an existing build

Pass -PlayerLock with the snurkplayer.lock.json included in the firmware ZIP. For offline use also provide -PlayerCache pointing to the original pair of SnurkPlayer ZIPs. The same lock can be checked independently.

    python tools/snurkplayer.py --locked snurkplayer.lock.json --cache ./archives --out ./build/replay
    python tools/test_snurkplayer.py
