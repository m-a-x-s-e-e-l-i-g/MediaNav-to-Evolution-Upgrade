# Native Ogg Vorbis decoder

MAX66 and later use Xiph's fixed-point Tremor decoder with libogg in MaxAudio.dll. This code handles standalone Vorbis tracks in the native USB player. The stable SnurkPlayer build still supplies the rest of the decoder objects and MaxVideo.exe. The SnurkPlayer executable does not gain a video container or codec from this change.

The two unmodified upstream archives here are from the Debian source pools for [libvorbisidec](https://deb.debian.org/debian/pool/main/libv/libvorbisidec/) and [libogg](https://deb.debian.org/debian/pool/main/libo/libogg/). Their SHA-256 values match the original tarball entries in libvorbisidec_1.2.1+git20180316-8.dsc and libogg_1.3.6-2.dsc. The build checks both digests before extraction, compiles only the required C units and packages both original COPYING texts in Xiph-LICENSES.txt.

To rebuild from MaxAudio-source.zip, unpack the included SnurkPlayer-source.zip into its own directory and build the bundled player as described in its README. Keep build/out. Set SNURKPLAYER to the absolute path of the extracted source tree and ZIG to Zig 0.13.0. With Python 3.12 or newer, pefile, pyelftools and the MIPS linker available, run the following command from the adapter source directory. Windows uses Ubuntu in WSL for linking.

    python -B audio65.py out --dll-only --vorbis

The resulting MaxAudio.dll is part of a paired firmware update with the matching MgrUSB.exe. Install through the full firmware package only.
