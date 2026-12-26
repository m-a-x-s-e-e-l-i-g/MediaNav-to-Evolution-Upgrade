"""Run compiled MIPS against explicit CE fixtures, including a real MD input."""
import json
import struct
import sys
from pathlib import Path

from build_issue56_repair import ROOT
from md_window import verify_messages
from test_issue95 import BootWorker, DBOOT, TEMP, APP
from verify_boot_recovery31 import rom_one
from verify_installer57 import (BOOT, CE, COMPLETE, ENGINE, NK, PENDING, RECOVERY,
                                SCAN, SLOTS, STAGE, UPDATER, VERSION, inputs, norm, sha)
from verify_installer57_native import Menu


class Migration(BootWorker):
    posts = 0
    behavior = "exit"

    def api(self, uc, addr, size, user):
        dll, ordinal = self.ordinals[(addr-0x7e000000)//8]
        if dll == "coredll.dll":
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
    assert len(rows)-2 == 1920

    def final_item(pass_number=0, binary=old, processes=(DBOOT,)):
        state = dict(files)
        state[db] = binary
        j = struct.pack("<5I", 0x59333031, 1, pass_number, 1920, 0) + sha(package)
        state[norm(SLOTS[1])] = j + sha(j)
        w = Migration(stage, state, dirs)
        w.processes.extend(processes)
        return w

    def completed(w):
        assert w.run(timeout=300) == 0, w.messages
        assert w.files[db] == target and not w.terminated
        assert w.files[norm(VERSION)] == b"7.0.6.MAXT1"
        assert norm(COMPLETE) in w.files and norm(PENDING) not in w.files

    def paused(w, phase):
        assert w.run(timeout=120) == 1 and w.elapsed == 15000, w.messages
        assert f"Phase {phase}, error 32" in w.messages[-1] and "DBoot is busy" in w.messages[-1]
        assert w.launches == [(RECOVERY, "-MAXT1NoAuto")] and not w.terminated
        assert all(norm(p) in w.files for p in (BOOT, PENDING, SCAN, STAGE+DBOOT))
        assert w.files[db] == w.before[db] and ("delete",db) not in w.events
        assert w.files[norm(VERSION)] == b"7.0.5.MD" and norm(COMPLETE) not in w.files
        if phase == 2:
            assert w.files[norm(TEMP)] == target

    def resume(w):
        assert rom_one(rom, flag=norm(BOOT) in w.files, intent=norm(CE) in w.files)[0] == [RECOVERY]
        menu = Menu(stage, w.files)
        assert menu.run() == 0 and menu.launches == [(ENGINE, "-MAXT1Resume")]
        h = Migration(stage, w.files, w.dirs)
        h.command = menu.launches[0][1]
        h.processes.remove("UpgradeManager.exe")
        completed(h)
        assert h.launches == [(UPDATER, "")] and not h.posts
        print("PASS fresh boot resumes and verifies all targets", flush=True)

    w = final_item()
    completed(w)
    assert w.posts == 1 and w.elapsed == 5250
    print("PASS MD exit followed by fresh process check and full verification", flush=True)
    for reason in ("absent", "wrong owner", "refused", "ignored", "unknown build", "bare", "duplicate"):
        processes = {"bare": ("dboot.exe",), "duplicate": (DBOOT, DBOOT)}.get(reason, (DBOOT,))
        w = final_item(binary=b"!" + old[1:] if reason=="unknown build" else old, processes=processes)
        w.behavior = reason
        paused(w, 2)
        assert w.posts == int(reason in ("refused", "ignored"))
        print("PASS retained phase 2", reason, flush=True)
    resume(w)
    w = final_item(1, target)
    w.read_locks = 100
    paused(w, 3)
    assert not w.posts
    resume(w)
    for marker in (PENDING, STAGE+r"\filecopy_success.bin"):
        saved = {norm(marker):b"receipt", norm(BOOT):b""}
        m = Menu(stage, saved, [7, 6], "-MAXT1NoAuto")
        m.failed_launches = {r"\Windows\explorer.exe"}
        assert m.run() == 0 and m.files == saved
        assert m.launches == [(r"\Windows\explorer.exe", ""), (ENGINE, "-MAXT1Repair")]
    print("PASS desktop launch failure returns to pending menu without launching old DBoot")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    verify(Path(sys.argv[1]).resolve())
