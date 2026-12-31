/* NeoFantasy home screen: rune rain behind a cover, a typed quote, and the menu.
 *
 * The official main loop calls paint_home() again and again while home is open. Each call draws
 * only what has changed. The wheel and opening an entry are still handled by the official code.
 * The select button only waits for a page to turn first. */
#include "fosi.h"
#include "art.h"

enum {
    ART_TOP = 28, RAIN_TOP = 30, COVER_LEFT = 58, COVER_TOP = 31,
    COLUMNS = 6, ROWS = 9, CELL_WIDTH = 9, TRAIL = 9, CYCLE = 15,
    QUOTE_TOP = 157, QUOTE_TEXT_TOP = 160, QUOTE_LEFT = 8, QUOTE_LIMIT = 222,
    MENU_TOP = 180, FIRST_ROW = 183, ROW_HEIGHT = 27, VISIBLE_ROWS = 5,
    /* in ticks of 10 ms */ RAIN_TICKS = 9, LETTER_TICKS = 3, BLINK_TICKS = 45, SHOW_TICKS = 600,
    PAGE_WIDTH = 78, PAGE_TICKS = 16, LINE_CAPACITY = 48, QUOTES_PER_MOOD = 8, NOTHING = 0xFF,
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
static const uint8_t page_edges[PAGE_BANDS + 1] = {0, 3, 26, 44, 58, 69, PAGE_WIDTH};
static const uint8_t column_left[COLUMNS] = {4, 23, 42, 189, 208, 227};

/* The loader copies this from flash each time home opens, so these start fresh. */
static struct {
    uint32_t rain_time, letter_time, blink_time, line_time, dice;
    uint16_t line[LINE_CAPACITY + 3], shown[LINE_CAPACITY + 3];
    uint8_t line_length, typed, cursor_left, cursor_on, line_count, mood;
    uint32_t page_time; /* when the page began to turn, or 0 */
    int16_t page_left;
    uint8_t page_back, redraw;
    uint8_t chosen, first_row;
    uint8_t head[COLUMNS], rune[COLUMNS][ROWS], level[COLUMNS][ROWS];
} home __attribute__((section(".data"))) = {.chosen = NOTHING, .first_row = NOTHING};

static void fill_columns(int from, int to, unsigned color)
{
    if (from < 0)
        from = 0;
    if (to > 240)
        to = 240;
    if (from < to)
        fill(from, 0, to - 1, 319, color);
}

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

/* While music is open, the title and the artist from the song's tags take turns with the quotes. */
static void choose_line(uint32_t now)
{
    unsigned length = 0;
    const volatile uint16_t *song = 0;
    if (home.mood != IDLE && home.line_count % 4 == 0)
        song = SONG_TITLE[0] ? SONG_TITLE : SONG_FILE;
    if (home.mood != IDLE && home.line_count % 4 == 2)
        song = SONG_ARTIST;
    home.line[length++] = '>';
    home.line[length++] = ' ';
    if (song && song[0]) {
        for (unsigned i = 0; length < LINE_CAPACITY && song[i]; i++)
            home.line[length++] = song[i];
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
        unsigned letters = (now - home.letter_time) / LETTER_TICKS;
        if (letters) { /* more than one when the player is busy, so typing keeps its speed */
            unsigned left = home.line_length - home.typed;
            home.letter_time += letters * LETTER_TICKS;
            draw_cursor(0);
            home.typed += letters < left ? letters : left;
            draw_line();
            draw_cursor(1);
            home.blink_time = home.line_time = now;
        }
    } else if (now - home.line_time >= SHOW_TICKS) {
        choose_line(now);
    } else if (now - home.blink_time >= BLINK_TICKS) {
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

/* A page crosses the screen: from right to left when an entry opens, back again when home returns.
 * Each step draws the page and clears only what it has just left. */
static void turn_page(uint32_t now)
{
    unsigned time = now - home.page_time;
    int rest = time < PAGE_TICKS ? PAGE_TICKS - time : 0;
    int way = 240 + PAGE_WIDTH;
    int moved = way - way * rest * rest / (PAGE_TICKS * PAGE_TICKS);
    int left = home.page_back ? moved - PAGE_WIDTH : 240 - moved;
    int before = home.page_left;
    home.page_left = left;
    if (left == before)
        return;
    if (home.page_back)
        fill_columns(before, left, THEME_BACK);
    else
        fill_columns(left + PAGE_WIDTH, before + PAGE_WIDTH, THEME_BACK);
    for (unsigned band = 0; band < PAGE_BANDS; band++) {
        /* The bright edge leads the way. */
        int start = page_edges[band], end = page_edges[band + 1];
        if (home.page_back)
            fill_columns(left + PAGE_WIDTH - end, left + PAGE_WIDTH - start, page_colors[band]);
        else
            fill_columns(left + start, left + end, page_colors[band]);
    }
    int from = left + 16 < 0 ? 0 : left + 16, to = left + 61 > 239 ? 239 : left + 61;
    if (from <= to) /* lines of writing */
        for (int top = 20; top < 300; top += 14)
            fill(from, top, to, top + 1, PAGE_INK);
}

static void start_page(uint32_t now, int back)
{
    home.page_time = now | 1;
    home.page_back = back;
    home.page_left = back ? -PAGE_WIDTH : 240;
}

static int page_is_turning(uint32_t now)
{
    return home.page_time && now - home.page_time < PAGE_TICKS;
}

/* Would the official code open a new screen now, instead of a message? */
static int entry_opens(void)
{
    if (HOME_CHOSEN == 0)
        return is_open(WINDOWS, MUSIC_WINDOW) == 1;
    return HOME_CHOSEN >= 5 || LIBRARY_SONGS != 0;
}

/* Called by the official home screen instead of official_button(). */
uint32_t next_button(void)
{
    uint32_t button = official_button(), now = TICKS;
    if (home.page_time && !home.page_back) {
        if (has_message(LOCKED)) {
            home.page_time = 0;
            home.redraw = 1;
            return button;
        }
        if (page_is_turning(now))
            return 0;
        home.page_time = 0;
        home.redraw = 1; /* in case home stays */
        return BUTTON_SELECT;
    }
    if (button == BUTTON_SELECT && !HOME_SUBLIST && home.dice && entry_opens()) {
        start_page(now, 0);
        return 0;
    }
    return button;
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
    if (has_message(LOCKED)) /* the lock screen is in front, and asks for a redraw when it opens */
        return;
    if (HOME_POPUP && !has_message(REDRAW) && !has_message(REDRAW_AFTER_POPUP))
        return;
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
        start_page(now, 1);
    }
    everything |= home.redraw;
    home.redraw = 0;
    if (home.page_time) {
        turn_page(now);
        if (page_is_turning(now) || !home.page_back)
            goto done;
        home.page_time = 0;
        everything = 1;
    }
    if (everything) {
        draw_everything(now);
        post_message(SHOW_BATTERY);
        post_message(SHOW_VOLUME);
    }
    draw_menu(0);
    if (now - home.rain_time >= RAIN_TICKS) {
        home.rain_time = now;
        step_rain(0);
    }
    step_line(now);
    draw_status_bar(everything);

done:
    set_text_mode(text_mode);
    TEXT_BACK = text_back;
    TEXT_COLOR = text_color;
    set_font(font);
}

/* tools/home.py reads these addresses and points the official code to them. */
__attribute__((section(".entries"), used)) static const void *const entries[] = {
    (const void *)paint_home, (const void *)next_button};
