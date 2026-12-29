"""Compile the installer and its test fixtures from stable MAX57. No LGU is created."""
import json
import shutil
import struct
import sys
from pathlib import Path

import pefile
from prepare import prepare, has_media
import stable_player
from build_issue56_repair import ROOT
from package_max16 import write
from debug_image import sha


def build(stage, revision="T1", *, locked=None, cache=None):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    stage = stage.resolve()
    base = ROOT/"build/max57-stable-video-01"
    assert stage.parent == base.parent
    assert sha((base/"upgrade.lgu").read_bytes()) == "f40cf03907fa748fc885599cb8c9547f0c025e89afce30ae3fc27f60781dc668"
    stage.mkdir()
    source = stage/"src"
    prepare(source, revision)
    if has_media(revision):
        zig = ROOT/"tools/vendor/zig-windows-x86_64-0.13.0/zig.exe"
        stable_player.build_media(stage, zig, locked, cache, vorbis=revision=="T1" or int(revision)>=66)
    elif locked or cache:
        raise ValueError("Legacy installer reproductions use the original MAX57 player")
    sys.path.insert(0, str(source))
    from build_max57 import compile_c, engine, patch_updater
    rows = json.loads((base/"member-plan.json").read_bytes())["members"]
    payload = stage/"payload"
    shutil.copytree(base/"roundtrip", payload)
    card = payload/"upgrade/Storage Card"
    for r in rows:
        assert sha((payload/r["path"]).read_bytes()) == r["after"]["sha256"]
        r["before"] = r["after"]
    if revision != "T1" and int(revision) >= 64:
        if revision == "67":
            from micom67 import build as build_manager
        else:
            from audio64 import build as build_manager
        path = card/"System/MicomManager.exe"
        original = ROOT/"extracted/705md/upgrade/Storage Card/System/MicomManager.exe"
        image, recipe = build_manager(original.read_bytes(),path.read_bytes())
        path.write_bytes(image)
        write(stage/("micom67.json" if revision=="67" else "audio64.json"),recipe)
    if has_media(revision):
        from audio65 import manager
        path = card/"System/MgrUSB.exe"
        image, recipe = manager(path.read_bytes())
        path.write_bytes(image)
        write(stage/"audio65.json",recipe)
        (stage/"usb/MgrUSB.exe").write_bytes(image)
        stable_player.install(stage, card/"System")
        rows.append(dict(path="upgrade/Storage Card/System/MaxAudio.dll",before=None))
    version = "7.0.6.MAX" + revision
    if revision != "T1":
        dll = card/"System/CmnDll.dll"
        header = "MAXmade 7.0.6.MAX57 diagnostics".encode("utf-16le")
        buf = bytearray(dll.read_bytes())
        assert buf.count(header) == 1
        buf = buf.replace(header, f"MAXmade {version} diagnostics".encode("utf-16le"))
        pe = pefile.PE(data=bytes(buf))
        struct.pack_into("<I", buf, pe.OPTIONAL_HEADER.get_field_absolute_offset("CheckSum"), pe.generate_checksum())
        dll.write_bytes(buf)
    menu, _ = compile_c(stage/"menu", "Recovery.exe", source/"recovery57.c",
                        [("COREDLL.dll", 0, [858,493,553,166,165,516,555,556,1231])])
    (card/"Recovery.exe").write_bytes(menu)
    prior = json.loads((ROOT/"build/max30-quieter-logging-development-03/UpgradeManager.exe.json").read_bytes())
    original = ROOT/"build/max32-iphone-release-01/payload/upgrade/Storage Card/System/UpgradeManager.exe"
    updater, recipe = patch_updater(original.read_bytes(), prior)
    for key in ("helper_rows", "routines"):
        recipe[key] = prior[key]+recipe[key]
    for key in ("boot_recovery", "recovery"):
        recipe[key] = prior[key]
    (stage/"UpgradeManager.exe").write_bytes(updater)
    write(stage/"UpgradeManager.exe.json", recipe)
    (card/"System/UpgradeManager.exe").write_bytes(updater)
    (card/"System/Version_Info.txt").write_bytes(version.encode("ascii"))

    def record(row):
        data = (payload/row["path"]).read_bytes()
        row["after"] = dict(bytes=len(data), sha256=sha(data))

    worker = next(r for r in rows if r["path"] == "upgrade/Storage Card/InstallResume.exe")
    manifest = [r for r in rows if r is not worker]
    for row in manifest:
        record(row)
    manifest.sort(key=lambda r:r["path"] == "upgrade/Storage Card/System/dboot.exe")
    assert len(manifest) == 1921+has_media(revision) and manifest[-1]["path"].endswith("/dboot.exe")
    raw, _ = engine(stage, manifest)
    (card/"InstallResume.exe").write_bytes(raw)
    record(worker)
    write(stage/"member-plan.json", dict(members=rows))
    print("Built", version, stage)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--player-lock", type=Path)
    parser.add_argument("--player-cache", type=Path)
    args = parser.parse_args()
    build(args.stage, locked=args.player_lock, cache=args.player_cache)
