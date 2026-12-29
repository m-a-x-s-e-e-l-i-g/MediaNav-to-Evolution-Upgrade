"""MAX68: scope empty-list protection to the successful HFP handler in MAX60."""
import struct
from debug_image import Image, sha
from patch_last_source import extend_image
from patch_updater_copy_safety import frame, end

PIN = "ec3b7a332f655284e42e886d163c5452d7adc02d59258af8744ab787c0d650e5"
OWNER = 0x188738  # New zero-filled word immediately after the MAX60 retry state.


def patch(raw):
    i = Image(raw, PIN, writable=False)
    data = next(s for s in i.p.sections if s.Name.rstrip(b'\0') == b'.data')
    assert i.base + data.VirtualAddress + data.Misc_VirtualSize == OWNER
    assert data.Characteristics & 0x80000000 and OWNER+4 <= 0x189000
    i.file_edit(data.get_field_absolute_offset('Misc_VirtualSize'),
                struct.pack('<I', data.Misc_VirtualSize+4), 'HFP list request owner')
    def hook(site, target, original, call=True):
        assert i.p.get_data(site-i.base, 8).hex() == original
        i.hook(site, target, call)

    # Count, local copy, active index and automatic scan cleanup already ran.
    # Suppress only the two profile resets during this coordinator's synchronous
    # HFP refresh. No branch sets either connection flag to true.
    guard = i.routine(f"""
lw t2, 0xa8(a1)
la t3, {OWNER}
lw t3, 0(t3)
beqz t3, reset
nop
bne t3, s1, reset
nop
lw t4, 0x618(t2)
beqz t4, reset
nop
lw t4, 0x614(t2)
beqz t4, reset
nop
lw t4, 0x630(t2)
bnez t4, reset
nop
lw t4, 0xa0(a1)
sw zero, 0x5ac(t4)
sw zero, 0x664(t2)
j 0x1216d4
nop
reset:
j 0x1216cc
sw zero, 0x614(t2)
""", 0x80)
    hook(0x1216c4, guard, 'a800aa8c140640ad', False)

    # A user operation supersedes a pending read. Tail calls retain MAX60's
    # original return address, arguments, anti-overlap and timer cancellation.
    outgoing = i.routine(f"""
srl t0, a2, 8
lui t1, 1
ori t1, t1, 0x0108
beq t0, t1, cancel
nop
addiu t1, t1, -3
beq t0, t1, cancel
nop
lui t1, 1
ori t1, t1, 0x0304
bne t0, t1, pass
nop
cancel:
la t0, {OWNER}
sw zero, 0(t0)
pass:
j 0x658b40
nop
""",0x60)
    hook(0x11b480, outgoing, 'd062190c2580c000')
    for site, old, target in ((0x1158cc,'3063190c25908000',0x658cc0),
                              (0x12cbd0,'1063190c16040524',0x658c40)):
        # 1158cc has the stack cookie live in t0 across the MAX60 hook.
        # Use the same scratch register as its original cancellation stub.
        cancel = i.routine(f"""
la t8, {OWNER}
sw zero, 0(t8)
j {target}
nop
""",0x20)
        hook(site, cancel, old)

    # Snapshot at most eight previously paired addresses on the stack, never
    # names, contacts or a reusable PB pointer. The first nonempty ACK uses the
    # existing MAX60 logic. Retry only an authenticated-format zero-count ACK.
    regs = ['s0','s1','s2','s3','s4','s5']
    size = 0x78
    refresh = i.routine(f"""
{frame(size,regs)}
move s0, a0
la s1, {OWNER}
la t0, 0x187be4
lw t0, 0(t0)
lw s2, 0xa8(t0)
lw s3, 0xa0(t0)
lw s4, 0x26c(s3)
sltiu t0, s4, 9
bnez t0, snapshot
nop
move s4, zero
snapshot:
addiu t0, s3, 0x274
addiu t1, sp, 0x10
move t2, s4
copy:
beqz t2, begin
nop
lw t3, 0(t0)
lw t4, 4(t0)
sw t3, 0(t1)
sw t4, 4(t1)
addiu t0, t0, 64
addiu t1, t1, 8
b copy
addiu t2, t2, -1
begin:
sw s0, 0(s1)
move s5, zero
request:
move a0, s0
addiu a1, zero, 2
lui a2, 0x101
ori a2, a2, 0x702
jal 0x11b464
move a3, zero
lw t0, 0(s1)
bne t0, s0, superseded
nop
lw t0, 0x618(s2)
beqz t0, superseded
nop
lw t0, 0x614(s2)
beqz t0, superseded
nop
lw t0, 0x630(s2)
bnez t0, superseded
nop
lui t0, 0x4c53
bne v0, t0, received
nop
# An empty ACK without delivery must also retire old active/PB state.
sw zero, 0x26c(s3)
addiu t0, zero, -1
sw t0, 0x5a4(s3)
sw zero, 0x5c0(s3)
sw zero, 0x5ac(s3)
sw zero, 0x664(s2)
bnez s5, unavailable
nop
lw t0, 0x61c(s2)
beqz t0, unavailable
nop
lw t0, 0x6d4(s2)
beqz t0, unavailable
nop
b request
addiu s5, zero, 1
received:
beqz s5, done
nop
# The retry needs a valid ACK, delivered callback, and one unambiguous
# HFP record in the same position the native active scan will select.
srl t0, v0, 16
addiu t1, zero, 0x4c53
bne t0, t1, unavailable
nop
andi t0, v0, 0xffff
addiu t1, t0, -1
sltiu t1, t1, 8
beqz t1, unavailable
nop
lw t1, 0x26c(s3)
bne t0, t1, unavailable
nop
lw t2, 0xc(s3)
beqz t2, unavailable
nop
lw t1, 0x5c0(s3)
bne t1, t2, unavailable
nop
lbu t1, 0(t2)
beqz t1, unavailable
nop
lw t3, 4(t2)
lw t4, 8(t2)
or t1, t3, t4
beqz t1, unavailable
nop
lw t1, 0x274(s3)
bne t1, t3, unavailable
nop
lw t1, 0x278(s3)
bne t1, t4, unavailable
nop
check_other:
addiu t0, t0, -1
beqz t0, known
addiu t2, t2, 64
lhu t1, 0(t2)
bnez t1, unavailable
nop
b check_other
nop
known:
addiu t2, sp, 0x10
compare:
beqz s4, unavailable
nop
lw t0, 0(t2)
lw t1, 4(t2)
bne t0, t3, next
nop
beq t1, t4, done
nop
next:
addiu t2, t2, 8
b compare
addiu s4, s4, -1
unavailable:
# MAX60's invalid-ACK branch clears all active and phonebook references.
move v0, zero
done:
sw zero, 0(s1)
{end(size,regs)}
superseded:
# Never reassert the HFP bit or notify the UI of an obsolete success.
sw zero, 0(s1)
{end(size,regs).replace('jr ra', 'j 0x1202e4')}
""",0x300,size,regs)
    hook(0x11f9a8,refresh,'196d040c25206002')
    result = extend_image(i)
    return result, dict(input_sha256=PIN,output_sha256=sha(result),owner=OWNER,
                        hooks=[hex(x['va']) for x in i.edits if x.get('va')],routines=i.routines)
