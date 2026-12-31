"""Add Windows CE beside Debugging on the native second System page."""
import struct
from debug_image import Image, sha
from patch_last_source import extend_image
from patch_updater_copy_safety import frame, end

PIN = '247685c865633a6f73dc1064a9f1f31bd54916c7b03f7650b01f44203b618c15'
OWNER, BUTTON, EVENT = 0x18873c, 0x188740, 0x4d5b
PATH = r'\Storage Card\System\MaxDesktop.exe'


def patch(raw):
    i = Image(raw, PIN, writable=False)
    data = next(s for s in i.p.sections if s.Name.startswith(b'.data'))
    assert data.VirtualAddress+i.base+data.Misc_VirtualSize == OWNER
    assert data.Characteristics & 0x80000000 and BUTTON+0x570 <= 0x189000
    i.file_edit(data.get_field_absolute_offset('Misc_VirtualSize'),
                struct.pack('<I',data.Misc_VirtualSize+4+0x570),'CE control and owner')
    i.apis = {k:i.import_at(n) for k,n in [('launch',493),('close',553),('message',858)]}
    title, path = i.string('Windows CE'), i.string(PATH)
    error = i.string('Could not start MaxDesktop.exe. MediaNav will stay open.')
    # Keep both the debug state and its live USB status inside the left hit area.
    assert i.p.get_data(0x393000,48) == struct.pack('<12I',10,247,694,69,392,247,288,65,62,0,554,69)
    i.edit(0x3a3000,struct.pack('<12I',10,247,484,69,242,247,246,65,8,0,220,69),
           'Debug status and title leave a 6 px gap to Windows CE')
    for addr,old,new in [(0x39c0b0,'Logger could not start','Start failed'),
                         (0x39c0f8,'Setting could not be saved','Save failed')]:
        assert i.p.get_data(addr-i.base,len(old)*2)==old.encode('utf-16le')
        i.edit(addr,(new+'\0').encode('utf-16le'),'Compact debug error')
    ctor = i.routine(f"""
{frame(0x70,['s0','s1'])}
move s0, a0
jal 0x400000
nop
la s1, {OWNER}
sw zero, 0(s1)
la t0, 0x300ffc
lw t0, 0(t0)
bne t0, s0, done
nop
lw t0, 12(s0)
lw t1, 16(s0)
sltu t0, t0, t1
beqz t0, done
nop
la a0, {BUTTON}
jal 0x13ea5c
nop
la t0, 0x187b38
lw t0, 0(t0)
lw t0, 0x2464(t0)
beqz t0, row
addiu t1, zero, 177
addiu t1, zero, 247
row:
sw t1, 0x3c(sp)
addiu t0, zero, 500
sw t0, 0x38(sp)
addiu t0, zero, 204
sw t0, 0x40(sp)
addiu t0, zero, 69
sw t0, 0x44(sp)
sw t0, 0x54(sp)
addiu t0, zero, 4
sw t0, 0x48(sp)
sw zero, 0x4c(sp)
addiu t0, zero, 196
sw t0, 0x50(sp)
addiu t0, zero, {EVENT}
sw t0, 0x10(sp)
addiu t0, zero, 9
sw t0, 0x14(sp)
la t0, {title}
sw t0, 0x18(sp)
addiu t0, sp, 0x48
sw t0, 0x1c(sp)
addiu t0, s0, 0x1b64
sw t0, 0x20(sp)
addiu t0, zero, 0x825
sw t0, 0x24(sp)
sw zero, 0x28(sp)
addiu t0, zero, 1
sw t0, 0x2c(sp)
sw zero, 0x30(sp)
addiu a0, s0, 4
la a1, {BUTTON}
addiu a2, zero, 303
jal 0x13d488
addiu a3, sp, 0x38
la t0, {BUTTON}
lw t1, 0x2c(t0)
ori t1, t1, 0x400
sw t1, 0x2c(t0)
sw s0, 0(s1)
done:
{end(0x70,['s0','s1'])}""",0x200,0x70,['s0','s1'])

    refresh = i.routine(f"""
{frame(0x28,['s0','s1'])}
jal 0x401000
nop
la t0, {OWNER}
lw s0, 0(t0)
beqz s0, done
nop
lw t0, 0x5260(s0)
sltu s1, zero, t0
la a0, {BUTTON}
move a1, s1
jal 0x1393e0
move a2, zero
beqz s1, done
nop
la a0, {BUTTON}
jal 0x139020
nop
addiu a0, s0, 4
la a1, {BUTTON+8}
jal 0x13d220
move a2, zero
done:
{end(0x28,['s0','s1'])}""",0x100,0x28,['s0','s1'])

    launch = i.routine(f"""
{frame(0x48,[])}
la a0, {path}
move a1, zero
move a2, zero
move a3, zero
sw zero, 0x10(sp)
sw zero, 0x14(sp)
sw zero, 0x18(sp)
sw zero, 0x1c(sp)
sw zero, 0x20(sp)
addiu t0, sp, 0x28
{i.api('launch','sw t0, 0x24(sp)')}
beqz v0, failed
nop
{i.api('close','lw a0, 0x28(sp)')}
{i.api('close','lw a0, 0x2c(sp)')}
b done
nop
failed:
move a0, zero
la a1, {error}
la a2, {title}
lui a3, 4
{i.api('message','ori a3, a3, 0x10')}
done:
move v0, zero
{end(0x48,[])}""",0x100,0x48)
    # Downstream of both startup controls and the debugging toggle.
    event = i.routine(f"""
addiu t0, zero, {EVENT}
beq a1, t0, check
nop
j 0xc78ec
nop
check:
la t0, {OWNER}
lw t0, 0(t0)
beqz t0, ignore
nop
bne t0, a0, ignore
nop
lw t0, 0x5260(a0)
beqz t0, ignore
nop
j {launch}
nop
ignore:
jr ra
move v0, zero
""",0x80)
    for site,old,new in [(0x38a2ac,0x400000,ctor)]+[
            (v,0x401000,refresh) for v in (0x38a2b4,0x38aca8,0x38b7a8,0x396080,0x396858)]:
        assert i.p.get_dword_at_rva(site-i.base)==0x0c000000 | old>>2
        i.hook(site,new,True)
    assert i.p.get_data(0x38600c,8)==struct.pack('<II',0x08000000 | 0xc78ec>>2,0)
    i.hook(0x39600c,event)
    out = extend_image(i)
    return out,dict(input_sha256=PIN,output_sha256=sha(out),routines=i.routines,
                    ctor=ctor,refresh=refresh,event=event,launch=launch,apis=i.apis)
