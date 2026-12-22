ENTRY(tema_boot)
SECTIONS { . = 0x3a9000; .text : { *(.text*) *(.rodata*) } /DISCARD/ : { *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.MIPS.*) *(.reginfo) *(.comment) *(.note*) *(.pdr) *(.gnu*) *(.eh_frame*) } }
