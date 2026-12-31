/* NeoFantasy lock screen: every wheel step wakes two runes of a ring. When all twelve are awake the
 * seal glows and the gate opens. It replaces the official drawing function in the same place. */
#include "fosi.h"
#include "art.h"

enum { STEPS = 6, GLOW_TICKS = 12, OPEN_TICKS = 30, CENTER = 120, EDGE = 3,
       CLOCK_TOP = 34, DATE_TOP = 80, HINT_TOP = 294 };

#define REST __attribute__((section(".rest")))

static struct {
    uint32_t opening; /* when the gate began to open, or 0 */
    uint8_t awake, minute, inner;
} lock __attribute__((section(".rest.data")));

static const uint8_t clock_left[5] = {67, 90, 113, 124, 147};

REST __attribute__((noinline)) static uint16_t *two_digits(uint16_t *text, unsigned number)
{
    text[0] = '0' + number / 10;
    text[1] = '0' + number % 10;
    text[2] = 0;
    return text + 2;
}

REST static void draw_battery(void)
{
    draw_part(WALLPAPER + 1, 0, 197, 26, 0, 7, 14);
    if (!take_message(CHARGING))
        draw_masked(150 + BATTERY, 197, 7);
    else if (SECONDS & 1)
        draw_masked(150, 197, 7);
}

/* The same stripe on both sides of the middle. */
REST __attribute__((noinline)) static void stripes(int from, int to, unsigned color)
{
    if (from >= to)
        return;
    fill(CENTER - to, 0, CENTER - 1 - from, 319, color);
    fill(CENTER + from, 0, CENTER - 1 + to, 319, color);
}

REST __attribute__((noinline)) static void open_gate(unsigned time)
{
    unsigned rest = time < OPEN_TICKS ? OPEN_TICKS - time : 0;
    int gap = CENTER - CENTER * rest * rest / (OPEN_TICKS * OPEN_TICKS);
    int inner = gap > EDGE ? gap - EDGE : 0;
    stripes(lock.inner, inner, 0);
    stripes(inner, gap, SEAL_LIGHT);
    lock.inner = inner;
}

REST __attribute__((noinline)) static void draw_status(void)
{
    uint16_t text[4], *end = text;
    unsigned volume = VOLUME;
    if (volume >= 100) {
        *end++ = '1';
        volume -= 100;
    }
    two_digits(end, volume);
    draw_masked(132, 10, 7);
    draw_digits(249, text, 9, 20, 8);
    draw_masked(119 + PLAY_ICON, 53, 8);
    draw_mode_icon(286 + PLAY_MODE, 76, 5);
}

REST __attribute__((noinline)) static void step_opening(void)
{
    unsigned time = TICKS - lock.opening;
    UNLOCK_STEPS = STEPS; /* no way back now */
    if (time < GLOW_TICKS)
        return;
    open_gate(time - GLOW_TICKS);
    send_screen();
    if (time >= GLOW_TICKS + OPEN_TICKS) {
        lock.opening = UNLOCK_STEPS = 0;
        clear_message(LOCKED);
        post_message(REDRAW);
    }
}

static void draw_everything(void)
{
    uint16_t text[12], *end;
    draw_picture(WALLPAPER + 1, 0, 0);

    two_digits(text, HOUR);
    two_digits(text + 3, MINUTE);
    text[2] = '0' + 10; /* the colon picture follows the digits */
    for (unsigned i = 0; i < 5; i++)
        draw_masked(16 + text[i] - '0', clock_left[i], CLOCK_TOP);

    unsigned mode = set_text_mode(1), font = set_font(2);
    unsigned color = TEXT_COLOR, back = TEXT_BACK;
    TEXT_COLOR = 0xFFFF;
    TEXT_BACK = 0;
    end = two_digits(two_digits(text, YEAR / 100), YEAR % 100);
    *end = '-';
    end = two_digits(end + 1, MONTH);
    *end = '-';
    two_digits(end + 1, DAY);
    draw_string(69, DATE_TOP, text);
    draw_menu_text(0, HINT_TOP, 240, 15, 2, 0x79);
    set_text_mode(mode);
    TEXT_BACK = back;
    TEXT_COLOR = color;
    set_font(font);
    draw_status();
}

void paint_lock(int everything)
{
    int changed = take_message(UNLOCK_MOVED);
    everything |= take_message(REDRAW) | (MINUTE != lock.minute);
    if (everything) {
        lock.minute = MINUTE;
        lock.opening = lock.awake = 0;
        draw_everything();
        post_message(SHOW_BATTERY);
        changed = 1;
    }
    if (lock.opening) {
        step_opening();
        return;
    }
    if (changed) {
        unsigned steps = UNLOCK_STEPS;
        if (steps < lock.awake) {
            draw_part(WALLPAPER + 1, 0, RING_LEFT, RING_SIZE, 0, RING_TOP, RING_SIZE);
            lock.awake = 0;
        }
        while (lock.awake < steps && lock.awake < STEPS) {
            draw_masked(RING_PART + lock.awake, part_left[lock.awake], part_top[lock.awake]);
            lock.awake++;
        }
        if (lock.awake == STEPS) {
            draw_masked(SEAL, SEAL_LEFT, SEAL_TOP);
            lock.inner = 0;
            lock.opening = TICKS | 1;
        }
    }
    if (take_message(SHOW_BATTERY)) {
        draw_battery();
        changed = 1;
    }
    if (changed) {
        send_screen();
        finish_redraw();
    }
}
