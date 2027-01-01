/* In place of the official drawing functions of the settings module, and past its end. The gaps
 * hold constants that other official code reads. */
INCLUDE fosi.ld
put_card_size = 0x0307E3F3;
PHDRS { main PT_LOAD FLAGS(7); text PT_LOAD FLAGS(7); words PT_LOAD FLAGS(7); steps PT_LOAD FLAGS(7); }
SECTIONS
{
    . = 0x030804AC;
    .main : { KEEP(*(.entries)) *(.text.paint_settings) *(.text.paint_page) . = ALIGN(4); } :main
    ASSERT(. <= 0x03080B54, "settings.c: the main part is too long")
    . = 0x0307F35C;
    .text : { *(.text*) *(.page*) } :text
    ASSERT(. <= 0x0307FA48, "settings.c: the shared part is too long")
    . = 0x0307D2F8;
    .words : { *(.rodata*) *(.data*) *(.bss*) } :words
    ASSERT(. <= 0x0307D7B8, "settings.c: the constants are too long")
    . = 0x0307F014;
    .steps : { *(.steps*) } :steps
    ASSERT(. <= 0x0307F354, "settings.c: the clock is too long")
    /DISCARD/ : { *(.ARM*) *(.comment) *(.note*) }
}
