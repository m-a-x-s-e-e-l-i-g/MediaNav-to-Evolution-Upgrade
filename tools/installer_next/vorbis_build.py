"""Cross-compile the pinned Xiph sources for the native USB adapter only."""
import hashlib
from pathlib import Path
import subprocess
import tarfile

HERE = Path(__file__).resolve().parent
SOURCES = {
    "libogg_1.3.6.orig.tar.xz": "5c8253428e181840cd20d41f3ca16557a9cc04bad4a3d04cce84808677fa1061",
    "libvorbisidec_1.2.1+git20180316.orig.tar.gz": "491b88661544f55b17154407420b5d78d2ac35d12786ee030d0925eb6aec03da",
}


def archives():
    for name, digest in SOURCES.items():
        path = HERE/"vorbis"/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected Xiph archive {name}")
        yield path


def compile_vorbis(out, zig, flags):
    work = out/"vorbis"
    work.mkdir(exist_ok=True)
    for path in archives():
        with tarfile.open(path) as archive:
            for item in archive:
                if item.isfile() and item.name.endswith((".h", ".c", "/COPYING")):
                    archive.extract(item, work, filter="data")
    ogg = work/"libogg-1.3.6"
    tremor = work/"libvorbisidec-1.2.1+git20180316"
    (ogg/"include/ogg/config_types.h").write_text("""#include <stdint.h>
typedef int16_t ogg_int16_t;
typedef uint16_t ogg_uint16_t;
typedef int32_t ogg_int32_t;
typedef uint32_t ogg_uint32_t;
typedef int64_t ogg_int64_t;
typedef uint64_t ogg_uint64_t;
""")
    (out/"Xiph-LICENSES.txt").write_bytes(b"Tremor\n"+(tremor/"COPYING").read_bytes()+
                                        b"\nlibogg\n"+(ogg/"COPYING").read_bytes())
    # Musl supplies declarations only. Use the same O32 calling convention and
    # software arithmetic as the player, with CE services supplied at link time.
    opts = ["mipsel-linux-musl" if s=="mipsel-freestanding" else s
            for s in flags if s not in ("-Werror","-fshort-wchar")]
    opts += ["-fwrapv", "-fno-strict-aliasing", "-fno-sanitize=all", "-fdata-sections",
             "-DHAVE_ALLOCA_H", "-include", "endian.h", "-I", ogg/"include", "-I", tremor]
    names = "mdct block window synthesis info floor1 floor0 vorbisfile res012 mapping0 registry codebook sharedbook"
    units = [ogg/"src/bitwise.c", ogg/"src/framing.c", *(tremor/(n+".c") for n in names.split())]
    objects = []
    with (out/"vorbis-build.log").open("w") as log:
        for unit in [*units, HERE/"vorbis66.c"]:
            obj = "vorbis_"+unit.stem+".o"
            args = ["-Werror"] if unit.parent==HERE else []
            proc = subprocess.run([zig,"cc",*opts,*args,"-c",unit,"-o",obj],cwd=out,stderr=log)
            if proc.returncode:
                raise RuntimeError(f"Cannot compile {unit.name}, see {log.name}")
            objects.append(obj)
    return objects
