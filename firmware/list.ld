/* Past the official list modules and the small ones they load, before the tag reader. */
INCLUDE fosi.ld
entry_name = 0x0307D4E3; /* of the library list */
PHDRS { list PT_LOAD FLAGS(7); }
SECTIONS
{
    . = 0x0307EE50;
    .list : { KEEP(*(.entries)) *(.text*) *(.rodata*) *(.data*) *(.bss*) . = ALIGN(4); } :list
    ASSERT(. <= 0x03080B54, "list.c: the code is too long")
    /DISCARD/ : { *(.ARM*) *(.comment) *(.note*) }
}
