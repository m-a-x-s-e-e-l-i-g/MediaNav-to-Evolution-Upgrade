"""Run the actual panel, timer, command and packet routines against a simulated CE host."""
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
from build_issue56_repair import ROOT
from micom67 import TIMER

PANEL, PARENT, CMD, MGR, STOP = 0x200000,0x210000,0x220000,0x230000,0x240000
WAIT, GET, SET, DEBUG, ATTR, TICK = range(0x250000,0x250018,4)
READS = [(13,6,2),(13,14,1),(13,76,1),(1,204,1),(13,15,2),(13,13,1),
         (6,7,5),(13,22,10),(1,202,1),(1,203,1),(1,222,1)]
PATH = "upgrade/Storage Card/System/MicomManager.exe"


class Fixture:
    def __init__(self,image,logging=True):
        self.u = Uc(UC_ARCH_MIPS,UC_MODE_MIPS32|UC_MODE_LITTLE_ENDIAN)
        self.u.mem_map(0x10000,0x500000)
        self.u.mem_write(0x10000,image)
        self.logging = logging
        self.reads,self.writes,self.waits,self.events = [],[],[],[]
        self.labels,self.disabled = {},set()
        self.config = b"\x95\x92"
        self.timer = self.no_timer = self.fail = self.reject = self.ignore = False
        self.malformed = None
        self.error = 37
        self.size = 0
        self.locks = 0
        for addr,ptr in [(PARENT+12,7),(0x6481c,0),(0x685fc,PARENT),(0x64a24,MGR),
                         (0x648e4,CMD),(0x62048,WAIT),(0x62014,GET),(0x135004,SET),
                         (0x135000,DEBUG),(0x62104,ATTR),(0x620e0,TICK)]:
            self.word(addr,ptr)
        self.u.hook_add(UC_HOOK_CODE,self.trace)

    def word(self,addr,value):
        self.u.mem_write(addr,struct.pack("<I",value))

    def read(self,addr):
        return struct.unpack("<I",self.u.mem_read(addr,4))[0]

    def trace(self,u,pc,n,data):
        if pc not in (0x4a49c,0x49e40,0x49e10,0x49e00,0x4a290,0x3f6bc,0x4a260,
                      0x4a220,0x49f60,0x4a3f4,0x49d60,0x49d90,0x49d80,0x28588,
                      0x28994,0x4a48c,0x49de0,0x49dd0,0x49dc0,WAIT,GET,SET,DEBUG,ATTR,TICK):
            return
        reg = u.reg_read
        sp = reg(UC_MIPS_REG_SP)
        a,b,c,d = [reg(UC_MIPS_REG_A0+j) for j in range(4)]
        result = 1
        if pc==0x4a49c:
            self.size = a
            u.mem_write(PANEL,b"\xa5"*(a+8))
            result = PANEL
        elif pc==0x49e40:
            result = 77
        elif pc==0x4a290:
            u.mem_write(a,bytes([b&255])*c)
            result = a
        elif pc==0x3f6bc:
            result = 0x100+self.read(sp+16)
        elif pc==0x4a260:
            if not b:
                self.disabled.add(a-0x100)
        elif pc==0x4a220:
            self.labels[a-0x100] = bytes(u.mem_read(b,80)).decode("utf-16le",errors="replace").split("\0")[0]
        elif pc==0x49f60:
            u.mem_write(a,b"\0\0")
        elif pc==0x4a3f4:
            assert a==self.read(0x64820)
        elif pc==0x49d90:
            assert (a,b,c,d)==(77,TIMER,160,0) and not self.timer
            self.timer = not self.no_timer
            result = b if self.timer else 0
        elif pc==0x49d80:
            assert (a,b)==(77,TIMER)
            self.timer = False
        elif pc==0x49dd0:
            self.locks += 1
        elif pc==0x49dc0:
            self.locks -= 1
        elif pc==0x28588:
            assert a==0x64b44 and self.locks==1
            ptr = self.read(sp+16)
            assert u.mem_read(sp+20,1)[0]==(4 if c==5 else 4+d)
            key = (b,self.read(ptr),d)
            self.writing = c==6
            if self.writing:
                assert key==(13,6,2)
                self.writes.append(bytes(u.mem_read(ptr+4,d)))
            else:
                assert c==5 and key in READS,key
                self.reads.append(key)
        elif pc==WAIT:
            self.waits.append(b)
            if self.writing:
                if not self.reject and not self.ignore:
                    self.config = self.writes[-1]
                result = 258 if self.reject else 0
            else:
                result = 258 if self.fail else 0
        elif pc==0x28994:
            key = self.reads[-1]
            payload = self.config if key==READS[0] else bytes(key[2])
            if self.malformed is not None:
                payload = b"\xaa"*self.malformed
            self.word(b,0x00021d00 | len(payload)<<24)
            u.mem_write(b+4,payload[:136])
            result = b
        elif pc==0x4a48c:
            assert c<=140
            u.mem_write(a,bytes(u.mem_read(b,c)))
            result = a
        elif pc==GET:
            result = self.error
        elif pc==SET:
            self.error = a
        elif pc==DEBUG:
            self.error = 999
            if a==0x4d584403:
                result = int(self.logging)
            else:
                assert self.logging and a==0x4d584404 and b==4
                self.events.append((c,d,self.read(sp+16)))
        elif pc==ATTR:
            result = getattr(self,"attrs",[0]).pop(0)
        elif pc==TICK:
            result = 42
        u.reg_write(UC_MIPS_REG_V0,result)
        u.reg_write(UC_MIPS_REG_PC,reg(UC_MIPS_REG_RA))

    def call(self,pc,*args):
        u = self.u
        saved = {UC_MIPS_REG_S0+j:0x1010+j for j in range(8)}
        saved[UC_MIPS_REG_SP] = 0x400000
        for reg,value in saved.items():
            u.reg_write(reg,value)
        for k,arg in enumerate(args):
            u.reg_write(UC_MIPS_REG_A0+k,arg)
        u.reg_write(UC_MIPS_REG_RA,STOP)
        self.word(0x400010,0)
        u.emu_start(pc,STOP,count=100000)
        assert u.reg_read(UC_MIPS_REG_PC)==STOP
        assert all(u.reg_read(k)==v for k,v in saved.items())
        assert not self.locks and self.error==37
        assert bytes(u.mem_read(PANEL+self.size,8))==b"\xa5"*8

    def msg(self,kind,value=0):
        self.call(0x44d5c,PANEL,77,kind,value)

    def open(self):
        self.call(0x475e4,PARENT,5)
        assert self.read(0x68600)==PANEL and self.read(PANEL)==0x5eb54
        self.msg(1)
        assert self.read(MGR+16)==77

    def tick(self):
        assert self.timer
        start = len(self.waits)
        self.msg(0x113,TIMER)
        assert sum(self.waits[start:])<=300


def verify(stage,folder="roundtrip"):
    checks = []
    def passed(name):
        checks.append(name)
        print("PASS",name)
    raw = (stage/folder/PATH).read_bytes()
    assert sha(raw)==json.loads((stage/"micom67.json").read_bytes())["sha256"]
    pe = pefile.PE(data=raw)
    assert pe.verify_checksum() and pe.OPTIONAL_HEADER.ImageBase==0x10000
    image = pe.get_memory_mapped_image()
    stable = (ROOT/"build/max57-stable-video-01/roundtrip"/PATH).read_bytes()
    old = pefile.PE(data=stable).get_memory_mapped_image()
    assert image[0x4db0:0x5604]==old[0x4db0:0x5604]
    baseline = Fixture(old)
    baseline.fail = True
    baseline.open()
    assert len(baseline.reads)==33 and sum(baseline.waits)==4500
    passed("MAX57 control runs all 33 timed-out waits during creation, 4500 ms requested")
    f = Fixture(image)
    f.open()
    assert f.size==192 and not f.reads and not f.writes and f.timer
    f.msg(0x113,1000)
    for code in range(0x48,0x5f):
        f.msg(0x111,code)
    assert not f.reads and not f.writes
    passed("Parent button 5 creates the panel without reads, ignores parent timer and blocks early toggles")
    for k,key in enumerate(READS):
        f.tick()
        assert f.reads==READS[:k+1] and not f.writes
        assert f.events[-2:]==[(0x80000000+430+k,key[2],0),(430+k,key[2],key[2])]
    assert not f.timer and f.labels[0x56]=="RVC Off"
    f.msg(0x113,TIMER)
    assert len(f.reads)==11
    passed("All eleven native helpers execute separately, ordered telemetry, no repeat after completion")
    f.msg(0x111,0x56)
    assert f.writes==[b"\x95\x96"] and f.labels[0x56]=="RVC On" and f.reads[-1]==READS[0]
    f.msg(0x111,0x56)
    assert f.writes[-1]==b"\x95\x92" and f.labels[0x56]=="RVC Off"
    passed("RVC on and off send only the native bit change and show the simulated MCU readback")
    f.ignore = True
    f.msg(0x111,0x56)
    assert f.labels[0x56]=="RVC Off"
    f.reject = True
    f.msg(0x111,0x56)
    assert len(f.writes)==6 and f.labels[0x56]=="RVC Off"
    passed("Ignored or unacknowledged writes do not imply successful camera activation")
    f = Fixture(image,False)
    f.open()
    f.fail = True
    for _ in READS:
        f.tick()
    assert not f.events and not f.timer and len(f.waits)==22 and f.labels[0x56]=="RVC ?"
    for code in range(0x48,0x5f):
        f.msg(0x111,code)
    assert not f.writes
    passed("All reads time out with logging off, bounded per dispatch and no writes from unknown state")
    for length in (0,1,3,10,136,255):
        f = Fixture(image)
        f.open()
        f.malformed = length
        f.tick()
        f.msg(0x111,0x56)
        assert not f.writes and f.labels[0x56]=="RVC ?" and f.read(PANEL+16)&65535==0
        passed(f"Invalid D:06 reply of {length} bytes rejected before copy")
    f = Fixture(image)
    f.open()
    f.tick()
    f.fail = True
    f.msg(0x111,0x56)
    f.msg(0x111,0x56)
    assert len(f.writes)==1 and f.labels[0x56]=="RVC ?"
    passed("Missing post-write readback invalidates the displayed state and blocks a second write")
    f.msg(2)
    assert not f.timer and f.read(MGR+16)==0
    count = len(f.reads)
    f.msg(0x113,TIMER)
    assert len(f.reads)==count
    passed("Closing mid-refresh cancels the timer, preserves native cleanup and ignores a late tick")
    for prior in (b"\x00\x00",b"\xff\xff",b"\x73\x80",b"\x9c\x0f"):
        f = Fixture(image,False)
        f.config = prior
        f.open()
        f.tick()
        f.msg(0x111,0x56)
        expected = bytes((prior[0],prior[1]^4))
        assert f.writes==[expected] and not f.events
        # A fresh UI instance receives only the simulated MCU state.
        fresh = Fixture(image)
        fresh.config = f.config
        fresh.open()
        fresh.tick()
        assert fresh.labels[0x56]==("RVC On" if expected[1]&4 else "RVC Off")
        assert not fresh.writes
    passed("Four configuration patterns preserve the other 15 bits, fresh UI reads simulated state without writes")
    f = Fixture(image)
    f.open()
    f.tick()
    f.fail = True
    f.tick()
    f.tick()
    f.fail = False
    f.msg(0x111,0x56)
    assert f.writes==[b"\x95\x96"] and f.labels[0x56]=="RVC On"
    passed("Missing UI and BOSE replies do not prevent RVC when D:06 remains available")
    f = Fixture(image)
    f.open()
    f.tick()
    f.malformed = 2
    f.tick()
    saved = bytes(f.u.mem_read(PANEL+20,4))
    f.tick()
    assert bytes(f.u.mem_read(PANEL+20,4))==saved
    f.msg(0x111,0x5e)
    assert not f.writes
    passed("Two-byte replies to one-byte UI and BOSE reads leave the next control intact and BOSE blocked")
    f = Fixture(image)
    f.no_timer = True
    f.open()
    assert not f.timer and f.reads==READS[:1] and not f.writes
    passed("Timer unavailable falls back to one configuration query")
    f = Fixture(image)
    f.attrs = [0xffffffff,0]
    f.open()
    f.tick()
    assert 0x56 in f.disabled
    passed("Restricted activation file keeps the native RVC control disabled")
    f = Fixture(image)
    f.word(CMD+196,1)
    f.open()
    f.tick()
    f.msg(0x111,0x56)
    assert not f.reads and not f.writes
    passed("Native blocked transport stays blocked")
    if folder=="roundtrip":
        write(stage/"micom-verification.json",dict(passed=True,cases=len(checks),checks=checks,
              micom_sha256=sha(raw),physical_tested=False,
              scope="MIPS MicomManager with simulated WinCE, read replies, waits and storage"))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    verify(Path(sys.argv[1]))
