"""Replay all five native page controls together, including the logger toggle."""
from verify_max19 import VM, MAGIC
from verify_media_responsiveness import call
from shortcut import BUTTON, EVENT, OWNER

def integrated(raw,meta,checks):
    vm=VM(raw)
    obj,res,vt,system=0x65000000,0x65010000,0x65020000,0x65030000
    debug,status,start,wait=0x214400,0x214980,0x300400,0x300980
    vm.write(0x186538,res)
    vm.write(res+0x20,0x7777)
    vm.write(0x187b38,system)
    vm.write(obj+8,0x11110000)
    vm.write(obj+16,32)
    vm.write(obj+0x50,0x2222)
    vm.write(0x300ff8,0)
    vm.write(0x300f10,0)
    for j,c in enumerate([0x46494c,0xffffff,0x53595c,0xffffff]):vm.write(obj+0x1b64+4*j,c)
    def rect(v,a):return [v.read(a+4*i) for i in range(4)]
    def add(v):
        assert v.read(obj+12)<v.read(obj+16)
        v.write(obj+12,v.read(obj+12)+1)
    def ctor(v):
        sp=v.reg[29]
        at=v.reg[5]
        add(v)
        controls[at]=(v.read(sp+16),rect(v,v.reg[7]))
        labels[at+0x74]=v.text(v.read(sp+24))
        v.write(at+0x2c,0x183)
        return 0
    def label(v):
        v.write(v.reg[4],vt)
        v.write(v.reg[4]+0x2c,0)
        return v.reg[4]
    def label_rect(v):
        assert v.reg[4]==status
        assert rect(v,v.reg[6])==[242,y,246,65]
        return 0
    def text(v):
        labels[v.reg[4]]=v.text(v.reg[5])
        return 0
    def show(v):
        visible[v.reg[4]]=v.reg[5]
        return 0
    def command(v):
        nonlocal on
        op=v.reg[4]-MAGIC
        if op==3:return on | (2<<8 if on else 0)
        if op==2:on=v.reg[5]
        else:assert op in (1,6)
        return 1
    dbg=next(s.address for d in vm.pe.DIRECTORY_ENTRY_IMPORT for s in d.imports if s.name==b'DbgDebugPrint')
    vm.write(dbg,0xf2000010)
    vm.write(vt+0x18,0xf2000020)
    vm.hooks.update({0xf2000010:command,0xf2000020:label_rect,0x13ea5c:label,0x139458:label,
        0x13d488:ctor,0x138e90:lambda v:add(v) or 0,0x139528:lambda v:0,0x139668:text,
        0x1393e0:show,0x13d220:lambda v:1,0x139020:lambda v:0})
    for eco,y in ((0,177),(1,247)):
        for profile in (0,1,3):
            on=0
            labels,controls,visible={},{},{}
            vm.write(system+0x2464,eco)
            vm.write(res+0x6d8,profile)
            vm.write(obj+12,23)
            vm.write(obj+0x5260,0)
            call(vm,meta['ctor'],[obj])
            assert vm.read(OWNER)==obj and vm.read(obj+12)==28
            assert controls=={debug:(0x4d58,[10,y,484,69]),BUTTON:(EVENT,[500,y,204,69]),
                start:(0x4d59,[10,y+71,344,69]),wait:(0x4d5a,[360,y+71,344,69])}
            for page in (0,1):
                vm.write(obj+0x5260,page)
                call(vm,meta['refresh'],[])
                assert visible==dict.fromkeys([debug,status,start,wait,BUTTON],page)
            for value in (1,0):
                call(vm,0x403000,[obj,0x4d58])
                assert on==value
                assert labels[debug+0x74]==('Debugging: On' if value else 'Debugging: Off')
                assert labels[status]==('Logging active' if value else 'Logging off')
                assert labels[BUTTON+0x74]=='Windows CE'
                assert labels[start+0x74]=='Startup: Last source' and labels[wait+0x74]=='USB wait: 18 s'
                checks.append(f'All controls, theme={profile}, eco={eco}, debugging={value}')
