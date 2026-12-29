"""Exercise the shipped MAX68 AppMain and Blue MIPS handlers with synthetic CE events."""
import json
from pathlib import Path
import sys
import pefile
from handsfree import OWNER, PIN, sha
from verify_bt_list_ack import ConfirmedSnapshot, ACK, STATE, OBJECT, SHARED, put, COORDINATOR
from verify_bt_list_publication import APP_RANGES, app_receive
from verify_bt_pairing_ui import UIVM
from inspect_bt_pairing import STACK
from reconnect import CACHE

stage = Path(sys.argv[1])
folder = stage/'roundtrip/upgrade/Storage Card/System'
app, blue = [pefile.PE(str(folder/n),fast_load=True) for n in ('AppMain.exe','Blue.exe')]
old = pefile.PE(str(stage/'prior/AppMain.exe'),fast_load=True)
meta = json.loads((stage/'handsfree.json').read_bytes())
prior = json.loads((Path.cwd()/'build/max60-reconnect-01/reconnect.json').read_bytes())
assert sha(old.__data__) == PIN == prior['output_sha256']
assert sha(app.__data__) == meta['output_sha256']
def ranges(m):
    return [(r['address'],r['address']+r['bytes']) for r in m['routines']]
# Both the nested CE notification and Blue publication fixture use this range list.
APP_RANGES.extend(ranges(meta))
checks=[]


class Replay(ConfirmedSnapshot):
    def __init__(self, counts, previous=1, popup=False, transport='success',
                 fault=False, mutation=None, binary=app, selected=0, outer='success'):
        super().__init__(blue,binary,counts[0],selected,False,popup,transport,outer=outer)
        self.vm.ranges=list(self.vm.ranges)+[(0x341000,0x341128)]+ranges(meta)+ranges(prior)
        self.counts, self.action, self.failed = counts, mutation, fault
        self.vm.write(OBJECT+0x26c,previous)
        self.vm.write(STATE+0x664,1)
        for bank in (SHARED,OBJECT+0x270):
            for j in range(8):
                put(self.vm,bank+j*64+4,(j+1 if j<previous else 0).to_bytes(8,'little'))
        self.changes=[]

    def list_callback(self,bank,count):
        before=self.vm.read(STATE+0x618)
        super().list_callback(bank,count)
        self.changes.append((count,before,self.vm.read(STATE+0x618)))

    def send(self,m):
        if m.reg[6]!=0x1010702:
            return super().send(m)
        assert self.attempts<len(self.counts), (self.attempts,self.counts)
        self.new_count=self.counts[self.attempts]
        self.fault=self.failed if self.attempts==len(self.counts)-1 else False
        if self.attempts and self.action=='bad-ack':self.status_override=ACK|9
        result=super().send(m)
        if self.attempts==1:
            if self.action=='disconnect':
                m.write(STATE+0x618,0)
                m.write(STATE+0x614,0)
            if self.action=='cancel':m.write(STATE+0x630,1)
            if self.action in ('manual','selection','outbound'):
                nested=UIVM(self.pe,ranges(meta)+ranges(prior))
                nested.mem=m.mem
                nested.reg[29]=STACK-0x20000
                nested.reg[31]=0x55000000
                nested.reg[6]=0x1010805
                nested.hooks[0x13fef8]=lambda _:1
                entry={'manual':0x12cbd0,'selection':0x1158cc,'outbound':0x11b480}[self.action]
                target=self.pe.get_dword_at_rva(entry-0x10000)&0x3ffffff
                nested.run(target*4,{0x55000000})
                assert m.read(OWNER)==0
        if self.attempts==2:
            if self.action=='media-only':
                m.write(SHARED,0,1)
                m.write(SHARED+1,1,1)
            if self.action=='shared-changed':m.write(SHARED+4,0xfffe)
            if self.action=='second-active':m.write(SHARED+64,1,1)
            if self.action=='null':m.write(OBJECT+0xc,0)
        return result

    def check(self,label,connected=True,opens=None,tries=None):
        trace=self.indication(0x3040101)
        paths=[e['path'] for e in trace['events'] if e['kind']=='file-open']
        assert trace['hf_connected']==int(connected), (label,self.changes,trace)
        assert self.vm.read(OWNER)==0
        assert self.attempts==(len(self.counts) if tries is None else tries),label
        assert paths==([] if opens is None else [f'\\Storage Card2\\PB\\0000-00-{opens:06x}.pbd']), (label,paths)
        if self.pe is app and not self.action in ('cancel','disconnect','selection','manual','outbound'):
            assert all(before==after==1 for n,before,after in self.changes),label
            assert self.vm.read(STATE+0x614)==1 and self.vm.read(STATE+0x10)&1
            if not paths:
                assert self.vm.read(OBJECT+0x5ac)==self.vm.read(STATE+0x664)==0,label
                assert trace['active_index']=='0xffffffff' and trace['active_pointer']=='0x0'
        checks.append(label)
        return trace


for popup in (False,True):
    for transport in ('success','retry','timeout'):
        ctx=f'popup={popup}, callback={transport}'
        Replay([0],popup=popup,transport=transport,binary=old).check('MAX60 empty '+ctx,transport=='timeout')
        Replay([0,0],popup=popup,transport=transport).check('MAX68 persistent empty '+ctx)
        Replay([0,1],popup=popup,transport=transport).check('MAX68 transient empty '+ctx,
            opens=None if transport=='timeout' else 1)
        Replay([1],popup=popup,transport=transport).check('MAX68 normal '+ctx,opens=1)
        for fault in ('header','seek','bulk-false-full','bulk-partial'):
            for seq in ([1],[0,1]):
                Replay(seq,popup=popup,transport=transport,fault=fault).check(f'{seq} {fault} '+ctx)
for n in range(1,9):
    for pos in range(n):
        Replay([0,n],previous=n,selected=pos).check(f'recovered {n}, record {pos}',opens=pos+1)
        Replay([n],previous=n,selected=pos).check(f'direct {n}, record {pos}',opens=pos+1)
for action in ('cancel','disconnect','selection','manual','outbound'):
    t=Replay([0],mutation=action).check(action,connected=action!='disconnect')
    assert not int(t['profile_flags'],16)&1
for action in ('media-only','shared-changed','second-active','bad-ack','null'):
    Replay([0,2],previous=2,mutation=action).check('do not open '+action)
Replay([0,2],previous=1,selected=1).check('new address during retry')
Replay([0,1],previous=0).check('no prior address')
Replay([1],outer='error').check('IPC error')
Replay([1,1],outer='timeout').check('IPC timeout')
Replay([1,1],outer='retry').check('IPC retry',opens=1)
Replay([1,1],outer='retry-missing').check('IPC retry without ACK')
for n in range(9):
    state=app_receive(app,bytes([1])+bytes(511),n)
    assert state==app_receive(old,bytes([1])+bytes(511),n)
    checks.append(f'ordinary callback unaffected, count={n}')
for attempt in range(1,6):
    for recovered in (False, True):
        f=Replay([0,int(recovered)])
        f.vm.write(CACHE,3)  # MAX60 WAIT, awaiting radio confirmation.
        f.vm.write(CACHE+4,attempt)
        f.check(f'MAX60 attempt {attempt}, empty response, recovery={recovered}',
                opens=1 if recovered else None)
        assert f.vm.read(CACHE)==0
        f.indication(0x4010506)
        assert f.vm.read(CACHE)==0 and f.vm.read(STATE+0x618)==1
f=Replay([0,1])
f.check('guard expires on return',opens=1)
f.list_callback(b'',0)
assert f.vm.read(STATE+0x618)==0
checks.append('ordinary subsequent empty notification clears profile state')
report=dict(passed=True,cases=len(checks),checks=checks,physical_tested=False,
            app_sha256=sha(app.__data__),blue_sha256=sha(blue.__data__),source='roundtrip',
            limits='MIPS handlers with simulated CE, scheduling, paired database and missing phonebook files. No live PBAP, call audio or head unit.')
(stage/'handsfree-verification.json').write_text(json.dumps(report,indent=2))
print('PASS',len(checks),'hands-free checks')
