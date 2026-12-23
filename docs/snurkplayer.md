# SnurkPlayer in MAXmade

The player, its codec builds and emulator comparisons live in the separate [SnurkPlayer repository](https://github.com/m-a-x-s-e-e-l-i-g/SnurkPlayer). MAXmade owns USB discovery, launch and firmware installation. End users need only the complete firmware package. The unit does not download player updates or contact GitHub.

## Preparing a new MAX54 build

The Windows maintainer workspace must include the earlier local MAX51 browser input, MAX53 stage, installer build tools, CE fixtures and Python dependencies. Use a fresh workspace for each candidate. The overlay contains source only. The public checkout alone cannot build a firmware image.

    python tools/prepare_max54.py "C:\path\to\MediaNav workspace"

Run the printed rebuild.ps1 with the authenticated GitHub CLI. Without arguments the script resolves the latest published stable release at build time. An absent, inaccessible or incompatible release stops the build. While SnurkPlayer is private, only maintainers with access can fetch it. For the first private MAX54 test build pass -PlayerTag v0.1.0-alpha.1 explicitly.

The resolver validates both GitHub asset digests, the target architecture, launch API, matching source digest, executable and decoder test reports. The firmware contains SnurkPlayer.exe under the existing MaxVideo.exe path to replace MAX53 in place. The round-trip extraction must contain those exact bytes. The browser continues to send one UTF-16 USB path and recognizes AVI and MP4.

Publish the matching source archive and notices alongside any approved firmware release. Keep experimental builds private. Do not silently change a published image when SnurkPlayer changes. Use the next firmware revision for the next update.

## Reproducing an existing build

Pass -PlayerLock with the snurkplayer.lock.json included in the tester ZIP. For offline use also provide -PlayerCache pointing to the original pair of SnurkPlayer ZIPs. The same lock can be checked independently.

    python tools/snurkplayer.py --locked snurkplayer.lock.json --cache ./archives --out ./build/replay
    python tools/test_snurkplayer.py
