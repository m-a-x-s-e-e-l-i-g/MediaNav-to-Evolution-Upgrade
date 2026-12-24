"""Build an isolated MAX57 SnurkPlayer USB browser on the pinned MAX51 base. No LGU."""
import os, io, json, struct, subprocess, sys
from pathlib import Path
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
OUT=ROOT/'build/issue92/max57-stable'
BUILD=ROOT/'build'
SYS=BUILD/'max51-avrcp-01/payload/upgrade/Storage Card/System'
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tools/python-libs'),str(ROOT/'tools/issue81')]+[
    str(BUILD/f'max{i}-build-sources') for i in range(51,35,-1)]
from debug_image import Image, sha, align
from patch_last_source import extend_image

import pefile
from elftools.elf.elffile import ELFFile

PIN='6b0c4df86d5d4f25d3586f846e3a37fd13cc9372745b8a06fd8a4f7388995388'
def browser(out=OUT,bundled=False):
    im=Image((SYS/'AppMain.exe').read_bytes(),PIN,writable=False)
    state=next(s for s in im.p.sections if s.Name.startswith(b'.mxstate'))
    assert state.Misc_VirtualSize==0xb000 and state.VirtualAddress+im.base==0x214000
    im.file_edit(state.get_field_absolute_offset('Misc_VirtualSize'),struct.pack('<I',0xc000),'Video UI state')
    # Preserve the original prologue for all non-video touches.
    trampoline=im.routine('addiu sp, sp, -0x30\nsw ra, 0x28(sp)\nj 0x4a344\nnop',capacity=64,frame_bytes=48)
    start=im.text+0x1000
    script=f'ENTRY(populate)\noriginalTap = {trampoline}; app = 0x186ce8; systemManager = 0x187b38; iat_1852c4 = 0x1852c4; iat_1852bc = 0x1852bc; videoState = 0x21f000;\nSECTIONS {{ . = {start}; .text : {{ *(.text*) *(.rodata*) }}'
    # IAT references must remain linker symbols so HIGHADJ/LOW records survive.
    for ordinal in [1041,1044,167,181,180,168,553,170,493,858,535]:
        va=im.import_at(ordinal)
        script=f'iat_{va:x} = {va};\n'+script
    e=ELFFile(io.BytesIO(link('browser',script,out,bundled)))
    t=e.get_section_by_name('.text')
    assert all(not x['sh_size'] or not x['sh_flags']&2 or x.name=='.text' for x in e.iter_sections())
    assert t['sh_addr']==start and t['sh_size']<=0x14000
    im.body[4096:4096+t['sh_size']]=t.data()
    im.code_cursor=align(4096+t['sh_size'])
    functions={}
    for s in e.get_section_by_name('.symtab').iter_symbols():
        if s['st_info']['type']!='STT_FUNC' or not s['st_size']:continue
        pos=s['st_value']; end=pos+s['st_size']; functions[s.name]=pos
        prolog=pos
        def word(a):return struct.unpack_from('<I',im.body,a-im.text)[0]
        if word(pos)>>16==0x27bd:
            prolog+=4
            while prolog<end and word(prolog)>>26==43 and (word(prolog)>>21)&31==29:prolog+=4
        im.rows.append((pos,end,0,0,prolog))
    pending={}
    for r in e.get_section_by_name('.rel.text').iter_relocations():
        a=r['r_offset'];k=r['r_info_type'];symbol=r['r_info_sym']
        if k==5:pending.setdefault(symbol,[]).append(a)
        elif k==6:
            im.reloc.append((a-im.base,2,None))
            for hi in pending.pop(symbol,[]):im.reloc.append((hi-im.base,4,word(a)&65535))
        elif k in (2,4):im.reloc.append((a-im.base,3 if k==2 else 5,None))
        else:raise ValueError((k,hex(a)))
    assert not pending
    # AppMain already saved RA and supplied the o32 outgoing argument area.
    for site,reg,restore in [(0x4a0d8,'t1','addiu a0, s1, 0x2e38'),(0x4a8c4,'t0','nop')]:
        stub=im.routine(f"""move a0, s1
jal {hex(functions['populate'])}
move a1, s0
move {reg}, v0
j {hex(site+8)}
{restore}""",capacity=64)
        im.hook(site,stub)
    draw=im.routine(f"""lw a1, 0xcc(t0)
jal {hex(functions['render'])}
move a0, s1
move s5, v0
lw a0, 0x4594(s1)
j 0x4ac90
sw zero, 0x45ac(s1)""",capacity=64)
    im.hook(0x4ac84,draw)
    im.hook(0x4a33c,functions['tap'])
    im.rows.sort()
    result=extend_image(im)
    assert pefile.PE(data=result,fast_load=True).verify_checksum()
    (out/'AppMain.exe').write_bytes(result)
    return dict(base=PIN,sha=sha(result),functions=functions)

def link(name,script,OUT,bundled=False):
    zig=Path(os.environ.get('ZIG',D.parent.parent/'tools/vendor/zig-windows-x86_64-0.13.0/zig.exe'))
    if subprocess.check_output([zig,'version'],text=True).strip()!='0.13.0':
        raise ValueError('Expected Zig 0.13.0')
    flags='-Xclang -target-feature -Xclang +noabicalls -target mipsel-freestanding -march=mips2 -mabi=32 -msoft-float -mno-abicalls -fno-pic -G0 -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -fomit-frame-pointer -fshort-wchar -Os -Wall -Wextra -Werror -Wno-unused-function -ffunction-sections'.split()
    extra=[]
    if name=='browser' and bundled:flags.append('-DBUNDLED_MP4')
    lock=OUT/'snurkplayer/snurkplayer.lock.json'
    if lock.exists() and 'mkv' in json.loads(lock.read_bytes())['extensions']:
        flags.append('-DSNURK_MKV')
    subprocess.run([zig,'cc',*flags,'-c',D/(name+'.c'),'-o',name+'.o'],cwd=OUT,check=True)
    (OUT/(name+'.ld')).write_text(script+' /DISCARD/ : { *(.MIPS.*) *(.reginfo) *(.pdr) *(.comment) *(.note*) *(.eh_frame*) *(.got*) } }')
    subprocess.run(['wsl','-d','Ubuntu','--','mipsel-linux-gnu-ld','--emit-relocs','-T',name+'.ld','-o',name+'.elf',name+'.o',*extra],cwd=OUT,check=True)
    return (OUT/(name+'.elf')).read_bytes()


if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    data=browser(OUT, True)
    (OUT/'browser.json').write_text(json.dumps(data,indent=2))
    print(data['sha'])
