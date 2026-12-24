"""Exercise actual CE MIPS code, replacing only OS and device calls."""
import io, json, struct, subprocess
from build_browser import OUT, D, ROOT, sha, pefile
from verify_usb_input_safety import relocated
from PIL import Image
from imageio_ffmpeg import get_ffmpeg_exe
from unicorn import Uc,UC_ARCH_MIPS,UC_MODE_MIPS32,UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_PC,UC_MIPS_REG_0

G=0x40000000
STOP=G+0x100
STACK=G+0x1ff000
PATH=G+0x1000
DLG=G+0x4000
SRC=G+0x10000
COPY=G+0xb0000
def wide(s):return (s+'\0').encode('utf-16le')
class VM:
    def __init__(self,name,delta,out=OUT):
        self.delta=delta
        raw=(out/name).read_bytes()
        meta=json.loads((out/('browser.json' if name=='AppMain.exe' else 'player.json')).read_text())
        assert sha(raw)==meta['sha']
        p=pefile.PE(data=relocated(raw,delta) if delta else raw,fast_load=True)
        if name=='SnurkPlayer.exe':
            p.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
            self.import_count=sum(len(d.imports) for d in p.DIRECTORY_ENTRY_IMPORT)
        self.u=u=Uc(UC_ARCH_MIPS,UC_MODE_MIPS32)
        u.mem_map(65536+delta,p.OPTIONAL_HEADER.SizeOfImage)
        u.mem_write(65536+delta,p.get_memory_mapped_image())
        u.mem_map(G,0x200000)
        self.calls={}
        self.tick=0
        self.errors=[]
        self.entry=p.OPTIONAL_HEADER.AddressOfEntryPoint+65536+delta
        def handler(cpu,pc,size,user):
            if pc&7:return
            f=self.calls[pc]
            ans=f()
            self.set(2,ans or 0)
        u.hook_add(UC_HOOK_CODE,handler,begin=G+0x200,end=G+0xfff)
    def reg(self,n):return self.u.reg_read(UC_MIPS_REG_0+n)
    def set(self,n,val):self.u.reg_write(UC_MIPS_REG_0+n,val)
    def read(self,a,n):return bytes(self.u.mem_read(a,n))
    def get(self,a):return int.from_bytes(self.read(a,4),'little')
    def text(self,a):return self.read(a,520).decode('utf-16le','replace').split('\0')[0]
    def put(self,a,v):self.u.mem_write(a,struct.pack('<I',v) if isinstance(v,int) else v)
    def hook(self,addr,f):
        at=G+0x200+8*len(self.calls)
        self.calls[at]=f
        self.put(at,struct.pack('<II',0x03e00008,0))
        self.put(addr,at)
    def run(self,pc,*args,until=STOP,long_clip=False):
        self.set(29,STACK);self.set(31,STOP)
        for i,v in enumerate(args):self.set(i+4,v)
        self.u.emu_start(pc,until,count=40_000_000_000 if long_clip else 350_000_000)
        assert self.u.reg_read(UC_MIPS_REG_PC)==until,hex(self.u.reg_read(UC_MIPS_REG_PC))
        return self.reg(2)
    def read_file(self):
        want=self.reg(6)
        b=self.data[self.pos:self.pos+want]
        self.put(self.reg(5),b)
        self.put(self.reg(7),len(b))
        self.pos+=len(b)
        return 1
    def advance(self):
        self.tick+=self.reg(4)

def playback(data,delta,*,stop=False,fail=False,capture=None,graph=None,bundled=False,extension=None,clock=None,draw_ms=0,long_clip=False):
    out=OUT/'snurkplayer'
    m=VM('SnurkPlayer.exe',delta,out)
    m.put(PATH,wide(r'\MD\Media\Test Clip.'+(extension or ('MP4' if graph is not None or bundled else 'avi'))))
    m.pos=0;m.data=data
    images=[];pcm=bytearray();closed=[]
    fac=G+0x2000;img=fac+256
    m.put(fac,fac+32);m.put(img,img+32)
    m.hook(fac+40,lambda:0);m.hook(img+40,lambda:0)
    def make():
        assert m.reg(4)==fac and m.reg(7)==0
        im=Image.open(io.BytesIO(m.read(m.reg(5),m.reg(6))))
        im.load()
        if capture is not None:capture.setdefault('video',[]).append(im.convert('RGB').tobytes())
        m.size=im.size
        m.put(m.get(m.reg(29)+16),img)
    def draw():
        assert m.reg(4)==img and m.reg(5)==9
        present()
    def present():
        images.append(m.size)
        if capture is not None:
            capture.setdefault('times',[]).append(m.tick)
            capture['size']=m.size
        m.tick+=draw_ms
    m.hook(fac+52,make);m.hook(img+56,draw)
    def seek():
        m.pos=m.reg(5);return m.pos
    def open_wave():
        fmt=m.reg(6)
        m.rate,m.align=struct.unpack_from('<I4xH',m.read(fmt+4,10))
        m.put(m.reg(4),8)
        return 0
    def position():
        if clock is None:return 8
        assert m.reg(4)==8 and m.reg(6)==12
        if clock in ('milliseconds','bytes','queued'):
            frames=min(m.tick*m.rate//1000,len(pcm)//m.align)
            if clock=='milliseconds':kind,value=1,min(m.tick,(len(pcm)//m.align)*1000//m.rate)
            elif clock=='bytes':kind,value=4,frames*m.align
            else:kind,value=2,frames
        else:
            kind,value=clock(m.tick)
        m.put(m.reg(5),struct.pack('<III',kind,value,0))
        return 0
    def wave():
        q=m.reg(5)
        pcm.extend(m.read(m.get(q),m.get(q+4)))
        m.put(q+16,3)
    close_taps=iter([(400,200),(744,440)])
    def peek():
        if graph is not None and graph.get('touch') and graph.get('running'):
            m.put(m.reg(4)+4,0x201);return 1
        if stop and len(images)==2:
            # The first alpha exits on touch. Newer builds reveal the
            # controls and then receive a second tap on the close button.
            x,y=next(close_taps)
            m.put(m.reg(4),struct.pack('<8I',7,0x201,0,x|(y<<16),m.tick,0,0,0))
            return 1
        return 0
    def create():
        if graph is not None:
            return mock_graph(m,graph)
        assert m.read(m.reg(4),16)==bytes.fromhex('a8bd7a322b07d3119d7b0000f81ef32e')
        m.put(m.get(m.reg(29)+16),fac)
    def opened():
        if m.text(m.reg(4)).startswith("\\MD\\MAXmade\\logs\\snurk-"):return 0xffffffff
        if m.text(m.reg(4))==m.text(PATH)[:-3]+'srt':return 0xffffffff
        assert m.text(m.reg(4))==m.text(PATH)
        return 6
    m.heap=G+0x200000
    m.u.mem_map(m.heap,0x1800000)
    sizes={}
    free_blocks={}
    def recycle(addr):
        size=sizes.pop(addr)
        if long_clip:free_blocks.setdefault(size,[]).append(addr)
        return size
    def allocate(size=None):
        if size is None:size=m.reg(4)
        if free_blocks.get(size):
            addr=free_blocks[size].pop()
            sizes[addr]=size
            return addr
        addr=m.heap
        sizes[addr]=size
        m.heap+=(max(1,size)+15)&~15
        assert m.heap<=G+0x1a00000
        return addr
    def dib():
        hdr,w,h,format_,mode,*fields=struct.unpack('<13I',m.read(m.reg(5),52))
        assert hdr==40 and format_==0x100001 and mode==3 and fields[-3:]==[0xf800,0x7e0,0x1f]
        assert 0<w<=800 and 0<h<=480
        m.dib_size=w,h
        m.pitch=(2*w+3)&~3
        m.pixels=allocate(m.pitch*h)
        m.put(m.reg(7),m.pixels)
        return 21
    def blit():
        height,dc,x,y,w,h,rop=struct.unpack('<7I',m.read(m.reg(29)+16,28))
        assert m.reg(4)==9 and dc==20 and w>0 and h>0 and x+w<=m.dib_size[0] and y+h<=m.dib_size[1] and rop==0xcc0020
        assert height+m.reg(6)<=480 and m.reg(5)+m.reg(7)<=800
        m.size=m.dib_size
        if capture is not None:
            im=Image.frombytes('RGB',m.size,m.read(m.pixels,m.pitch*m.dib_size[1]),'raw','BGR;16',m.pitch,-1)
            capture.setdefault('video',[]).append(im.tobytes())
        present()
        return 1
    def reallocate():
        old,size=m.reg(4),m.reg(5)
        p=allocate(size)
        if old:m.put(p,m.read(old,min(size,recycle(old))))
        return p
    def release():
        if m.reg(4):recycle(m.reg(4))
    def unexpected():
        raise AssertionError(('unexpected CE call',hex(m.reg(31))))
    def timecode():
        fmt=m.read(m.reg(6),32).split(b'\0')[0]
        assert fmt==b'%02u:%02u:%02u%c%02u',fmt
        args=(m.reg(7),*(m.get(m.reg(29)+i) for i in range(16,32,4)))
        result=fmt%args
        assert len(result)<m.reg(5)
        m.put(m.reg(4),result+b'\0')
        return len(result)
    def copy_bytes():
        m.put(m.reg(4),m.read(m.reg(5),m.reg(6)))
        return m.reg(4)
    def fill():
        m.put(m.reg(4),bytes([m.reg(5)&255])*m.reg(6))
        return m.reg(4)
    hooks={0:lambda:PATH,1:opened,2:m.read_file,3:seek,4:lambda:len(data),
           5:lambda:closed.append(m.reg(4)),6:lambda:m.tick,7:m.advance,
           8:lambda:7,9:lambda:1,10:lambda:9,11:lambda:1,12:peek,13:lambda:0,
           14:lambda:1,15:lambda:7,16:lambda:m.errors.append(m.text(m.reg(5))),
           17:open_wave,18:lambda:0,19:wave,20:lambda:0,21:lambda:0,
           22:lambda:0,24:lambda:5,25:lambda:0,26:lambda:0,27:create,28:lambda:0,
           29:copy_bytes,30:copy_bytes,31:fill,32:allocate}
    if bundled:
        hooks.update({33:release,34:reallocate,35:unexpected,36:lambda:0,42:position,46:lambda:0,50:lambda:1,51:lambda:0x80,58:lambda:0,
                      53:lambda:1,55:lambda:19,59:dib,60:lambda:20,61:lambda:1,62:blit,63:lambda:2,64:lambda:1,65:lambda:1,66:lambda:0xffffffff,67:unexpected,68:unexpected})
        hooks[37]=timecode
        for i in range(38,42):hooks[i]=unexpected
    iat=json.loads((out/'player.json').read_text())['symbols']['imports']+delta
    for i,fn in hooks.items():
        if i<m.import_count:m.hook(iat+i*4,fn)
    try:result=m.run(m.entry,long_clip=long_clip)
    except Exception:
        print('PC',hex(m.u.reg_read(UC_MIPS_REG_PC)),'RA',hex(m.reg(31)),'position',m.pos,'images',len(images),'PCM',len(pcm))
        raise
    assert result==int(fail) and bool(m.errors)==fail and closed==[6,5],(result,m.errors,closed,len(images))
    if graph is not None and graph.get('render') and m.errors:graph['message']=m.errors[0]
    if capture is not None:capture['audio']=bytes(pcm)
    return len(images),len(pcm),m.tick

def mock_graph(m,log):
    import uuid
    def guid(s):return uuid.UUID(s).bytes_le
    def iid(s):return guid('56a868'+s+'-0ad4-11ce-b03a-0020af0ba770')
    assert m.read(m.reg(4),16)==guid('e436ebb3-524f-11ce-9f53-0020af0ba770')
    assert m.read(m.reg(7),16)==iid('a9')
    graph,control,events,view,basic=[G+0x8000+i*512 for i in range(5)]
    objects={iid('b1'):control,iid('c0'):events,iid('b4'):view,iid('b5'):basic}
    def hook(obj,slot,fn):m.hook(obj+32+4*slot,fn)
    for obj in [graph,*objects.values()]:
        m.put(obj,obj+32)
        hook(obj,2,lambda:log.setdefault('released',[]).append(m.reg(4)))
    def query():
        m.put(m.reg(6),objects[m.read(m.reg(5),16)])
    def render():
        assert m.text(m.reg(5))==m.text(PATH) and m.reg(6)==0
        log['render']=True
        return log.get('hr',0)
    def size():
        m.put(m.reg(5),640);m.put(m.reg(6),360)
    def position():
        assert (m.reg(5),m.reg(6),m.reg(7),m.get(m.reg(29)+16))==(0,15,800,450)
    def event():
        assert m.get(m.reg(29)+16)==0
        if not m.tick:return 0x80004004
        m.put(m.reg(5),log.get('event',1));m.put(m.reg(6),0);m.put(m.reg(7),0)
    hook(graph,0,query);hook(graph,13,render);hook(basic,34,size)
    hook(control,7,lambda:log.update(running=True))
    hook(control,9,lambda:log.update(stopped=True))
    hook(events,8,event);hook(events,12,lambda:log.update(freed=True))
    for slot in (9,19,29,31):hook(view,slot,lambda:0)
    hook(view,39,position)
    m.put(m.get(m.reg(29)+16),graph)

def browser(files,delta,second='H\u00e9llo.AVI',out=OUT):
    m=VM('AppMain.exe',delta,out)
    audio=[]
    sys=G+0x1b0000
    m.put(delta+0x187b38,sys)
    m.put(sys+0xac,1);m.put(sys+0x88,2)
    def media_start():
        assert [m.reg(i) for i in range(4,8)]==[21,3,139,4]
        assert m.get(m.get(m.reg(29)+16))==0
        audio.append(len(launched))
        return 1
    m.hook(delta+0x1852c4,media_start)
    m.hook(delta+0x1852bc,lambda:0)
    launched=[];paths=[];allocs=[COPY,G+0x150000]
    m.put(delta+0x186ce8,G+0x3000)
    m.put(G+0x30cc,SRC)
    m.put(SRC,2);m.put(SRC+12,1)
    m.put(SRC+16,wide('MD\\Music\\'))
    m.put(SRC+0x218,wide('A.mp3'))
    m.put(SRC+0x290,wide('B.wma'))
    saved=m.read(SRC,0x977fc)
    def find():
        m.i+=1
        while m.i<len(files) and not files[m.i][0].lower().endswith(m.ext):m.i+=1
        if m.i>=len(files):return 0
        name,data=files[m.i]
        base=m.reg(5)
        m.put(base,bytes(560));m.put(base+28,len(data)>>32);m.put(base+32,len(data)&0xffffffff);m.put(base+40,wide(name))
        return 1
    def first():
        pattern=m.text(m.reg(4))
        assert pattern in ('MD\\Music\\*.avi','MD\\Music\\*.mp4','MD\\Music\\*.mkv')
        m.ext=pattern[-4:]
        m.i=-1
        return 9 if find() else 0xffffffff
    def opened():
        path=m.text(m.reg(4))
        paths.append(path)
        assert path=='MD\\Music\\'+files[m.i][0]
        m.pos=0;m.data=files[m.i][1];return 7
    def launch():
        assert m.text(m.reg(4))==r'\Storage Card\System\MaxVideo.exe'
        launched.append(m.text(m.reg(5)))
        m.put(m.get(m.reg(29)+36),struct.pack('<II',8,9))
        return 1
    def copy_bytes():
        m.put(m.reg(4),m.read(m.reg(5),m.reg(6)))
        return m.reg(4)
    for addr,f in {0x1851d0:lambda:allocs.pop(0),0x185220:copy_bytes,
                   0x185100:first,0x215004:find,0x185114:lambda:1,0x185084:opened,
                   0x185028:lambda:1,0x185080:m.read_file,0x18506c:launch,
                   0x185000:lambda:m.tick,0x185014:lambda:m.errors.append('failed')}.items():
        m.hook(addr+delta,f)
    for site,res in [(0x4a0d8,9),(0x4a8c4,8)]:
        m.set(16,SRC);m.set(17,DLG)
        m.run(site+delta,until=site+8+delta)
        assert m.reg(res)==4,(m.reg(res),paths)
    m.put(DLG+0x4594,4)
    m.set(8,G+0x3000);m.set(17,DLG)
    m.run(0x4ac84+delta,until=0x4ac90+delta)
    assert m.reg(21)==COPY and m.reg(4)==4
    assert [m.text(COPY+0x218+i*120) for i in range(4)]==['A.mp3','B.wma','Test Clip.avi',second]
    m.run(0x4a33c+delta,DLG,1002,0,until=0x4a344+delta)
    assert m.reg(4)==DLG and m.reg(5)==1002 and m.get(m.reg(29)+40)==m.reg(31)
    m.run(0x4a33c+delta,DLG,1004,0)
    m.put(DLG+0x4598,1)
    m.run(0x4a33c+delta,DLG,1002,0)
    m.run(0x4a33c+delta,DLG,1003,0)
    assert m.read(SRC,0x977fc)==saved
    m.put(SRC,0)
    m.run(0x4a33c+delta,DLG,1002,0)
    assert launched==['MD\\Music\\Test Clip.avi','MD\\Music\\'+second] and not m.errors
    assert audio==[1,2],audio
    m.put(SRC,2)
    for offset,value in [(0x23e8,1),(0xe4,1),(0x23bc,1),(0x23c0,1),(0x22e0,1),(0x88,4),(0xac,0),(0xac,10)]:
        old=m.get(sys+offset)
        m.put(sys+offset,value)
        m.run(0x4a33c+delta,DLG,1002,0)
        m.put(sys+offset,old)
    assert len(launched)==10 and audio==[1,2]
    for mode in [0,2]:
        m.put(SRC+12,mode);m.set(16,SRC);m.set(17,DLG)
        m.run(0x4a8c4+delta,until=0x4a8cc+delta)
        assert m.reg(8)==2
    m.put(SRC+12,1)
    for count,expected in [(4999,5000),(5000,5000)]:
        m.put(SRC,count)
        m.set(16,SRC);m.set(17,DLG)
        m.run(0x4a8c4+delta,until=0x4a8cc+delta)
        assert m.reg(8)==expected and m.get(SRC)==count
        if count==4999:
            assert m.text(COPY+0x218+120*4999)=='Test Clip.avi'
            assert m.read(COPY+0x218+120*5000,2)==bytes(2)
    m.put(SRC,2)
    for folder in ['Storage Card\\','MD\\..\\','MD\\Hidden\\..\\','MD\\bad/dir\\']:
        m.put(SRC+16,wide(folder))
        m.set(16,SRC);m.set(17,DLG)
        m.run(0x4a8c4+delta,until=0x4a8cc+delta)
        assert m.reg(8)==2
    return launched
