"""Native replay of MAX60. Windows CE, input records and radio results simulated."""
from pathlib import Path
import json
import sys
import pefile
from reconnect import CACHE, DELAYS, sha, patch as patch60
from handsfree import patch
from verify_bt_connection_success import Success, SHARED, OBJECT, STATE, COORDINATOR, MESSAGE, abi, DIALOG
from verify_bt_reconnect import APP_CONTEXT, UIVM
from inspect_bt_pairing import STACK

def blue_failure(pe, status):
    vm = UIVM(pe, [(0x174f8, 0x17540)])
    messages = []

    def emit(machine):
        messages.append(tuple(machine.reg[4:7]))
        for reg in (*range(2, 16), 24, 25):
            machine.reg[reg] = 0xcafe0000 + reg
        return 0

    vm.hooks[0x33390] = emit
    vm.reg[18], vm.reg[29] = status, STACK
    vm.run(0x174f8, {0x17540})
    return [(cmd, param) for dest, cmd, param in messages if dest == 2]


stage=Path(sys.argv[1])
folder=stage/'roundtrip/upgrade/Storage Card/System'
if not (folder/"AppMain.exe").exists():
    folder=stage/'payload/upgrade/Storage Card/System'
orig=(stage/'prior/AppMain.exe').read_bytes()
baseline=Path.cwd()/'build/max60-reconnect-01/prior/AppMain.exe'
rebuilt,meta=patch60(baseline.read_bytes())
assert rebuilt==orig
raw,extra=patch(orig)
meta['routines'].extend(extra['routines'])
meta['hooks'].extend(extra['hooks'])
meta['input_sha256']=sha(orig)
orig=baseline.read_bytes()
assert raw==(folder/'AppMain.exe').read_bytes()
pe=pefile.PE(data=raw)
blue=pefile.PE(str(folder/'Blue.exe'))
assert pe.verify_checksum()
pair=blue_failure(blue,1)
assert pair==[(0x3040101,1),(0x4010507,0)]
checks=[]

class Trial(Success):
    def __init__(self,count=1,app=pe):
        super().__init__(app,count,0)
        self.vm.ranges=self.vm.ranges+[(0x341000,0x341128),(0x11589c,0x1158dc),(0x12cbc8,0x12cbd8)]+[
            (r['address'],r['address']+r['bytes']) for r in meta['routines']]
        for at,val in [(STATE+0x174,1),(STATE+0x5a4,1),(STATE+0x17c,0),
                       (STATE+0x5a8,0),(DIALOG+0x74,0)]:
            self.vm.write(at,val)
        self.pending={}
        self.timer_ok=True
        self.ipc_ok=True

    def send(self,m):
        if not self.ipc_ok:
            self.clobber(m)
            return 0
        cmd=m.reg[6]
        out=m.read(m.reg[29]+0x18)
        result=super().send(m)
        if cmd==0x1010702 and result:
            m.write(out,0x4c530000 | self.count)
        return result

    def timer(self,m):
        hwnd,tid,ms,callback=m.reg[4:8]
        assert hwnd==0x7777 and not callback
        if not 0x6b00<tid<0x6c00:
            return super().timer(m)
        assert ms in DELAYS and tid not in self.pending
        if self.timer_ok:
            self.pending[tid]=ms
        self.clobber(m)
        return tid if self.timer_ok else 0

    def kill(self,m):
        self.pending.pop(m.reg[5],None)
        return super().kill(m)

    def fail(self,messages=pair):
        for cmd,param in messages:
            for n,value in enumerate((0,0,cmd,param,0)):
                self.vm.write(MESSAGE+n*4,value)
            self.vm.reg[5]=MESSAGE
            abi(self.vm,0x11cb00,COORDINATOR)

    def sent(self):
        return [e['parameter'] for e in self.events if e['kind']=='send' and e['command']=='0x1010804']

    def scan(self):
        self.fail()
        assert [e['ms'] for e in self.events if e['kind']=='timer']==[10]
        for n in range(self.count):
            t=self.tick(0x416)
            assert [e['ms'] for e in t['events'] if e['kind']=='timer']==([25000] if n+1<self.count else [])
        assert self.sent()==list(range(2,self.count+1))
        assert not self.vm.read(STATE+0x174)
        return self

    def fire(self,n=0):
        assert self.pending=={0x6b01+n:DELAYS[n]},(self.pending,self.vm.read(CACHE),self.events[-5:])
        self.tick(0x6b01+n)
        assert not self.pending

for count in range(1,9):
    old=Trial(count,pefile.PE(data=orig,fast_load=True)).scan()
    assert not old.pending
    f=Trial(count).scan()
    for n in range(5):
        f.fire(n)
        assert f.sent()==old.sent()+[1]*(n+1), (f.sent(),f.events[-6:])
        assert f.vm.read(CACHE)==3
        f.fail()
    assert not f.pending and not f.vm.read(CACHE)
    checks.append(f'{count} records: original scan preserved, five delayed requests, exhausted')
for n in range(6):
    f=Trial()
    if n:
        f.scan()
        for k in range(n):
            f.fire(k)
            if k<n-1:f.fail()
    result=f.indication(0x3040101)
    assert result['hf_connected']==1 and result['active_index']=='0x0', (n,result)
    f.indication(0x4010506)
    assert not f.pending and not f.vm.read(CACHE)
    checks.append(f'native HF and phonebook success after {n} retries')


# Changes while waiting, including an independently established media profile.
for base,off,value,reason in [
    (STATE,0x10,1,'HFP'),(STATE,0x10,2,'A2DP'),(STATE,0x10,3,'both profiles'),
    (STATE,0x618,1,'phone connected'),(STATE,0x614,1,'phone state'),
    (STATE,0x61c,0,'Blue unavailable'),(STATE,0x6d4,0,'IPC disabled'),
    (STATE,0x630,1,'cancel pending'),(STATE,0x174,1,'another auto scan'),
    (STATE,0x17c,1,'manual selection'),(STATE,0x5fc,1,'busy'),
    (STATE,0x5b0,1,'native link loss'),(APP_CONTEXT,0xe8,1,'reset'),
    (APP_CONTEXT,0x23bc,1,'native inhibition'),(OBJECT,0x26c,0,'unpaired'),
    (OBJECT,0x26c,2,'count changed'),(OBJECT,0x274,22,'local reorder'),
    (SHARED,4,22,'shared reorder'),(SHARED,8,7,'shared address change'),
    (OBJECT,0xc,0,'mapping unavailable')]:
    f=Trial().scan()
    f.vm.write(base+off,value)
    f.fire()
    assert not f.sent() and not f.vm.read(CACHE),reason
    checks.append('blocked: '+reason)
for cmd in [0x1010804,0x1010805,0x1030403,0x1010501]:
    f=Trial().scan()
    f.vm.reg[5:8]=[1,cmd,1]
    abi(f.vm,0x11b464,COORDINATOR)
    assert f.vm.reg[2]==0 and not f.vm.read(CACHE)
    before=f.sent()
    f.fire()
    assert f.sent()==before
    checks.append(f'native request {cmd:#x} supersedes delayed retry')
for addr,end in [(0x11589c,0x1158d8),(0x12cbc8,0x12cbd8)]:
    f=Trial().scan()
    f.vm.reg[29]=STACK
    f.vm.reg[18]=0x180000
    f.vm.reg[4:6]=[0x1234,0x9999]
    f.vm.run(addr,{end})
    if addr==0x11589c:
        assert f.vm.reg[17:19]==[0x9999,0x1234]
        assert f.vm.read(f.vm.reg[29]+0x5d8)==f.vm.read(0x1853f4)
    assert not f.vm.read(CACHE)
    f.fire()
    assert not f.sent()
    checks.append(f'manual UI at {addr:#x} vetoes queued retry')
f=Trial().scan()
f.indication(0x3040101)
assert f.vm.read(STATE+0x618)==1 and not f.vm.read(CACHE)
f.vm.write(STATE+0x618,0)
f.vm.write(STATE+0x614,0)
f.vm.write(STATE+0x10,0)
f.fire()
assert not f.sent()
checks.append('incoming success followed by disconnect does not reconnect')
f=Trial().scan()
f.tick(0x6b02)
f.fire()
f.tick(0x6b01)
assert f.sent()==[1] and not f.pending
f.fail(pair[::-1])
f.fail()
assert f.pending=={0x6b02:30000}
f.tick(0x6b01)
f.fire(1)
assert f.sent()==[1,1]
checks.append('wrong timer, missing response, duplicate and reversed negative indications')
f=Trial()
f.timer_ok=False
f.scan()
assert not f.pending and not f.vm.read(CACHE)
checks.append('new SetTimer fails')
f=Trial().scan()
f.ipc_ok=False
f.fire()
assert not f.pending and not f.vm.read(CACHE)
checks.append('failed IPC cannot rearm')
f=Trial()
f.vm.write(APP_CONTEXT+0xe8,1)
f.fail()
assert not f.vm.read(CACHE) and any(e.get('timer')=='0x41a' for e in f.events)
checks.append('alternate native reset branch')
for count in range(2,9):
    f=Trial(count)
    f.fail()
    for pos in range(2,count+1):
        f.tick(0x416)
        f.fail()
    f.tick(0x416)
    f.fire()
    assert f.sent()==list(range(2,count+1))+[1]
    checks.append(f'{count} records with negative radio result after every attempt')
# Trigger the observer at the entry used by the real dispatcher, before
# subsequent UI and profile handlers. Ensure cancellation survives clearance
# of the native connection flags before the old timer is delivered.
for cmd in (0x3040701,0x3010806,0x4010506,0x3070801,0x3070901,0x3030102):
    f=Trial().scan()
    f.vm.write(MESSAGE+8,cmd)
    f.vm.reg[18]=MESSAGE
    f.vm.reg[29]=STACK
    f.vm.run(0x11cb8c,{0x11cb94})
    assert f.vm.reg[4]==cmd and f.vm.reg[8]==0x3070000
    assert not f.vm.read(CACHE)
    f.fire()
    assert not f.sent()
    checks.append(f'inbound {cmd:#x} cancels recovery and retains native dispatcher arguments')
for messages in (pair[:1],pair[1:]):
    f=Trial().scan()
    f.fire()
    f.fail(messages)
    f.fire(1)
    assert f.sent()==[1,1]
    checks.append(f'single failure indication {messages[0][0]:#x} permits next attempt')
f=Trial().scan()
f.fire()
assert not f.pending and f.vm.read(CACHE)==3
f.tick(0x6b01)
assert f.sent()==[1] and not f.pending
checks.append('no response never starts a second request')
from verify_usb_input_safety import relocated
for delta in (0x10000,0x01800000):
    moved=pefile.PE(data=relocated(raw,delta),fast_load=True)
    for site in meta['hooks']:
        rva=int(site,16)-0x10000
        assert moved.get_dword_at_rva(rva)==pe.get_dword_at_rva(rva)+(delta>>2)
    checks.append(f'MIPS relocation of every hook +{delta:#x}')
report=dict(passed=True,cases=len(checks),checks=checks,physical_tested=False,
    input_sha256=meta['input_sha256'],app_sha256=sha(raw),blue_sha256=sha((folder/'Blue.exe').read_bytes()),
    source='roundtrip' if 'roundtrip' in folder.parts else 'payload',delays_ms=DELAYS,
    limits='MIPS interpreter with simulated CE, pairing records, radio responses and delivery order.')
(stage/'reconnect-verification.json').write_text(json.dumps(report,indent=2))
print('PASS',len(checks),'reconnect checks',report['source'])
