"""Execute the written MIPS OK, draw and navigation startup paths with CE API fixtures."""
import argparse
import json
import struct
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_0, UC_MIPS_REG_PC

from clock import CACHE, SYSTEM, PATH, READS, SAVE, TAG, UTC, sha
from verify_usb_input_safety import relocated

STACK, OBJ, API = 0x40404000, 0x40410000, 0x40420000
MODE = 'ManualTimeSet'


class Clock:
    def __init__(self, raw, delta=0):
        self.delta = delta
        self.registry = {}
        self.reads = 0
        self.record = None
        self.errors = []
        self.year = 2026
        self.utc = self.local = 15*60+33
        self.fail = None
        self.cpu = u = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        image = pefile.PE(data=relocated(raw, delta) if delta else raw, fast_load=True)
        base = image.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,image.OPTIONAL_HEADER.SizeOfImage)
        u.mem_write(base,image.get_memory_mapped_image())
        u.mem_map(0x40400000,0x30000)
        for at,ordinal in [(0x18502c,23),(UTC,25),(0x18526c,456),(0x185268,463),
                           (0x185254,464),(0x185258,455),(0x185028,553),
                           (0x185080,170),(0x185084,168),(0x18510c,171),(0x1852bc,1000)]:
            self.write(at+delta,API+ordinal*8)
        u.hook_add(UC_HOOK_CODE,self.api,begin=API,end=API+0xffff)
        # The OK path crosses cd008. Stop at this address only for a
        # single-site test, even when Unicorn has cached the longer block.
        for at in [x+8 for x in READS]+[0xcd094,0xcd1bc,0xe3fec]:
            u.hook_add(UC_HOOK_CODE,self.stop,begin=at+delta,end=at+delta)
        for at in (0x139020,0x139104,0x1392c0):
            u.hook_add(UC_HOOK_CODE,self.paint,begin=at+delta,end=at+delta)
        self.set(29, STACK)
        self.write(SYSTEM+delta,OBJ+0x8000)
        self.set_mode(0)

    def paint(self,u,pc,size,user):
        # AppMain has already selected the sprite indices at this point.
        if pc-self.delta==0x139104:
            self.period = self.get(5)
        self.set(2,1)
        u.reg_write(UC_MIPS_REG_PC,self.get(31))

    def digits(self,minute):
        h,m = divmod(minute,60)
        control = OBJ+0x4000
        self.write(0x186ce8+self.delta,OBJ+0x6000)
        self.write(control+0x4c,11)
        self.write(control+0x50,12)
        for full in (True, False):
            self.write(OBJ+0x8000+0x2354,int(full))
            places = [control+off+0x30 for off in (0xac,0x100,0x1a8,0x1fc)]
            for addr in places:
                self.cpu.mem_write(addr,bytes([255,10]))
            self.set(4,control)
            self.set(5,1)
            self.set(6,1)
            self.set(31,API+0xf000)
            self.cpu.emu_start(0x15318+self.delta,API+0xf000,count=2000)
            assert self.get(29)==STACK
            digits = ''.join(str(self.cpu.mem_read(addr,1)[0]) for addr in places)
            assert digits==f'{h if full else (h%12 or 12):02}{m:02}',(digits,h,m)
            if not full:
                assert self.period==(11 if h<12 else 12)

    def set_mode(self,mode):
        self.write(OBJ+0x8000+0x237c,mode)

    def stop(self,u,pc,size,user):
        if self.until==pc:
            u.emu_stop()

    def set(self,n,value):
        self.cpu.reg_write(UC_MIPS_REG_0+n,value)

    def get(self,n):
        return self.cpu.reg_read(UC_MIPS_REG_0+n)

    def write(self,addr,n):
        self.cpu.mem_write(addr,struct.pack('<I',n))

    def word(self,addr):
        return struct.unpack('<I',self.cpu.mem_read(addr,4))[0]

    def text(self,addr):
        return self.cpu.mem_read(addr,80).decode('utf-16le').split('\0')[0]

    def api(self,u,pc,size,user):
        op = (pc-API)//8
        a,b,c,d,sp = (self.get(j) for j in (4,5,6,7,29))
        result = 0
        if op in (23,25):
            h,m = divmod(self.utc if op==25 else self.local,60)
            u.mem_write(a,struct.pack('<8H',self.year,12,0,20,h,m,42,567))
        elif op==168:
            assert self.text(a)==PATH and c==d==0
            writing = b==0x40000000
            assert self.word(sp+16)==(2 if writing else 3)
            if writing:
                self.record = b''
            result = 99 if self.record is not None else 0xffffffff
        elif op==553:
            assert a==99
            result = 1
        elif op in (170,171):
            assert a==99 and self.word(sp+16)==0
            if op==170:
                self.reads += 1
                assert c==9
                data = self.record[:c]
                if data:
                    u.mem_write(b,data)
            else:
                assert c==8
                data = bytes(u.mem_read(b,c))
                self.record = data[:3] if self.fail=='short' else data
                data = self.record
            self.write(d,len(data))
            result = 1
        elif op==1000:
            self.errors.append(self.text(c))
        elif op==456:
            assert a==0x80000002 and self.text(b)==r'LGE\SystemInfo'
            self.write(self.word(sp+28),123)
        elif op==455:
            assert a==123
        elif op in (463,464):
            assert a==123
            name = self.text(b)
            dest = self.word(sp+16)
            if op==463:
                self.reads += 1
                if name in self.registry:
                    self.write(dest,self.registry[name])
                    self.write(d,4)
                else:
                    result = 2
            elif name==self.fail:
                result = 5
            else:
                assert d==4 and self.word(sp+20)==4
                self.registry[name] = self.word(dest)
        else:
            raise AssertionError(op)
        self.set(2,result)
        u.reg_write(UC_MIPS_REG_PC,self.get(31))

    def run(self,start,stop):
        self.until=stop+self.delta
        self.cpu.emu_start(start+self.delta,0,count=2000)
        assert self.cpu.reg_read(UC_MIPS_REG_PC)==stop+self.delta
        assert self.get(29)==STACK

    def ok(self,minute,manual=True):
        self.set(16,OBJ)
        self.write(OBJ+0xf68,int(manual))
        h,m = divmod(minute,60)
        self.write(OBJ+0x364c,h)
        self.write(OBJ+0x3650,m)
        self.run(0xccffc,0xcd094)
        assert self.get(16)==OBJ and self.get(17)==(2 if manual else 0)
        assert self.registry['Manual_Time_Hour']==h and self.registry['Manual_Time_Minute']==m
        # Both OK branches converge here, after the native IPC and redraw.
        self.run(0xcd1ac,0xcd1bc)

    def reboot(self):
        mode = self.word(OBJ+0x8000+0x237c)
        self.registry.clear()
        self.set_mode(0)
        self.write(CACHE+self.delta,0)
        assert self.draw()==self.local
        self.set_mode(mode)

    def draw(self,at=0x1534c):
        self.set(16,OBJ)
        self.set(23,0x14d078+self.delta)
        self.set(22,0x80000002)
        offset = {0x150d4:16,0x1534c:24,0xccd50:16,0xccee8:32,0xcd000:32,0xe3fa8:120}[at]
        self.set(4,STACK+offset)
        self.cpu.mem_write(STACK+offset,bytes(16))
        self.run(at,at+8)
        y,mo,dow,day,h,m,s,ms = struct.unpack('<8H',self.cpu.mem_read(STACK+offset,16))
        assert (y,mo,dow,day,s,ms)==(self.year,12,0,20,42,567)
        return h*60+m


def test(raw,original):
    p = pefile.PE(data=raw)
    assert p.verify_checksum()
    def imports(pe):
        return [(d.dll,x.address,x.ordinal,x.name) for d in pe.DIRECTORY_ENTRY_IMPORT for x in d.imports]
    assert imports(p)==imports(pefile.PE(data=original))+[(b'COREDLL.dll',UTC,25,None)]
    # Only reviewed JAL words may change inside the native code section.
    old = pefile.PE(data=original,fast_load=True).sections[0].get_data()
    code = p.sections[0].get_data()
    diffs = {0x11000+(j&~3) for j,(a,b) in enumerate(zip(old,code)) if a!=b}
    assert diffs == set(READS)|{SAVE}
    checks = []
    for delta in (0,0x2000000):
        vm = Clock(raw,delta)
        def expect(minute,label):
            for at in READS:
                value = vm.draw(at)
                assert value == minute,(label,hex(at),value,minute)
            vm.digits(minute)
            checks.append(dict(delta=delta,scenario=label,expected_minutes=minute))
        expect(933,'original automatic UTC')
        vm.ok(1113)
        expect(1113,'issue 80 manual 18:33 at UTC 15:33')
        vm.utc = vm.local = 934
        expect(1114,'next minute')
        vm.local = 1114
        expect(1114,'CE catches up without double offset')
        vm.ok(1114)
        vm.reboot()
        vm.utc,vm.local = 1360,1360
        expect(100,'restart across midnight')
        vm.set(23,0x14d078+delta)
        vm.set(22,0x80000002)
        vm.run(0xe3fa8,0xe3fec)
        assert (vm.registry['Manual_Time_Hour'],vm.registry['Manual_Time_Minute'])==(1,40)
        reads = vm.reads
        expect(100,'navigation startup receives corrected running time')
        assert vm.reads==reads
        vm.ok(100,False)
        expect(1360,'automatic clears immediately')
        vm.reboot()
        expect(1360,'automatic after restart')
        vm.utc,vm.local = 33,33
        vm.ok(33)
        expect(33,'zero offset')
        vm.ok(1440-267)
        vm.reboot()
        expect(1173,'negative five hours wraps to previous evening')
        vm.ok(378)
        expect(378,'fractional zone replaces earlier correction')
        vm.year=2006
        expect(33,'unsynced UTC')
        vm.year=2026
        expect(378,'sync resumes')
        for bad in (0,0xffff1234,(TAG<<16)+1440):
            vm.record = struct.pack('<II',bad,0xffffffff-bad)
            vm.reboot()
            expect(33,f'invalid persisted value {bad}')
        good = (TAG<<16)+180
        record = struct.pack('<II',good,0xffffffff-good)
        for broken in (record[:4],record+b'X',record[:4]+bytes(4)):
            vm.record=broken
            vm.reboot()
            expect(33,'invalid file '+broken.hex())
        vm.record=record
        vm.set_mode(0)
        vm.reboot()
        expect(33,'automatic ignores stale offset')
        vm.fail=MODE
        vm.ok(213)
        expect(33,'failed native mode change')
        assert vm.errors==['MAX58 clock save failed']
        vm.errors.clear()
        vm.fail='short'
        vm.record=None
        vm.ok(213)
        expect(213,'volatile correction on failed persistence')
        assert vm.errors==['MAX58 clock save failed']
        vm.reboot()
        expect(33,'missing record after restart')
        vm.fail=None
        vm.ok(1440)
        expect(33,'bad hour')
        vm.utc=vm.local=0
        vm.ok(180)
        for minute in range(1440):
            vm.utc=vm.local=minute
            assert vm.draw()==(minute+180)%1440
    return dict(passed=True,physical_tested=False,sha256=sha(raw),scenarios=checks,
                read_site_checks=len(checks)*len(READS),minute_checks=2880,digit_checks=2*len(checks))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage',type=Path)
    args = parser.parse_args()
    app = 'upgrade/Storage Card/System/AppMain.exe'
    stage = args.stage
    raw = (stage/'payload'/app).read_bytes()
    if (stage/'roundtrip').exists():
        assert raw==(stage/'roundtrip'/app).read_bytes()
    report = test(raw,(stage/'prior/AppMain.exe').read_bytes())
    (stage/'clock-verification.json').write_text(json.dumps(report,indent=2))
    print('PASS',report['read_site_checks'],'clock checks and',report['minute_checks'],'minute checks')
