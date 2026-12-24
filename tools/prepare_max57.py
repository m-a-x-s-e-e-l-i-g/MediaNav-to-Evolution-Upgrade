"""Stage the MAX57 build overlay in an existing MAXmade development workspace."""
from pathlib import Path
import argparse
import shutil

HERE = Path(__file__).resolve().parent


def stage(workspace):
    root = workspace.resolve(strict=True)
    for dependency in ("build/max56-video-01/upgrade.lgu", "tools/build_issue56_repair.py",
                       "build/max51-avrcp-01/payload/upgrade/Storage Card/System/AppMain.exe"):
        if not (root / dependency).is_file():
            raise FileNotFoundError(root / dependency)
    destination = root / "build/max57-stable-build-sources"
    shutil.copytree(HERE / "max57", destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copyfile(HERE / "snurkplayer.py", destination / "snurkplayer.py")
    print(destination / "rebuild.ps1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    stage(parser.parse_args().workspace)
