"""Create a small USB test set from synthetic noise. No firmware or recordings."""
from array import array
from pathlib import Path
import random
import subprocess
import sys
import zipfile

from imageio_ffmpeg import get_ffmpeg_exe


def noise(rate, channels, seconds):
    rng = random.Random(rate)
    data = array("h")
    value = 0
    for i in range(rate*seconds):
        step, k = divmod(i, rate*2)
        value = (3*value + rng.randint(-6000, 6000))//4
        gain = min(k, rate*2-k, rate//20)
        sample = value*gain//(rate//20)
        if channels == 1:
            data.append(sample)
        else:
            data.extend((0 if step==1 else sample, 0 if step==0 else sample))
    if sys.byteorder != "little":
        data.byteswap()
    return data.tobytes()


def create(dest):
    dest.mkdir()
    folder = dest/"Vorbis"
    folder.mkdir()
    tracks = [("01 Left Right Both.ogg",44100,2,6),("02 Mono.oga",48000,1,4)]
    for name, rate, channels, seconds in tracks:
        target = folder/name
        subprocess.run([get_ffmpeg_exe(),"-v","error","-f","s16le","-ar",str(rate),"-ac",
                        str(channels),"-i","pipe:0","-metadata","title="+target.stem[3:],
                        "-metadata","artist=MAXmade","-metadata","album=USB audio check",
                        "-c:a","libvorbis","-q:a","4","-f","ogg",target],
                       input=noise(rate,channels,seconds),check=True)
    (dest/"Vorbis.m3u").write_bytes(b"".join(
        ("Vorbis/"+name+"\r\n").encode("ascii") for name,*_ in tracks))
    (dest/"README.txt").write_text(
        "MAXmade USB audio check - Ogg Vorbis\n\n"
        "This archive contains audio tests only. After installing the test firmware, "
        "extract this archive to a separate FAT32 music stick. Park the car and start at low volume.\n\n"
        "1. Open Media > USB > List. The Vorbis folder should appear without MP3 files.\n"
        "2. Left Right Both (.ogg, 44.1 kHz). Expect soft noise for two seconds on the left, "
        "two on the right, then two on both sides. Check the balance is centered first.\n"
        "3. Mono (.oga, 48 kHz). Expect four seconds of centered noise across both sides.\n"
        "4. Check automatic advance, artist MAXmade, album USB audio check and the M3U playlist. "
        "Please also test a full-length Vorbis track for seeking and real-time playback.\n",
        encoding="ascii")
    with zipfile.ZipFile(dest.with_suffix(".zip"),"x",zipfile.ZIP_DEFLATED) as z:
        for path in sorted(dest.rglob("*")):
            if path.is_file():
                z.write(path,path.relative_to(dest))


if __name__=="__main__":
    create(Path(sys.argv[1]))
