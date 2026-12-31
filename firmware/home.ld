PHDRS { home PT_LOAD FLAGS(7); }
SECTIONS
{
    . = 0x0307E960;
    .home : { *(.text*) *(.rodata*) *(.data*) *(.bss*) . = ALIGN(4); } :home
    /DISCARD/ : { *(.ARM*) *(.comment) *(.note*) }
}
