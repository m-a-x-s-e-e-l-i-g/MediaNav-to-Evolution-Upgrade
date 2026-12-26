"""Issue 80. Anchor the native Manual clock to UTC without setting the OS clock."""
import struct

from debug_image import Image, sha
from patch_last_source import extend_image, open_file
from patch_updater_copy_safety import frame, end

PIN = "434cb200694835cba2479caa132b1976e9f5692c6475b508f04035e4a9e48bb4"
# Only the two clock draws, the two edit paths, the before/after comparison
# on OK, and the manual time supplied to navigation on startup.
READS = (0x150d4, 0x1534c, 0xccd50, 0xccee8, 0xcd000, 0xe3fa8)
SAVE = 0xcd08c
UTC = 0x215008
CACHE = 0x188718  # new zero-initialized DWORD beyond MAX57 .data
SYSTEM = 0x187b38
PATH = r'\Storage Card3\MAXClock.bin'
TAG = 0x4d58  # high word, low word is the positive residue modulo one day


def patch(raw):
    i = Image(raw, PIN, writable=False)
    p = i.p
    data = next(s for s in p.sections if s.Name.rstrip(b'\0') == b'.data')
    assert i.base + data.VirtualAddress + data.Misc_VirtualSize == CACHE - 4
    assert data.Characteristics & 0x80000000 and CACHE + 4 < 0x189000
    i.file_edit(data.get_field_absolute_offset('Misc_VirtualSize'),
                struct.pack('<I', data.Misc_VirtualSize + 8), 'Private clock cache in zero-fill tail')
    # MAX47 left space for one additional ordinal and a terminator.
    d = p.DIRECTORY_ENTRY_IMPORT[-1]
    assert d.dll.lower() == b'coredll.dll' and [e.ordinal for e in d.imports] == [184, 181]
    assert d.imports[-1].address + 4 == UTC
    thunk = d.struct.OriginalFirstThunk + 8
    assert p.get_data(thunk, 8) == p.get_data(UTC-i.base, 8) == bytes(8)
    i.edit(i.base+thunk, struct.pack('<I', 0x80000019), 'COREDLL GetSystemTime ordinal 25')
    i.apis = {name:i.import_at(n) for name,n in
              dict(open=168,read=170,write=171,close=553,log='DbgDebugPrint').items()}
    i.apis['utc'] = UTC
    path = i.string(PATH)
    error = i.string("MAX58 clock save failed")
    # Reject torn or oversized records. Only touch our own file. Reads are
    # cached per process and writes happen exclusively on the OK path.
    def storage(write):
        regs = ['s0','s1']
        op = 'write' if write else 'read'
        return i.routine(f'''
{frame(0x40,regs)}
sw a0, 0x24(sp)
addiu t0, zero, -1
subu t0, t0, a0
sw t0, 0x28(sp)
{open_file(i,path,write=write)}
addiu t0, zero, -1
beq v0, t0, fail
move s0, v0
sw zero, 0x10(sp)
sw zero, 0x20(sp)
move a0, s0
addiu a1, sp, 0x24
addiu a2, zero, {8 if write else 9}
{i.api(op,'addiu a3, sp, 0x20')}
move s1, v0
{i.api('close','move a0, s0')}
beqz v0, fail
nop
beqz s1, fail
lw t0, 0x20(sp)
addiu t1, zero, 8
bne t0, t1, fail
lw t0, 0x24(sp)
lw t1, 0x28(sp)
addu t1, t1, t0
addiu t1, t1, 1
bnez t1, fail
nop
b done
{"addiu v0, zero, 1" if write else "move v0, t0"}
fail:
move v0, zero
done:
{end(0x40,regs)}
''', 0x200, 0x40, regs)
    load_file, save_file = storage(False), storage(True)

    # v0 is UTC minutes or -1. Ignore the pre-sync 2006 desktop epoch.
    minutes = i.routine(f'''
{frame(0x28, [])}
{i.api("utc", "addiu a0, sp, 0x10")}
lhu t0, 0x10(sp)
addiu v0, zero, -1
sltiu t0, t0, 2010
bnez t0, done
lhu t1, 0x18(sp)
sltiu t0, t1, 24
beqz t0, done
lhu t2, 0x1a(sp)
sltiu t0, t2, 60
beqz t0, done
addiu t3, zero, 60
multu t1, t3
mflo t1
addu v0, t1, t2
done:
{end(0x28, [])}
''', 0x100, 0x28)

    regs = ['s0', 's1', 's2']
    read = i.routine(f'''
{frame(0x30, regs)}
jal 0x13ff48
move s0, a0
la t0, {SYSTEM}
lw t0, 0(t0)
beqz t0, done
nop
lwl t1, 0x237f(t0)
lwr t1, 0x237c(t0)
addiu t2, zero, 2
bne t1, t2, done
nop
la s1, {CACHE}
lw s2, 0(s1)
bnez s2, loaded
nop
jal {load_file}
nop
move s2, v0
bnez s2, cache
nop
addiu s2, zero, -1
cache:
sw s2, 0(s1)
loaded:
lui t0, {TAG}
subu s2, s2, t0
sltiu t0, s2, 1440
beqz t0, done
nop
jal {minutes}
nop
sltiu t0, v0, 1440
beqz t0, done
addu t1, v0, s2
sltiu t0, t1, 1440
bnez t0, split
addiu t2, zero, 60
addiu t1, t1, -1440
split:
divu t1, t2
mflo t0
mfhi t1
sh t0, 8(s0)
sh t1, 10(s0)
done:
{end(0x30, regs)}
''', 0x200, 0x30, regs)

    # s0 at the call site is CTimeSetting*. Preserve the native mode write,
    # including its result. Only an explicit Manual OK arms a correction.
    save = i.routine(f'''
{frame(0x30, regs)}
move s1, a3
jal 0x137d84
nop
move s2, zero
bnez v0, mode_ok
nop
b failed
move s1, zero
mode_ok:
addiu t0, zero, 2
bne s1, t0, store
move s1, v0
jal {minutes}
nop
sltiu t0, v0, 1440
beqz t0, store
lw t1, 0x364c(s0)
sltiu t0, t1, 24
beqz t0, store
lw t2, 0x3650(s0)
sltiu t0, t2, 60
beqz t0, store
addiu t3, zero, 60
multu t1, t3
mflo t1
addu t1, t1, t2
subu s2, t1, v0
bgez s2, encode
nop
addiu s2, s2, 1440
encode:
lui t0, {TAG}
or s2, s2, t0
store:
jal {save_file}
move a0, s2
bnez v0, saved
nop
failed:
addiu a0, zero, 0x15
addiu a1, zero, 3
la a2, {error}
{i.api('log','move a3, zero')}
saved:
la t0, {CACHE}
bnez s2, publish
nop
addiu s2, zero, -1
publish:
sw s2, 0(t0)
move v0, s1
done:
{end(0x30, regs)}
''', 0x200, 0x30, regs)
    for site in (*READS, SAVE):
        original = 0x137d84 if site == SAVE else 0x13ff48
        assert p.get_dword_at_rva(site-i.base) == 0x0c000000 | (original >> 2)
        i.hook(site, save if site == SAVE else read, True)
    out = extend_image(i)
    return out, dict(input_sha256=PIN, output_sha256=sha(out), read=read, save=save,
                     minutes=minutes, hooks=[*READS, SAVE], routines=i.routines)
