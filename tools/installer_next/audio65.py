"""Build a private CE MIPS audio backend for the MAX57/64 USB manager."""
import hashlib
import inspect
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pefile
HERE = Path(__file__).resolve().parent
ROOT = (HERE/"../../../../build/m55a3").resolve()
PLAYER = Path(os.environ.get("SNURKPLAYER", ROOT.parents[1]/"sources/SnurkPlayer")).resolve()
def sha(data):
    return hashlib.sha256(data).hexdigest()

PIN = "4e9baf8d2bf99c19a0d4adfae58d272718be62408b50ceeeb4aef8f653421cb9"
EXPORTS = ("scan", "playlist", "loadTrack", "readTags")


def checked(buf):
    p = pefile.PE(data=bytes(buf))
    struct.pack_into("<I", buf, p.OPTIONAL_HEADER.get_field_absolute_offset("CheckSum"), p.generate_checksum())
    return bytes(buf)


def manager(raw):
    from debug_image import Image
    i = Image(raw, PIN, writable=True)
    # The MAX57 diagnostics wrapper runs a relocated clone of ScanFolder.
    hooks = [
        ((0x13ab0, 0x9b21c), "move a2,s3", True),
        ((0x16340,), "", False),
        ((0x123b4,), "la t8,0x35138\nlw t8,0(t8)\nnop\nsw t8,16(sp)\nla a2,0x11f78\nla a3,0x40600", True),
        ((0x192f0,), "la a3,0x18f84", True),
    ]
    for ordinal, (sites, setup, call) in enumerate(hooks, 1):
        slot = i.add_import("MaxAudio.dll", ordinal)
        stub = i.routine(f"{setup}\nla t8,{hex(slot)}\nlw t9,0(t8)\nnop\njr t9\nnop", capacity=128)
        for site in sites:
            i.hook(site, stub, call)
    data, info = i.finish()
    p = pefile.PE(data=data)
    b = bytearray(data)
    for section, name in zip(p.sections[-2:], (b".mxaudio", b".mxaiat\0")):
        struct.pack_into("8s", b, section.get_file_offset(), name)
    assert [s.ordinal for s in p.DIRECTORY_ENTRY_IMPORT[-1].imports] == [1,2,3,4]
    data = checked(b)
    info["output_sha256"] = sha(data)
    return data, info


def backend(out, vorbis=False):
    out.mkdir(exist_ok=True)
    sys.path.insert(0, str(PLAYER/"src"))
    import build_player as sp
    src = PLAYER/"build/out"
    zig = Path(os.environ.get("ZIG",ROOT/"tools/vendor/zig-windows-x86_64-0.13.0/zig.exe"))
    assert subprocess.check_output([zig, "version"]).strip() == b"0.13.0"
    flags = inspect.getsource(sp.link).split("flags='")[1].split("'")[0].split()
    script = inspect.getsource(sp.player).split("link('player','")[1].split("'")[0].replace("\\n","\n")
    script += " /DISCARD/ : { *(.MIPS.*) *(.reginfo) *(.pdr) *(.comment) *(.note*) *(.eh_frame*) *(.got*) } }"
    (out/"audio.ld").write_text(script)
    objects = "ce.o ffdecode.o audio_tables.o decoders.o".split()
    libs = "libavcodec.a libavutil.a libm-ce.a libcompiler_rt.a".split()
    for f in objects + libs:
        shutil.copyfile(src/f, out/f)
    if vorbis:
        from vorbis_build import compile_vorbis
        objects.extend(compile_vorbis(out, zig, flags))
        flags.append("-DMAX_VORBIS")
    wraps = inspect.getsource(sp.link).split("wraps='")[1].split("'")[0].split()
    subprocess.run([zig, "cc", *flags, "-c", HERE/"usb65.c", "-o", "audio.o"], cwd=out, check=True)
    prefix = ["wsl","-d","Ubuntu","--"] if os.name=="nt" else []
    subprocess.run([*prefix,"mipsel-linux-gnu-ld","--emit-relocs","-T","audio.ld",
                    "-o","audio.elf","audio.o","--gc-sections", *["-u"+s for s in EXPORTS],
                    *objects,*["--wrap="+s for s in wraps],"--start-group",*libs,"--end-group"], cwd=out, check=True)
    groups = json.loads((src/"player.json").read_bytes())["groups"]
    groups = [["coredll.dll",0,groups[0][2][:23]],
              ["coredll.dll",29,groups[-1][2][:16]+[492,497,865,12]]]
    data, info = sp.linked_to_pe((out/"audio.elf").read_bytes(), groups, True)
    p = pefile.PE(data=data)
    section = next(s for s in p.sections if s.Name.startswith(b".idata"))
    pos = section.PointerToRawData + section.SizeOfRawData - 80
    assert data[pos:pos+80] == bytes(80)
    va = section.VirtualAddress + pos - section.PointerToRawData
    b = bytearray(data)
    struct.pack_into("<H",b,p.FILE_HEADER.get_field_absolute_offset("Characteristics"),0x2102)
    struct.pack_into("<II",b,p.OPTIONAL_HEADER.DATA_DIRECTORY[0].get_file_offset(),va,80)
    struct.pack_into("<IIHHIIIIIII4I13s",b,pos,0,0,0,0,va+56,1,4,0,va+40,0,0,
                     *[info["symbols"][s]-sp.BASE_ADDRESS for s in EXPORTS],b"MaxAudio.dll")
    data = checked(b)
    assert len(pefile.PE(data=data).DIRECTORY_ENTRY_EXPORT.symbols) == 4
    (out/"MaxAudio.dll").write_bytes(data)
    (out/"player.json").write_text(json.dumps(dict(sha=sha(data), groups=groups, **info)))
    return data


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(exist_ok=True)
    if "--dll-only" not in sys.argv:
        raw = (ROOT/"build/max57-stable-video-01/roundtrip/upgrade/Storage Card/System/MgrUSB.exe").read_bytes()
        (out/"MgrUSB.exe").write_bytes(manager(raw)[0])
    print("MaxAudio.dll", sha(backend(out, vorbis="--vorbis" in sys.argv)))
