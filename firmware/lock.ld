/* The official drawing function has 8 bytes in the middle that other code reads. They stay. */
INCLUDE fosi.ld
PHDRS { main PT_LOAD FLAGS(7); rest PT_LOAD FLAGS(7); }
SECTIONS
{
    . = 0x03065B64;
    .main : { *(.text.paint_lock) *(.text*) } :main
    ASSERT(. <= 0x03065DE8, "lock.c: the main part is too long") /* letter.c comes next */
    . = 0x03065E28;
    .rest : { *(.rest*) *(.rodata*) *(.data*) *(.bss*) } :rest
    ASSERT(. <= 0x03065FD4, "lock.c: the rest is too long")
    /DISCARD/ : { *(.ARM*) *(.comment) *(.note*) }
}
