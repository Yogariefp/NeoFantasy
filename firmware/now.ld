/* The official Now Playing module fills its memory, so this code takes the place of the official
 * drawing functions. The gaps hold constants that other official code reads. */
INCLUDE fosi.ld
find_lyrics = 0x0307DBA1;
open_lyrics = 0x0307DD93;
update_lyrics = 0x0307D641;
draw_song_info = 0x0307E987;
PHDRS { main PT_LOAD FLAGS(7); more PT_LOAD FLAGS(7); text PT_LOAD FLAGS(7); rest PT_LOAD FLAGS(7); last PT_LOAD FLAGS(7); }
SECTIONS
{
    . = 0x0307F1E8;
    .main : { *(.text*) } :main
    ASSERT(. <= 0x0307FB3A, "now.c: the main part is too long")
    . = 0x0307EF54;
    .more : { *(.more*) } :more
    ASSERT(. <= 0x0307F1E0, "now.c: the second part is too long")
    . = 0x0307E234;
    .words : { *(.words*) } :text
    ASSERT(. <= 0x0307E3F0, "now.c: the words are too long")
    . = 0x0307E8A4;
    .rest : { *(.rest*) } :rest
    ASSERT(. <= 0x0307E986, "now.c: the rest is too long")
    . = 0x0307E72C;
    .last : { *(.rodata*) *(.data*) *(.bss*) } :last
    ASSERT(. <= 0x0307E7C0, "now.c: the constants are too long")
    /DISCARD/ : { *(.ARM*) *(.comment) *(.note*) }
}
