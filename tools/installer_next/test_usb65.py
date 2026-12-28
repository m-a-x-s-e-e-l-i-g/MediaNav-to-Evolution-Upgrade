"""Exercise real relocated MaxAudio and MgrUSB code with synthetic audio and CE service doubles."""
import array
import json
import random
import struct
import subprocess
import sys
from pathlib import Path
import pefile
from audio65 import PLAYER, sha
bundle = Path(sys.argv[1]).resolve().parent/"snurkplayer" if __name__=="__main__" else None
if bundle and bundle.is_dir():
    PLAYER = bundle/"source"
    assert (PLAYER/"tests/test_video.py").is_file()
sys.path.insert(0,str(PLAYER/"tests"))
from test_video import VM, G, STOP, STACK, wide, get_ffmpeg_exe
from unicorn.mips_const import UC_MIPS_REG_PC

DELTA=0x800000
OBJ,APP,PATH,TAG=G+0x8000,G+0x9000,G+0x1000,G+0x10000
def test(out,ext,data,pcm,rate,channels,bad=False,seek=False,cover=None,seek_ms=100,sample=None):
    m=VM("MaxAudio.dll",DELTA,out)
    sy={k:v+DELTA for k,v in json.loads((out/"player.json").read_text())["symbols"].items()}
    pe=pefile.PE(str(out/"MgrUSB.exe"))
    m.u.mem_map(65536,pe.OPTIONAL_HEADER.SizeOfImage)
    m.put(65536,pe.get_memory_mapped_image())
    dll=pefile.PE(str(out/"MaxAudio.dll"))
    for entry,export in zip(pe.DIRECTORY_ENTRY_IMPORT[-1].imports,dll.DIRECTORY_ENTRY_EXPORT.symbols,strict=True):
        assert entry.ordinal==export.ordinal
        m.put(entry.address,65536+DELTA+export.address)
    m.heap=G+0x200000
    m.u.mem_map(m.heap,0x1800000)
    sizes={}
    def alloc(size=None):
        if size is None:size=m.reg(4)
        p=m.heap;sizes[p]=size;m.heap+=(max(1,size)+15)&~15
        assert m.heap<=G+0x1a00000
        return p
    def resize():
        old,size=m.reg(4),m.reg(5)
        p=alloc(size)
        if old:m.put(p,m.read(old,min(size,sizes.pop(old))))
        return p
    def free():
        if m.reg(4):sizes.pop(m.reg(4))
    def copy():
        m.put(m.reg(4),m.read(m.reg(5),m.reg(6)))
        return m.reg(4)
    def fill():
        m.put(m.reg(4),bytes([m.reg(5)&255])*m.reg(6))
        return m.reg(4)
    def move():
        m.pos=m.reg(5);return m.pos
    def exchange():
        value=m.get(m.reg(4));m.put(m.reg(4),m.reg(5));return value
    def wave():
        assert struct.unpack("<HHI",m.read(m.reg(6),8))==(1,channels,rate)
        m.put(m.reg(4),17)
        return 0
    capture=bytearray()
    def write():
        h=m.reg(5)
        capture.extend(m.read(m.get(h),m.get(h+4)))
        m.put(h+16,1)
    events=[]
    m.data=data;m.pos=0
    def post():
        events.append((m.reg(4),m.reg(5)));return 1
    for k,f in {1:lambda:5,2:m.read_file,3:move,4:lambda:len(data),5:lambda:1,
                7:m.u.emu_stop,17:wave,18:lambda:0,19:write,20:lambda:0,21:lambda:0,22:lambda:0,
                29:copy,30:copy,31:fill,32:alloc,33:free,34:resize,36:lambda:0,
                43:lambda:0,44:lambda:0,45:lambda:7,46:lambda:0,47:post,48:exchange}.items():
        m.hook(sy["imports"]+4*k,f)
    for name,value in [("a.Mp3",1),("b.WMA",2),("x.flac.bak",0),("x.ogg.tmp",0),
                       ("a.opus",0),("a.mp4",0),("a."+ext,1)]:
        m.put(PATH,wide(name));m.set(19,PATH)
        assert m.run(0x16340,0,PATH)==value
        for site in [0x13ab0,0x9b21c]:
            assert m.run(site,until=site+8)==(value==1)
    m.put(0x35138,APP);m.put(OBJ+28,1234)
    if not bad and ext!="AaC":
        m.set(17,TAG)
        m.put(TAG+0xe44,G+0x20000)
        assert m.run(0x192f0,TAG,PATH,TAG,until=0x192f8)==0
        expected=["MAXmade","USB audio check",sample.stem[3:]] if sample else ["Audio test","Example","Test track"]
        assert [m.text(TAG+520*i) for i in range(3)]==expected
        if cover:
            assert m.get(TAG+0xc34)==len(cover)
            assert m.read(G+0x20000,len(cover))==cover
    m.set(21,OBJ);m.set(20,1)
    wait=m.get(sy["imports"]+7*4)
    m.run(0x123b4,OBJ,PATH,until=wait)
    ui=m.u.context_save()
    def resume(pc,until):
        m.u.emu_start(pc,until,count=2_000_000_000 if sample else 500_000_000)
        assert m.u.reg_read(UC_MIPS_REG_PC)==until,hex(m.u.reg_read(UC_MIPS_REG_PC))
    m.set(29,STACK-0x80000);m.set(31,STOP)
    resume(sy["worker"],STOP if bad else wait)
    worker=m.u.context_save()
    m.u.context_restore(ui);resume(m.reg(31),0x123bc)
    if bad:
        assert m.reg(2)==0 and not sizes
        print("Rejected",ext,flush=True);return
    assert m.reg(2)==1 and m.get(APP+40)==1
    def call(interface,slot,*args):
        p=m.get(OBJ+interface*4)
        return m.run(m.get(m.get(p)+4*slot),p,*args)
    def pump(until=wait):
        nonlocal worker
        m.u.context_restore(worker);resume(m.reg(31),until);worker=m.u.context_save()
    assert call(3,10,G+0x5000)==0
    duration=int.from_bytes(m.read(G+0x5000,8),"little")
    assert duration>=len(pcm)//(2*channels)*10000000//rate
    assert call(1,7)==call(1,8)==0
    pump()
    assert not capture and not events
    if seek:
        m.put(G+0x5000,struct.pack("<Q",seek_ms*10000))
        assert call(3,14,G+0x5000,1,0)==0
        pcm=pcm[(rate*seek_ms//1000)*channels*2:]
    assert call(1,7)==0
    for _ in range(100):
        pump()
        if events:break
    assert events==[(1234,0x8001)],events
    assert call(2,8,G+0x5000,G+0x5004,G+0x5008)==0 and m.get(G+0x5000)==1
    assert call(2,8,G+0x5000,G+0x5004,G+0x5008)==0x80004004
    assert call(3,12,G+0x5000)==0 and int.from_bytes(m.read(G+0x5000,8),"little")==duration
    if ext.lower()=="flac":assert capture==pcm,(len(capture),len(pcm))
    else:
        assert len(pcm)<=len(capture)<=len(pcm)+channels*4096 and any(capture)
        reference=subprocess.run([get_ffmpeg_exe(),"-v","error","-i",sample or out/("fixture."+ext),
                                  "-f","s16le","pipe:1"],stdout=subprocess.PIPE,check=True).stdout
        if seek:reference=reference[(rate*seek_ms//1000)*channels*2:]
        a=array.array("h",capture)
        b=array.array("h",reference[:len(capture)])
        assert len(a)==len(b) and sum((x-y)**2 for x,y in zip(a,b))<sum(y*y for y in b)*0.01
    assert call(1,9)==0
    m.put(sy["quit"],1);pump(STOP)
    # Native release loop, after the stop guard, must clear all six interfaces.
    m.set(16,OBJ)
    m.put(STACK+0x1c,STOP)
    assert m.run(0x40634)==1 and m.get(APP+40)==0
    assert m.read(OBJ+4,24)==bytes(24) and not sizes,sizes
    for ext2 in ("mp3","wma"):
        m.put(PATH,wide("legacy."+ext2))
        m.run(0x123b4,OBJ,PATH,until=0x11f78)
        assert (m.reg(4),m.reg(5))==(OBJ,PATH)
    print(ext,rate,channels,"seek" if seek else "full",len(capture),flush=True)

if __name__=="__main__":
    out=Path(sys.argv[1])
    checks=[]
    # A small PNG is only a parser fixture. No Windows CE renderer is emulated.
    import base64
    art=out/"fixture.png"
    art.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="))
    formats=[("fLaC","flac","flac"),("AaC","aac","adts"),("M4A","aac","ipod")]
    vorbis="openVorbis" in json.loads((out/"player.json").read_bytes())["symbols"]
    if vorbis:
        formats.extend([("OgG","libvorbis","ogg"),("oGa","libvorbis","ogg")])
    for ext,codec,fmt in formats:
        for rate,ch in [(44100,2),(48000,1)]:
            pcm=random.Random(rate).randbytes((55013 if fmt=="ogg" else 18013)*ch*2)
            path=out/("fixture."+ext)
            # Seeking restarts the decoder's perceptual noise generator. Disable PNS
            # on seek fixtures so sample comparison against a linear decode is meaningful.
            options=["-aac_pns","0"] if ch==1 and codec=="aac" else []
            cover=art.read_bytes() if codec=="flac" or fmt=="ipod" else None
            image=["-i",art,"-map","0:a","-map","1:v","-c:v","copy","-disposition:v","attached_pic",
                   "-metadata:s:v","comment=Cover (front)"] if cover else []
            if fmt=="ogg":
                cover=art.read_bytes()
                picture=struct.pack(">II9s6I",3,9,b"image/png",0,1,1,16,0,len(cover))+cover
                options=["-metadata","METADATA_BLOCK_PICTURE="+base64.b64encode(picture).decode()]
            subprocess.run([get_ffmpeg_exe(),"-v","error","-y","-f","s16le","-ar",str(rate),"-ac",
                            str(ch),"-i","pipe:0",*image,"-metadata","title=Test track","-metadata","artist=Audio test",
                            "-metadata","album=Example","-c:a",codec,*options,"-f",fmt,path],input=pcm,check=True)
            test(out,ext,path.read_bytes(),pcm,rate,ch,seek=ch==1,cover=cover)
            checks.append(f"{ext} {rate} Hz {ch} ch, scanner and playlist, load, pause, "+
                          ("seek, " if ch==1 else "")+("tags and cover, " if cover else "tags, " if fmt=="ogg" else "")+
                          "PCM, duration, completion, native teardown and MP3/WMA fallback")
        test(out,ext,path.read_bytes()[:32],pcm,rate,ch,bad=True)
        checks.append(f"{ext} truncated header rejected")
    if vorbis:
        test(out,"ogg",path.read_bytes()[:-20],pcm,rate,ch,bad=True)
        checks.append("Vorbis with truncated final page rejected")
        damaged=bytearray(path.read_bytes())
        damaged[-1]^=1
        test(out,"oga",bytes(damaged),pcm,rate,ch,bad=True)
        checks.append("Vorbis with incorrect final page checksum rejected")
        opus=out/"unsupported.ogg"
        subprocess.run([get_ffmpeg_exe(),"-v","error","-y","-f","s16le","-ar","48000","-ac","1",
                        "-i","pipe:0","-c:a","libopus","-f","ogg",opus],input=pcm,check=True)
        test(out,"ogg",opus.read_bytes(),pcm,48000,1,bad=True)
        checks.append("Opus inside Ogg rejected")
        # Seek over many Ogg pages and USB cache fills. Keep only the final
        # second of decoding in the emulator and compare against a linear decode.
        rate=44100
        pcm=random.Random(84).randbytes(13*rate*4)
        path=out/"fixture.ogg"
        subprocess.run([get_ffmpeg_exe(),"-v","error","-y","-f","s16le","-ar",str(rate),"-ac","2",
                        "-i","pipe:0","-metadata","title=Test track","-metadata","artist=Audio test",
                        "-metadata","album=Example","-c:a","libvorbis","-f","ogg",path],input=pcm,check=True)
        assert path.stat().st_size>4*32768
        test(out,"ogg",path.read_bytes(),pcm,rate,2,seek=True,seek_ms=12000)
        checks.append("Vorbis seek across pages and read buffers matches linear FFmpeg decode")
    alac=out/"unsupported.m4a"
    subprocess.run([get_ffmpeg_exe(),"-v","error","-y","-f","s16le","-ar","48000","-ac","1",
                    "-i","pipe:0","-c:a","alac",alac],input=pcm,check=True)
    test(out,"M4A",alac.read_bytes(),pcm,48000,1,bad=True)
    checks.append("ALAC in M4A rejected")
    if out.name=="usb":
        system=out.parent/"roundtrip/upgrade/Storage Card/System"
        hashes={name:sha((out/name).read_bytes()) for name in ("MgrUSB.exe","MaxAudio.dll")}
        for name,digest in hashes.items():
            assert sha((system/name).read_bytes())==digest
        (out.parent/"usb-verification.json").write_text(json.dumps(dict(
            passed=True,checks=checks,cases=len(checks),hashes=hashes,vorbis=vorbis,physical_tested=False,
            scope="CE MIPS with simulated OS, thread scheduling, messages and waveOut")))
