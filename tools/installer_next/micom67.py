"""MAX67: stage the eleven MICOM TEST reads on the panel's own window."""
import struct

from audio64 import api, original
from debug_image import sha
from micom_diag24 import command
from patch_updater_copy_safety import frame, end

# Display helper, its only SendReadCmd site, and the panel register for
# cached read-modify-write settings. No changes to the common read routine.
FIELDS = (
    (0x414f0, 0x41528, "s0"),  # D:06 RVC, GPS and audio
    (0x41380, 0x413b0, "s0"),  # D:0e UI
    (0x41444, 0x41490, "s1"),  # D:4c BOSE
    (0x411c4, 0x41204, "s0"),  # 1:cc ECO
    (0x40f64, 0x40fa0, None),
    (0x40ff4, 0x41024, "s0"),  # D:0d brand
    (0x41088, 0x410c4, None),
    (0x40e80, 0x40ebc, None),
    (0x40df4, 0x40e28, None),
    (0x40d2c, 0x40d64, None),
    (0x40c94, 0x40ccc, None),
)
TIMER = 1067
NEXT = 0xb8
VALID = 0xb9


def build(raw, stable):
    assert original(raw,stable).finish()[0] == stable
    i = original(raw,stable)
    dbg = i.rw + 0x2000
    unknown = i.string("RVC ?")
    def word(pc,old,new,why):
        assert i.p.get_data(pc-i.base,4) == struct.pack("<I",old),hex(pc)
        i.edit(pc,struct.pack("<I",new),why)

    # Sole allocation of the 0x40284 class in the parent button-5 handler.
    # Eight private bytes per panel, no global HWND or retained object pointer.
    word(0x477fc,0x240400b8,0x240400c0,"Extend MICOM panel with progress and valid bytes")
    # Keep CE wait, locking, native packet format and release paths. This
    # image is fixed-base. Only the panel uses the cloned reader. At the final
    # memcpy s0 holds the returned length, s5 the requested length. Reject a
    # mismatch before touching the destination, returning zero like timeout.
    checked = i.routine("""beq s0, s5, copy
nop
move s0, zero
jr ra
nop
copy:
j 0x4a48c
nop""",0x40)
    def reader(attempts):
        addr,row = i.clone(0x153dc)
        assert row == (0x153dc,0x15604,0x4a3c8,0x60ea8,0x15408)
        for pc,old,new in [(0x1555c,0x2d080003,0x2d080000|attempts),
                           (0x155b8,0x0c000000|(0x4a48c>>2),0x0c000000|(checked>>2))]:
            off = addr-i.text+pc-0x153dc
            assert struct.unpack_from("<I",i.body,off)[0]==old
            struct.pack_into("<I",i.body,off,new)
        return addr

    reads = {n:reader(n) for n in (1,2,3)}
    regs = ["s2","s3","s4","s5"]
    for k,(_,site,panel) in enumerate(FIELDS):
        assert i.p.get_data(site-i.base,4)==struct.pack("<I",0x0c000000|(0x153dc>>2))
        # Up to 300 ms of requested event waits in one dispatch. Keep
        # three attempts for the shared two-byte vehicle configuration.
        attempts = 3 if k==0 else 1 if k==2 else 2
        status = f"sb s2, {VALID+k}({panel})" if panel else ""
        if k==0:
            status += f"""
bnez s2, reported
nop
lw a0, 0x40(s0)
beqz a0, reported
nop
la a1, {unknown}
jal 0x4a220
nop
reported:"""
        # Debug events 430..440 contain only field number and length.
        body = f"""{frame(64,regs)}
lbu t0, 80(sp)
lw t1, 84(sp)
sw t0, 16(sp)
sw t1, 20(sp)
move s3, t0
sw a0, 24(sp)
sw a1, 28(sp)
sw a2, 32(sp)
sw a3, 36(sp)
{api(i.import_at(516))}
move s4, v0
{command(i,dbg,3)}
andi s5, v0, 1
beqz s5, quiet
nop
addiu a1, zero, 4
lui a2, 0x8000
ori a2, a2, {430+k}
move a3, s3
sw zero, 16(sp)
{command(i,dbg,4)}
quiet:
move a0, s4
{api(dbg+4)}
lw a0, 24(sp)
lw a1, 28(sp)
lw a2, 32(sp)
lw a3, 36(sp)
sw s3, 16(sp)
beqz a0, missing
nop
jal {reads[attempts]}
nop
b got
move s2, v0
missing:
move s2, zero
got:
{status}
beqz s5, done
nop
{api(i.import_at(516))}
move s4, v0
addiu a1, zero, 4
addiu a2, zero, {430+k}
move a3, s3
sw s2, 16(sp)
{command(i,dbg,4)}
move a0, s4
{api(dbg+4)}
done:
move v0, s2
{end(64,regs)}"""
        i.hook(site,i.routine(body,0x200,64,regs),True)

    # Only admit cached toggles after a complete read. Preserve the native
    # command handler, USB activation checks, writes and post-write rereads.
    guards = []
    for lo,hi,k in [(0x4d,0x5b,0),(0x5c,0x5d,1),(0x5e,0x5e,2),
                     (0x48,0x4c,3),(0xf,0x11,5)]:
        guards.append(f"""addiu t0, a1, -{lo}
sltiu t0, t0, {hi-lo+1}
beqz t0, next{k}
nop
lbu t0, {VALID+k}(a0)
beqz t0, reject
nop
b native
nop
next{k}:""")
    cmd = i.routine("\n".join(guards)+"""
native:
j 0x4183c
nop
reject:
jr ra
move v0, zero""",0x200)
    word(0x5eb74,0x4183c,cmd,"Gate writes on complete panel reads")

    regs = ["s0","s1"]
    # One-shot scheduling: cancel before the read and rearm only on return.
    # WM_TIMER 1000 from the parent is deliberately ignored by this panel.
    actions = []
    for k,(target,_,_) in enumerate(FIELDS):
        actions.append(f"""addiu t0, s1, -{k}
bnez t0, skip{k}
nop
jal {target}
move a0, s0
b advance
nop
skip{k}:""")
    dispatch = "\n".join(actions)
    schedule = f"""move a0, s0
addiu a1, zero, {TIMER}
addiu a2, zero, 160
jal 0x44f38
move a3, zero"""
    cancel = f"""move a0, s0
jal 0x44f54
addiu a1, zero, {TIMER}"""
    timer = i.routine(f"""{frame(40,regs)}
addiu t0, a1, -{TIMER}
bnez t0, finish
move s0, a0
lbu s1, {NEXT}(s0)
sltiu t0, s1, {len(FIELDS)}
beqz t0, finish
nop
addiu t0, zero, 255
sb t0, {NEXT}(s0)
{cancel}
{dispatch}
advance:
addiu s1, s1, 1
sb s1, {NEXT}(s0)
sltiu t0, s1, {len(FIELDS)}
beqz t0, finish
nop
{schedule}
finish:
{end(40,regs)}""",0x400,40,regs)
    word(0x5eb70,0x36f60,timer,"Use previously empty panel WM_TIMER slot")
    close = i.routine(f"""{frame(32,['s0'])}
move s0, a0
addiu t0, zero, 255
sb t0, {NEXT}(s0)
{cancel}
jal 0x42f94
move a0, s0
{end(32,['s0'])}""",0xc0,32,["s0"])
    word(0x5eb7c,0x42f94,close,"Cancel timer before native panel cleanup")
    start = i.routine(f"""{frame(32,['s0'])}
move s0, a0
sw zero, 184(s0)
sw zero, 188(s0)
{schedule}
bnez v0, ready
nop
addiu t0, zero, 255
sb t0, {NEXT}(s0)
jal 0x414f0
move a0, s0
ready:
{end(32,['s0'])}""",0xc0,32,["s0"])
    for k,(target,_,_) in enumerate(FIELDS):
        site=0x43fc0+8*k
        assert i.p.get_data(site-i.base,8)==struct.pack("<II",0x0c000000|(target>>2),0x02202025)
        if k==0:
            i.hook(site,start,True)
        else:
            i.edit(site,bytes(8),"Move panel read to its own timer dispatch")
    result,_ = i.finish()
    return result,dict(sha256=sha(result),start=start,timer=timer,cmd=cmd,close=close,readers=reads)
