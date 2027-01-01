/* Draws letters with smooth edges. Takes the place of the official loop that only knows on and off.
 *
 * The official font keeps 16 rows of 16 pixels for a letter. Our letters are 8 pixels wide, so the
 * same 32 bytes hold 2 bits for each pixel: 0 is the ground, 3 is the letter. There is little
 * room for this code, so its loop is in assembly and its parts are in three places. */
#include "fosi.h"

#define INK VALUE(uint16_t, 0x0302385C)
#define GROUND VALUE(uint16_t, 0x0302385E)
#define BUFFER VALUE(uint16_t, 0x030238B8)
enum { MIX = 0x07E0F81F };

/* The screen is kept in two pieces: the upper 240 rows and the lower 80. */
__attribute__((section(".third"), noinline)) static unsigned screen_pixel(unsigned x, unsigned y)
{
    uint32_t start = 0x030065A8, rows = 240;
    if (y >= 240) {
        start = 0x0306F224 - 2 * 240 * 240;
        rows = 80;
    }
    return VALUE(uint16_t, start + 2 * ((BUFFER * rows + y) * 240 + x));
}

static uint32_t spread(uint32_t color)
{
    return (color | color << 16) & MIX;
}

/* The ink over the ground. Part 0 is only ground, part 3 only ink. */
__attribute__((section(".second"), used)) unsigned mix(unsigned part, unsigned x, unsigned y,
                                                       unsigned has_ground)
{
    unsigned ground = has_ground ? GROUND : screen_pixel(x, y);
    part = part * 43 >> 2; /* 0, 10, 21 or 32 */
    uint32_t mixed = (spread(INK) * part + spread(ground) * (32 - part)) >> 5 & MIX;
    return (uint16_t)(mixed | mixed >> 16);
}

/* The official function jumps here. r0: kind of bitmap, r5: its rows, r6: y, r8: x, r9: height,
 * r10: width. The text mode is at 0x03023860. Bit 0: leave the ground as it is. Bit 1: swap the
 * colours. */
__asm__(
    ".syntax unified\n.thumb\n.section .first,\"ax\"\n.global enter_letter\n.thumb_func\n"
    "enter_letter:\n"
    "    ldr.w r11, =0x0302385C\n"
    "    movs r7, #1\n"              /* bits for each pixel */
    "    cmp r0, #2\n"               /* a letter, not another bitmap */
    "    bne 1f\n"
    "    ldrb.w r0, [r5, #33]\n"     /* its width: 0x10 marks our letters */
    "    cmp r0, #0x10\n"
    "    it eq\n"
    "    moveq r7, #2\n"
    "1:  ldrh r4, [r5], #2\n"        /* a row */
    "    lsls r4, r4, #16\n"
    "    movs r0, #0\n"
    "2:  str r0, [sp]\n"             /* the column */
    "    rsb.w r1, r7, #32\n"
    "    lsr.w r0, r4, r1\n"
    "    lsls r4, r7\n"
    "    cmp r7, #1\n"
    "    it eq\n"
    "    addeq.w r0, r0, r0, lsl #1\n" /* 1 bit: 0 or 3 */
    "    ldrh.w r1, [r11, #4]\n"
    "    lsls r2, r1, #30\n"
    "    it mi\n"
    "    eormi r0, r0, #3\n"
    "    subs.w r3, r2, #0x40000000\n"
    "    bne 3f\n"
    "    cbz r0, 4f\n"
    "3:  ldr r1, [sp]\n"
    "    add r1, r8\n"
    "    uxth r1, r1\n"
    "    mov r2, r6\n"
    "    bl mix\n"
    "    mov r2, r0\n"
    "    ldr r0, [sp]\n"
    "    add r0, r8\n"
    "    uxth r0, r0\n"
    "    uxth r1, r6\n"
    "    bl plot\n"
    "4:  ldr r0, [sp]\n"
    "    adds r0, #1\n"
    "    cmp r0, r10\n"
    "    blt 2b\n"
    "    adds r6, #1\n"
    "    subs.w r9, r9, #1\n"
    "    bne 1b\n"
    "    pop.w {r3, r4, r5, r6, r7, r8, r9, r10, r11, pc}\n"
    "    .ltorg\n");
