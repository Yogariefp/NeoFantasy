/* Past the official list of Bluetooth devices. */
INCLUDE fosi.ld
decode_name = 0x0307D40D;
PHDRS { main PT_LOAD FLAGS(7); }
SECTIONS
{
    . = 0x0307E7F0;
    .main : { *(.text*) *(.rodata*) *(.data*) *(.bss*) . = ALIGN(4); } :main
    ASSERT(. <= 0x03080B54, "bluetooth.c: the code is too long")
    /DISCARD/ : { *(.ARM*) *(.comment) *(.note*) }
}
