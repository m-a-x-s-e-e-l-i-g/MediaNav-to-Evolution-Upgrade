"""Exercise the actual MIPS timeout, recovery handoff and resume without touch."""
import json
import struct
import sys
from pathlib import Path

from test_md import (APP, BOOT, CE, COMPLETE, DBOOT, ENGINE, KEEP, Menu, Migration,
                     PENDING, RECOVERY, REV, ROOT, SCAN, SLOTS, STAGE, TEMP,
                     UPDATER, USED, VERSION, inputs, norm, rom_one, sha)
from package_max16 import write


class Restart(Migration):
    power_calls = 0
    power_result = None
    damage = None

    def fast_hash(self, uc, addr, size, user):
        # Execute the real MIPS readback for the restart token, including read faults.
        if norm(self.text(self.reg(4))) != USED:
            super().fast_hash(uc,addr,size,user)

    def api(self, uc, addr, size, user):
        dll, ordinal = self.ordinals[(addr-0x7e000000)//8]
        if dll == "coredll.dll" and ordinal == 1582:
            assert self.text(self.reg(4)) == "reboot" and self.args(3)[1:] == [0,0]
            assert self.elapsed == 15000 and not self.power_calls
            assert not self.messages and not self.offers and not self.launches and not self.terminated
            assert self.files[USED] == self.files[norm(PENDING)]
            assert ("flush",USED) in self.events and KEEP not in self.files
            assert all(norm(k) in self.files for k in (BOOT, SCAN, STAGE+DBOOT))
            assert norm(CE) not in self.files and norm(COMPLETE) not in self.files
            handles = [h["path"] for h in self.handles.values() if h["kind"] == "file"]
            assert len(handles)==1 and handles[0].endswith(".log")
            assert ("flush",handles[0]) in self.events and b"one normal CE restart" in self.files[handles[0]]
            self.power_calls += 1
            if self.power_result is not None:
                return self.ret(self.power_result)
            uc.emu_stop()
            return
        if self.elapsed == 15000 and self.damage:
            self.damage(self)
            self.damage = None
        return super().api(uc,addr,size,user)


def reboot(w):
    w.stop_at = lambda _: False  # SetSystemPowerState ends this emulated session.
    w.run(timeout=600)
    assert w.power_calls == 1, (w.messages,w.events[-6:])
    assert w.files[norm(DBOOT)] == w.before[norm(DBOOT)]
    assert ("delete",norm(DBOOT)) not in w.events


def boot(stage,w):
    rom = ROOT/"build/max31-dboot-intent-development-03"
    assert rom_one(rom,flag=norm(BOOT) in w.files,intent=norm(CE) in w.files)[0] == [RECOVERY]
    m = Menu(stage,w.files)
    assert m.run() == 0 and not m.messages and m.launches == [(ENGINE,f"-{REV}Resume")]
    h = Restart(stage,w.files,w.dirs)
    h.command = m.launches[0][1]
    h.processes.remove("UpgradeManager.exe")
    return h


def resume(stage,w):
    h = boot(stage,w)
    assert h.run(timeout=600)==0, h.messages
    assert not h.messages and not h.offers and not h.power_calls and not h.terminated
    assert h.launches == [(UPDATER,"")] and h.files[norm(VERSION)] == ("7.0.6."+REV).encode()
    assert norm(COMPLETE) in h.files and norm(PENDING) not in h.files and KEEP not in h.files
    assert h.files[norm(DBOOT)] == w.files[norm(STAGE+DBOOT)]
    return h


def verify(stage):
    assert __debug__ and REV in ("MAX63","MAX64","MAX65")
    rows, files, dirs = inputs(stage)
    files.pop(norm(CE))
    for app in (APP, r"\Storage Card\System\MaxVideo.exe"):
        files[norm(app)] = files[norm(STAGE+app)]
    package = json.loads((stage/"engine/build.json").read_bytes())["package_id"].encode()
    files[norm(PENDING)] = package
    md = ROOT/"extracted/705md/upgrade/Storage Card/System"
    files[norm(VERSION)] = b"7.0.5.MD"
    old = (md/"dboot.exe").read_bytes()
    checks = []

    def passed(label):
        checks.append(label)
        print("PASS",label,flush=True)

    def locked(verification=False,block=0):
        state = dict(files)
        j = struct.pack("<5I",0x59333031,1,int(verification),len(rows)-2,block)+sha(package)
        state[norm(SLOTS[1])] = j+sha(j)
        if not verification:
            state[norm(DBOOT)] = old
        w = Restart(stage,state,dirs)
        if verification:
            w.read_locks = 100
            w.command = f"-{REV}Resume"
            w.processes.remove("UpgradeManager.exe")
        else:
            w.processes.append(DBOOT)
            w.behavior = "ignored"
        return w

    def paused(w,calls=0):
        assert w.run(timeout=120)==1 and w.power_calls==calls, w.messages
        assert w.launches == [(RECOVERY,f"-{REV}NoAuto")] and not w.terminated
        assert norm(PENDING) in w.files and norm(COMPLETE) not in w.files
        assert w.files[norm(DBOOT)] == old and ("delete",norm(DBOOT)) not in w.events

    w = locked()
    reboot(w)
    assert w.posts == 1 and w.files[norm(TEMP)] == files[norm(STAGE+DBOOT)]
    h = boot(stage,w)
    h.processes.append(DBOOT)
    h.behavior = "ignored"
    paused(h)
    assert h.offers == 1
    passed("A second timeout after boot cannot trigger another reboot or silently skip")
    h = locked(True)
    reboot(h)
    resume(stage,h)
    passed("Phase 3 sharing violation without parent, ROM recovery and verification without input")
    h = locked(True,1)
    reboot(h)
    assert struct.unpack_from("<5I",h.files[norm(SLOTS[0])]) == (0x59333031,2,1,len(rows)-2,0)
    resume(stage,h)
    passed("Read lock on second DBoot block resets verification to the first block")
    for result in (5,0):
        h = locked()
        h.power_result = result
        paused(h,1)
        assert h.offers == 1 and h.files[USED]==package
        passed(f"Power API returned {result} without reset, attempt consumed")
    h = locked()
    h.files[USED] = b"torn"
    paused(h)
    assert h.offers == 1
    passed("Torn restart token prevents a loop")
    for key in (CE, BOOT, PENDING, STAGE+DBOOT, TEMP, STAGE+r"\filecopy_success.bin", "latest journal", RECOVERY):
        h = locked()
        def damage(worker):
            if key in (BOOT, STAGE+r"\filecopy_success.bin"):
                del worker.files[norm(key)]
            elif key == "latest journal":
                slot = max(map(norm,SLOTS),key=lambda p: struct.unpack_from("<I",worker.files[p],4)[0])
                worker.files[slot] = b"broken"
            else:
                worker.files[norm(key)] = b"broken"
        h.damage = damage
        paused(h)
        assert not h.offers and h.damage is None
        passed("No reboot with missing or changed "+key)
    h = locked()
    h.damage = lambda worker: setattr(worker,"busy",1)
    paused(h)
    assert not h.offers
    passed("Updater became busy during the wait")
    for api in ("open","write","flush","close","read"):
        h = locked()
        h.fault = {"api":api,"path":USED}
        paused(h)
        assert h.fired and not h.offers
        passed("No reboot on restart token "+api+" failure")
    w = locked()
    w.processes.remove(DBOOT)
    w.delete_locks = 100
    reboot(w)
    resume(stage,w)
    passed("Phase 2 delete sharing violation, reboot and full verification without input")
    worker = (stage/"roundtrip/upgrade/Storage Card/InstallResume.exe").read_bytes()
    assert worker == files[norm(ENGINE)]
    write(stage/"restart-verification.json",dict(passed=True,cases=len(checks),checks=checks,
          worker_sha256=sha(worker).hex(),physical_tested=False,
          scope="MIPS with simulated CE power transition, storage, clock and accelerated bulk hashes"))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    verify(Path(sys.argv[1]).resolve())
