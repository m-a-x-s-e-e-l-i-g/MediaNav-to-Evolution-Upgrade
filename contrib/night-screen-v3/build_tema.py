import pefile, struct, sys
from keystone import Ks, KS_ARCH_MIPS, KS_MODE_MIPS32, KS_MODE_LITTLE_ENDIAN
from elftools.elf.elffile import ELFFile
src, out = sys.argv[1], sys.argv[2]
pe = pefile.PE(src); base = pe.OPTIONAL_HEADER.ImageBase; d = bytearray(open(src, 'rb').read())
off = lambda va: pe.get_offset_from_rva(va - base)
rd = lambda va: struct.unpack_from('<I', d, off(va))[0]
def wr(va, w): struct.pack_into('<I', d, off(va), w)
ks = Ks(KS_ARCH_MIPS, KS_MODE_MIPS32 + KS_MODE_LITTLE_ENDIAN)
def asm(code, va):
    enc, _ = ks.asm('.set noreorder\n' + code, va); return bytes(enc)
def put(va, b):
    o = off(va); d[o:o + len(b)] = b
e = ELFFile(open('tema.elf', 'rb')); t = e.get_section_by_name('.text')
sym = {s.name: s['st_value'] for s in e.get_section_by_name('.symtab').iter_symbols()}
code = t.data(); assert t['sh_addr'] == 0x3a9000 and len(code) < 0x6f00
assert all(b == 0 for b in d[off(0x3a8600):off(0x3a8600) + 0x7900]), 'area ocupada'
assert len(code) < 0x6f00
put(0x3a9000, code)
# desfaz os testes de tema (claro -> M0)
if rd(0x1fd20) == 0x24130000: wr(0x1fd20, 0x24130003)
if rd(0xbcfac) == 0x24050000: wr(0xbcfac, 0x24050003)
assert rd(0x1fd3c) == 0x3c0a0018 and rd(0xbcf60) == 0x240803f2, (hex(rd(0x1fd3c)), hex(rd(0xbcf60)))
# entrada 1 da tabela de skins -> PASTA (0x300C00)
assert rd(0x1858f4) == 0x14f5ac; wr(0x1858f4, 0x300C00)
C1, C2 = 0x3a8600, 0x3a8680
put(C1, asm(f'''addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 sw $gp,0x18($sp)
 jal {sym['tema_boot']:#x}
 move $a0,$s3
 move $s3,$v0
 lw $gp,0x18($sp)
 lw $ra,0x1c($sp)
 addiu $sp,$sp,0x20
 lui $t2,0x18
 j 0x1fd40
 nop''', C1))
put(C2, asm(f'''addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 sw $gp,0x18($sp)
 move $a0,$s2
 jal {sym['tema_cmd']:#x}
 move $a1,$s1
 move $s2,$v0
 lw $gp,0x18($sp)
 lw $ra,0x1c($sp)
 addiu $sp,$sp,0x20
 j 0xbcfe4
 nop''', C2))
C3, C4, C5, C6 = 0x3a8700, 0x3a8780, 0x3a8800, 0x3a8880
# OnCommand da tela: ids novos 0x3fb/0x3fc
assert rd(0xbca08) == 0x27bdffc8 and rd(0xbca0c) == 0xafbf0034
put(C3, asm(f'''addiu $t0,$a1,-0x3fb
 sltiu $t0,$t0,2
 beqz $t0, orig
 nop
 addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 jal {sym['esc_cmd']:#x}
 nop
 lw $ra,0x1c($sp)
 addiu $sp,$sp,0x20
 jr $ra
 move $v0,$zero
orig:
 addiu $sp,$sp,-0x38
 j 0xbca10
 sw $ra,0x34($sp)''', C3))
put(0xbca08, asm(f'j {C3:#x}\n nop', 0xbca08))
# fim da criacao da tela: cria a linha nova
assert rd(0xbc658) == 0x8fb70390 and rd(0xbc65c) == 0x8fb60394
put(C4, asm(f'''addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 move $a0,$s3
 move $a1,$s4
 jal {sym['linha_cria']:#x}
 addiu $a2,$sp,0x20
 lw $ra,0x1c($sp)
 addiu $sp,$sp,0x20
 lw $s7,0x390($sp)
 j 0xbc660
 nop''', C4))
put(0xbc658, asm(f'j {C4:#x}', 0xbc658))
# ao mostrar a tela: textos das linhas
assert rd(0xbc6f0) == 0x0c02f578
put(C5, asm(f'''addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 jal 0xbd5e0
 sw $a0,0x18($sp)
 jal {sym['linhas_texto']:#x}
 lw $a0,0x18($sp)
 lw $ra,0x1c($sp)
 jr $ra
 addiu $sp,$sp,0x20''', C5))
put(0xbc6f0, asm(f'jal {C5:#x}', 0xbc6f0))
# toque (WM_LBUTTONDOWN no framework)
assert rd(0x13531c) == 0x8e040050 and rd(0x135320) == 0x0c04ffbe, (hex(rd(0x13531c)),hex(rd(0x135320)))
put(C6, asm(f'''addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 move $a0,$s0
 jal {sym['toque']:#x}
 move $a1,$s4
 lw $ra,0x1c($sp)
 addiu $sp,$sp,0x20
 lw $a0,0x50($s0)
 jal 0x13fef8
 addiu $a1,$zero,0x3f8
 j 0x135328
 nop''', C6))
put(0x13531c, asm(f'j {C6:#x}\n nop', 0x13531c))
put(0x1fd3c, asm(f'j {C1:#x}', 0x1fd3c))   # slot = addiu t0 (inofensivo, refeito na volta)
put(0xbcf60, asm(f'j {C2:#x}\n nop', 0xbcf60))

# tela escura: registra quando abre (vtable do CDarkDlg, entrada OnShow 0x21128)
C7=0x3a8900
assert rd(0x14f714) == 0x21128
put(C7, asm(f'''addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 jal 0x21128
 sw $a0,0x18($sp)
 sw $v0,0x14($sp)
 jal {sym['escura_log']:#x}
 lw $a0,0x18($sp)
 lw $v0,0x14($sp)
 lw $ra,0x1c($sp)
 jr $ra
 addiu $sp,$sp,0x20''', C7))
wr(0x14f714, C7)
# tela escura: ao fechar (vtable slot 24 = 0x2189c) para o relogio
C8=0x3a8980
assert rd(0x14f74c) == 0x2189c
put(C8, asm(f'''addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 sw $a0,0x18($sp)
 jal {sym['escura_fecha']:#x}
 nop
 lw $a0,0x18($sp)
 lw $ra,0x1c($sp)
 j 0x2189c
 addiu $sp,$sp,0x20''', C8))
wr(0x14f74c, C8)
# Present: tela escura com modelo -> nosso desenho (sem piscar)
C9=0x3a8a00
assert rd(0x13d220) == 0x27bdffc8 and rd(0x13d224) == 0xafbf0030
put(C9, asm(f'''addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 sw $a0,0x18($sp)
 sw $a1,0x14($sp)
 sw $a2,0x10($sp)
 jal {sym['escura_present']:#x}
 nop
 lw $a0,0x18($sp)
 lw $a1,0x14($sp)
 lw $a2,0x10($sp)
 lw $ra,0x1c($sp)
 beqz $v0, orig
 addiu $sp,$sp,0x20
 jr $ra
 nop
orig:
 addiu $sp,$sp,-0x38
 j 0x13d228
 sw $ra,0x30($sp)''', C9))
put(0x13d220, asm(f'j {C9:#x}\n nop', 0x13d220))
# H7: OnCommand da tela escura (vtable slot 17) -> escura_cmd (controles por toque; sair chama o original)
assert rd(0x14f730) == 0x21198
wr(0x14f730, sym['escura_cmd'])
# H7: WM_MOUSEMOVE no framework (0x13533c: move a1,s4 / jal 0x135bcc / move a0,s0) -> escura_move
C10=0x3a8a80
assert rd(0x13533c) == 0x02802825 and rd(0x135340) == 0x0c04d6f3 and rd(0x135344) == 0x02002025, (hex(rd(0x13533c)),hex(rd(0x135340)),hex(rd(0x135344)))
assert all(rd(C10+4*i)==0 for i in range(32))
put(C10, asm(f'''addiu $sp,$sp,-0x20
 sw $ra,0x1c($sp)
 move $a0,$s0
 jal {sym['escura_move']:#x}
 move $a1,$s4
 lw $ra,0x1c($sp)
 addiu $sp,$sp,0x20
 move $a1,$s4
 jal 0x135bcc
 move $a0,$s0
 j 0x135348
 nop''', C10))
put(0x13533c, asm(f'j {C10:#x}\n nop', 0x13533c))
open(out, 'wb').write(d)
pe2 = pefile.PE(out); pe2.OPTIONAL_HEADER.CheckSum = pe2.generate_checksum(); pe2.write(out)
print('ok', hex(sym['tema_boot']), hex(sym['tema_cmd']))
