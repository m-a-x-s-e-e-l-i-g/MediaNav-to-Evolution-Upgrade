"""Execute the inserted instructions with simulated CE APIs. No hardware claims."""
import json
import struct
import sys
import zipfile
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_0, UC_MIPS_REG_PC

from diag import FILES, PATH, sha

stage = Path(sys.argv[1])
info = json.loads((stage/'diagnostics.json').read_bytes())
folder = stage/'payload/upgrade'
revision = (folder/'Storage Card/System/Version_Info.txt').read_text()
limit = 3584 if revision == '7.0.6.MAX62' else 2048
tests = []
BASE, STACK, BUF, SHARED = 0x2000000, 0x200f000, 0x2003000, 0x2010000
MASK = 0xffffffff


class Machine:
    def __init__(self,index,real_queue=False):
        file = folder/list(FILES)[index]
        raw = file.read_bytes()
        self.meta = info[file.name]
        assert sha(raw)==self.meta['output']
        if (stage/'roundtrip'/file.relative_to(stage/'payload')).exists():
            assert (stage/'roundtrip'/file.relative_to(stage/'payload')).read_bytes()==raw
        pe = pefile.PE(data=raw,fast_load=True)
        self.pe = pe
        self.u = u = Uc(UC_ARCH_MIPS,UC_MODE_MIPS32|UC_MODE_LITTLE_ENDIAN)
        b = pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(b,pe.OPTIONAL_HEADER.SizeOfImage)
        u.mem_write(b,pe.get_memory_mapped_image())
        u.mem_map(BASE,0x40000)
        self.hooks = {}
        self.events = []
        self.setter_calls = []
        self.err = 123
        self.tick = 100
        self.bias = -180
        self.data = b''
        self.closed = 0
        self.api = {int(k):v for k,v in self.meta['apis'].items()}
        for number,addr in self.api.items():
            dest = BASE+number*4
            self.write(addr,dest)
            self.hook(dest,lambda k=number:self.ce(k))
        if index==0:
            self.hook(0x10013000,lambda:self.ret(6))
            if not real_queue:
                self.hook(0x1000c800,self.enqueue)
        elif index==2:
            assert 'DbgDebugPrint' in pe.get_data(0xa3f040-b,40).decode('utf-16le')
            self.write(0xb27100,BASE+0x2000)
            self.hook(BASE+0x2000,self.emit)
        else:
            self.write(0x135000,BASE+0x2000)
            self.hook(BASE+0x2000,self.emit)

    def hook(self,addr,fn):
        self.u.hook_add(UC_HOOK_CODE,lambda *_:fn(),begin=addr,end=addr)

    def reg(self,n):
        return self.u.reg_read(UC_MIPS_REG_0+n)

    def set(self,n,v):
        self.u.reg_write(UC_MIPS_REG_0+n,v&MASK)

    def write(self,addr,v):
        self.u.mem_write(addr,struct.pack('<I',v&MASK))

    def read(self,addr):
        return struct.unpack('<I',self.u.mem_read(addr,4))[0]

    def ret(self,value):
        self.set(2,value)
        self.u.reg_write(UC_MIPS_REG_PC,self.reg(31))

    def emit(self):
        assert self.reg(4)==0x4d584404 and self.reg(5)==59
        self.events.append((self.reg(6),self.reg(7),self.read(self.reg(29)+16)))
        self.err = 777
        self.ret(1)

    def enqueue(self):
        assert self.reg(4)==59
        if self.read(SHARED+16):
            self.events.append((self.reg(5),self.reg(6),self.reg(7)))
        self.err = 999
        self.ret(1)

    def ce(self,k):
        a,b,c,d = [self.reg(j) for j in range(4,8)]
        if k==516:
            return self.ret(self.err)
        if k==517:
            self.err = a
        elif k==535:
            return self.ret(self.tick)
        elif k==27:
            self.write(a,self.bias)
        elif k in (23,25):
            self.write(a+8,(33<<16)+(15 if k==25 else 18))
        elif k==168:
            assert self.u.mem_read(a,len(PATH)*2+2)==(PATH+'\0').encode('utf-16le')
            assert (b,c,d,self.read(self.reg(29)+16))==(0x80000000,3,0,3)
            if type(self.data)==int:
                self.err = self.data
                return self.ret(-1)
            return self.ret(47)
        elif k==170:
            assert a==47 and c==limit+1
            if self.data is None:
                self.err = 30
                return self.ret(0)
            self.u.mem_write(b,self.data[:c])
            self.write(d,min(len(self.data),c))
            return self.ret(1)
        elif k==553:
            assert a==47
            self.closed += 1
        else:
            raise AssertionError(k)
        self.ret(0)

    def start(self,pc,stop):
        self.set(29,STACK)
        self.u.emu_start(pc,stop,count=1500000)
        assert self.u.reg_read(UC_MIPS_REG_PC)==stop
        assert self.reg(29)==STACK

    def call(self,site,*args):
        for j,v in enumerate(args):
            self.set(4+j,v)
        preserved = [self.reg(x) for x in range(16,24)]
        self.start(site,site+8)
        assert preserved==[self.reg(x) for x in range(16,24)]
        return self.reg(2)


def worker():
    m = Machine(0)
    m.set(17,SHARED)
    m.set(21,SHARED)
    m.call(0x1000dd04,59,1104,0,7)
    assert not m.events and m.read(SHARED+0x22840)==1
    m.write(SHARED+16,1)
    m.err = 13
    m.call(0x10011e58,2)
    assert m.err==13 and m.events==[(1099,0,0),(1304,100,1),(1204,0,7)],m.events
    m.events.clear()
    m.call(0x10011db4,2)
    assert not m.events
    m.tick += 60000
    m.call(0x10011db4,2)
    assert m.events[0]==(1099,0,0)
    m.call(0x1000dd04,59,1104,-180,0)
    assert m.events[-1]==(1104,-180&MASK,0)
    m.call(0x1000dd04,59,999,44,55)
    assert m.events[-1]==(999,44,55)
    tests.append('Disabled queue, pre-USB clock snapshot, live events, replay and scan interval')
    stock = '[device]\r\ntype="lge_ulc"\r\n'
    override = '[modules]\nIOS_TIME_SYNCHRONIZER = "EMPTY_OS_TIME_SYNCHRONIZER"\n'
    region = '[regional.time_timezone_sync]\n enabled = 0 ;disabled'
    for data,expected in [
        (stock.encode(),(0,1)),(2,(1,2)),(5,(1,5)),(None,(2,30)),
        (b'A'*(limit+1),(3,limit+1)),(b'X'*limit,(0,128)),(b'',(0,0)),
        (b'\xff\xfeX',(0,256)),(b'[device]\ntype=bad',(0,3)),
        (b'[device]\ntype=lge_ulc\ntype=x',(0,67)),
        ((stock+override+region).encode('utf-16'),(0,41)),
        ((stock+override.replace('EMPTY','WIN32')+region.replace('0','1')).upper().encode('utf-8-sig'),(0,21)),
        (b';[device]\ntype=lge_ulc\n#secret\n[other]\nenabled=1',(0,0)),
        (b'[modules]\nIOS_TIME_SYNCHRONIZER=other',(0,12)),
        (b'[regional.time_timezone_sync]\nenabled=?',(0,48))]:
        m.events.clear()
        before = m.closed
        m.data = data
        m.call(0x10011e58,2)
        assert m.events[0]==(1099,*expected),(data,m.events[0])
        assert m.closed-before==int(type(data)!=int)
        assert not any(m.u.mem_read(0x100cf100,0xf00 if limit==3584 else 0xa00))
    tests.append('15 SYS.TXT fixtures including UTF-16LE, BOM, missing, denied, truncated, duplicate and override')


def micom():
    for site,entry,event in [(0x254f4,0x4a110,1104),(0x255b8,0x4a100,1105),(0x2567c,0x4a0f0,1106)]:
        m = Machine(1)
        m.bias = 0
        def native():
            addr = m.reg(4)
            m.setter_calls.append(addr)
            m.err = 87
            m.set(3,1234)
            m.ret(ok)
        m.hook(entry,native)
        for ok in (0,1):
            m.events.clear()
            # Simulate the original caller's delay slot to locate the argument.
            m.set(29,STACK)
            m.set(4,BUF)
            m.u.emu_start(site+4,site+8,count=1)
            arg = m.reg(4)
            m.write(arg,0)
            m.write(arg+8,(33<<16)+15)
            assert m.call(site,BUF)==ok and m.reg(3)==1234 and m.err==87
            assert m.setter_calls[-1]==arg
            assert m.events==[(event,0 if event==1104 else (33<<16)+15,0 if ok else 87),
                              (event+10,0,0),(event+20,(33<<16)+15,(33<<16)+18)],m.events
        assert len(m.setter_calls)==2
    tests.append('MicomManager zone reset, UTC and local setters, success and failure, preserved return and last error')



def navigation():
    m = Machine(2)
    u = m.u
    with zipfile.ZipFile(folder/'Storage Card4/NNG/data.zip') as archive:
        assert 'IOS_TIME_SYNCHRONIZER="WIN32_OS_TIME_SYNCHRONIZER"' in archive.read('config/devices/lge_ulc.ini').decode('utf-16')
        assert '[regional.time_timezone_sync]\nenabled=1' in archive.read('project_config/lg_renault.ini').decode('utf-16').replace('\r','')
    m.set(8,BASE+0x1010)
    m.hook(BASE+0x1010,lambda:m.ret(obj))
    for mode,vt in enumerate((0,0x92c340,0x92c330,BUF+80)):
        obj = BUF if vt else 0
        m.write(BUF,vt)
        m.set(8,BASE+0x1010)
        assert m.call(0x63fe44)==obj
        assert m.events[-1]==(1100,mode,0),m.events
    tests.append('Provider lookup, missing, Win32, empty and unrecognized')
    m.write(0x9690f0,BASE+0x1100)
    m.write(0x9690f4,BASE+0x1110)
    m.hook(0x21e638,lambda:m.ret(1))
    def utc():
        u.mem_write(m.reg(5),struct.pack('<8H',2026,12,0,20,15,33,40,562))
        m.ret(1)
    def zone():
        m.setter_calls.append('zone')
        assert m.read(m.reg(4))==expected and not any(u.mem_read(m.reg(4)+4,168))
        m.err = 87
        m.ret(zone_ok)
    def clock():
        m.setter_calls.append('time')
        assert m.read(m.reg(4)+8)==(33<<16)+15
        m.err = 5
        m.ret(time_ok)
    def stop():
        u.emu_stop()
    m.hook(0x6fdeb0,utc)
    m.hook(BASE+0x1100,zone)
    m.hook(BASE+0x1110,clock)
    m.hook(BASE+0x1120,lambda:m.ret(1))
    m.hook(0x71d3fc,lambda:m.ret(1))
    m.hook(0x63ff84,stop)
    m.hook(0x63ffd8,stop)
    for name,bias,dst,zone_ok,time_ok,empty in [
            ('UTC+3',-180,0,1,1,0),('UTC+2 plus summer hour',-120,-60,1,1,0),
            ('UTC',0,0,1,1,0),('zone rejected',-180,0,0,1,0),
            ('UTC rejected',-180,0,1,0,0),('empty provider',-180,0,1,1,1)]:
        expected = (bias+dst)&MASK
        m.events.clear()
        m.setter_calls.clear()
        selected,method = BUF+0x800,BUF+0x900
        m.set(29,STACK)
        m.set(16,selected)
        m.set(22,method)
        m.write(selected+4,bias)
        m.write(selected+8,dst)
        m.write(selected+12,bool(dst))
        m.write(method,0x92c330 if empty else 0x92c340)
        m.write(method+4,BUF+0xa00)
        m.write(BUF+0xa30,BASE+0x1120)
        u.emu_start(0x63ff30,0,count=5000)
        ok = empty or (zone_ok and time_ok)
        assert u.reg_read(UC_MIPS_REG_PC)==(0x63ffd8 if ok else 0x63ff84)
        assert m.setter_calls==([] if empty else ['zone']+(['time'] if zone_ok else []))
        assert m.events[-1]==(1101,expected,ok),m.events
        if not empty:
            assert m.events[0]==(1102,expected,0 if zone_ok else 87)
            if zone_ok:
                assert m.events[3]==(1103,(33<<16)+15,0 if time_ok else 5)
        tests.append('Navigation '+name)



def transport():
    from decode_clock import decode
    m = Machine(0,True)
    m.write(0x100cc000,SHARED)
    m.write(0x100cc004,44)
    m.set(17,SHARED)
    m.pe.parse_data_directories(directories=[1])
    for dll in m.pe.DIRECTORY_ENTRY_IMPORT:
        for imp in dll.imports:
            if imp.ordinal in (516,517,535,497,556):
                m.write(imp.address,BASE+imp.ordinal*4)
    for num in (497,556):
        m.hook(BASE+num*4,lambda:m.ret(0))
    def emit(event,value,result):
        for j,x in enumerate((0x4d584404,59,event,value)):
            m.set(4+j,x)
        m.write(STACK+16,result)
        m.set(31,BASE+0x2800)
        m.start(0x1000dc00,BASE+0x2800)
        assert m.reg(2)==1
    emit(1102,-180,0)
    assert m.read(SHARED+12)==0 and m.read(SHARED+0x22820)==1
    m.write(SHARED+16,1)
    m.data=b'[device]\ntype=lge_ulc\n[other]\nkey=PRIVATE'
    m.call(0x10011e58,2)
    emit(1104,0,5)
    emit(1124,15+33*65536,18+33*65536)
    assert m.read(SHARED+12)==5
    lines = [f'MAXmade {revision} diagnostics','9\t2\t4\t0\t0\t0\tPRIVATE']
    for slot in range(5):
        data = m.u.mem_read(SHARED+0x100+544*slot,544)
        assert not any(data[24:])
        lines.append('%u\t%u\t%u\t%u\t%u\t%u\t'%struct.unpack_from('<6I',data))
    for encoding in ('utf-16','utf-8-sig'):
        output = list(decode('\r\n'.join(lines).encode(encoding)))
        assert len(output)==4 and 'device=lge_ulc' in output[0],output
        assert 'snapshot #1' in output[1] and '-180 min, accepted' in output[1]
        assert 'failed (CE 5)' in output[2] and 'UTC 15:33, local 18:33' in output[3]
        assert 'PRIVATE' not in str(output)
    tests.append('Original CmnDll control and queue, replay, signed bias, CE errors, extracted clock-only report')



def tables():
    from debug_image import reloc_records
    for name,(start,_) in FILES.items():
        path = folder/name
        pe = pefile.PE(str(path),fast_load=True)
        base = pe.OPTIONAL_HEADER.ImageBase
        records = {r+base:(k,x) for r,k,x in reloc_records(pe)}
        pdata = pe.OPTIONAL_HEADER.DATA_DIRECTORY[3]
        rows = info[path.name]['rows']
        offset = base+pdata.VirtualAddress+pdata.Size-20*len(rows)
        for row in rows:
            assert list(struct.unpack('<5I',pe.get_data(offset-base,20)))==row
            for field in (0,4,16):
                assert records[offset+field][0]==3
            offset += 20
            for a in range(row[0],row[1],4):
                word = pe.get_dword_at_rva(a-base)
                if word>>26 in (2,3):
                    assert records[a][0]==5
                if records.get(a,(0,))[0]==4:
                    assert word>>26==15 and records[a+4][0]==2
                    assert pe.get_dword_at_rva(a-base+4)&65535==records[a][1]
        sites = [a for a,(kind,_) in records.items() if kind==5 and a<start
                 and start<=((a&0xf0000000)|((pe.get_dword_at_rva(a-base)&0x3ffffff)*4))<start+0x8000]
        assert len(sites)==(4 if path.name=='nngnavi.exe' else 3),sites
    tests.append('Hook, function table, absolute jump and split-address relocation records')


if __name__=='__main__':
    tables()
    worker()
    micom()
    navigation()
    transport()
    result = dict(passed=True,checks=tests,hardware_tested=False,
                  sha256={k:v['output'] for k,v in info.items()})
    print(json.dumps(result,indent=2))
    (stage/'diag-verification.json').write_text(json.dumps(result,indent=2))
