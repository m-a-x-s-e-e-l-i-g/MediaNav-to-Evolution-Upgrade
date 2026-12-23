# Local MAX54 video build

The incremental installer sources in this directory belong under build/max54-build-sources in the MediaNav workspace. They depend on the exact MAX53 stage, the existing MAX32 updater and earlier workspace tools, fixtures and test inputs. See build/max51-build-sources/BUILD.md for the baseline requirements. No build step publishes firmware or writes to a head unit.

## Prepare a release

Place tools/snurkplayer.py alongside these scripts in build/max54-build-sources. Run rebuild.ps1 from a fresh build workspace. The script uses the authenticated GitHub CLI to retrieve the latest stable m-a-x-s-e-e-l-i-g/SnurkPlayer release. It stops before firmware assembly if the release is missing, incompatible or has an invalid digest. The verified player manifest controls the USB browser build. A release declaring `mkv` enables MKV discovery, large MP4/MKV offsets and the extra two-track test movie. Older releases keep the AVI and MP4 filter. For an explicit prerelease use the following command.

    ./build/max54-build-sources/rebuild.ps1 -PlayerTag v0.1.0-alpha.1

To reproduce an earlier build, pass -PlayerLock with the snurkplayer.lock.json from its firmware ZIP. To work offline, also pass -PlayerCache pointing to a directory containing both original SnurkPlayer ZIPs.

The MAX54 browser uses the pinned MAX51 input and preserves the existing MaxVideo.exe installation path. The file installed there is byte-identical to SnurkPlayer.exe from the selected release. The browser, installer and test tools never compile player code. The optional firmware diagnostics, player reports and release checksums refer to the exact selected executable. Changes to the USB file types or launch interface require browser review.

Use a new MAX revision and installer namespace for a new distributed firmware build. Never replace the payload of an existing release. The delivery directory contains the firmware ZIP, matching SnurkPlayer source and binary archives, test clips and incremental firmware build scripts. Keep the corresponding sources with any distribution. The alpha is for private testing only.

The test pack contains nine videos plus an MP3 for folder visibility, with an additional dual-track movie and SRT for MKV builds. `video54.py` checks the applications extracted from the package, generates the files, decodes all video frames with desktop FFmpeg and tests early exit in the MIPS player. `extended.py` plays those same files to the end in three groups. It checks the picture count, amount of audio submitted and elapsed time on the simulated clock. The emulator bounds the sample position by the number of submitted PCM frames. Elapsed time in the report measures the media timeline. Actual decoder speed, sound output and synchronization on a head unit are unverified.
