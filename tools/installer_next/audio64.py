"""Rebuild the pinned MAX57 MicomManager, then add bounded audio reapplication."""
import struct

from debug_image import Image, sha
from micom_diag24 import build as diagnostics, command
from patch_updater_copy_safety import frame, end

MD = "c56e8e08600cd69a656ec487779d3dbb0cea672ae2c5cb2da685b9217e6f8824"
BASE = "f842c1d04ed88f2a9006815b1136a0ecf69bb59bea333385a536a174eeb71130"
SEND = 0x15158
SETTERS = (0x11314,0x11370,0x113cc,0x11428,0x11484)
TICK = 0x25fd4


def original(raw, stable):
    """Preserve the previous diagnostics, five later edits and all PE metadata."""
    assert sha(raw)==MD and sha(stable)==BASE
    _, recipe = diagnostics(raw,MD)
    i = Image(raw,MD)
    i.replace_imports = {(b'coredll.dll',541):('CmnDll.dll','MxOutputDebugStringW'),
                         (b'coredll.dll',545):('CmnDll.dll','MxNKDbgPrintfW')}
    i.add_import("CmnDll.dll","DbgDebugPrint")
    i.add_import("COREDLL.dll",517)
    for r in recipe["routines"]:
        addr = i.routine(r["assembly"],r["capacity"],r["frame_bytes"],r["registers"])
        assert addr==r["address"]
    for hook in recipe["issue_diagnostics"]:
        i.hook(hook["site"],hook["wrapper"],True)
    for va in (0x1cc68,0x1cc74,0x1cc80,0x1cc8c,0x22850):
        off = i.p.get_offset_from_rva(va-i.base)
        i.edit(va,stable[off:off+4],"Preserve MAX57 change")
    return i


def api(addr):
    return f"la t8, {addr}\nlw t9, 0(t8)\njalr t9\nnop"


def build(raw,stable):
    i = original(raw,stable)
    # Image.finish consumes its working buffers.
    assert i.finish()[0]==stable
    i = original(raw,stable)
    state = i.rw+0x100
    dbg = i.rw+0x2000
    last, restore = api(i.import_at(516)), api(dbg+4)
    sites = {}

    def wrap(addresses,target,body,regs):
        addr = i.routine(f"{frame(96,regs)}\n{body}\n{end(96,regs)}",0x600,96,regs)
        for pc in addresses:
            assert i.p.get_data(pc-i.base,4)==struct.pack("<I",0x0c000000 | (target>>2))
            i.hook(pc,addr,True)
            sites[hex(pc)] = addr

    # SendCommandEx has three stack arguments. Copy even the byte argument
    # from the caller's frame. All added work runs on the manager window thread.
    forward = """
lw t0, 112(sp)
lbu t1, 116(sp)
lw t2, 120(sp)
sw t0, 16(sp)
sb t1, 20(sp)
sw t2, 24(sp)
jal 0x15158
nop
move s0, v0
move s1, v1"""
    # Diagnostic start temporarily centers the five channels. Suspend queued
    # sends until native boot/diagnostic restore enters its common tail.
    wrap([0x13738],SEND,f"""
la t0, {state}
addiu t1, zero, 1
sb t1, 6(t0)
{forward}""",["s0","s1"])
    wrap([0x13868],0x112cc,f"""
la t0, {state}
sb zero, 6(t0)
jal 0x112cc
nop""",[])

    # State 0..4 = remaining sends per control, 5 = initialized, 6 = audio
    # diagnostic, 7 = delay. A new menu value always supersedes an old one.
    # No settings bytes are stored in the queue.
    def report(event):
        return f"""
{command(i,dbg,3)}
andi t0, v0, 1
beqz t0, reported
nop
addiu a1, zero, 4
addiu a2, s2, {event}
move a3, zero
sw s5, 16(sp)
{command(i,dbg,4)}
reported:"""

    regs = ["s0","s1","s2","s3","s4","s5","s6"]
    wrap(SETTERS,SEND,f"""
addiu s2, a3, -32
move s6, a0
{forward}
bnez s0, done
nop
lw t0, 196(s6)
bnez t0, done
nop
la s3, {state}
lbu t0, 6(s3)
bnez t0, done
nop
addu t1, s3, s2
lbu t0, 0(t1)
bnez t0, queued
nop
addiu t0, zero, 1
sb t0, 0(t1)
queued:
addiu t0, zero, 1
sb t0, 7(s3)
{last}
move s4, v0
move s5, zero
{report(410)}
move a0, s4
{restore}
done:
move v0, s0
move v1, s1""",regs)

    # The existing 1 s manager heartbeat must have returned success. Keep its
    # arguments and result, including on idle ticks. One extra command per
    # eligible tick limits a timeout to the existing native retry budget.
    wrap([TICK],SEND,f"""
move s6, a0
{forward}
beqz s0, done
nop
lw t0, 196(s6)
bnez t0, done
nop
la s3, {state}
lbu t0, 6(s3)
bnez t0, done
nop
la t0, 0x64828
lw t0, 0(t0)
beqz t0, done
nop
lw t1, 12(t0)
beqz t1, done
nop
lw t2, 92(t0)
bnez t2, done
nop
lbu t0, 5(s3)
bnez t0, initialized
nop
addiu t0, zero, 2
sb t0, 0(s3)
sb t0, 1(s3)
sb t0, 2(s3)
sb t0, 3(s3)
sb t0, 4(s3)
addiu t0, zero, 1
sb t0, 5(s3)
sb t0, 7(s3)
b done
nop
initialized:
lbu t0, 7(s3)
beqz t0, scan
nop
sb zero, 7(s3)
b done
nop
scan:
move s2, zero
next:
addu t2, s3, s2
lbu t3, 0(t2)
bnez t3, selected
nop
addiu s2, s2, 1
sltiu t4, s2, 5
bnez t4, next
nop
b done
nop
selected:
addiu t3, t3, -1
sb t3, 0(t2)
# Native storage order is fader, balance, bass, mid, treble.
move t4, s2
sltiu t5, s2, 2
beqz t5, mapped
nop
xori t4, s2, 1
mapped:
la t5, 0x6767b
addu t5, t5, t4
lbu t6, 0(t5)
addu t1, t1, t4
lbu t7, 2804(t1)
bne t6, t7, invalid
nop
addiu t7, t6, -123
sltiu t7, t7, 11
beqz t7, invalid
nop
sb t6, 32(sp)
{last}
move s4, v0
move a0, s6
addiu a1, zero, 5
addiu a2, zero, 1
addiu a3, s2, 32
addiu t0, sp, 32
sw t0, 16(sp)
addiu t0, zero, 1
sb t0, 20(sp)
addiu t0, zero, 50
sw t0, 24(sp)
jal 0x15158
nop
move s5, v0
beqz s5, failed
nop
addu t2, s3, s2
sb zero, 0(t2)
b log
nop
failed:
addiu t0, zero, 1
sb t0, 7(s3)
b log
nop
invalid:
sb zero, 0(t2)
{last}
move s4, v0
addiu s5, zero, 2
log:
{report(420)}
move a0, s4
{restore}
done:
move v0, s0
move v1, s1""",regs)
    result,recipe = i.finish()
    return result,dict(sites=sites,state=state,sha256=sha(result),base=BASE,
                       routines=recipe["routines"][-4:])
