"""Run with Linux Python inside the extracted SnurkPlayer source directory."""
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    # Keep Zig's many small files on the native Linux filesystem under WSL.
    with tempfile.TemporaryDirectory(prefix="maxmade-") as tmp:
        work = Path(tmp)/"player"
        shutil.copytree(Path.cwd(), work)
        subprocess.run(["bash", "src/bundled/build-libs.sh"], cwd=work, check=True)
        for name in ("ffdecode.o", "libavcodec.a", "libavutil.a", "libm-ce.a", "libcompiler_rt.a"):
            shutil.copyfile(work/"build/out"/name, Path("build/out")/name)


if __name__ == "__main__":
    main()
