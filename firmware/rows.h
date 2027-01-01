/* What every NeoFantasy list shares: a heading with the place in the list, and seven rows with an
 * icon. Each list is compiled with its own icons, from art.h. */
#ifndef ROWS_H
#define ROWS_H

enum { HEADING_TOP = 23, LIST_TOP = 40, ROW_HEIGHT = 40, ROWS = 7, ICON_LEFT = 11, TEXT_LEFT = 37,
       TEXT_RIGHT = 212, ARROW_LEFT = 221, NAME_LENGTH = 128 };

/* How a row is drawn: with an arrow, and with texts from the menus instead of titles. */
enum { OPENS = 1, MENU_TEXT = 2 };

typedef struct { unsigned text_mode, font, color, back; } Style;

static Style begin(void)
{
    Style style = {set_text_mode(1), set_font(2), TEXT_COLOR, TEXT_BACK};
    TEXT_BACK = MENU_BACK;
    return style;
}

static void end(Style style)
{
    set_text_mode(style.text_mode);
    set_font(style.font);
    TEXT_COLOR = style.color;
    TEXT_BACK = style.back;
}

static void draw_icon(unsigned icon, int top, unsigned color, unsigned back)
{
    set_window(ICON_LEFT, top, ICON_LEFT + 15, top + 15);
    for (unsigned y = 0; y < 16; y++)
        for (unsigned x = 0; x < 16; x++)
            push_pixel(icons[icon][y] >> x & 1 ? color : back);
}

/* Draw text from the left, with dots at the end when it is too long. */
static void draw_fitted(int left, int top, int right, const uint16_t *text, unsigned flags)
{
    uint16_t line[NAME_LENGTH + 3];
    unsigned length = 0;
    Box box = {left, top, right, top + 15};
    while (length < NAME_LENGTH && text[length]) {
        line[length] = text[length];
        length++;
    }
    line[length] = 0;
    while (length && (int)text_width(line) > right - left) {
        length--;
        line[length] = line[length + 1] = '.';
        line[length + 2] = 0;
    }
    TEXT_IS_ORDERED = (flags & MENU_TEXT) != 0;
    draw_text(&box, &box, line, 0);
    TEXT_IS_ORDERED = 0;
}

static uint16_t *put_number(uint16_t *out, unsigned number)
{
    if (number > 9)
        out = put_number(out, number / 10);
    *out++ = '0' + number % 10;
    *out = 0;
    return out;
}

/* Where the heading ends, so that the longest place, such as 12/12, fits beside it. */
static int heading_right(unsigned count)
{
    uint16_t text[14], *out = put_number(text, count);
    *out++ = '/';
    put_number(out, count);
    return 229 - 8 - (int)text_width(text);
}

/* The place in the list, at the right of the heading. Number 0 shows the count alone. */
static void draw_place(unsigned number, unsigned count)
{
    uint16_t text[14], *out = text;
    Box box = {heading_right(count) + 3, HEADING_TOP, 229, HEADING_TOP + 15};
    fill(box.left, box.top, 239, box.bottom, THEME_BACK);
    if (!count)
        return;
    if (number) {
        out = put_number(out, number);
        *out++ = '/';
    }
    put_number(out, count);
    TEXT_COLOR = THEME_ACCENT;
    draw_text(&box, &box, text, 1);
}

static void draw_heading(const uint16_t *name, unsigned count, unsigned flags)
{
    fill(0, HEADING_TOP, 239, LIST_TOP - 2, THEME_BACK);
    fill(0, LIST_TOP - 1, 239, LIST_TOP - 1, THEME_ACCENT);
    TEXT_COLOR = THEME_ACCENT;
    draw_string(11, HEADING_TOP, u"~/"); /* like a folder in a terminal */
    TEXT_COLOR = THEME_TEXT;
    for (int i = 0; i < 2; i++) /* letters drawn twice get harder edges, so they look bold */
        draw_fitted(11 + 16, HEADING_TOP, heading_right(count), name, flags);
}

static void draw_menu_heading(unsigned text, unsigned count)
{
    uint16_t name[NAME_LENGTH];
    copy_menu_text(text, name, NAME_LENGTH);
    draw_heading(name, count, MENU_TEXT);
}

/* The value, if any, stands in a second line. Returns whether the text is scrolling now. */
static int draw_row(unsigned row, unsigned icon, const uint16_t *text, const uint16_t *value,
                    int chosen, unsigned flags)
{
    int top = LIST_TOP + row * ROW_HEIGHT, scrolls = 0;
    unsigned back = chosen ? THEME_ACCENT : THEME_BACK;
    fill(0, top, 239, top + ROW_HEIGHT - 2, back);
    fill(0, top + ROW_HEIGHT - 1, 239, top + ROW_HEIGHT - 1, LINE_COLOR);
    draw_icon(icon, top + 12, chosen ? 0xFFFF : THEME_ACCENT, back);
    if (flags & OPENS)
        draw_picture(chosen ? 131 : 130, ARROW_LEFT, top + 14);
    if (value) {
        TEXT_COLOR = chosen ? 0xFFFF : THEME_ACCENT;
        draw_fitted(TEXT_LEFT, top + 21, TEXT_RIGHT, value, flags);
    }
    TEXT_COLOR = chosen ? 0xFFFF : THEME_TEXT;
    top += value ? 3 : 12;
    if (chosen && text_width(text) > TEXT_RIGHT - TEXT_LEFT) {
        Box box = {TEXT_LEFT, top, TEXT_RIGHT, top + 15};
        start_scroll(&box, TEXT_LEFT | (uint32_t)top << 16, 16u << 16, 0, text, 30);
        scrolls = 1;
        TEXT_IS_ORDERED = (flags & MENU_TEXT) != 0;
        draw_text(&box, &box, text, 0);
        TEXT_IS_ORDERED = 0;
    } else {
        draw_fitted(TEXT_LEFT, top, TEXT_RIGHT, text, flags);
    }
    return scrolls;
}

static void keep_scrolling(unsigned message, const uint16_t *text)
{
    if (has_message(message)) {
        TEXT_COLOR = 0xFFFF;
        step_scroll(text);
    }
}

static void clear_below(unsigned rows)
{
    if (rows < ROWS)
        fill(0, LIST_TOP + rows * ROW_HEIGHT, 239, 319, THEME_BACK);
}
#endif
