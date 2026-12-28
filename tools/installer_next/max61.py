"""Build and round-trip installer prereleases using stable MAX57."""
import json
import sys
from pathlib import Path

import pefile
import build_review_update as container
from build_fixture import build, ROOT, sha, write
from package_max16 import tree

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
    if version in ("7.0.6.MAX64","7.0.6.MAX65"):
        expected.add(SYS+"MicomManager.exe")
    if version == "7.0.6.MAX65":
        expected.update({SYS+"MgrUSB.exe", SYS+"MaxAudio.dll"})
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
    assert len(report.pop("members")) == len(after)
    report.update(baseline=baseline, changed_members=changed, retained_members=len(after)-len(changed),
                  physical_tested=False, pc_roundtrip=True)
    write(stage/"package-verification.json", report)
    print("Verified", version, report["lgu_sha256"])


if __name__ == "__main__":
    stage = Path(sys.argv[2])
    revision = sys.argv[3] if len(sys.argv)>3 else "61"
    assert revision in ("61","63","64","65")
    if sys.argv[1] == "build":
        build(stage, revision)
    elif sys.argv[1] == "package":
        package(stage, "7.0.6.MAX"+revision)
    else:
        raise ValueError("Expected build or package")
