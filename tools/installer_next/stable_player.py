"""Resolve a single SnurkPlayer release for the two native media binaries."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import snurkplayer as player
from snurkplayer import require, sha


def selection(bundle):
    lock = json.loads((bundle/player.LOCK).read_bytes())
    require(lock["prerelease"] is False and "-" not in lock["version"],
            "MAXmade requires a stable SnurkPlayer release")
    require({"avi", "mp4", "mkv"} <= set(lock["extensions"]),
            "Player no longer supports all native video extensions")
    return lock


def rebuild(bundle, zig):
    """Compile the selected source archive without using a developer checkout."""
    src = bundle/"source"
    src.mkdir()
    with zipfile.ZipFile(bundle/player.SOURCE) as archive:
        # Never accept prebuilt decoder objects from the archive.
        for item in archive.infolist():
            if item.filename.startswith(("src/", "tests/", "build/")) and not item.filename.startswith("build/out/"):
                archive.extract(item, src)
    (src/"build/out").mkdir(parents=True)
    linux = ["wsl", "-d", "Ubuntu", "--"] if os.name == "nt" else []
    with (HERE/"build_libraries.py").open("rb") as script, (bundle/"decoder-build.log").open("wb") as log:
        print("Building SnurkPlayer decoders. Log:", log.name, flush=True)
        subprocess.run([*linux, "python3", "-B", "-"], cwd=src, stdin=script,
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    env = dict(os.environ, ZIG=str(zig), SNURKPLAYER=str(src))
    subprocess.run([sys.executable, "-B", "src/build_player.py"], cwd=src, env=env, check=True)
    require((src/"build/out/SnurkPlayer.exe").read_bytes() == (bundle/"SnurkPlayer.exe").read_bytes(),
            "SnurkPlayer rebuilt from source differs from the verified release")
    return env


def build_media(stage, zig, locked=None, cache=None, *, vorbis=False):
    """Resolve exactly once, then use an isolated process for the release's Python modules."""
    bundle = stage/"snurkplayer"
    require(not cache or locked, "Offline mode needs a SnurkPlayer lock")
    player.prepare(bundle, locked=locked, cache=cache)
    lock = selection(bundle)
    env = rebuild(bundle, zig)
    usb = stage/"usb"
    usb.mkdir()
    args = [sys.executable, "-B", HERE/"audio65.py", usb, "--dll-only"]
    if vorbis:
        args.append("--vorbis")
    subprocess.run(args, env=env, check=True)
    audio = usb/"MaxAudio.dll"
    require(sha(audio.read_bytes()) == json.loads((usb/"player.json").read_bytes())["sha"],
            "Audio adapter hash mismatch")
    record = dict(version=lock["version"], commit=lock["commit"], source_sha256=lock["source_sha256"],
                  video_sha256=lock["player_sha256"], audio_sha256=sha(audio.read_bytes()))
    if vorbis:
        if __package__:
            from .vorbis_build import SOURCES
        else:
            from vorbis_build import SOURCES
        record["vorbis_sources"] = SOURCES
        record["vorbis_licenses_sha256"] = sha((usb/"Xiph-LICENSES.txt").read_bytes())
    (stage/"media-build.json").write_text(json.dumps(record, indent=2)+"\n", encoding="utf-8")


def install(stage, system):
    shutil.copyfile(stage/"snurkplayer/SnurkPlayer.exe", system/"MaxVideo.exe")
    shutil.copyfile(stage/"usb/MaxAudio.dll", system/"MaxAudio.dll")
    verify_media(stage, system)


def verify_media(stage, system):
    bundle = stage/"snurkplayer"
    lock = selection(bundle)
    record = json.loads((stage/"media-build.json").read_bytes())
    require(record["version"] == lock["version"] and record["commit"] == lock["commit"]
            and record["source_sha256"] == lock["source_sha256"], "Changed SnurkPlayer selection")
    require(sha((system/"MaxVideo.exe").read_bytes()) == record["video_sha256"] == lock["player_sha256"],
            "Packaged MaxVideo.exe does not match the selected release")
    require(sha((system/"MaxAudio.dll").read_bytes()) == record["audio_sha256"],
            "Packaged MaxAudio.dll does not match the selected build")
    return record


def verify_bundle(stage, system):
    """Check both original archives, including the license files used by delivery."""
    record = verify_media(stage, system)
    bundle = stage/"snurkplayer"
    lock = selection(bundle)
    pinned, files = player.verify(bundle, {key: lock[key] for key in
                                          ("repository", "version", "prerelease", "assets")})
    require(pinned == lock, "Changed release manifest")
    for name, data in files.items():
        require((bundle/name).read_bytes() == data, "Changed release file " + name)
    return record


def copy_notices(bundle, folder):
    lock = selection(bundle)
    for name in ("LICENSE", "musl-COPYRIGHT", "Zig-LICENSE", "FFmpeg-LICENSE", "THIRD-PARTY.txt", player.LOCK):
        shutil.copyfile(bundle/name, folder/name)
    url = f'https://github.com/{player.REPO}/releases/download/{lock["version"]}/{player.SOURCE}'
    notice = f'SnurkPlayer {lock["version"]} (GPL-3.0)\n{url}\nSHA-256 {lock["source_sha256"]}\n'
    (folder/"SnurkPlayer-source.txt").write_text(notice, encoding="utf-8", newline="\n")
    shutil.copyfile(bundle/player.SOURCE, folder.parent/player.SOURCE)
