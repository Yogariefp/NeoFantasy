/* NeoFantasy home screen: rune rain behind a cover, a typed quote, and the menu.
 *
 * The official main loop calls paint_home() again and again while home is open. Each call draws
 * only what has changed. Buttons, the wheel and opening an entry are still handled by the
 * official code. */
#include "fosi.h"
#include "art.h"

enum {
    ART_TOP = 28, RAIN_TOP = 30, COVER_LEFT = 58, COVER_TOP = 31,
    COLUMNS = 6, ROWS = 9, CELL_WIDTH = 9, TRAIL = 9, CYCLE = 15,
    QUOTE_TOP = 157, QUOTE_TEXT_TOP = 160, QUOTE_LEFT = 8, QUOTE_LIMIT = 222,
    MENU_TOP = 180, FIRST_ROW = 183, ROW_HEIGHT = 27, VISIBLE_ROWS = 5,
    RAIN_MS = 240, LETTER_MS = 45, BLINK_MS = 480, SHOW_MS = 7000,
    LINE_CAPACITY = 48, QUOTES_PER_MOOD = 8, NOTHING = 0xFF,
};
enum { IDLE, PLAYING, PAUSED };

static const char *const quotes[3][QUOTES_PER_MOOD] = {
    {"The tavern is quiet...", "A lute gathers dust", "The bards await your call",
     "Which tale tonight?", "An owl watches the gate", "The hearth burns low",
     "No quest too small", "The scrolls lie unread"},
    {"The bard plays on", "The whole tavern listens", "Even the dragon hums",
     "A fine tune, traveler", "The runes dance along", "Mead flows, music grows",
     "The torches sway in time", "Sing on, brave bard"},
    {"The bard rests his voice", "A hush falls on the hall", "The lute is still warm",
     "The crowd holds its breath", "Shall the song go on?", "The dragon wants more",
     "The bard sips his mead", "Silence... a trap?"},
};
static const uint8_t column_left[COLUMNS] = {4, 23, 42, 189, 208, 227};

/* The loader copies this from flash each time home opens, so these start fresh. */
static struct {
    uint32_t rain_time, letter_time, blink_time, line_time, dice;
    uint16_t line[LINE_CAPACITY + 3], shown[LINE_CAPACITY + 3];
    uint8_t line_length, typed, cursor_left, cursor_on, line_count, mood;
    uint8_t chosen, first_row, step;
    uint8_t head[COLUMNS], rune[COLUMNS][ROWS], level[COLUMNS][ROWS];
} home __attribute__((section(".data"))) = {.chosen = NOTHING, .first_row = NOTHING};

static unsigned roll(unsigned sides)
{
    home.dice = home.dice * 1103515245u + 12345u;
    return (home.dice >> 16) % sides;
}

static void draw_cell(unsigned column, unsigned row, unsigned level)
{
    unsigned back = THEME_BACK;
    unsigned left = column_left[column], top = RAIN_TOP + row * RUNE_HEIGHT;
    set_window(left, top, left + CELL_WIDTH - 1, top + RUNE_HEIGHT - 1);
    for (unsigned y = 0; y < RUNE_HEIGHT; y++) {
        unsigned bits = level < RAIN_LEVELS ? runes[home.rune[column][row]][y] : 0;
        for (unsigned x = 0; x < CELL_WIDTH; x++)
            push_pixel(bits >> x & 1 ? rain_colors[level] : back);
    }
}

static unsigned level_of(unsigned age)
{
    if (age >= TRAIL)
        return RAIN_LEVELS;
    return age < 2 ? age : (age + 2) / 2;
}

static void step_rain(int everything)
{
    for (unsigned column = 0; column < COLUMNS; column++) {
        if (!everything)
            home.head[column] = (home.head[column] + 1) % CYCLE;
        for (unsigned row = 0; row < ROWS; row++) {
            unsigned age = (home.head[column] + CYCLE - row) % CYCLE;
            unsigned level = level_of(age);
            if (age == 0 && !everything)
                home.rune[column][row] = roll(RUNE_COUNT);
            if (everything || level != home.level[column][row]) {
                home.level[column][row] = level;
                draw_cell(column, row, level);
            }
        }
    }
}

static unsigned current_mood(void)
{
    if (is_open(WINDOWS, MUSIC_WINDOW) != 1)
        return IDLE;
    return PLAY_ICON == 1 ? PLAYING : PAUSED;
}

static void draw_line(void)
{
    Box box = {QUOTE_LEFT, QUOTE_TEXT_TOP, 239, QUOTE_TEXT_TOP + 15};
    for (unsigned i = 0; i < home.typed; i++)
        home.shown[i] = home.line[i];
    home.shown[home.typed] = 0;
    TEXT_COLOR = THEME_TEXT;
    if (home.typed)
        draw_text(&box, &box, home.shown, 0);
    home.cursor_left = QUOTE_LEFT + 2 + (home.typed ? text_width(home.shown) : 0);
}

static void draw_cursor(int on)
{
    home.cursor_on = on;
    fill(home.cursor_left, QUOTE_TEXT_TOP + 1, home.cursor_left + 5, QUOTE_TEXT_TOP + 13,
         on ? THEME_ACCENT : THEME_BACK);
}

/* While music is open, the song title from its tags takes turns with the quotes. */
static void choose_line(uint32_t now)
{
    unsigned length = 0;
    home.line[length++] = '>';
    home.line[length++] = ' ';
    if (home.mood != IDLE && home.line_count % 2 == 0 && SONG_TITLE[0]) {
        for (unsigned i = 0; length < LINE_CAPACITY && SONG_TITLE[i]; i++)
            home.line[length++] = SONG_TITLE[i];
    } else {
        const char *quote = quotes[home.mood][roll(QUOTES_PER_MOOD)];
        while (*quote && length < LINE_CAPACITY)
            home.line[length++] = (uint8_t)*quote++;
    }
    home.line[length] = 0;
    if (text_width(home.line) > QUOTE_LIMIT - QUOTE_LEFT) { /* the prompt goes first */
        length -= 2;
        for (unsigned i = 0; i <= length; i++)
            home.line[i] = home.line[i + 2];
    }
    if (text_width(home.line) > QUOTE_LIMIT - QUOTE_LEFT) {
        do {
            length--;
            home.line[length] = '.';
            home.line[length + 1] = '.';
            home.line[length + 2] = 0;
        } while (length > 3 && text_width(home.line) > QUOTE_LIMIT - QUOTE_LEFT);
        length += 2;
    }
    home.line_length = length;
    home.typed = 0;
    home.line_count++;
    home.letter_time = home.line_time = now;
    fill(0, QUOTE_TOP + 1, 239, MENU_TOP - 1, THEME_BACK);
    draw_line();
}

static void step_line(uint32_t now)
{
    unsigned mood = current_mood();
    if (mood != home.mood) {
        home.mood = mood;
        home.line_count = 0;
        choose_line(now);
    } else if (home.typed < home.line_length) {
        if (now - home.letter_time >= LETTER_MS) {
            home.letter_time = now;
            draw_cursor(0);
            home.typed++;
            draw_line();
            draw_cursor(1);
            home.blink_time = home.line_time = now;
        }
    } else if (now - home.line_time >= SHOW_MS) {
        choose_line(now);
    } else if (now - home.blink_time >= BLINK_MS) {
        home.blink_time = now;
        draw_cursor(!home.cursor_on);
    }
}

static void draw_row(unsigned row)
{
    unsigned entry = home.first_row + row;
    int top = FIRST_ROW + row * ROW_HEIGHT;
    int chosen = entry == home.chosen;
    fill(0, top, 239, top + ROW_HEIGHT - 2, chosen ? THEME_ACCENT : THEME_BACK);
    TEXT_COLOR = chosen ? 0xFFFF : THEME_TEXT;
    draw_menu_text(12, top + 5, 200, 16, 0, HOME_TEXT(entry));
    draw_picture(chosen ? 131 : 130, 219, top + 7);
}

static void draw_menu(int everything)
{
    unsigned chosen = HOME_CHOSEN < HOME_ENTRIES ? HOME_CHOSEN : 0;
    unsigned before = home.chosen, first = home.first_row;
    if (first == NOTHING)
        first = 0;
    if (chosen < first)
        first = chosen;
    if (chosen >= first + VISIBLE_ROWS)
        first = chosen - VISIBLE_ROWS + 1;
    everything |= first != home.first_row;
    home.first_row = first;
    home.chosen = chosen;
    for (unsigned row = 0; row < VISIBLE_ROWS; row++)
        if (everything || (before != chosen && (first + row == before || first + row == chosen)))
            draw_row(row);
}

static void draw_everything(uint32_t now)
{
    fill(0, 0, 239, 319, THEME_BACK);
    fill(0, ART_TOP - 1, 239, ART_TOP - 1, THEME_ACCENT);
    fill(0, QUOTE_TOP, 239, QUOTE_TOP, THEME_ACCENT);
    fill(0, MENU_TOP, 239, MENU_TOP, THEME_ACCENT);
    draw_picture(COVER, COVER_LEFT, COVER_TOP);
    step_rain(1);
    home.mood = current_mood();
    choose_line(now);
    draw_menu(1);
}

void paint_home(void)
{
    uint32_t now = TICKS;
    unsigned text_mode = set_text_mode(1), font = set_font(2);
    unsigned text_color = THEME_TEXT, text_back = TEXT_BACK;
    int everything = has_message(REDRAW) != 0;
    TEXT_BACK = MENU_BACK;
    everything |= take_message(REDRAW_AFTER_POPUP) != 0;
    /* Moving to the last entry asks for a redraw too. The menu alone is enough then. */
    if (take_message(HOME_REDRAW))
        everything |= HOME_CHOSEN == home.chosen;
    take_message(HOME_MOVED);
    clear_message(SCROLL_TEXT);

    if (!home.dice) { /* first call since home opened */
        home.dice = now | 1;
        for (unsigned column = 0; column < COLUMNS; column++) {
            home.head[column] = roll(CYCLE);
            for (unsigned row = 0; row < ROWS; row++)
                home.rune[column][row] = roll(RUNE_COUNT);
        }
        everything = 1;
    }
    if (everything) {
        draw_everything(now);
        post_message(SHOW_BATTERY);
        post_message(SHOW_VOLUME);
    }
    draw_menu(0);
    if (now - home.rain_time >= RAIN_MS) {
        home.rain_time = now;
        step_rain(0);
    }
    step_line(now);
    draw_status_bar(everything);

    set_text_mode(text_mode);
    TEXT_BACK = text_back;
    TEXT_COLOR = text_color;
    set_font(font);
}
