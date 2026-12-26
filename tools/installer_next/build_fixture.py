"""Build only MIPS test fixtures. No LGU is created."""
import json
import shutil
import sys
from pathlib import Path

from prepare import prepare
from build_issue56_repair import ROOT
from package_max16 import write
from debug_image import sha


def build(stage):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    stage = stage.resolve()
    base = ROOT/"build/max57-stable-video-01"
    assert stage.parent == base.parent
    assert sha((base/"upgrade.lgu").read_bytes()) == "f40cf03907fa748fc885599cb8c9547f0c025e89afce30ae3fc27f60781dc668"
    stage.mkdir()
    source = stage/"src"
    prepare(source, "T1")
    sys.path.insert(0, str(source))
    from build_max57 import compile_c, engine, patch_updater
    rows = json.loads((base/"member-plan.json").read_bytes())["members"]
    payload = stage/"payload"
    shutil.copytree(base/"roundtrip", payload)
    card = payload/"upgrade/Storage Card"
    for r in rows:
        assert sha((payload/r["path"]).read_bytes()) == r["after"]["sha256"]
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
    (card/"System/Version_Info.txt").write_bytes(b"7.0.6.MAXT1")

    def record(row):
        data = (payload/row["path"]).read_bytes()
        row["after"] = dict(bytes=len(data), sha256=sha(data))

    worker = next(r for r in rows if r["path"] == "upgrade/Storage Card/InstallResume.exe")
    manifest = [r for r in rows if r is not worker]
    for row in manifest:
        record(row)
    manifest.sort(key=lambda r:r["path"] == "upgrade/Storage Card/System/dboot.exe")
    assert len(manifest) == 1921 and manifest[-1]["path"].endswith("/dboot.exe")
    raw, _ = engine(stage, manifest)
    (card/"InstallResume.exe").write_bytes(raw)
    record(worker)
    write(stage/"member-plan.json", dict(members=rows))
    print("Built MAXT1 test fixtures", stage)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
