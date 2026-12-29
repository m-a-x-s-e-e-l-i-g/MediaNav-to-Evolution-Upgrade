"""Run compiled MIPS against explicit CE fixtures, including a real MD input."""
import json
import struct
import sys
from pathlib import Path
from prepare import has_media

from build_issue56_repair import ROOT
from md_window import verify_messages
from test_issue95 import BootWorker, DBOOT, TEMP, APP
from verify_boot_recovery31 import rom_one
from verify_installer57 import (BOOT, CE, COMPLETE, ENGINE, NK, PENDING, RECOVERY,
                                SCAN, SLOTS, STAGE, UPDATER, VERSION, inputs, norm, sha)
from verify_installer57_native import Menu

REV = "MAX"+PENDING.split("MXV")[-1][:2]
KEEP = norm(rf"\Storage Card3\{REV}-keep-md.bin")
USED = norm(rf"\Storage Card3\{REV}-restart.used")


class Migration(BootWorker):
    posts = 0
    behavior = "exit"
    skip_answer = 7
    offers = 0

    def api(self, uc, addr, size, user):
        dll, ordinal = self.ordinals[(addr-0x7e000000)//8]
        if dll == "coredll.dll":
            if ordinal == 858 and self.reg(7) == 0x40134:
                prompt = self.text(self.reg(5))
                assert self.elapsed == (25000 if getattr(self,"power_result",None)==0 else 15000)
                assert "Skip replacing it?" in prompt
                assert "7.0.5 MD" in prompt and "NO: Pause" in prompt
                self.offers += 1
                if self.behavior == "changed during prompt":
                    self.files[norm(DBOOT)] = b"changed while waiting"
                return self.ret(self.skip_answer)
            if ordinal == 286:
                assert self.text(self.reg(4)) == self.text(self.reg(5)) == "dboot"
                return self.ret(0 if self.behavior == "absent" else 123)
            if ordinal == 292:
                assert self.reg(4) == 123
                pid = 1000+self.processes.index(DBOOT)
                self.write(self.reg(5), pid + int(self.behavior == "wrong owner"))
                return self.ret(888)
            if ordinal == 865:
                assert self.args(4) == [123, 0x10, 0, 0] and self.elapsed == 5000
                self.posts += 1
                if self.behavior == "exit":
                    self.processes.remove(DBOOT)
                return self.ret(int(self.behavior != "refused"))
        return super().api(uc, addr, size, user)


def verify(stage):
    rows, files, dirs = inputs(stage)
    rom = ROOT/"build/max31-dboot-intent-development-03"
    assert files[norm(NK)] == (rom/"NK.bin").read_bytes()
    for path, folder in [(ENGINE, "engine"), (RECOVERY, "menu")]:
        assert files[norm(path)] == (stage/folder/"fixture/MAX56Repair.exe").read_bytes()
    if REV != "MAXT1":
        system = stage/"roundtrip/upgrade/Storage Card"
        for key in (NK, ENGINE, RECOVERY, UPDATER, DBOOT, VERSION):
            # The live version in inputs() intentionally represents the prior installation.
            actual = (system/key.removeprefix("\\Storage Card\\").replace("\\","/")).read_bytes()
            assert actual == files[norm(STAGE+key)], key
        assert (system/"System/UpgradeManager.exe").read_bytes() == (stage/"UpgradeManager.exe").read_bytes()
    md = ROOT/"extracted/705md/upgrade/Storage Card/System"
    old = (md/"dboot.exe").read_bytes()
    assert sha(old).hex() == "a7cddff89aeed7970b332b2fb7f2c579e5fc68ce8c4d03875d7167cddb70546c"
    verify_messages(old)
    db = norm(DBOOT)
    target = files[db]
    files.pop(norm(CE))
    for app in (APP, r"\Storage Card\System\MaxVideo.exe"):
        files[norm(app)] = files[norm(STAGE+app)]
    files[norm(VERSION)] = (md/"Version_Info.txt").read_bytes()
    package = json.loads((stage/"engine/build.json").read_bytes())["package_id"].encode()
    files[norm(PENDING)] = package
    assert len(rows)-2 == 1920+has_media(REV[3:])

    def final_item(pass_number=0, binary=old, processes=(DBOOT,)):
        state = dict(files)
        if REV!="MAXT1" and int(REV[3:])>=63:
            # Run the MAX61 fallback tests after the single restart allowance.
            state[USED] = package
        state[db] = binary
        j = struct.pack("<5I", 0x59333031, 1, pass_number, len(rows)-2, 0) + sha(package)
        state[norm(SLOTS[1])] = j + sha(j)
        w = Migration(stage, state, dirs)
        w.processes.extend(processes)
        return w

    def completed(w, expected=target):
        assert w.run(timeout=300) == 0, w.messages
        assert w.files[db] == expected and not w.terminated
        assert w.files[norm(VERSION)] == ("7.0.6."+REV).encode()
        assert norm(COMPLETE) in w.files and norm(PENDING) not in w.files
        assert (KEEP in w.files) == (expected == old)
        if expected == old:
            assert ("delete",db) not in w.events and norm(TEMP) not in w.files
            assert all(w.files[norm(p)] == files[norm(p)] for p in (NK, ENGINE, RECOVERY, UPDATER))
            assert any(b"finished with 7.0.5 MD DBoot retained" in data
                       for path,data in w.files.items() if path.endswith(".log"))

    def paused(w, phase):
        assert w.run(timeout=120) == 1 and w.elapsed == 15000, w.messages
        assert f"Phase {phase}, error 32" in w.messages[-1] and "DBoot is busy" in w.messages[-1]
        assert w.launches == [(RECOVERY, f"-{REV}NoAuto")] and not w.terminated
        assert all(norm(p) in w.files for p in (BOOT, PENDING, SCAN, STAGE+DBOOT))
        assert w.files[db] == w.before[db] and ("delete",db) not in w.events
        assert w.files[norm(VERSION)] == b"7.0.5.MD" and norm(COMPLETE) not in w.files
        if phase == 2:
            assert w.files[norm(TEMP)] == target

    def resume(w, expected=target):
        assert rom_one(rom, flag=norm(BOOT) in w.files, intent=norm(CE) in w.files)[0] == [RECOVERY]
        menu = Menu(stage, w.files)
        assert menu.run() == 0 and menu.launches == [(ENGINE, f"-{REV}Resume")]
        h = Migration(stage, w.files, w.dirs)
        h.command = menu.launches[0][1]
        h.processes.remove("UpgradeManager.exe")
        completed(h, expected)
        assert h.launches == [(UPDATER, "")] and not h.posts and not h.offers
        print("PASS fresh boot resumes and verifies all targets", flush=True)

    w = final_item()
    completed(w)
    assert w.posts == 1 and w.elapsed == 5250 and not w.offers
    print("PASS MD exit followed by fresh process check and full verification", flush=True)
    for reason in ("absent", "wrong owner", "refused", "ignored", "unknown build", "bare", "duplicate"):
        processes = {"bare": ("dboot.exe",), "duplicate": (DBOOT, DBOOT)}.get(reason, (DBOOT,))
        w = final_item(binary=b"!" + old[1:] if reason=="unknown build" else old, processes=processes)
        w.behavior = reason
        paused(w, 2)
        assert w.posts == int(reason in ("refused", "ignored"))
        assert w.offers == int(reason != "unknown build") and KEEP not in w.files
        print("PASS retained phase 2", reason, flush=True)
    resume(w)
    w = final_item(1, target)
    w.read_locks = 100
    paused(w, 3)
    assert not w.posts and not w.offers
    resume(w)

    w = final_item()
    w.behavior = "ignored"
    w.skip_answer = 6
    completed(w, old)
    assert w.posts == w.offers == 1
    for r in rows:
        key = norm("\\"+r["path"].removeprefix("upgrade/").replace("/", "\\"))
        if key not in (db, norm(r"\firmware.hex")):
            assert sha(w.files[key]).hex() == r["after"]["sha256"], key
    menu = Menu(stage, w.files, [7])
    assert menu.run() == 0 and menu.launches == [(r"\Windows\explorer.exe","")]
    print("PASS explicit skip keeps only MD DBoot, other targets verified, desktop still works", flush=True)

    w = final_item()
    w.behavior = "refused"
    w.skip_answer = 6
    w.stop_at = lambda x: bool(x.events) and x.events[-1] == ("move", KEEP+".new", KEEP)
    w.run(timeout=120)
    assert KEEP in w.files and norm(PENDING) in w.files and norm(TEMP) in w.files
    resume(w, old)
    for damaged in (KEEP, db):
        state = dict(w.files)
        state[damaged] = b"!" + state[damaged][1:]
        h = Migration(stage, state, w.dirs)
        h.command = f"-{REV}Resume"
        h.processes.remove("UpgradeManager.exe")
        assert h.run(timeout=120) == 1 and norm(COMPLETE) not in h.files
        assert norm(PENDING) in h.files and h.files[norm(VERSION)] == b"7.0.5.MD"
    print("PASS interrupted skip rechecks package receipt and MD image", flush=True)

    w = final_item()
    w.behavior = "changed during prompt"
    w.skip_answer = 6
    assert w.run(timeout=120) == 1 and w.offers == 1 and KEEP not in w.files
    assert norm(PENDING) in w.files and norm(COMPLETE) not in w.files
    w = final_item()
    w.behavior = "ignored"
    w.skip_answer = 6
    w.fault = {"api":"move", "path":KEEP}
    assert w.run(timeout=120) == 1 and w.fired and KEEP not in w.files
    assert norm(PENDING) in w.files and norm(TEMP) in w.files and w.files[db] == old
    print("PASS changed image and failed receipt publication cannot commit", flush=True)
    for marker in (PENDING, STAGE+r"\filecopy_success.bin"):
        saved = {norm(marker):b"receipt", norm(BOOT):b""}
        m = Menu(stage, saved, [7, 6], f"-{REV}NoAuto")
        m.failed_launches = {r"\Windows\explorer.exe"}
        assert m.run() == 0 and m.files == saved
        assert m.launches == [(r"\Windows\explorer.exe", ""), (ENGINE, f"-{REV}Repair")]
    print("PASS desktop launch failure returns to pending menu without launching old DBoot")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    verify(Path(sys.argv[1]).resolve())
