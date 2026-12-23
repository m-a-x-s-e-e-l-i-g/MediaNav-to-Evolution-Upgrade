"""Exercise the packaged worker with time, sharing and process changes on CE API boundaries."""
import json
import struct
import sys
from pathlib import Path

from verify_issue56_repair import Fixture
import verify_installer49 as baseline
from verify_installer54 import (Worker, inputs, norm, sha, STAGE, ENGINE, VERSION,
                                PENDING, COMPLETE, RECOVERY, SLOTS, SCAN)

DBOOT = r'\Storage Card\System\dboot.exe'
TEMP = DBOOT + '.max54-new'
APP = r'\Storage Card\System\AppMain.exe'


class BootWorker(Worker):
    elapsed = 0
    release_at = None
    delete_locks = 0
    read_locks = 0
    fail_scan = False

    def api(self, uc, addr, size, user):
        dll, o = self.ordinals[(addr-0x7e000000)//8]
        if dll == 'toolhelp.dll' and o == 2 and self.fail_scan and self.elapsed:
            self.error = 5
            return self.ret(0xffffffff)
        if dll == 'coredll.dll':
            if o == 535:
                return self.ret(0xffffff00 + self.elapsed)
            if o == 496:
                assert 0 < self.reg(4) <= 250
                self.elapsed += self.reg(4)
                self.events.append(('sleep', self.elapsed))
                if self.elapsed == self.release_at:
                    self.processes.remove('DBOOT.EXE')
                return self.ret(0)
            if o == 165 and norm(self.text(self.reg(4))) == norm(DBOOT):
                assert not any(p.lower().endswith('dboot.exe') for p in self.processes)
                if self.delete_locks:
                    self.delete_locks -= 1
                    self.error = 32
                    return self.ret(0)
            if o == 168 and self.read_locks and norm(self.text(self.reg(4))) == norm(DBOOT):
                self.read_locks -= 1
                self.error = 32
                return self.ret(0xffffffff)
        return super().api(uc, addr, size, user)


def verify(stage):
    checks = []
    def passed(label):
        print('PASS', label, flush=True)
        checks.append(label)

    rows, files, dirs = inputs(stage)
    worker = (stage/'roundtrip/upgrade/Storage Card/InstallResume.exe').read_bytes()
    assert worker == (stage/'engine/fixture/MAX56Repair.exe').read_bytes() == files[norm(ENGINE)]
    package = json.loads((stage/'engine/build.json').read_bytes())['package_id'].encode()
    count = len(rows)-1
    db = norm(DBOOT)
    current = files[db]
    assert current == (stage.parent/'max49-night-02/payload/upgrade/Storage Card/System/dboot.exe').read_bytes()
    previous = stage.parent/'max49-night-02'
    _, old_files, old_dirs = baseline.inputs(previous)
    old = baseline.Worker(previous, old_files, old_dirs)
    old.processes.append('dboot.exe')
    assert old.run() == 1 and 'Phase 1, error 32' in old.messages[-1] and 'dboot.exe' in old.messages[-1]
    passed('MAX49 reproduces the reported phase 1 refusal with DBoot active')
    for data in (current, current[:-1]+bytes([current[-1]^1])):
        native = Fixture(stage/'engine/fixture', {db:data}, set(), accelerate=False)
        native.wide(0x60010000,DBOOT)
        native.uc.mem_write(0x60011000,sha(current))
        result = native.run(native.syms['hash_file'], [0x60010000,len(data),0x60011000], timeout=120)
        assert result == int(data==current) and native.hashcalls == 0
        passed('unaccelerated DBoot comparison, expected match '+str(bool(result)))
    # Exact changed applications from MAX53. The first-stage bootstraps have
    # already been installed by the time the worker starts.
    video = norm(r'\Storage Card\System\MaxVideo.exe')
    files[video]=files[norm(STAGE)+video]
    files[norm(APP)] = files[norm(STAGE+APP)]
    cmn = norm(r'\Storage Card\System\CmnDll.dll')
    files[cmn] = (stage.parent/'max53-video-01/payload/upgrade/Storage Card/System/CmnDll.dll').read_bytes()
    assert files[cmn] != files[norm(STAGE)+cmn]

    def last_item(pass_no=0, block=0, old=b'older boot executable'):
        state = dict(files)
        state[cmn] = state[norm(STAGE)+cmn]
        state[db] = old
        state[norm(PENDING)] = package
        journal = struct.pack('<5I', 0x59333031, 1, pass_no, count-1, block) + sha(package)
        state[norm(SLOTS[1])] = journal + sha(journal)
        return BootWorker(stage, state, dirs)

    def next_pass(w):
        if not w.events or w.events[-1][0] != 'flush' or w.events[-1][1] not in map(norm,SLOTS):
            return False
        return struct.unpack_from('<III',w.files[w.events[-1][1]],8) == (1,0,0)

    def until_verified_copy(w):
        w.stop_at = next_pass
        w.run(timeout=120)
        assert next_pass(w) and w.files[db] == current
        assert ('move', norm(TEMP), db) in w.events

    def paused(w):
        assert w.run(timeout=180) == 1, w.messages
        assert w.launches == [(RECOVERY,'-MAX54NoAuto')] and not w.terminated
        assert norm(PENDING) in w.files and norm(SCAN) in w.files
        assert norm(COMPLETE) not in w.files and w.files[norm(VERSION)] == files[norm(VERSION)]
        assert w.files[norm(STAGE+DBOOT)] == current and ('delete',db) not in w.events

    for path in ['AppMain.exe',r'\MD\dboot.exe']:
        w = BootWorker(stage, files, dirs)
        w.processes.extend(['dboot.exe',path])
        assert w.run() == 1 and norm(PENDING) not in w.files
        assert 'Phase 1, error 32' in w.messages[-1] and path in w.messages[-1]
        passed('preflight still rejects '+path+' alongside DBoot')

    w = last_item()
    w.processes.append('DBOOT.EXE')
    w.release_at = 1000
    until_verified_copy(w)
    assert w.elapsed == 1000 and not w.terminated
    passed('DBoot exits during retries across tick rollover, replacement succeeds')

    w = last_item()
    w.delete_locks = 2
    until_verified_copy(w)
    assert w.elapsed == 500
    passed('transient file sharing error after process exit is retried')

    w = last_item()
    w.processes.append('dboot.exe')
    w.fail_scan = True
    paused(w)
    assert 'Process snapshot' in w.messages[-1] and w.elapsed == 250
    passed('failed snapshot never counts as process exit')

    w = last_item()
    w.processes.append('dboot.exe')
    paused(w)
    assert w.elapsed == 15000 and 'Phase 2, error 32' in w.messages[-1]
    assert w.files[norm(TEMP)] == current and w.files[db] == w.before[db]
    passed('15 second timeout preserves old DBoot, staged data, journal and verified candidate')

    damaged = dict(w.files)
    damaged[norm(TEMP)] = b'!' + current[1:]
    bad = BootWorker(stage,damaged,w.dirs)
    bad.command = '-MAX54Resume'
    bad.processes.remove('UpgradeManager.exe')
    paused(bad)
    assert 'error 23' in bad.messages[-1]
    passed('damaged temporary on restart never replaces the installed executable')

    repair = BootWorker(stage,bad.files,bad.dirs)
    repair.command = '-MAX54Repair'
    repair.processes.remove('UpgradeManager.exe')
    until_verified_copy(repair)
    assert any(e[0]=='write' and e[1]==norm(TEMP) for e in repair.events)
    passed('Repair rebuilds the damaged candidate from retained staging')

    identical = BootWorker(stage,w.files,w.dirs)
    identical.files[db] = current
    identical.command = '-MAX54Resume'
    identical.processes.remove('UpgradeManager.exe')
    identical.stop_at = next_pass
    identical.run()
    assert next_pass(identical) and ('delete',db) not in identical.events
    assert identical.files[db] == current and norm(TEMP) not in identical.files
    passed('readable identical DBoot discovered on restart avoids replacement')

    resumed = BootWorker(stage,w.files,w.dirs)
    resumed.command = '-MAX54Resume'
    resumed.processes.remove('UpgradeManager.exe')
    until_verified_copy(resumed)
    assert not any(e[0]=='write' and e[1]==norm(TEMP) for e in resumed.events)
    passed('fresh process resumes the final item without copying completed blocks again')

    w = last_item(1, old=current)
    w.read_locks = 2
    assert w.run(timeout=180) == 0 and w.elapsed == 500
    assert ('delete',db) not in w.events and norm(COMPLETE) in w.files
    passed('temporary DBoot read lock during final verification')

    w = last_item(1, old=b'!' + current[1:])
    paused(w)
    assert 'Phase 3, error 23' in w.messages[-1]
    passed('corruption detected after skip prevents version commit')

    blue = norm(r'\Storage Card\System\Blue.exe')
    prior = dict(files)
    prior[video]=(stage.parent/'max53-video-01/payload/upgrade/Storage Card/System/MaxVideo.exe').read_bytes()
    prior[norm(APP)]=(stage.parent/'max53-video-01/payload/upgrade/Storage Card/System/AppMain.exe').read_bytes()
    assert prior[blue]==(stage.parent/'max53-video-01/payload/upgrade/Storage Card/System/Blue.exe').read_bytes()
    w = BootWorker(stage,prior,dirs)
    w.processes.append('dboot.exe')
    assert w.run(timeout=300) == 0, w.messages
    moves = [e[2] for e in w.events if e[0]=='move' and e[1].endswith('.max54-new')]
    assert moves == [norm(APP),cmn,video,norm(VERSION)], moves
    assert not w.elapsed and not w.terminated and ('delete',db) not in w.events
    assert norm(COMPLETE) in w.files and norm(PENDING) not in w.files
    assert w.files[db] == current and w.files[cmn] == files[norm(STAGE)+cmn]
    passed('MAX53 application set with active unchanged DBoot updates only AppMain, CmnDll, MaxVideo and version')

    w = BootWorker(stage,files,dirs)
    w.files[db] = b'older boot executable'
    w.processes.append(DBOOT)
    paused(w)
    assert w.elapsed == 15000 and w.files[cmn] == files[norm(STAGE)+cmn]
    assert w.events.index(('move',cmn+'.max54-new',cmn)) < w.events.index(('sleep',250))
    passed('full-path DBoot deferred until other applications finish, version still unchanged on timeout')
    report = dict(passed=True,cases=len(checks),checks=checks,worker_sha256=sha(worker).hex(),
                  physical_tested=False,scope='Packaged MIPS worker with simulated CE APIs, accelerated hashes and clock')
    (stage/'issue95-verification.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    verify(Path(sys.argv[1]).resolve())
