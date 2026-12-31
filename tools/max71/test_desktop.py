"""Replay the LGU's MIPS settings code and helper with simulated WinCE APIs."""
from pathlib import Path
import json
import sys
import pefile
from build import SYS, ROOT
from shortcut import EVENT, BUTTON, OWNER, PATH, sha
from verify_issue56_repair import Fixture, API_BASE
from unicorn.mips_const import UC_MIPS_REG_PC as PC
from test_controls import integrated
from verify_last_source import SettingsVM
from verify_media_responsiveness import call, STACK, STOP
from verify_usb_input_safety import relocated

stage=Path(sys.argv[1])
folder=stage/'roundtrip'/SYS
meta=json.loads((stage/'shortcut.json').read_bytes())
raw=(folder/'AppMain.exe').read_bytes()
helper=(folder/'MaxDesktop.exe').read_bytes()
assert sha(raw)==meta['output_sha256']
checks=[]

def imports():
    rom=ROOT/'extracted/705md-rom/fs/Windows'
    core=pefile.PE(str(rom/'coredll.dll'))
    exports={s.ordinal:s.name for s in core.DIRECTORY_ENTRY_EXPORT.symbols}
    expected="""CreateMutexW GetLastError CloseHandle FindWindowW GetForegroundWindow
    SetForegroundWindow SetWindowPos IsWindowVisible ShowWindow MessageBoxW CreateProcessW
    Sleep GetModuleHandleW RegisterClassW CreateWindowExW DestroyWindow SetTimer KillTimer
    GetMessageW TranslateMessage DispatchMessageW DefWindowProcW BeginPaint EndPaint
    CreateSolidBrush FillRect DeleteObject SetTextColor SetBkMode DrawTextW UpdateWindow""".split()
    image=pefile.PE(data=helper)
    assert image.verify_checksum() and image.OPTIONAL_HEADER.Subsystem==9
    assert [d.dll.lower() for d in image.DIRECTORY_ENTRY_IMPORT]==[b'coredll.dll']
    assert [exports[s.ordinal].decode() for s in image.DIRECTORY_ENTRY_IMPORT[0].imports]==expected
    shell=(rom/'explorer.exe').read_bytes()
    for cls in ('DesktopExplorerWindow','HHTaskBar'):
        assert (cls+chr(0)).encode('utf-16le') in shell
    assert (stage/'desktop/desktop.c').read_bytes()==Path(__file__).with_name('desktop.c').read_bytes()
    checks.append('Helper checksum, source match, ROM imports and shell class strings')


def settings(delta):
    p=pefile.PE(data=relocated(raw,delta) if delta else raw,fast_load=True)
    obj,system=0x45100000,0x45110000
    ranges=[(r['address']+delta,r['address']+delta+r['bytes']) for r in meta['routines']]
    ranges.extend([(x+delta,x+delta+0x40) for x in (0x403000,0x396000)])
    vm=SettingsVM(p,ranges)
    def target(va):
        word=p.get_dword_at_rva(va-0x10000)
        assert word>>26==3
        return (word&0x3ffffff)*4
    ctor=target(0x38a2ac)
    assert ctor==meta['ctor']+delta
    refresh=target(0x38a2b4)
    for site in [0x38aca8,0x38b7a8,0x396080,0x396858]:
        assert refresh==target(site)==meta['refresh']+delta
    handler=p.get_dword_at_rva(0x15f99c)
    assert handler==0x403000+delta
    vm.write(0x187b38+delta,system)
    vm.write(obj+16,32)
    vm.write(obj+0x5260,0)
    calls=[]
    def old(v):
        assert v.reg[4]==obj
        v.write(0x300ffc+delta,obj)
        v.write(obj+12,used)
        return 0
    def create(v):
        assert v.reg[4:7]==[obj+4,BUTTON+delta,303]
        sp=v.reg[29]
        assert v.read(sp+16)==EVENT and v.text(v.read(sp+24))=='Windows CE'
        assert [v.read(v.reg[7]+4*j) for j in range(4)]==[500,row,204,69]
        assert [v.read(v.read(sp+28)+4*j) for j in range(4)]==[4,0,196,69]
        v.write(BUTTON+delta+0x2c,0x183)
        calls.append('create')
        return 0
    def launch(v):
        assert v.text(v.reg[4])==PATH and v.reg[5:8]==[0,0,0]
        sp=v.reg[29]
        assert not any(v.read(sp+4*j) for j in range(4,9))
        pi=v.read(sp+36)
        v.write(pi,11)
        v.write(pi+4,12)
        calls.append('start')
        return success
    def show(v):
        assert v.reg[4]==BUTTON+delta
        calls.append(('show',v.reg[5]))
        return 0
    for at,f in {0x400000:old,0x401000:lambda v:0,0x13ea5c:lambda v:0,0x13d488:create,
                 0x1393e0:show,0x139020:lambda v:calls.append('draw') or 0,
                 0x13d220:lambda v:calls.append('present') or 0,
                 0xc78ec:lambda v:calls.append(tuple(v.reg[4:6])) or 0}.items():
        vm.hooks[at+delta]=f
    for j,(k,f) in enumerate([('launch',launch),('close',lambda v:calls.append(v.reg[4]) or 1),
                                     ('message',lambda v:calls.append('error') or 1)]):
        address=0xf2000010+16*j
        vm.write(meta['apis'][k]+delta,address)
        vm.hooks[address]=f
    for eco,row in enumerate((177,247)):
        vm.write(system+0x2464,eco)
        used=31
        calls.clear()
        call(vm,ctor,[obj])
        call(vm,refresh,[])
        call(vm,handler,[obj,EVENT])
        assert calls==['create',('show',0)]
        vm.write(obj+0x5260,1)
        call(vm,refresh,[])
        call(vm,handler,[obj+4,EVENT])
        assert calls[-3:]==[('show',1),'draw','present']
        for success,expected in [(1,['start',11,12]),(0,['start','error'])]:
            calls.clear()
            call(vm,handler,[obj,EVENT])
            assert calls==expected,calls
            checks.append(f'System page 2 eco={eco} helper success={success} delta={delta:#x}')
        vm.reg[4:6],vm.reg[29],vm.reg[31]=[obj,123],STACK,STOP
        vm.run(handler,{0xc78ec+delta})
        assert vm.reg[4:6]==[obj,123] and vm.reg[29]==STACK and vm.reg[31]==STOP
        used=32
        calls.clear()
        call(vm,ctor,[obj])
        call(vm,refresh,[])
        call(vm,handler,[obj,EVENT])
        assert calls==[] and vm.read(OWNER+delta)==0
        vm.write(obj+0x5260,0)
        checks.append(f'Capacity, page, owner and existing event routing eco={eco} delta={delta:#x}')


class Desktop(Fixture):
    def __init__(self,mode,delta):
        super().__init__(stage/'desktop/fixture',{},set(),load=0x10000+delta,accelerate=False)
        assert self.raw==helper
        self.mode=mode
        self.fg=99 if mode=="background" else 10
        self.windows={'AppMain':10}
        self.visible={10}
        self.activations=[]
        self.starts=0
        self.ticks=0
        self.delayed=0
        self.drawn=False
        if mode in ('existing','hidden'):
            self.shell()
            if mode=='hidden':self.visible.remove(12)

    def shell(self):
        self.windows.update(DesktopExplorerWindow=11,HHTaskBar=12)
        self.visible.update([11,12])

    def api(self,uc,at,size,user):
        o=self.ordinals[(at-API_BASE)//8][1]
        a=self.args(12)
        mode=self.mode
        r=1
        if o==555:r=self.handle('mutex')
        elif o==516:r=183 if mode=='duplicate' else 0
        elif o==553:self.handles.pop(a[0])
        elif o==286:r=self.windows.get(self.text(a[0]),0)
        elif o==701:r=self.fg
        elif o==702:
            self.activations.append(a[0])
            if mode=='retry' and a[0]==10 and self.activations.count(10)==1:r=0
            else:self.fg=a[0]
        elif o==247:
            if a[0:2]==[10,1]:
                assert {10,11,12,13}<=self.visible
                if mode=='position':r=0
        elif o==886:r=int(a[0] in self.visible)
        elif o==266:
            assert a[0] in (12,13)
            if a[1]:
                self.visible.add(a[0])
                if a[1]==5:self.fg=a[0]
            else:self.visible.discard(a[0])
        elif o==858:
            self.messages.append(self.text(a[1]))
            if len(self.messages)==1:assert a[3]==0x40131
            if mode=='interrupted':self.fg=99
            r=2 if mode=='cancel' else 1
        elif o==493:
            assert self.text(a[0])==r'\Windows\explorer.exe'
            self.starts+=1
            if mode=='launch':r=0
            else:
                self.write(a[9],self.handle('process'))
                self.write(a[9]+4,self.handle('thread'))
                if mode not in ('timeout','delayed'):self.shell()
        elif o==496:
            self.delayed+=1
            if mode=='delayed' and self.delayed==8:self.shell()
        elif o==1177:r=1000
        elif o==95:assert self.read(a[0]+4)==self.syms['proc']
        elif o==246:
            assert self.text(a[2])=='Back to MediaNav' and a[4:8]==[312,4,176,52]
            r=0 if mode=='button' else 13
        elif o==265:self.visible.discard(a[0])
        elif o==875:r=int(mode!='timer')
        elif o in (876,870,261,912,924,923,931,935,260):pass
        elif o==945:
            assert self.text(a[1])=='Back to MediaNav'
            self.drawn=True
        elif o in (267,859):
            # Execute the shipped WndProc on WM_PAINT and the actual touch event.
            if o==859 and mode in ('shell_exit','foreground'):return self.ret(1)
            self.setreg(4,13)
            self.setreg(5,15 if o==267 else (0x10 if mode=="close" else 0x202))
            uc.reg_write(PC,self.syms['proc'])
            return
        elif o==861:
            self.ticks+=1
            assert self.ticks<=2 and 13 in self.visible
            if mode=='shell_exit':self.windows.pop('DesktopExplorerWindow')
            if mode=='foreground':self.fg=10
        else:raise AssertionError(o)
        self.ret(r)

imports()
for delta in (0,0x123000):
    settings(delta)
    for name in ('background','interrupted','close','fresh','existing','hidden','delayed','cancel','duplicate','launch','timeout',
                 'position','retry','button','timer','shell_exit','foreground'):
        f=Desktop(name,delta)
        result=f.run(timeout=5)
        if name in ('background','interrupted'):
            assert result==0 and f.fg==99 and not f.starts and not f.activations
            assert len(f.messages)==int(name=='interrupted')
            checks.append(f'Leave foreground alone during {name} delta={delta:#x}')
            continue
        assert f.fg==10 and 10 in f.visible and 13 not in f.visible
        assert (12 in f.visible)==(name=='existing')
        if name in ('cancel','duplicate','button','timer','existing','hidden'):assert f.starts==0
        else:assert f.starts==1
        if name in ('launch','timeout','button','timer','position'):
            assert result==1 and len(f.messages)==2 and not f.ticks
        elif name in ('duplicate','cancel'):
            assert result==0 and not f.ticks
        else:
            assert result==0 and f.drawn and f.activations[0]==11
            assert f.ticks==(2 if name=='retry' else 1)
        checks.append(f'WinCE session {name} delta={delta:#x}')
integrated(raw,meta,checks)
report=dict(passed=True,cases=len(checks),checks=checks,physical_tested=False,
            source='roundtrip',app_sha256=sha(raw),helper_sha256=sha(helper),
            limits='MIPS with simulated window manager, shell, touch and process APIs. No physical MN1.')
(stage/'desktop-verification.json').write_text(json.dumps(report,indent=2))
print('PASS',len(checks),'desktop checks')
