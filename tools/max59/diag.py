"""MAX59 diagnostics in the existing MAXmade debug sections of the pinned images."""
import json
import struct
import subprocess
from pathlib import Path

import pefile
from elftools.elf.elffile import ELFFile
from debug_image import Image, sha
from patch_updater_copy_safety import frame, end

FILES = {
    'Storage Card/System/CmnDll.dll': (0x10019000, '6d2ccf94ebb6b7299f5f89c5fd0c0b9f4a43e745cfc6b713a755cf8e64e5f8ba'),
    'Storage Card/System/MicomManager.exe': (0x7d000, 'f842c1d04ed88f2a9006815b1136a0ecf69bb59bea333385a536a174eeb71130'),
    'Storage Card4/NNG/nngnavi.exe': (0xa36000, '79e694c4a288e664179664cdfae1085b2e5f922a82d0176c87c09d9d2a9f27a4'),
}
TOKENS = ('[device]', '[modules]', '[regional.time_timezone_sync]', 'type',
          'ios_time_synchronizer', 'enabled', 'lge_ulc', 'win32_os_time_synchronizer',
          'empty_os_time_synchronizer', '1', '0')
PATH = r'\Storage Card4\NNG\SYS.TXT'
REGS = ('s0','s1','s2','s3','s4','s5','s6','s7')


def checked_hook(i, site, target, original):
    expect = 0x0100f809 if original is None else 0x0c000000 | ((original >> 2) & 0x3ffffff)
    assert i.p.get_dword_at_rva(site-i.base) == expect, hex(site)
    i.hook(site, target, True)


def parser(i, root, work, revision):
    obj = work/'profile.o'
    subprocess.run([root/'tools/vendor/zig-windows-x86_64-0.13.0/zig.exe','cc',
                    '-target','mipsel-freestanding','-march=mips2','-mabi=32','-msoft-float',
                    '-fno-pic','-ffreestanding','-fno-builtin','-fno-stack-protector',
                    '-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fomit-frame-pointer',
                    '-fno-jump-tables',f'-DMAX_REVISION={revision}','-Os','-c',
                    Path(__file__).with_name('profile.c'),'-o',obj],check=True)
    with obj.open('rb') as f:
        elf = ELFFile(f)
        code = bytearray(elf.get_section_by_name('.text').data())
        sym = elf.get_section_by_name('.symtab')
        assert sym.get_symbol_by_name('profile')[0]['st_value']==0
        # The leaf only uses local jumps. Encode those as PC-relative branches.
        for rel in elf.get_section_by_name('.rel.text').iter_relocations():
            assert rel['r_info_type']==4 and sym.get_symbol(rel['r_info_sym'])['st_shndx']==1
            off = rel['r_offset']
            word = struct.unpack_from('<I',code,off)[0]
            assert word>>26==2 and (word&0x3ffffff)*4 < len(code)
            struct.pack_into('<I',code,off,0x10000000 | ((word-off//4-1)&65535))
    assert len(code)<4096 and i.code_cursor==0
    i.body[:len(code)] = code
    i.rows.append((i.text,i.text+len(code),0,0,i.text))
    i.code_cursor = 4096
    return i.text


def clock_probe(i, nav, site, callee, event, kind):
    """Call the original target first. Preserve both result registers and last error."""
    size = 0x130
    prefix = ''
    after = ''
    if kind == 'dispatch':
        prefix = 'lw s0, 0(a2)'
    if kind == 'lookup':
        after = '''move s0, zero
beqz s1, classified
nop
lw t0, 0(s1)
la t1, 0x92c340
beq t0, t1, classified
addiu s0, zero, 1
la t1, 0x92c330
beq t0, t1, classified
addiu s0, zero, 2
addiu s0, zero, 3
classified:'''
    if kind == 'zone':
        prefix = 'lw s0, 0(a0)'
    if kind == 'time':
        prefix = 'lw s0, 8(a0)'
    invoke = 'jalr t0' if callee is None else f'jal {hex(callee)}'
    resolver = ('jal 0xa27a00\nnop\nbeqz v0, restore\nmove s4, v0' if nav else
                f"la t8, {hex(i.import_at('DbgDebugPrint'))}\nlw s4, 0(t8)")
    def log(number,value,result):
        return f'''lui a0, 0x4d58
ori a0, a0, 0x4404
addiu a1, zero, 59
addiu a2, zero, {number}
move a3, {value}
sw {result}, 0x10(sp)
jalr s4
nop'''
    # Zero signifies success in the error field. Keep a failure with last error 0 distinct.
    outcome = '''move s5, zero
bnez s1, complete
nop
bnez s3, complete
move s5, s3
addiu s5, zero, -1
complete:'''
    if kind=='lookup':
        outcome = 'move s5, zero'
    elif kind=='dispatch':
        outcome = 'move s5, s1'
    sample = ''
    if kind in ('time','zone'):
        sample = f'''addiu a0, sp, 0x20
{i.api(27)}
move s6, v0
addiu t0, zero, -1
beq s6, t0, invalid
move s5, zero
lw s5, 0x20(sp)
invalid:
{log(event+10,'s5','s6')}
addiu a0, sp, 0x20
{i.api(25)}
lw s5, 0x28(sp)
addiu a0, sp, 0x20
{i.api(23)}
lw s6, 0x28(sp)
{log(event+20,'s5','s6')}'''
    target = i.routine(f'''{frame(size,REGS)}
{prefix}
{invoke}
nop
move s1, v0
move s2, v1
{i.api(516)}
move s3, v0
{resolver}
{after}
{outcome}
{log(event,'s0','s5')}
{sample}
restore:
move a0, s3
{i.api(517)}
move v0, s1
move v1, s2
{end(size,REGS)}''',0x800,size,REGS)
    checked_hook(i,site,target,callee)


def worker(i, root, work, revision):
    parse = parser(i, root, work, revision)
    path = i.string(PATH)
    tokens = i.string('\0'.join(TOKENS + (('android',) if revision == 62 else ()))+'\0',False)
    # Private to the existing writer thread. Read only once per file open, then once a minute.
    scratch = 0x100cf000
    assert not any(i.p.get_data(scratch-i.base,4096))
    # Keep one overflow byte and a separate 192-byte line buffer in this page.
    limit, line, end_offset = (3584, 0xf10, 0x1000) if revision == 62 else (2048, 0xa00, 0xb00)
    assert 0x100 + limit < line and line + 192 <= end_offset <= 4096
    def enqueue(event,value,result):
        return f'''addiu a0, zero, 59
{event}
move a2, {value}
move a3, {result}
sw zero, 0x10(sp)
sw zero, 0x14(sp)
jal 0x1000c800
nop'''
    # Module 59 uses 32 single-writer slots after the existing text deduplication
    # cache in MAXmade_Debug_19_v1. No file I/O or waiting on the clock thread.
    capture = i.routine(f'''{frame(0x50,REGS)}
move s0, a0
move s1, a1
move s2, a2
move s3, a3
addiu t0, zero, 59
bne a0, t0, forward
addiu t1, a1, -1100
sltiu t0, t1, 32
beqz t0, forward
sll t1, t1, 4
lui t0, 2
ori t0, t0, 0x2800
addu t0, t0, s5
addu s6, t0, t1
{i.api(535)}
lw t0, 0(s6)
sw zero, 0(s6)
sync
sw v0, 4(s6)
sw s2, 8(s6)
sw s3, 12(s6)
addiu t0, t0, 1
sync
sw t0, 0(s6)
forward:
move a0, s0
move a1, s1
move a2, s2
move a3, s3
sw zero, 0x10(sp)
sw zero, 0x14(sp)
jal 0x1000c800
nop
{end(0x50,REGS)}''',0x400,0x50,REGS)
    checked_hook(i,0x1000dd04,capture,0x1000c800)
    scan = i.routine(f'''{frame(0x60,REGS)}
la s0, {hex(scratch)}
la a0, {hex(path)}
lui a1, 0x8000
addiu a2, zero, 3
move a3, zero
addiu t0, zero, 3
sw t0, 0x10(sp)
addiu t0, zero, 128
sw t0, 0x14(sp)
sw zero, 0x18(sp)
{i.api(168)}
move s1, v0
addiu t0, zero, -1
bne v0, t0, read
nop
{i.api(516)}
addiu s2, zero, 1
b report
move s3, v0
read:
move a0, s1
addiu a1, s0, 0x100
addiu a2, zero, {limit+1}
addiu a3, sp, 0x20
sw zero, 0x20(sp)
sw zero, 0x10(sp)
{i.api(170)}
move s4, v0
{i.api(516)}
move s3, v0
move a0, s1
{i.api(553)}
beqz s4, report
addiu s2, zero, 2
lw a1, 0x20(sp)
sltiu t0, a1, {limit+1}
addiu s2, zero, 3
beqz t0, report
move s3, a1
addiu a0, s0, 0x100
la a2, {hex(tokens)}
jal {hex(parse)}
addiu a3, s0, {hex(line)}
move s2, zero
move s3, v0
report:
addiu t0, s0, 0x100
addiu t1, s0, {hex(end_offset)}
wipe:
sw zero, 0(t0)
addiu t0, t0, 4
bne t0, t1, wipe
nop
{enqueue('addiu a1, zero, 1099','s2','s3')}
{end(0x60,REGS)}''',0x800,0x60,REGS)
    # The worker holds the mapping in s1. Hook both initial open and active drains.
    # Replay latest writes under separate IDs, including the original tick for ordering.
    status = i.routine(f'''{frame(0x60,REGS)}
move s2, a0
jal 0x10013000
nop
sw v0, 0x20(sp)
sw v1, 0x24(sp)
{i.api(516)}
sw v0, 0x28(sp)
addiu t0, zero, 2
bne s2, t0, done
nop
la s0, {hex(scratch)}
{i.api(535)}
la t1, 0x10011e60
lw t2, 0x5c(sp)
beq t2, t1, refresh
nop
lw t0, 0(s0)
subu t0, v0, t0
ori t1, zero, 60000
sltu t0, t0, t1
bnez t0, done
nop
refresh:
sw v0, 0(s0)
jal {hex(scan)}
nop
lui s2, 2
ori s2, s2, 0x2800
addu s2, s2, s1
move s3, zero
slot:
lw s4, 0(s2)
beqz s4, next
nop
sync
lw s5, 4(s2)
lw s6, 8(s2)
lw s7, 12(s2)
sync
lw t0, 0(s2)
bne t0, s4, next
nop
{enqueue('addiu a1, s3, 1300','s5','s4')}
{enqueue('addiu a1, s3, 1200','s6','s7')}
next:
addiu s3, s3, 1
sltiu t0, s3, 32
bnez t0, slot
addiu s2, s2, 16
done:
lw a0, 0x28(sp)
{i.api(517)}
lw v0, 0x20(sp)
lw v1, 0x24(sp)
{end(0x60,REGS)}''',0x800,0x60,REGS)
    for site in (0x10011db4,0x10011e58):
        checked_hook(i,site,status,0x10013000)
    old = 'MAXmade 7.0.6.MAX58 diagnostics'.encode('utf-16le')
    assert i.raw.count(old)==1
    header = f'MAXmade 7.0.6.MAX{revision} diagnostics'.encode('utf-16le')
    i.file_edit(i.raw.index(old),header,f'MAX{revision} log header')


def finalize(i):
    p = i.p
    assert i.code_cursor <= 0x8000 and i.str_cursor<=len(i.body)==0x9000
    i.edit(i.text,i.body,'Clock diagnostics')
    rows = p.OPTIONAL_HEADER.DATA_DIRECTORY[3]
    reloc = p.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    def extend(directory, content):
        start = directory.VirtualAddress
        old = directory.Size
        section = p.get_section_by_rva(start)
        assert start+len(content)<=section.VirtualAddress+min(section.SizeOfRawData,section.Misc_VirtualSize)
        if len(content)>old:
            assert p.get_data(start+old,len(content)-old)==bytes(len(content)-old)
        i.edit(i.base+start,content,'Extend existing table')
        struct.pack_into('<I',i.out,directory.get_field_absolute_offset('Size'),len(content))
    table = bytearray(p.get_data(rows.VirtualAddress,rows.Size))
    prev = struct.unpack_from('<I',table,len(table)-20)[0]
    for row in i.rows:
        assert row[0]>prev
        prev = row[0]
        for x,value in enumerate(row):
            if value:
                i.reloc.append((rows.VirtualAddress+len(table)+4*x,3,None))
        table += struct.pack('<5I',*row)
    extend(rows,table)
    pages = {}
    assert len({r[0] for r in i.reloc})==len(i.reloc)
    for rva,kind,extra in sorted(i.reloc):
        entries = pages.setdefault(rva & ~4095,[])
        entries.append(kind<<12 | rva&4095)
        if kind==4:
            entries.append(extra)
    data = bytearray()
    for page,entries in pages.items():
        if len(entries)%2:
            entries.append(0)
        data += struct.pack(f'<II{len(entries)}H',page,8+2*len(entries),*entries)
    extend(reloc,data)
    checksum = pefile.PE(data=bytes(i.out),fast_load=True).generate_checksum()
    struct.pack_into('<I',i.out,p.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum'),checksum)
    return bytes(i.out)


def patch_all(stage, root, work, revision=59):
    report = {}
    outputs = {}
    for key,(location,pin) in FILES.items():
        path = stage/'payload/upgrade'/key
        print('Instrumenting',path.name,flush=True)
        i = Image(path.read_bytes(),pin,False)
        i.text, i.body, i.str_cursor = location,bytearray(0x9000),0x8000
        assert i.p.get_data(location-i.base,len(i.body))==bytes(len(i.body))
        i.apis = {o:i.import_at(o) for o in ([516,517,168,170,553,535] if path.suffix=='.dll' else [516,517,23,25,27])}
        if path.suffix=='.dll':
            worker(i,root,work,revision)
        elif path.name=='nngnavi.exe':
            clock_probe(i,True,0x63fe44,None,1100,'lookup')
            clock_probe(i,True,0x63ff74,None,1101,'dispatch')
            clock_probe(i,True,0x21e444,0x778900,1102,'zone')
            clock_probe(i,True,0x21e454,0x778910,1103,'time')
        else:
            clock_probe(i,False,0x254f4,0x4a110,1104,'zone')
            clock_probe(i,False,0x255b8,0x4a100,1105,'time')
            clock_probe(i,False,0x2567c,0x4a0f0,1106,'time')
        outputs[path] = finalize(i)
        report[path.name] = dict(input=pin,output=sha(outputs[path]),apis=i.apis,rows=i.rows)
    for path,raw in outputs.items():
        path.write_bytes(raw)
    (stage/'diagnostics.json').write_text(json.dumps(report,indent=2))
