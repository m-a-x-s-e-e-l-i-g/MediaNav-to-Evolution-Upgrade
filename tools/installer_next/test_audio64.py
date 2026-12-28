"""MIPS tests of the shipped MicomManager at the command and CE wait boundaries."""
import json
import struct
import sys
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
from unicorn.mips_const import (UC_MIPS_REG_A0, UC_MIPS_REG_V0, UC_MIPS_REG_PC,
                                UC_MIPS_REG_RA, UC_MIPS_REG_SP, UC_MIPS_REG_S0)
from debug_image import sha
from package_max16 import write
from audio64 import SETTERS, TICK

OBJ, UI, CMD, MSG, STOP = 0x200000,0x210000,0x220000,0x230000,0x240000
WAIT,GET,SET,DEBUG = 0x250000,0x250004,0x250008,0x25000c
PREFS = bytes([123,133,126,129,130])
ORDER = (1,0,2,3,4)
EXPECTED = [(32+k,PREFS[j]) for k,j in enumerate(ORDER)]


class Fixture:
    def __init__(self,image,logging=True):
        self.uc = Uc(UC_ARCH_MIPS,UC_MODE_MIPS32|UC_MODE_LITTLE_ENDIAN)
        self.uc.mem_map(0x10000,0x500000)
        self.uc.mem_write(0x10000,image)
        self.logging = logging
        self.events,self.sends,self.waits = [],[],[]
        self.fail = set()
        self.error = 37
        for addr,ptr in [(OBJ+12,UI),(0x64828,OBJ),(0x648e4,CMD),(MSG,0x200),
                         (0x62048,WAIT),(0x62014,GET),(0x135004,SET),(0x135000,DEBUG)]:
            self.word(addr,ptr)
        self.uc.mem_write(0x6767b,PREFS)
        self.uc.mem_write(UI+0xaf4,PREFS)
        self.uc.hook_add(UC_HOOK_CODE,self.trace)

    def word(self,addr,value):
        self.uc.mem_write(addr,struct.pack("<I",value))

    def read(self,addr):
        return struct.unpack("<I",self.uc.mem_read(addr,4))[0]

    def trace(self,uc,pc,n,data):
        if pc not in (0x28588,WAIT,GET,SET,DEBUG,0x11fac,0x14db0,0x49d60,0x49dd0,0x49de0,0x49dc0):
            return
        reg = uc.reg_read
        sp = reg(UC_MIPS_REG_SP)
        a,b,c,d = [reg(UC_MIPS_REG_A0+j) for j in range(4)]
        result = 0
        if pc==0x28588:
            ptr = self.read(sp+16)
            size = uc.mem_read(sp+20,1)[0]
            assert a==0x64b44 and c==1
            if d==255:
                assert b==1 and not ptr and not size
            else:
                assert b==5 and size==1 and d in (19,32,33,34,35,36)
            self.sends.append((d,uc.mem_read(ptr,1)[0] if ptr else None))
        elif pc==WAIT:
            code = self.sends[-1][0]
            assert b==(150 if code==255 else 100)
            self.waits.append(b)
            result = 258 if code in self.fail else 0
        elif pc==GET:
            result = self.error
        elif pc==SET:
            self.error = a
        elif pc==DEBUG:
            self.error = 999
            if a==0x4d584403:
                result = int(self.logging)
            else:
                assert self.logging and a==0x4d584404 and b==4 and not d
                self.events.append((c,self.read(sp+16)))
        uc.reg_write(UC_MIPS_REG_V0,result)
        uc.reg_write(UC_MIPS_REG_PC,reg(UC_MIPS_REG_RA))

    def invoke(self,pc,*args):
        u = self.uc
        saved = {UC_MIPS_REG_S0+j:0x1010+j for j in range(8)}
        saved[UC_MIPS_REG_SP] = 0x400000
        for reg,value in saved.items():
            u.reg_write(reg,value)
        for k,arg in enumerate(args):
            u.reg_write(UC_MIPS_REG_A0+k,arg)
        u.reg_write(UC_MIPS_REG_RA,STOP)
        u.emu_start(pc,STOP,count=40000)
        assert u.reg_read(UC_MIPS_REG_PC)==STOP
        assert all(u.reg_read(k)==v for k,v in saved.items())
        assert self.error==37 and len(self.sends)==len(self.waits)

    def tick(self,n=1):
        extra = []
        for _ in range(n):
            start = len(self.sends)
            self.invoke(0x25ef0,1,0x113,1,0)
            batch = self.sends[start:]
            if self.read(CMD+196):
                assert not batch
                continue
            if 255 in self.fail:
                assert batch==[(255,None)]*3
                continue
            assert batch[0]==(255,None)
            assert len(batch)<=4 and len(set(batch[1:]))<=1
            extra.extend(batch[1:])
        return extra

    def notify(self,diag=0):
        self.word(MSG,0x50200 if diag else 0x200)
        self.word(MSG+4,diag)
        self.invoke(0x1358c,OBJ,MSG)

    def unchanged(self):
        assert self.uc.mem_read(0x6767b,5)==self.uc.mem_read(UI+0xaf4,5)==PREFS


def verify(stage,folder="roundtrip"):
    checks = []
    def passed(name):
        checks.append(name)
        print("PASS",name)

    raw = (stage/folder/"upgrade/Storage Card/System/MicomManager.exe").read_bytes()
    recipe = json.loads((stage/"audio64.json").read_bytes())
    assert sha(raw)==recipe["sha256"]
    pe = pefile.PE(data=raw)
    assert pe.verify_checksum() and pe.OPTIONAL_HEADER.ImageBase==0x10000
    image = pe.get_memory_mapped_image()
    for pc in (*SETTERS,TICK,0x13738,0x13868):
        assert struct.unpack_from("<I",image,pc-65536)[0]==0x0c000000 | (recipe["sites"][hex(pc)]>>2)
    passed("MIPS image checksum and eight call sites")
    f = Fixture(image)
    f.notify()
    assert f.sends[1:]==EXPECTED and not f.tick(2)
    assert f.tick(20)==EXPECTED and f.events==[(420+j,1) for j in range(5)]
    f.unchanged()
    passed("One delayed replay of five non-default values after boot, no periodic writes")
    f = Fixture(image,False)
    f.fail.add(255)
    assert not f.tick(5)
    f.fail.clear()
    assert f.tick(12)==EXPECTED and not f.events
    f.unchanged()
    passed("No sends on failed heartbeat, successful recovery even without notification or logging")
    for index,(code,value) in enumerate(EXPECTED):
        f = Fixture(image)
        f.fail.add(code)
        f.notify()
        assert f.sends.count((code,value))==3 and f.events==[(410+index,0)]
        f.fail.clear()
        assert f.tick(12)==EXPECTED and (420+index,1) in f.events
        f.unchanged()
        passed(f"Native timeout on 0x{code:02x} logged, value reapplied after recovery")
    f = Fixture(image)
    f.fail.update(range(32,37))
    assert f.tick(40)==[x for x in EXPECTED for _ in range(6)]
    assert f.events==[(420+j,0) for j in range(5) for _ in range(2)]
    assert not f.tick(10)
    f.unchanged()
    passed("Persistent failure exhausts two bounded send groups per control")
    f = Fixture(image)
    f.tick(2)
    f.invoke(0x12a54,OBJ,0x80,0)
    assert not f.tick(3)
    f.invoke(0x12a54,OBJ,0x79,125)
    f.invoke(0x12a54,OBJ,0x7e,0)
    assert f.tick(8)==[(32,125)]+EXPECTED[1:]
    passed("Pause during editing and use the updated balance after OK")
    f.fail.add(33)
    f.invoke(0x12a54,OBJ,0x78,130)
    assert f.events[-1]==(411,0)
    f.fail.clear()
    assert not f.tick() and f.tick(6)==[(33,130)]
    passed("A later fader failure schedules only the affected control")
    f = Fixture(image)
    f.tick(10)
    f.invoke(0x12a54,OBJ,0x80,0)
    f.fail.add(34)
    f.invoke(0x12a54,OBJ,0x7a,132)
    assert f.events[-1]==(412,0) and not f.tick(4)
    f.fail.clear()
    f.invoke(0x12a54,OBJ,0x7f,0)
    assert f.tick(8)==[EXPECTED[2]]
    f.unchanged()
    passed("Cancel during a pending bass retry restores the previous value")
    f = Fixture(image)
    f.tick(2)
    f.fail.add(32)
    assert f.tick()==[EXPECTED[0]]*3
    f.fail.clear()
    assert not f.tick() and f.tick(15)==EXPECTED
    assert f.events[:2]==[(420,0),(420,1)]
    f.unchanged()
    passed("Replay timeout backs off, recovers and stops after success")
    f = Fixture(image)
    f.word(0x64828,0)
    assert not f.tick(5)
    f.word(0x64828,OBJ)
    f.word(OBJ+12,0)
    assert not f.tick(5)
    f.word(OBJ+12,UI)
    assert f.tick(10)==EXPECTED
    passed("Delay until both the audio object and shared settings are available")
    f = Fixture(image)
    f.notify(0x55)
    assert f.sends==[(k,128) for k in range(32,37)] and not f.tick(10)
    f.notify(0xaa)
    assert f.sends[-5:]==EXPECTED and f.tick(12)==EXPECTED
    f.unchanged()
    passed("Diagnostic centering remains temporary until diagnostic stop")
    f = Fixture(image)
    f.word(CMD+196,1)
    assert not f.tick(4)
    f.word(CMD+196,0)
    f.uc.mem_write(UI+0xaf5,b'\x82')
    f.uc.mem_write(UI+0xaf4,b'\xff')
    f.uc.mem_write(0x6767b,b'\xff')
    assert f.tick(10)==EXPECTED[2:] and f.events[:2]==[(420,2),(421,2)]
    passed("Suppress test mode, invalid range and inconsistent preferences")
    if folder=="roundtrip":
        write(stage/"audio-verification.json",dict(passed=True,cases=len(checks),checks=checks,
              micom_sha256=sha(raw),physical_tested=False,
              scope="MIPS MicomManager, simulated CE calls, manager timer, transport and wait events"))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    verify(Path(sys.argv[1]))
