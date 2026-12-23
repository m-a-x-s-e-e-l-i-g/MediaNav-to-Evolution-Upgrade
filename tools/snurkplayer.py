"""Fetch one tested SnurkPlayer release for MAXmade. Requires an authenticated gh."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile

REPO = "m-a-x-s-e-e-l-i-g/SnurkPlayer"
BINARY = "SnurkPlayer-wince-mips.zip"
SOURCE = "SnurkPlayer-source.zip"
LOCK = "snurkplayer.lock.json"
VERSION = re.compile(r"v\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?")
FILES = ("SnurkPlayer.exe", "player.json", "decoder-tests.json", "compatibility.json",
         "THIRD-PARTY.txt", "LICENSE", "FFmpeg-LICENSE", "musl-COPYRIGHT", "Zig-LICENSE")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def release(tag=None):
    if tag:
        require(VERSION.fullmatch(tag), "Invalid version tag")
    endpoint = "tags/" + tag if tag else "latest"
    try:
        raw = subprocess.check_output(["gh", "api", f"repos/{REPO}/releases/{endpoint}"])
    except subprocess.CalledProcessError as exc:
        which = tag or "latest stable release"
        raise ValueError(f"Cannot access {which} of {REPO}. Check release availability and gh access.") from exc
    data = json.loads(raw)
    version = data["tag_name"]
    require(not data["draft"] and VERSION.fullmatch(version), "Not a published player version")
    if tag:
        require(version == tag, "Unexpected release tag")
    else:
        require(not data["prerelease"] and "-" not in version, "Stable release required")
    assets = {item["name"]: item for item in data["assets"] if item["state"] == "uploaded"}
    for name in (BINARY, SOURCE):
        require(name in assets and re.fullmatch("sha256:[0-9a-f]{64}", assets[name].get("digest") or ""),
                "Missing asset or GitHub digest for " + name)
    return dict(repository=REPO, version=version, prerelease=data["prerelease"],
                assets={name: assets[name]["digest"][7:] for name in (BINARY, SOURCE)})


def verify(folder, record):
    require(record["repository"] == REPO and VERSION.fullmatch(record["version"]), "Unexpected source")
    for name in (BINARY, SOURCE):
        require(sha((folder / name).read_bytes()) == record["assets"][name], "Digest mismatch for " + name)
    with zipfile.ZipFile(folder / BINARY) as z:
        require(len(z.namelist()) == len(set(z.namelist())), "Duplicate entry")
        require(sum(i.file_size for i in z.infolist()) < 16 * 1024**2, "Unexpected player package size")
        manifest = json.loads(z.read("manifest.json"))
        require(manifest["version"] == record["version"] and manifest["target"] == "wince-mips"
                and manifest["launch_api"] == 1 and {"avi", "mp4"} <= set(manifest["extensions"]),
                "Incompatible player or USB launch API")
        require(manifest["source_sha256"] == record["assets"][SOURCE], "Wrong matching sources")
        payload = {name: z.read(name) for name in FILES}
    exe = payload["SnurkPlayer.exe"]
    digest = sha(exe)
    pe = struct.unpack_from("<I", exe, 60)[0]
    require(exe[:2] == b"MZ" and exe[pe:pe+6] == b"PE\0\0\x66\x01"
            and struct.unpack_from("<H", exe, pe+24+68)[0] == 9, "Expected CE MIPS executable")
    tests = json.loads(payload["decoder-tests.json"])
    compat = json.loads(payload["compatibility.json"])
    require(digest == manifest["player_sha256"] == json.loads(payload["player.json"])["sha"]
            == tests["sha"] == compat["player"] and compat["passed"] and compat["cases"] >= 20
            and tests["touch_exit"] and tests["truncated_rejected"], "No matching player tests")
    require(not {"repository", "assets", "prerelease"}.intersection(manifest), "Unexpected manifest keys")
    return {**record, **manifest}, payload


def prepare(out, tag=None, locked=None, cache=None):
    previous = json.loads(locked.read_bytes()) if locked else None
    if locked:
        require(isinstance(previous, dict) and {"version", "repository", "assets", "player_sha256"} <= previous.keys(),
                "Invalid SnurkPlayer lock")
    record = previous if locked else release(tag)
    require(not out.exists(), "Use a fresh destination")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp) / "player"
        folder.mkdir()
        if cache:
            require(previous, "Offline mode needs a lock")
            for name in (BINARY, SOURCE):
                shutil.copyfile(cache / name, folder / name)
        else:
            require(record["repository"] == REPO and VERSION.fullmatch(record["version"]), "Invalid lock")
            subprocess.run(["gh", "release", "download", record["version"], "--repo", REPO,
                            "--dir", str(folder), "--pattern", BINARY, "--pattern", SOURCE], check=True)
        pinned, files = verify(folder, record)
        require(not previous or previous == pinned, "Changed locked release")
        for name, data in files.items():
            (folder / name).write_bytes(data)
        (folder / LOCK).write_text(json.dumps(pinned, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        folder.rename(out)
    print(pinned["version"], pinned["player_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tag", help="Explicit test version, including prerelease")
    mode.add_argument("--locked", type=Path, help="Reproduce an existing build")
    parser.add_argument("--cache", type=Path, help="Offline archives for --locked")
    args = parser.parse_args()
    try:
        prepare(args.out, args.tag, args.locked, args.cache)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"SnurkPlayer: {exc}\n")
