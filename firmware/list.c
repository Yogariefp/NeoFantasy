/* NeoFantasy lists: the library menu, its lists (songs, artists, albums and so on) and the folders.
 *
 * All three look alike: a heading with the place in the list, and seven rows with an icon. The
 * official code fills the lists, and moves the picture by one row of 40 pixels when they scroll.
 * It posts messages about what has changed, and calls these functions in its main loop. */
#include "fosi.h"
#include "art.h"
#include "rows.h"

int entry_name(uint16_t *name, unsigned number); /* of an entry at the current level */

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
        draw_row(row, icon_of[kind & 7], name, 0, row == chosen, OPENS | MENU_TEXT);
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
    draw_heading(name, LIST_COUNT, level ? 0 : MENU_TEXT);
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
            uint16_t title[TITLE_BYTES / 2 + 2];
            if (!(wanted >> row & 1) || favorite->folder != file.folder ||
                favorite->number != file.number)
                continue;
            wanted &= ~(1u << row);
            read_flash(USER_DATA, record + RECORD_TITLE, TITLE_BYTES, title);
            title[TITLE_BYTES / 2] = title[TITLE_BYTES / 2 + 1] = 0;
            if (title[0] && title[0] != 0xFFFF) {
                remove_extension(title, MUSIC_EXTENSIONS); /* a song without a title has its file name here */
                copy_memory(node + 12, title, TITLE_BYTES + 2);
            }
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
                int scrolls = draw_row(row, icon, name, 0, row == chosen,
                                       type != SONGS && icon != PLAY ? OPENS : 0);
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
                draw_row(row, folder ? CHEST : SONG, name, 0, entry == chosen, folder ? OPENS : 0)) {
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
