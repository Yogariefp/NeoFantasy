/* NeoFantasy lists: the library menu, its lists (songs, artists, albums and so on) and the folders.
 *
 * All three look alike: a heading with the place in the list, and seven rows with an icon. The
 * official code fills the lists, and moves the picture by one row of 40 pixels when they scroll.
 * It posts messages about what has changed, and calls these functions in its main loop. */
#include "fosi.h"
#include "art.h"

int entry_name(uint16_t *name, unsigned number); /* of an entry at the current level */

enum { HEADING_TOP = 23, LIST_TOP = 40, ROW_HEIGHT = 40, ROWS = 7, ICON_LEFT = 11, TEXT_LEFT = 37,
       TEXT_RIGHT = 212, ARROW_LEFT = 221, NAME_LENGTH = 128 };

/* The library menu. */
typedef struct { uint16_t icon, text, kind; } MenuEntry;
#define MENU ((const volatile MenuEntry *)0x030247C4)
#define MENU_COUNT VALUE(uint8_t, 0x0302480C)
#define MENU_FIRST VALUE(uint8_t, 0x0302480D)
#define MENU_ROW VALUE(uint8_t, 0x0302480E)
#define MENU_ROW_BEFORE VALUE(uint8_t, 0x0302480F)
enum { MENU_OPENED = 0x15F, MENU_ROWS = 0x160, MENU_MOVED = 0x161, MENU_HEADING = 79 };

/* A library list: up to four levels, such as genre, artist, album, song. */
#define KIND VALUE(uint16_t, 0x030235C0)
#define LEVEL VALUE(uint16_t, 0x03024F82)
#define LEVEL_TYPE ((const volatile uint16_t *)0x0302480C)
#define LEVEL_CHOSEN ((const volatile uint16_t *)0x03024F84)
#define LIST_COUNT VALUE(uint16_t, 0x03024F78)
#define LIST_VISIBLE VALUE(uint16_t, 0x03024F92)
#define LIST_ROW VALUE(uint16_t, 0x03024F8E)
#define LIST_ROW_BEFORE VALUE(uint16_t, 0x03024F90)
#define LIST_NODE (*(const uint8_t **)0x03024F94)
#define LIST_HEADING VALUE(uint16_t, 0x030247F8)
#define LIST_SCROLLED (*(const uint16_t **)0x030247FC)
enum { SONGS = 0x400, ARTISTS = 0x500, ALBUMS = 0x600, GENRES = 0x700 };
enum { FAVORITES = 7, RECORDINGS = 8, RECORDINGS_2 = 12 };
enum { LIST_OPENED = 0x162, LIST_ROWS = 0x163, LIST_MOVED = 0x164, LIST_SCROLL = 0x168,
       LIST_DRAWN = 0x17E, NO_SONGS = 61 };

/* The library in flash: a record for each song. Favourites keep only where the file is. */
typedef struct { uint32_t folder, number; } File;
#define PLAYLIST VALUE(uint8_t, 0x030237F0)
#define FAVORITE_FILES ((const volatile File *)(0x03078824 + 1024 * PLAYLIST))
#define LIBRARY_START (VALUE(uint32_t, 0x0302329C) * 512)
#define LIBRARY_SONGS VALUE(uint16_t, 0x030232CC)
enum { USER_DATA = 0x30001, RECORD_SIZE = 0x800, RECORD_TITLE = 0x400, TITLE_BYTES = 254,
       SEARCH_LIMIT = 1500, FAVORITE_LIMIT = 128, HAS_TITLE = 2 };

/* The folders. */
#define FOLDER_NODE (*(const uint8_t **)0x030228A8)
#define FOLDER_ROOTS VALUE(uint16_t, 0x030228B0)
#define FOLDER_DEPTH VALUE(uint16_t, 0x03022A74)
#define FOLDER_COUNT VALUE(uint16_t, 0x030228B4 + 56 * FOLDER_DEPTH)
#define FOLDER_FIRST VALUE(uint16_t, 0x03022A76 + 2 * FOLDER_DEPTH)
#define FOLDER_CHOSEN VALUE(uint16_t, 0x03022A96)
#define FOLDER_BEFORE VALUE(uint16_t, 0x03022A98)
#define AT_ROOT VALUE(uint16_t, 0x03025930)
#define FOLDER_SCROLLED (*(const uint16_t **)0x03025934)
enum { FOLDER_OPENED = 0x141, FOLDER_ROWS = 0x143, FOLDER_MOVED = 0x144, FOLDER_DRAWN = 0x147,
       FOLDER_HEADING = 86 };

/* The windows in front of each of them, or 0. */
#define MENU_POPUP VALUE(uint32_t, 0x030247F0)
#define LIST_POPUP VALUE(uint32_t, 0x030247DC)
#define FOLDER_POPUP VALUE(uint32_t, 0x030247F8)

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
static void draw_fitted(int left, int top, int right, const uint16_t *text)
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
    draw_text(&box, &box, line, 0);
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

static void draw_heading(const uint16_t *name, unsigned count)
{
    fill(0, HEADING_TOP, 239, LIST_TOP - 2, THEME_BACK);
    fill(0, LIST_TOP - 1, 239, LIST_TOP - 1, THEME_ACCENT);
    TEXT_COLOR = THEME_TEXT;
    draw_fitted(11, HEADING_TOP, heading_right(count), name);
}

static void draw_menu_heading(unsigned text, unsigned count)
{
    uint16_t name[NAME_LENGTH];
    copy_menu_text(text, name, NAME_LENGTH);
    draw_heading(name, count);
}

/* Returns whether the text is scrolling now. */
static int draw_row(unsigned row, unsigned icon, const uint16_t *text, int chosen, int opens)
{
    int top = LIST_TOP + row * ROW_HEIGHT, scrolls = 0;
    unsigned back = chosen ? THEME_ACCENT : THEME_BACK;
    fill(0, top, 239, top + ROW_HEIGHT - 2, back);
    fill(0, top + ROW_HEIGHT - 1, 239, top + ROW_HEIGHT - 1, LINE_COLOR);
    draw_icon(icon, top + 12, chosen ? 0xFFFF : THEME_ACCENT, back);
    if (opens)
        draw_picture(chosen ? 131 : 130, ARROW_LEFT, top + 14);
    TEXT_COLOR = chosen ? 0xFFFF : THEME_TEXT;
    top += 12;
    if (chosen && text_width(text) > TEXT_RIGHT - TEXT_LEFT) {
        Box box = {TEXT_LEFT, top, TEXT_RIGHT, top + 15};
        start_scroll(&box, TEXT_LEFT | (uint32_t)top << 16, 16u << 16, 0, text, 30);
        scrolls = 1;
        draw_text(&box, &box, text, 0);
    } else {
        draw_fitted(TEXT_LEFT, top, TEXT_RIGHT, text);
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

void paint_library(void)
{
    static const uint8_t icon_of[] = {PLAY, SONG, PERSON, BOOK, REALM, SONG, CHEST, STAR};
    if (is_covered(MENU_POPUP))
        return;
    Style style = begin();
    int everything = has_message(REDRAW) != 0;
    everything |= take_message(MENU_OPENED);
    everything |= take_message(REDRAW_AFTER_POPUP);
    if (everything) {
        fill(0, 0, 239, LIST_TOP - 1, THEME_BACK);
        clear_below(MENU_COUNT);
        draw_menu_heading(MENU_HEADING, 0);
    }
    draw_status_bar(everything);
    int all = take_message(MENU_ROWS) | everything, moved = take_message(MENU_MOVED);
    unsigned chosen = MENU_FIRST + MENU_ROW, before = MENU_FIRST + MENU_ROW_BEFORE;
    for (unsigned row = 0; (all || moved) && row < ROWS && row < MENU_COUNT; row++) {
        uint16_t name[NAME_LENGTH];
        unsigned kind = MENU[row].kind;
        if (!all && row != chosen && row != before)
            continue;
        copy_menu_text(MENU[row].text, name, NAME_LENGTH);
        draw_row(row, icon_of[kind & 7], name, row == chosen, 1);
    }
    if (all || moved)
        post_message(0x180);
    end(style);
}

static int is_recordings(void)
{
    return KIND == RECORDINGS || KIND == RECORDINGS_2;
}

/* Lists of albums below another list start with an entry that plays them all. */
static int plays_all(unsigned level)
{
    return level && LEVEL_TYPE[level] == ALBUMS;
}

static void draw_list_heading(void)
{
    uint16_t name[NAME_LENGTH];
    unsigned level = LEVEL;
    if (!level) {
        copy_menu_text(LIST_HEADING, name, NAME_LENGTH);
    } else { /* the entry that was opened, one level up */
        name[0] = 0;
        LEVEL = level - 1;
        unsigned number = LEVEL_CHOSEN[level - 1], extra = plays_all(level - 1);
        if (number >= extra)
            entry_name(name, number - extra);
        LEVEL = level;
    }
    draw_heading(name, LIST_COUNT);
}

/* The official code names favourites after their files. Look up their titles in the library, once
 * for each row that it has filled. */
static void find_titles(uint8_t *first_node, unsigned first, unsigned rows)
{
    unsigned wanted = 0, songs = LIBRARY_SONGS;
    uint8_t *node = first_node;
    for (unsigned row = 0; row < rows; row++, node = *(uint8_t **)(node + 4))
        if (*(uint16_t *)(node + 8) != HAS_TITLE && first + row < FAVORITE_LIMIT) {
            *(uint16_t *)(node + 8) = HAS_TITLE;
            wanted |= 1u << row;
        }
    if (songs > SEARCH_LIMIT)
        return;
    for (unsigned song = 0; wanted && song <= songs; song++) {
        uint32_t record = LIBRARY_START + song * RECORD_SIZE;
        File file;
        read_flash(USER_DATA, record, sizeof file, &file);
        node = first_node;
        for (unsigned row = 0; row < rows; row++, node = *(uint8_t **)(node + 4)) {
            const volatile File *favorite = &FAVORITE_FILES[first + row];
            uint16_t title[TITLE_BYTES / 2 + 1];
            if (!(wanted >> row & 1) || favorite->folder != file.folder ||
                favorite->number != file.number)
                continue;
            wanted &= ~(1u << row);
            read_flash(USER_DATA, record + RECORD_TITLE, TITLE_BYTES, title);
            title[TITLE_BYTES / 2] = 0;
            if (title[0] && title[0] != 0xFFFF)
                copy_memory(node + 12, title, sizeof title);
        }
    }
}

void paint_list(void)
{
    if (is_covered(LIST_POPUP))
        return;
    Style style = begin();
    int everything = has_message(REDRAW) != 0;
    everything |= take_message(LIST_OPENED);
    everything |= take_message(REDRAW_AFTER_POPUP);
    if (everything)
        fill(0, 0, 239, LIST_TOP - 1, THEME_BACK);
    draw_status_bar(everything);
    int all = take_message(LIST_ROWS) | everything, moved = take_message(LIST_MOVED);
    if (all || moved) {
        const uint8_t *node = LIST_NODE;
        unsigned count = LIST_VISIBLE + is_recordings(), type = is_recordings() || KIND == FAVORITES || KIND > 8
            ? SONGS : LEVEL_TYPE[LEVEL];
        unsigned special = plays_all(LEVEL);
        if (all) {
            clear_below(count);
            draw_list_heading();
            clear_message(LIST_SCROLL);
            if (!count)
                draw_menu_text(0, 150, 240, 16, 2, NO_SONGS);
        }
        draw_place(is_recordings() ? 0 : LEVEL_CHOSEN[LEVEL] + 1 - special,
                   LIST_COUNT - (LIST_COUNT ? special : 0));
        unsigned chosen = LIST_ROW, before = LIST_ROW_BEFORE;
        unsigned top_entry = LEVEL_CHOSEN[LEVEL] - chosen;
        if (KIND == FAVORITES)
            find_titles((uint8_t *)node, top_entry, count < ROWS ? count : ROWS);
        for (unsigned row = 0; row < count && row < ROWS; row++) {
            const uint16_t *name = (const uint16_t *)(node + 12);
            unsigned icon = type == ALBUMS ? BOOK : type == ARTISTS ? PERSON
                : type == GENRES ? REALM : SONG;
            if (special && top_entry + row == 0)
                icon = PLAY;
            if (all || row == chosen || row == before) {
                int scrolls = draw_row(row, icon, name, row == chosen,
                                       type != SONGS && icon != PLAY);
                if (row == chosen) {
                    if (scrolls) {
                        LIST_SCROLLED = name;
                        post_message(LIST_SCROLL);
                    } else {
                        clear_message(LIST_SCROLL);
                    }
                }
            }
            node = *(const uint8_t *const *)(node + 4);
        }
        post_message(LIST_DRAWN);
    }
    keep_scrolling(LIST_SCROLL, LIST_SCROLLED);
    end(style);
}

void paint_folders(void)
{
    if (is_covered(FOLDER_POPUP))
        return;
    Style style = begin();
    int everything = has_message(REDRAW) != 0;
    everything |= take_message(FOLDER_OPENED);
    everything |= take_message(REDRAW_AFTER_POPUP);
    if (everything)
        fill(0, 0, 239, LIST_TOP - 1, THEME_BACK);
    draw_status_bar(everything);
    int all = take_message(FOLDER_ROWS) | everything, moved = take_message(FOLDER_MOVED);
    if (all || moved) {
        const uint8_t *node = FOLDER_NODE;
        int root = AT_ROOT != 0;
        unsigned first = root ? 0 : FOLDER_FIRST, count = root ? FOLDER_ROOTS : FOLDER_COUNT;
        unsigned chosen = FOLDER_CHOSEN, before = FOLDER_BEFORE;
        if (all) {
            clear_below(count - first);
            draw_menu_heading(FOLDER_HEADING, count);
        }
        clear_message(SCROLL_TEXT);
        draw_place(chosen + 1, count);
        for (unsigned row = 0; row < ROWS && first + row < count; row++) {
            const uint16_t *name = (const uint16_t *)(node + 0x70);
            unsigned entry = first + row;
            int folder = node[0x4E] == 0;
            if ((all || entry == chosen || entry == before) &&
                draw_row(row, folder ? CHEST : SONG, name, entry == chosen, folder)) {
                FOLDER_SCROLLED = name;
                post_message(SCROLL_TEXT);
            }
            node = *(const uint8_t *const *)(node + 4);
        }
        post_message(FOLDER_DRAWN);
    }
    keep_scrolling(SCROLL_TEXT, FOLDER_SCROLLED);
    end(style);
}

/* tools/lists.py reads these addresses and points the official code to them. */
__attribute__((section(".entries"), used)) static const void *const entries[] = {
    (const void *)paint_library, (const void *)paint_list, (const void *)paint_folders};
