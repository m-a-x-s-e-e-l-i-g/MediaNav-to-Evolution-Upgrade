# MAX57 release build

The incremental installer sources in this directory belong under build/max57-stable-build-sources in the MediaNav workspace. They depend on the exact MAX56 stage, the existing MAX32 updater and earlier workspace tools, fixtures and test inputs. See build/max51-build-sources/BUILD.md for the baseline requirements. No build step publishes firmware or writes to a head unit.

## Prepare a release

Stage the overlay with `python tools/prepare_max57.py WORKSPACE` from this repository. This copies the release resolver alongside the build scripts. Run rebuild.ps1 from a fresh build workspace. The script uses the authenticated GitHub CLI to retrieve the latest stable m-a-x-s-e-e-l-i-g/SnurkPlayer release. It stops before firmware assembly if the release is missing, incompatible or has an invalid digest. The verified player manifest controls the USB browser build. This overlay pins a browser with MKV support. A different extension set requires review and a new browser digest. For a pinned rebuild, put the firmware lock and both standalone player ZIPs together in a folder named player-cache.

    ./build/max57-stable-build-sources/rebuild.ps1 -PlayerLock player-cache/snurkplayer.lock.json -PlayerCache player-cache

The MAX57 browser uses the pinned MAX51 input and preserves the existing MaxVideo.exe installation path. The file installed there is byte-identical to SnurkPlayer.exe from the selected release. The browser, installer and test tools never compile player code. The optional firmware diagnostics, player reports and release checksums refer to the exact selected executable. Changes to the USB file types or launch interface require browser review.

Use a new MAX revision and installer namespace for a new distributed firmware build. Never replace the payload of an existing release. The delivery directory contains the firmware ZIP, matching SnurkPlayer source and binary archives, test clips and incremental firmware build scripts. Keep the corresponding sources with any distribution. The alpha is for private testing only.

The test pack contains nine videos plus an MP3 for folder visibility, with an additional dual-track movie and two SRT files for MKV builds. `video57.py` checks the applications extracted from the package, generates the files, decodes all video frames with desktop FFmpeg and tests early exit in the MIPS player. `extended.py` plays those same files to the end in three groups. It checks the picture count, amount of audio submitted and elapsed time on the simulated clock. The emulator bounds the sample position by the number of submitted PCM frames. Elapsed time in the report measures the media timeline. Actual decoder speed, sound output and synchronization on a head unit are unverified.

This release overlay uses the MAX56 build with SnurkPlayer v0.3.0-alpha.4 as its input. The USB browser is pinned separately for the guarded media start request. It uses the same MediaNav media gate as native USB resume, only after launching a video. The worker uses MXV57 for pending receipts and scratch files to avoid a collision with the separate issue 56 repair utility. Use the included release lock to reproduce the player selection.
