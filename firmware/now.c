/* NeoFantasy Now Playing: the cover between two walls of runes that light up as the song goes on,
 * the song's names and format, a bar of blocks, and the official controls.
 *
 * The official main loop calls paint_now() again and again. Messages say what has changed. Buttons,
 * seeking, lyrics files and the page with file details are still official code. */
#include "fosi.h"
#include "art.h"

#define MORE __attribute__((section(".more"), noinline))
#define WORDS __attribute__((section(".words"), noinline))
#define REST __attribute__((section(".rest"), noinline))

int find_lyrics(const volatile uint16_t *song); /* 0 when there is a file */
void open_lyrics(void);
void update_lyrics(uint32_t time); /* 0: now */
void draw_song_info(void);

enum { COVER_VIEW, LYRICS_VIEW, INFO_VIEW };
enum { TITLE_TOP = 160, INFO_TITLE_TOP = 182, LINE_STEP = 19, FORMAT_TOP = 218,
       BAR_LEFT = 12, BAR_TOP = 238, BAR_BOTTOM = 245, BLOCK_STEP = 9, BLOCKS = 24,
       BAR_WIDTH = BLOCKS * BLOCK_STEP, TIME_TOP = 253, COUNT_TOP = 249, CONTROLS_TOP = 275,
       CONTROL_STEP = 50, LINE_LENGTH = 128, COVER_LINES = 8, MODE_LEFT = 76, MODE_TOP = 5 };
enum { OPENED = 0x39, SONG_CHANGED = 0x3A, SHOW_COVER = 0x3B, LYRICS_WAIT = 0x3C, SHOW_TIME = 0x40,
       SHOW_LENGTH = 0x41, SHOW_CONTROLS = 0x43, SHOW_COUNT = 0x49, SHOW_TITLE = 0x4A,
       SCROLL_TITLE = 0x4B, SHOW_BAR = 0x4D, SHOW_VIEW = 0x4F, SHOW_LYRICS = 0x50 };

#define VIEW VALUE(uint8_t, 0x030232BA)
#define PLAY_STATE VALUE(uint8_t, 0x03023924) /* 0 playing, 3 paused */
#define PLAY_WANTED VALUE(uint8_t, 0x030247EC)
#define CONTROL VALUE(uint8_t, 0x0302314A) /* 1 to 10, or 0: the bar */
#define CONTROL_PAGE VALUE(uint8_t, 0x0302314B)
#define SEEKING VALUE(uint8_t, 0x030247EA) /* 6 while seeking */
#define SEEK_BACK VALUE(uint32_t, 0x03004408)
#define SEEK_ON VALUE(uint32_t, 0x0300440C)
#define SEEK_START VALUE(uint32_t, 0x03004414)
#define SONG_NUMBER VALUE(uint16_t, 0x03023982)
#define SONG_COUNT VALUE(uint16_t, 0x03023980)
#define CUE_START VALUE(uint32_t, 0x030239C8)
#define CUE_END VALUE(uint32_t, 0x030239CC)
#define CODEC VALUE(uint32_t, 0x0304B4D4)
#define SHOWN_SECOND VALUE(uint32_t, 0x0304AD98)
#define SONG_ALBUM ((const volatile uint16_t *)0x0304B180)
#define TITLE_LINE ((uint16_t *)0x03024804)
#define HAS_LYRICS VALUE(uint8_t, 0x030247E5)
#define LYRIC_TIMES ((uint32_t *)0x03024958)
#define LYRIC_NOW ((uint16_t *)0x03024D78)
#define LYRIC_BEFORE ((uint16_t *)0x03024F7A)
#define LYRIC_NEXT ((uint16_t *)0x0302517A)
/* The official code closes this file when the window closes. */
#define HAS_COVER VALUE(uint32_t, 0x0304ADA4)
#define COVER_DONE VALUE(uint32_t, 0x0304ADA8)
#define COVER_SEEN VALUE(uint32_t, 0x0304ADAC)
#define COVER_FILE VALUE(int, 0x0304ADB0)
#define RUNES_LIT VALUE(uint32_t, 0x03024904) /* in memory of the official bar */

typedef struct { uint32_t length, position, rate, bits_a_second; } Song;
#define SONG (*(volatile Song **)0x0304AD78)
#define SONG_BITS (((volatile uint32_t *)SONG)[39])

static const uint8_t column_left[RUNE_COLUMNS] = {4, 23, 42, 189, 208, 227};
static const uint8_t follow_up[] = {SHOW_CONTROLS, SHOW_BAR, SHOW_TIME, SHOW_LENGTH, SHOW_COUNT,
                                    SHOW_TITLE, SHOW_VIEW, SHOW_COVER};
static const char codecs[10][5] = {"MP3", "WMA", "AAC", "WAV", "OGG", "APE", "FLAC", "ALAC",
                                   "DFF", "DSF"};

WORDS static uint16_t *put(uint16_t *out, const char *text)
{
    while (*text)
        *out++ = (uint8_t)*text++;
    *out = 0;
    return out;
}

WORDS static uint16_t *put_number(uint16_t *out, unsigned number)
{
    if (number > 9)
        out = put_number(out, number / 10);
    *out++ = '0' + number % 10;
    *out = 0;
    return out;
}

/* One line in the middle, or from the left with dots at the end when it is too long. */
WORDS static void draw_line(int top, const volatile uint16_t *text, unsigned color)
{
    uint16_t line[LINE_LENGTH + 3];
    unsigned length = 0;
    Box box = {8, top, 231, top + 15};
    while (length < LINE_LENGTH && text[length]) {
        line[length] = text[length];
        length++;
    }
    line[length] = 0;
    while (length && text_width(line) > 223) {
        length--;
        put(line + length, "..");
    }
    TEXT_COLOR = color;
    draw_text(&box, &box, line, 2);
}

__attribute__((noinline)) static void draw_format(void)
{
    uint16_t codec[6], line[40], *end = line;
    unsigned kind = CODEC, rate = SONG->rate;
    put(codec, codecs[kind < 10 ? kind : 0]);
    if (kind == 0 || kind == 1 || kind == 2 || kind == 4) {
        end = put(put_number(end, SONG->bits_a_second / 1000), " kbps");
    } else {
        end = put(put_number(end, SONG_BITS), "-bit");
    }
    end = put(end, " / ");
    const char *unit = " kHz";
    if (rate >= 1000000) {
        rate /= 1000;
        unit = " MHz";
    }
    end = put_number(end, rate / 1000);
    if (rate / 100 % 10)
        end = put_number(put(end, "."), rate / 100 % 10);
    put(end, unit);
    int width = text_width(codec), left = (240 - width - 12 - (int)text_width(line)) / 2;
    fill(left - 4, FORMAT_TOP - 1, left + width + 2, FORMAT_TOP + 15, THEME_ACCENT);
    fill(left - 3, FORMAT_TOP, left + width + 1, FORMAT_TOP + 14, THEME_BACK);
    TEXT_COLOR = THEME_TEXT;
    draw_string(left, FORMAT_TOP, codec);
    TEXT_COLOR = THEME_ACCENT;
    draw_string(left + width + 12, FORMAT_TOP, line);
}

__attribute__((noinline)) static void draw_names(void)
{
    int top = VIEW == INFO_VIEW ? INFO_TITLE_TOP : TITLE_TOP;
    const volatile uint16_t *title = SONG_TITLE[0] ? SONG_TITLE : SONG_FILE;
    unsigned length = 0;
    Box box = {8, top, 231, top + 15};
    fill(0, top, 239, BAR_TOP - 3, THEME_BACK);
    for (; length < LINE_LENGTH - 1 && title[length]; length++)
        TITLE_LINE[length] = title[length];
    for (unsigned i = length; title == SONG_FILE && i > 1 && i + 5 > length; i--)
        if (TITLE_LINE[i - 1] == '.') { /* the ending of a file name */
            length = i - 1;
            break;
        }
    TITLE_LINE[length] = 0;
    TEXT_COLOR = 0xFFFF;
    if (text_width(TITLE_LINE) <= 223) {
        clear_message(SCROLL_TITLE);
        draw_text(&box, &box, TITLE_LINE, 2);
    } else {
        unsigned accent = THEME_ACCENT; /* the ground of scrolling text */
        THEME_ACCENT = THEME_BACK;
        start_scroll(&box, 8 | (uint32_t)top << 16, 16u << 16, 0, TITLE_LINE, 30);
        THEME_ACCENT = accent;
        draw_text(&box, &box, TITLE_LINE, 0);
        post_message(SCROLL_TITLE);
    }
    draw_line(top + LINE_STEP, SONG_ARTIST, THEME_TEXT);
    if (VIEW != INFO_VIEW) {
        draw_line(top + 2 * LINE_STEP, SONG_ALBUM, THEME_ACCENT);
        draw_format();
    }
}

MORE static void draw_time(unsigned time, int left)
{
    uint16_t digits[6];
    unsigned seconds = time / 1000, minutes = seconds / 60;
    if (minutes > 99)
        minutes = 99;
    seconds %= 60;
    digits[0] = '0' + minutes / 10;
    digits[1] = '0' + minutes % 10;
    digits[2] = '<'; /* the colon in this set of pictures */
    digits[3] = '0' + seconds / 10;
    digits[4] = '0' + seconds % 10;
    digits[5] = 0;
    draw_digits(TIME_DIGITS, digits, 6, left, TIME_TOP);
}

static unsigned song_length(void)
{
    return SONG_IN_CUE ? CUE_END - CUE_START : SONG->length;
}

static unsigned song_position(void)
{
    unsigned position = SONG->position;
    if (SONG_IN_CUE)
        position = position < CUE_START ? 0 : position - CUE_START;
    return position;
}

/* The share of the song that has been played, out of parts. */
static unsigned played(unsigned parts)
{
    unsigned length = song_length() / 16, share = length ? song_position() / 16 * parts / length : 0;
    return share < parts ? share : parts;
}

static void light_runes(void)
{
    unsigned wanted = played(RUNE_COLUMNS * RUNE_ROWS + 1);
    if (wanted > RUNE_COLUMNS * RUNE_ROWS)
        wanted = RUNE_COLUMNS * RUNE_ROWS;
    while (RUNES_LIT != wanted) {
        int more = RUNES_LIT < wanted;
        unsigned rune = more ? RUNES_LIT : RUNES_LIT - 1;
        unsigned row = RUNE_ROWS - 1 - rune / RUNE_COLUMNS;
        draw_part(more ? LIT_RUNES : BACKGROUND, 0, column_left[rune % RUNE_COLUMNS], RUNE_WIDTH,
                  0, RUNE_TOP + row * RUNE_HEIGHT, RUNE_HEIGHT);
        RUNES_LIT = more ? RUNES_LIT + 1 : RUNES_LIT - 1;
    }
}

static void draw_bar(void)
{
    if (CONTROL == 0 && SEEKING == 6)
        SONG->position = SEEK_ON - SEEK_BACK + SEEK_START;
    if (SONG_IN_CUE && SONG->position < CUE_START)
        SONG->position = CUE_START;
    unsigned done = played(BAR_WIDTH);
    fill(0, BAR_TOP - 2, 239, BAR_BOTTOM + 2, THEME_BACK);
    for (unsigned block = 0; block < BLOCKS; block++) {
        unsigned start = block * BLOCK_STEP, end = start + BLOCK_STEP - 2;
        fill(BAR_LEFT + start, BAR_TOP, BAR_LEFT + end, BAR_BOTTOM,
             done > start ? THEME_ACCENT : DIM_COLOR);
    }
    if (done > BAR_WIDTH - 3)
        done = BAR_WIDTH - 3;
    int reach = CONTROL == 0 ? 2 : 0; /* a taller mark while the wheel moves it */
    fill(BAR_LEFT + done, BAR_TOP - reach, BAR_LEFT + done + 1 + reach / 2, BAR_BOTTOM + reach,
         0xFFFF);
    if (VIEW == COVER_VIEW)
        light_runes();
}

static void control(unsigned picture, int left)
{
    draw_picture(picture, left, CONTROLS_TOP);
}

static void draw_controls(void)
{
    unsigned chosen = CONTROL, mode = PLAY_MODE, view = VIEW;
    int left = (int)(chosen - 1) % 5 * CONTROL_STEP + 4, loved = is_favorite() != 0;
    fill(MODE_LEFT, MODE_TOP, MODE_LEFT + 23, MODE_TOP + 17, THEME_BACK);
    draw_mode_icon(286 + mode, MODE_LEFT, MODE_TOP);
    control(155 + CONTROL_PAGE, 0);
    if (!CONTROL_PAGE) {
        control(PLAY_STATE ? 169 : 168, 104);
    } else {
        if (view == LYRICS_VIEW && chosen != 9)
            control(178, 154);
        if (view == INFO_VIEW && chosen != 10)
            control(179, 204);
        if (chosen != 8 && !loved)
            control(180, 104);
        control(174 + mode, 54);
    }
    if (chosen == 3)
        control(PLAY_STATE ? 159 : 167, left);
    else if (chosen == 7)
        control(170 + mode, left);
    else if (chosen == 8 && !loved)
        control(181, left);
    else if (chosen)
        control(156 + chosen, left);
}

MORE static void draw_lyrics(void)
{
    update_lyrics(0);
    if (!take_message(SHOW_LYRICS))
        return;
    unsigned lines = text_width(LYRIC_NOW) / 220 + 1;
    if (lines > 4)
        lines = 4;
    int top = 92 - 8 * lines;
    Box now = {8, top, 231, top + 16 * lines - 1};
    fill(0, RUNE_TOP, 239, TITLE_TOP - 1, THEME_BACK);
    draw_line(36, LYRIC_BEFORE, THEME_ACCENT);
    TEXT_COLOR = 0xFFFF;
    draw_text(&now, &now, LYRIC_NOW, 2);
    /* Ask for the line after this one, then put everything back. */
    uint32_t start = LYRIC_TIMES[0], end = LYRIC_TIMES[1];
    copy_memory(LYRIC_BEFORE, LYRIC_NOW, 256);
    update_lyrics(end);
    take_message(SHOW_LYRICS);
    LYRIC_TIMES[0] = start;
    LYRIC_TIMES[1] = end;
    copy_memory(LYRIC_NEXT, LYRIC_NOW, 256);
    copy_memory(LYRIC_NOW, LYRIC_BEFORE, 256);
    draw_line(134, LYRIC_NEXT, THEME_ACCENT);
}

static void close_cover(void)
{
    if (COVER_FILE != -1) {
        close_file(COVER_FILE);
        lower_speed(COVER_SPEED);
        COVER_FILE = -1;
    }
}

REST static void open_cover(void)
{
    int kind = -1;
    close_cover();
    HAS_COVER = COVER_DONE = 0;
    if (!SONG_IN_CUE) {
        COVER_WIDTH = COVER_HEIGHT = COVER_SIZE;
        COVER_X = COVER_LEFT;
        COVER_Y = COVER_TOP;
        set_cover_mode(0);
        set_cover_top(0);
        COVER_FILE = open_song(SONG_NAMES, SONG_FOLDER, SONG_ENTRY - 1,
                               SONG_SOURCE == 6 ? 1 : SONG_SOURCE == 8 ? 2 : 3, READ_MODE);
        if (COVER_FILE != -1) {
            raise_speed(COVER_SPEED);
            if (find_cover(COVER_FILE, &kind) && start_cover(COVER_FILE, kind)) {
                HAS_COVER = 1;
                fill(COVER_LEFT, COVER_TOP, COVER_LEFT + COVER_SIZE - 1,
                     COVER_TOP + COVER_SIZE - 1, THEME_BACK);
                return;
            }
            close_cover();
        }
    }
    draw_part(BACKGROUND, 0, COVER_LEFT, COVER_SIZE, 0, COVER_TOP, COVER_SIZE);
}

/* A few lines at a time, so that music and buttons keep running. */
static void read_cover(void)
{
    uint32_t start = TICKS;
    unsigned lines = 0;
    while (HAS_COVER && !COVER_DONE && lines++ < COVER_LINES && TICKS == start)
        if (!draw_cover_line()) {
            close_cover();
            COVER_DONE = COVER_SEEN = 1;
        }
}

MORE static void draw_view(void)
{
    if (VIEW == COVER_VIEW)
        return;
    fill(0, RUNE_TOP, 239, VIEW == INFO_VIEW ? INFO_TITLE_TOP - 1 : TITLE_TOP - 1, THEME_BACK);
    HAS_LYRICS = 0;
    if (VIEW == INFO_VIEW) {
        draw_song_info();
    } else if (find_lyrics(SONG_FILE) == 0) {
        open_lyrics();
        HAS_LYRICS = 1;
        post_message(SHOW_LYRICS);
    } else {
        TEXT_COLOR = THEME_ACCENT;
        draw_menu_text(0, 84, 240, 16, 2, 20);
    }
}

void paint_now(void)
{
    if (is_covered(HOME_POPUP)) {
        close_cover();
        HAS_COVER = 0;
        return;
    }
    unsigned text_mode = set_text_mode(1), font = set_font(2);
    unsigned text_color = TEXT_COLOR, text_back = TEXT_BACK;
    int everything = has_message(REDRAW) != 0;
    everything |= take_message(OPENED);
    everything |= take_message(REDRAW_AFTER_POPUP);
    TEXT_BACK = MENU_BACK;
    if (everything) {
        if (VIEW == COVER_VIEW)
            draw_picture(BACKGROUND, 0, 0);
        else
            fill(0, 0, 239, 319, THEME_BACK);
        fill(0, RUNE_TOP - 3, 239, RUNE_TOP - 3, THEME_ACCENT);
        RUNES_LIT = 0;
        PLAY_WANTED = PLAY_STATE == 3 ? 0 : 3;
        post_message(SONG_CHANGED);
    }
    if (take_message(SONG_CHANGED)) {
        for (unsigned i = 0; i < sizeof follow_up; i++)
            post_message(follow_up[i]);
        clear_message(SCROLL_TITLE);
        SHOWN_SECOND = ~0u;
        COVER_SEEN = 0;
    }
    if (take_message(SHOW_VIEW))
        draw_view();
    if (take_message(SHOW_COVER)) {
        if (VIEW == COVER_VIEW) {
            open_cover();
        } else {
            close_cover();
            HAS_COVER = 0;
        }
    }
    if (VIEW == COVER_VIEW)
        read_cover();
    if (VIEW == LYRICS_VIEW && HAS_LYRICS && !has_message(LYRICS_WAIT))
        draw_lyrics();
    draw_status_bar(everything);
    if (take_message(SHOW_LENGTH))
        draw_time(song_length(), 198);
    if (take_message(SHOW_TIME) && song_position() / 1000 != SHOWN_SECOND) {
        SHOWN_SECOND = song_position() / 1000;
        post_message(SHOW_BAR);
        draw_time(song_position(), 12);
    }
    if (take_message(SHOW_BAR))
        draw_bar();
    if (take_message(SHOW_COUNT)) {
        uint16_t count[14];
        put_number(put(put_number(count, SONG_NUMBER), " / "), SONG_COUNT);
        fill(60, COUNT_TOP, 180, COUNT_TOP + 15, THEME_BACK);
        Box box = {60, COUNT_TOP, 180, COUNT_TOP + 15};
        TEXT_COLOR = THEME_ACCENT;
        draw_text(&box, &box, count, 2);
    }
    if (take_message(SHOW_CONTROLS))
        draw_controls();
    if (take_message(SHOW_TITLE))
        draw_names();
    if (has_message(SCROLL_TITLE)) {
        unsigned accent = THEME_ACCENT;
        THEME_ACCENT = THEME_BACK;
        TEXT_COLOR = 0xFFFF;
        step_scroll(TITLE_LINE);
        THEME_ACCENT = accent;
    }
    set_text_mode(text_mode);
    set_font(font);
    TEXT_COLOR = text_color;
    TEXT_BACK = text_back;
}
