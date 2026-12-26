"""MAX60: one bounded late-availability cycle after a failed native automatic scan."""
import struct
from debug_image import Image, sha
from patch_last_source import extend_image
from patch_updater_copy_safety import frame, end

PIN = "434cb200694835cba2479caa132b1976e9f5692c6475b508f04035e4a9e48bb4"
# Fresh zero-fill .data tail: phase, attempts, timer generation, count,
# first device address (two words), native scan exhausted, owning HWND.
CACHE = 0x188718
DELAYS = (15000, 30000, 60000, 120000, 180000)
# Idle, native scan, delayed retry, awaiting radio confirmation.
IDLE, SCAN, DELAY, WAIT = range(4)


def patch(raw):
    i = Image(raw, PIN, writable=False)
    p = i.p
    data = next(s for s in p.sections if s.Name.rstrip(b'\0') == b'.data')
    assert i.base+data.VirtualAddress+data.Misc_VirtualSize == CACHE-4
    assert data.Characteristics & 0x80000000 and CACHE+32 < 0x189000
    i.file_edit(data.get_field_absolute_offset('Misc_VirtualSize'),
                struct.pack('<I',data.Misc_VirtualSize+36),'Volatile reconnect state')
    i.apis = {'log': i.import_at('DbgDebugPrint')}
    def log(message, value):
        text = i.string('[MAX60] BT '+message+' %u')
        return f"""addiu a0, zero, 0x17
addiu a1, zero, 3
la a2, {text}
{i.api('log', 'move a3, '+value)}"""
    def hook(site, target, original):
        assert p.get_data(site-i.base,8).hex()==original
        i.hook(site,target,True)

    # Validate both the AppMain copy and the current shared record. The
    # native Blue request takes a position, so stop on any target change.
    checks = ''.join(f'lw t4, {o}(t1)\nbnez t4, reject\nnop\n'
                     for o in (0x10,0x17c,0x5b0,0x5fc,0x614,0x618,0x630))
    valid = i.routine(f"""
la t0, 0x187be4
lw t0, 0(t0)
beqz t0, reject
nop
lw t1, 0xa8(t0)
lw t2, 0xa0(t0)
beqz t1, reject
nop
beqz t2, reject
nop
lw t4, 0xa4(t0)
beqz t4, reject
nop
lw t4, 0x61c(t1)
beqz t4, reject
nop
lw t4, 0x6d4(t1)
beqz t4, reject
nop
{checks}
lw t4, 0x174(t1)
bne t4, a0, reject
nop
la t4, 0x187b38
lw t4, 0(t4)
beqz t4, reject
nop
lw t5, 0xe8(t4)
bnez t5, reject
nop
lw t5, 0x23bc(t4)
bnez t5, reject
nop
lw t3, 0x26c(t2)
addiu t4, t3, -1
sltiu t4, t4, 8
beqz t4, reject
nop
lw t4, 0xc(t2)
beqz t4, reject
nop
lw t5, 0x274(t2)
lw t6, 0x278(t2)
or t7, t5, t6
beqz t7, reject
nop
lw t7, 4(t4)
bne t7, t5, reject
nop
lw t7, 8(t4)
bne t7, t6, reject
nop
la t0, {CACHE}
beqz a0, compare
nop
sw t3, 12(t0)
sw t5, 16(t0)
sw t6, 20(t0)
jr ra
addiu v0, zero, 1
compare:
lw t7, 12(t0)
bne t7, t3, reject
nop
lw t7, 16(t0)
bne t7, t5, reject
nop
lw t7, 20(t0)
bne t7, t6, reject
nop
jr ra
addiu v0, zero, 1
reject:
jr ra
move v0, zero
""",0x240)

    # Preserve the initial 10 ms timer. Only this confirmed automatic failure
    # may seed recovery. The manual fallback (417) and reset (41a) do not.
    regs = ['s0','s1']
    seed = i.routine(f"""
{frame(0x28,regs)}
move s1, a0
jal 0x13ff08
nop
move s0, v0
beqz s0, done
nop
la t0, {CACHE}
lw t1, 0(t0)
bnez t1, done
nop
jal {valid}
addiu a0, zero, 1
beqz v0, done
nop
la t0, {CACHE}
lw t1, 0(t0)
bnez t1, done
nop
sw s1, 28(t0)
sw zero, 4(t0)
sw zero, 24(t0)
addiu t1, zero, 1
sw t1, 0(t0)
done:
move v0, s0
{end(0x28,regs)}
""",0x100,0x28,regs)
    hook(0x11e1d4,seed,'c2ff040c16040524')

    # Allocate a fresh timer ID, never reuse a stale queued WM_TIMER.
    delay_code = ''
    for n,ms in enumerate(DELAYS):
        delay_code += f"""addiu t1, zero, {n}
bne t0, t1, next{n}
nop
lui a2, {ms>>16}
b arm
ori a2, a2, {ms&65535}
next{n}:
"""
    schedule = i.routine(f"""
{frame(0x28,regs)}
la s0, {CACHE}
sw zero, 0(s0)
lw t0, 4(s0)
{delay_code}
b done
nop
arm:
lw t0, 8(s0)
sltiu t1, t0, 255
beqz t1, done
nop
addiu t0, t0, 1
sw t0, 8(s0)
addiu a1, t0, 0x6b00
lw a0, 28(s0)
move s1, a2
jal 0x13ff08
move a3, zero
beqz v0, done
nop
addiu t1, zero, 2
sw t1, 0(s0)
{log('delay ms','s1')}
done:
{end(0x28,regs)}
""",0x200,0x28,regs)

    finish = i.routine(f"""
{frame(0x20,['s0'])}
jal 0x127654
nop
la s0, {CACHE}
lw t0, 0(s0)
addiu t1, zero, 1
bne t0, t1, done
nop
sw zero, 0(s0)
lw t0, 24(s0)
beqz t0, done
nop
jal {valid}
move a0, zero
beqz v0, done
nop
jal {schedule}
nop
done:
{end(0x20,['s0'])}
""",0x100,0x20,['s0'])
    hook(0x132c2c,finish,'959d040c25280000')

    # A timer never re-arms itself. Wait for a negative result before
    # scheduling again. A missing result or IPC failure cannot cause flooding.
    fire = i.routine(f"""
{frame(0x28,regs)}
la s0, {CACHE}
la t0, 0x186ce8
lw t0, 0(t0)
lw a0, 4(t0)
sw s1, 0x10(sp)
move a1, s1
jal 0x13fef8
move s1, a0
lw t0, 0(s0)
addiu t1, zero, 2
bne t0, t1, done
nop
lw t0, 8(s0)
addiu t0, t0, 0x6b00
lw t1, 28(s0)
bne s1, t1, done
nop
lw t1, 0x10(sp)
bne t1, t0, done
nop
sw zero, 0(s0)
jal {valid}
move a0, zero
beqz v0, done
nop
lw t0, 4(s0)
addiu t0, t0, 1
sw t0, 4(s0)
addiu t1, zero, 3
sw t1, 0(s0)
la t0, 0x187be4
lw t0, 0(t0)
lw a0, 0xa4(t0)
addiu a1, zero, 1
lui a2, 0x101
ori a2, a2, 0x804
jal 0x11b464
addiu a3, zero, 1
beqz v0, sent
nop
sw zero, 0(s0)
b done
nop
sent:
lw s1, 4(s0)
{log('retry sent','s1')}
done:
{end(0x28,regs)}
""",0x200,0x28,regs)
    body = i.body[fire-i.text:fire-i.text+0x200]
    send_return = fire + body.index(struct.pack('<I',0x0c000000 | (0x11b464>>2))) + 8

    # Original WndProc has already saved ra. Preserve its native branches.
    dispatch = i.routine(f"""
addiu t0, zero, 0x416
bne s1, t0, other
nop
la t0, {CACHE}
lw t1, 0(t0)
addiu t2, zero, 1
bne t1, t2, original
nop
la t1, 0x187be4
lw t1, 0(t1)
lw t1, 0xa8(t1)
lw t1, 0x5a4(t1)
lw t2, 12(t0)
bne t1, t2, original
nop
addiu t2, zero, 1
sw t2, 24(t0)
original:
j 0x132b7c
nop
other:
addiu t0, s1, -0x6b01
sltiu t0, t0, 255
beqz t0, pass
nop
jal {fire}
nop
j 0x1347ac
nop
pass:
j 0x132cfc
nop
""",0x100)
    assert p.get_data(0x132b70-i.base,8).hex()=='1604082461002816'
    i.hook(0x132b70,dispatch)

    # Early observation only. Return through the existing MAX57 dispatcher
    # extension so every indication still reaches its original consumer.
    cancels = (0x4010506,0x3010806,0x3040701,0x3040201,0x3040401,
               0x3070801,0x3070901,0x3030102)
    cancel_cases = ''.join(f'lui t2, {c>>16}\nori t2, t2, {c&65535}\nbeq t1, t2, cancel\nnop\n' for c in cancels)
    observe = i.routine(f"""
{frame(0x20,[])}
la t0, {CACHE}
lw t3, 0(t0)
beqz t3, pass
nop
lw t1, 8(s2)
{cancel_cases}
lui t2, 0x401
ori t2, t2, 0x507
beq t1, t2, failed
nop
lui t2, 0x304
ori t2, t2, 0x101
bne t1, t2, pass
nop
lw t2, 12(s2)
addiu t4, zero, 1
bne t2, t4, cancel
nop
failed:
addiu t2, zero, 3
bne t3, t2, pass
nop
jal {schedule}
nop
b pass
nop
cancel:
sw zero, 0(t0)
pass:
jal 0x341000
nop
{end(0x20,[])}
""",0x200,0x20)
    hook(0x11cb8c,observe,'00040d0c00000000')

    # Original send prologue saved the caller return address at sp+0x3c.
    # Allow our own request and the native automatic scan. A fresh connect,
    # disconnect, pairing or selection command supersedes queued recovery.
    outbound = i.routine(f"""
move s2, a3
la t0, {CACHE}
lw t1, 0(t0)
beqz t1, done
nop
lw t2, 0x3c(sp)
la t3, {send_return}
beq t2, t3, done
nop
la t3, 0x132bf0
beq t2, t3, done
nop
srl t2, a2, 8
lui t3, 1
ori t3, t3, 0x0108
beq t2, t3, cancel
nop
addiu t3, t3, -3
beq t2, t3, cancel
nop
lui t3, 1
ori t3, t3, 0x0304
bne t2, t3, done
nop
cancel:
sw zero, 0(t0)
done:
jr ra
nop
""",0x100)
    hook(0x11b480,outbound,'2590e0002580c000')
    # Explicit UI cancel and manual device selection, even before IPC.
    for site,original,op in [(0x12cbd0,'beff040c16040524','jal 0x13fef8'),
                             (0x1158cc,'2588a00025908000','move s1, a1')]:
        cancel = i.routine(f"""
{frame(0x20,[])}
la t8, {CACHE}
sw zero, 0(t8)
{op}
nop
{end(0x20,[])}
""",0x80,0x20)
        hook(site,cancel,original)
    out = extend_image(i)
    return out, dict(input_sha256=PIN,output_sha256=sha(out),delays_ms=DELAYS,
        hooks=[hex(x['va']) for x in i.edits if x.get('va')],routines=i.routines)
