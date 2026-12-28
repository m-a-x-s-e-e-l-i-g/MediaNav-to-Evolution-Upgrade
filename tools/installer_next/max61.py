"""Build and round-trip installer prereleases using stable MAX57."""
import json
import argparse
from pathlib import Path

import pefile
import build_review_update as container
from build_fixture import build, ROOT, sha, write
from package_max16 import tree
from prepare import release_revision, has_media
import stable_player

REV = "7.0.6.MAX61"
BASE = ROOT/"build/max57-stable-video-01"
SYS = "upgrade/Storage Card/System/"
TOOLS = ROOT/"tools/vendor/lgu-favremod"


def package(stage, version=REV):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    stage = stage.resolve()
    rows = json.loads((stage/"member-plan.json").read_bytes())["members"]
    before = {r["path"]:r["before"] for r in rows if r["before"] is not None}
    after = {r["path"]:r["after"] for r in rows}
    changed = sorted(k for k in after if before.get(k) != after[k])
    expected = {
        "upgrade/Storage Card/InstallResume.exe", "upgrade/Storage Card/Recovery.exe",
        SYS+"CmnDll.dll", SYS+"UpgradeManager.exe", SYS+"Version_Info.txt"}
    revision = release_revision(version.removeprefix("7.0.6.MAX"))
    if int(revision) >= 64:
        expected.add(SYS+"MicomManager.exe")
    if has_media(revision):
        media = stable_player.verify_bundle(stage, stage/"payload"/SYS)
        expected.update({SYS+"MgrUSB.exe", SYS+"MaxAudio.dll"})
        if before[SYS+"MaxVideo.exe"]["sha256"] != media["video_sha256"]:
            expected.add(SYS+"MaxVideo.exe")
        assert after.keys()-before.keys()=={SYS+"MaxAudio.dll"}
    assert len(before) == 1922 and set(changed)==expected
    for key in changed:
        path = stage/"payload"/key
        if key.endswith(".txt"):
            assert path.read_bytes() == version.encode("ascii")
        else:
            p = pefile.PE(str(path))
            assert p.FILE_HEADER.Machine == 0x166 and p.OPTIONAL_HEADER.Subsystem == 9 and p.verify_checksum(), key
    lgu = stage/"upgrade.lgu"
    writer, extractor = TOOLS/"dir2lgu.exe", TOOLS/"lgu2dir.exe"
    assert sha(writer.read_bytes()) == container.WRITER_HASH
    assert sha(extractor.read_bytes()) == container.EXTRACTOR_HASH
    assert not lgu.exists()
    tree(stage/"payload", after)
    baseline = sha((BASE/"upgrade.lgu").read_bytes())
    assert baseline == "f40cf03907fa748fc885599cb8c9547f0c025e89afce30ae3fc27f60781dc668"
    container.verify_package(BASE/"upgrade.lgu", before, "7.0.6.MAX57")
    container.run_pc_tool(writer, ["-p","m1",version,stage/"payload",lgu], stage/"dir2lgu.log")
    container.run_pc_tool(extractor, [lgu,stage/"roundtrip"], stage/"lgu2dir.log")
    tree(stage/"roundtrip", after)
    report = container.verify_package(lgu, after, version)
    if has_media(revision):
        report["media"] = stable_player.verify_media(stage, stage/"roundtrip"/SYS)
        assert report["media"] == media
    assert len(report.pop("members")) == len(after)
    report.update(baseline=baseline, changed_members=changed, retained_members=len(after)-len(changed),
                  physical_tested=False, pc_roundtrip=True)
    write(stage/"package-verification.json", report)
    print("Verified", version, report["lgu_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "package"))
    parser.add_argument("stage", type=Path)
    parser.add_argument("revision", type=release_revision)
    parser.add_argument("--player-lock", type=Path)
    parser.add_argument("--player-cache", type=Path)
    args = parser.parse_args()
    if args.action == "build":
        build(args.stage, args.revision, locked=args.player_lock, cache=args.player_cache)
    elif args.player_lock or args.player_cache:
        parser.error("Player selection is fixed at build time")
    else:
        package(args.stage, "7.0.6.MAX"+args.revision)
