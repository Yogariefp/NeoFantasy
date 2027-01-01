/* In the place of the official pixel loop, of the function that measured the letters A to Z, and
   of the part of the official lock screen that lock.c leaves free. */
INCLUDE fosi.ld
PHDRS { first PT_LOAD FLAGS(7); second PT_LOAD FLAGS(7); third PT_LOAD FLAGS(7); }
SECTIONS
{
    . = 0x030633AC;
    .first : { *(.first) } :first
    ASSERT(. <= 0x03063444, "letter.c: the first part is too long")
    . = 0x03063E06;
    .second : { *(.second) } :second
    ASSERT(. <= 0x03063E5E, "letter.c: the second part is too long")
    . = 0x03065DE8;
    .third : { *(.third) *(.text*) *(.rodata*) *(.data*) *(.bss*) } :third
    ASSERT(. <= 0x03065E20, "letter.c: the third part is too long")
    /DISCARD/ : { *(.ARM*) *(.comment) *(.note*) }
}
