/* NeoFantasy settings: every menu as a list with icons and its present value, and the pages for the
 * balance, the clock, the wallpaper and the version.
 *
 * The official code still opens the menus, reads the buttons and changes the settings. It posts
 * messages, and calls these functions in its main loop. */
#include "fosi.h"
#include "art.h"
#include "rows.h"

#define PAGE __attribute__((section(".page"), noinline))
#define STEPS __attribute__((section(".steps"), noinline))

/* The size of the card: part 0 is what is used, part 1 is all of it. */
void put_card_size(unsigned device, unsigned part, uint16_t *out, int *length);

/* The menus that are open, from the first one. The texts of a menu are its own and its entries'. */
typedef struct { uint16_t text, unused[6], count, entries[21]; } Menu;
typedef struct {
    uint8_t visible, first, row, row_before, unused, chosen, current, unused_2;
    const Menu *menu;
} Level;
#define DEPTH VALUE(uint32_t, 0x03024840)
#define LEVELS ((const volatile Level *)0x03024844)
#define SCROLLED ((uint16_t *)0x03024958)
#define SETTINGS_POPUP VALUE(uint32_t, 0x030247C4)
#define PAGE_WINDOW 0x030247E0u /* fills the screen */
enum { NO_VALUE = 0xFF, SCROLLED_LENGTH = 80 };
enum { MENU_OPENED = 0xC3, MENU_ROWS = 0xC5, MENU_DRAWN = 0xC6, MENU_CHANGED = 0xC7,
       MENU_MOVED = 0xC8, KEEP_SCREEN = 0xCB };

/* Texts of the menus and their entries. */
enum { T_MUSIC = 150, T_PLAY_MODE = 151, T_RESUME = 157, T_START_VOLUME = 161, T_SYSTEM = 164,
       T_GUIDE = 165, T_BLUETOOTH = 166, T_BLUETOOTH_SWITCH = 167, T_SEARCH = 170, T_PAIRED = 171,
       T_BALANCE = 172, T_EQUALIZER = 173, T_GAIN = 181, T_WALLPAPER = 184, T_CLOCK = 185,
       T_DATE = 186, T_TIME = 187, T_SCREEN_OFF = 188, T_BRIGHTNESS = 196, T_POWER_OFF = 202,
       T_SLEEP = 208, T_USB_POWER = 215, T_LANGUAGES = 219, T_LANGUAGE = 220, T_FORMAT = 241,
       T_RESET = 242, T_VERSION = 243, T_LANGUAGES_2 = 244, T_SCAN = 145 };

/* The entries of a menu follow it in the texts. Settings are bytes from 0x03023000. */
static const struct { uint8_t menu, icon, choices; uint16_t setting; } entries[] = {
    {T_MUSIC, SONG, 0, 0},
    {T_PLAY_MODE, LOOP, 5, 0x301},
    {T_RESUME, BOOK, 3, 0x2BB},
    {T_START_VOLUME, HORN, 2, 0x2BC},
    {T_SYSTEM, GEAR, 0, 0},
    {T_GUIDE, BOOK, 0, 0},
    {T_BLUETOOTH, BINDRUNE, 0, 0},
    {T_BLUETOOTH_SWITCH, BINDRUNE, 2, 0x574},
    {T_SEARCH, LENS, 0, 0},
    {T_PAIRED, CHEST, 0, 0},
    {T_BALANCE, SCALES, 0, 0},
    {T_EQUALIZER, BARS, 7, 0x308},
    {T_GAIN, FLAME, 2, 0x584},
    {T_WALLPAPER, CASTLE, 0, 0},
    {T_CLOCK, HOURGLASS, 0, 0},
    {T_DATE, MOON, 0, 0},
    {T_TIME, HOURGLASS, 0, 0},
    {T_SCREEN_OFF, MOON, 7, 0x2B5},
    {T_BRIGHTNESS, SUN, 5, 0x2B4},
    {T_POWER_OFF, FLAME, 5, 0x2B8},
    {T_SLEEP, HOURGLASS, 6, 0x2B7},
    {T_USB_POWER, BOLT, 3, 0x585},
    {T_LANGUAGES, REALM, 0, 0},
    {T_FORMAT, CHEST, 0, 0},
    {T_RESET, LOOP, 0, 0},
    {T_VERSION, SHIELD, 0, 0},
    {T_LANGUAGES_2, REALM, 0, 0},
};
#define SHUFFLES VALUE(uint8_t, 0x03023303)
#define BALANCE VALUE(uint8_t, 0x03023588) /* 0 left, 12 middle, 24 right */

/* The pages. */
#define PAGE_KIND VALUE(uint8_t, 0x03024834)
#define PAGE_POPUP VALUE(uint32_t, PAGE_WINDOW)
#define CLOCK_VALUES ((const volatile uint16_t *)0x03022AA4) /* year to day, hour to second */
#define CLOCK_CHOSEN VALUE(uint8_t, 0x0300441D) /* 1 to 6 */
#define HAS_CARD (!VALUE(uint8_t, 0x0302309D) && VALUE(uint32_t, 0x030041EC))
#define RELEASED VALUE(uint32_t, 0x030232A8)
enum { VERSION_PAGE, BALANCE_PAGE, TIME_PAGE, WALLPAPER_PAGE, DATE_PAGE, GUIDE_PAGE };
enum { PAGE_OPENED = 0xBB, PAGE_CHANGED = 0xCA, CARD_SHOWN = 0xAD, CARD = 4 };
enum { PICKER = 12, DOT = 125, WALLPAPERS = 4, GUIDE_PICTURE = 1 };
enum { STEP = 12, BLOCKS = 24, BLOCK_STEP = 8, BALANCE_LEFT = 20, BALANCE_TOP = 150,
       CELL_STEP = 78, CELL_WIDTH = 72, CELL_LEFT = 6, CELL_TOP = 144, CELL_HEIGHT = 40 };

static void draw_centered(int left, int top, int right, const uint16_t *text, unsigned color)
{
    left += (right - left - (int)text_width(text)) / 2;
    Box box = {left, top, right, top + 15};
    TEXT_COLOR = color;
    draw_text(&box, &box, text, 0);
}

static uint16_t *put_two(uint16_t *out, unsigned number)
{
    if (number < 10)
        *out++ = '0';
    return put_number(out, number);
}

/* L04, R04 or 00. */
static void put_balance(uint16_t *out)
{
    int balance = BALANCE - STEP;
    if (balance)
        *out++ = balance < 0 ? 'L' : 'R';
    put_two(out, balance < 0 ? -balance : balance);
}

/* The present value of a setting. Returns 0 for an entry without one. */
static int put_value(unsigned entry, uint16_t *out)
{
    unsigned menu = entries[entry].menu, text;
    if (menu == T_BALANCE) {
        put_balance(out);
        return 1;
    }
    if (menu == T_LANGUAGES || menu == T_LANGUAGES_2) {
        text = T_LANGUAGE + LANGUAGE;
    } else {
        unsigned choice = VALUE(uint8_t, 0x03023000 + entries[entry].setting);
        if (menu == T_PLAY_MODE && SHUFFLES == 1)
            choice = 4;
        if (menu == T_BLUETOOTH_SWITCH)
            choice = !choice; /* the first entry turns it on */
        if (choice >= entries[entry].choices)
            return 0;
        text = menu + 1 + choice;
    }
    copy_menu_text(text, out, NAME_LENGTH);
    return 1;
}

static int draw_entry(unsigned row, unsigned text, int is_choice, int current, int chosen)
{
    uint16_t other[SCROLLED_LENGTH], value[NAME_LENGTH], *name = chosen ? SCROLLED : other;
    unsigned icon = current ? LIT : ASLEEP;
    int has_value = 0;
    copy_menu_text(text, name, SCROLLED_LENGTH);
    for (unsigned entry = 0; !is_choice && entry < sizeof entries / sizeof *entries; entry++)
        if (entries[entry].menu == text) {
            icon = entries[entry].icon;
            has_value = put_value(entry, value);
        }
    return draw_row(row, icon, name, has_value ? value : 0, chosen,
                    is_choice ? MENU_TEXT : MENU_TEXT | OPENS);
}

void paint_settings(void)
{
    if (SETTINGS_POPUP == PAGE_WINDOW || is_covered(SETTINGS_POPUP) || (has_message(REDRAW) && has_message(KEEP_SCREEN)))
        return;
    Style style = begin();
    const volatile Level *level = &LEVELS[DEPTH];
    const Menu *menu = level->menu;
    int everything = has_message(REDRAW) != 0;
    everything |= take_message(MENU_OPENED);
    everything |= take_message(REDRAW_AFTER_POPUP);
    if (everything) {
        fill(0, 0, 239, LIST_TOP - 1, THEME_BACK);
        draw_menu_heading(menu->text, menu->count);
        post_message(MENU_CHANGED);
    }
    draw_status_bar(everything);
    int all = take_message(MENU_ROWS) | everything, moved = take_message(MENU_MOVED);
    if (all || moved) {
        unsigned first = level->first, chosen = level->row, current = level->current;
        if (all)
            clear_below(level->visible);
        draw_place(first + chosen + 1, menu->count);
        clear_message(SCROLL_TEXT);
        for (unsigned row = 0; row < level->visible && row < ROWS; row++) {
            if (!all && row != chosen && row != level->row_before)
                continue;
            if (draw_entry(row, menu->entries[first + row], current != NO_VALUE,
                           first + row == current, row == chosen))
                post_message(SCROLL_TEXT);
        }
        post_message(MENU_DRAWN);
    }
    keep_scrolling(SCROLL_TEXT, SCROLLED);
    end(style);
}

PAGE static void draw_version(void)
{
    int chinese = !LANGUAGE;
    uint16_t card[130];
    int length = 0;
    draw_row(0, SHIELD, u"NeoFantasy", u"" NEOFANTASY_VERSION, 0, 0);
    draw_row(1, GEAR, chinese ? u"软件版本" : u"Fosi Audio software",
             RELEASED ? u"1.3.7" : u"0.3.7", 0, 0);
    draw_row(2, BOLT, chinese ? u"硬件版本" : u"Hardware", u"1.1.1", 0, 0);
    if (HAS_CARD) {
        put_card_size(CARD, 0, card, &length);
        put_card_size(CARD, 1, card, &length);
        draw_row(3, CHEST, chinese ? u"TF卡容量" : u"Card memory", card, 0, 0);
        if (!chinese)
            post_message(CARD_SHOWN);
    }
}

/* Twelve blocks for each side, lit from the middle. */
PAGE static void draw_balance(void)
{
    uint16_t text[5];
    int balance = BALANCE;
    for (int block = 0; block < BLOCKS; block++) {
        int left = BALANCE_LEFT + block * BLOCK_STEP + (block < STEP ? 0 : BLOCK_STEP);
        int lit = block < STEP ? block >= balance : block < balance;
        fill(left, BALANCE_TOP, left + BLOCK_STEP - 3, BALANCE_TOP + 11,
             lit ? THEME_ACCENT : DIM_COLOR);
    }
    int middle = BALANCE_LEFT + STEP * BLOCK_STEP;
    fill(middle, BALANCE_TOP - 5, middle + BLOCK_STEP - 3, BALANCE_TOP + 16, THEME_TEXT);
    put_balance(text);
    fill(0, BALANCE_TOP + 30, 239, BALANCE_TOP + 45, THEME_BACK);
    draw_centered(0, BALANCE_TOP + 30, 239, text, THEME_TEXT);
}

/* Year, month and day, or hour, minute and second, each between the value before and after it. */
STEPS static void draw_clock(unsigned first)
{
    static const struct { uint16_t least, most; } limits[] = {
        {2000, 3000}, {1, 12}, {1, 31}, {0, 23}, {0, 59}, {0, 59}};
    for (unsigned cell = 0; cell < 3; cell++) {
        unsigned value = CLOCK_VALUES[first + cell], chosen = first + cell + 1 == CLOCK_CHOSEN;
        int left = CELL_LEFT + cell * CELL_STEP, right = left + CELL_WIDTH - 1;
        for (int step = -1; step <= 1; step++) {
            uint16_t text[8];
            int top = CELL_TOP + step * CELL_HEIGHT, exists = step < 0 ?
                value > limits[first + cell].least : step == 0 || value < limits[first + cell].most;
            fill(left, top, right, top + CELL_HEIGHT - 1,
                 step ? THEME_BACK : chosen ? THEME_ACCENT : DIM_COLOR);
            put_two(text, value + step);
            if (exists)
                draw_centered(left, top + 12, right, text,
                              !step ? (chosen ? 0xFFFF : THEME_TEXT) : THEME_ACCENT);
        }
    }
}

STEPS static void draw_guide(void)
{
    Box box = {0, 260, 240, 308};
    draw_screen(GUIDE_PICTURE);
    draw_menu_text(0, 210, 240, 50, 2, T_SCAN);
    draw_text(&box, &box, u"support.fosiaudio.com/products/dapneo ", 2);
}

void paint_page(void)
{
    static const uint8_t titles[] = {T_VERSION, T_BALANCE, T_TIME, T_WALLPAPER, T_DATE};
    if (is_covered(PAGE_POPUP))
        return;
    Style style = begin();
    unsigned page = PAGE_KIND;
    int everything = take_message(PAGE_OPENED) | (has_message(REDRAW) != 0);
    if (page == GUIDE_PAGE) { /* its picture fills the screen */
        TEXT_COLOR = THEME_TEXT;
        if (everything)
            draw_guide();
        clear_message(SHOW_VOLUME);
        clear_message(SHOW_BATTERY);
    } else if (page < GUIDE_PAGE) {
        if (everything) {
            fill(0, 0, 239, 319, THEME_BACK);
            draw_menu_heading(titles[page], 0);
        }
        draw_status_bar(everything);
        if (take_message(PAGE_CHANGED) | everything) {
            if (page == VERSION_PAGE) {
                draw_version();
            } else if (page == BALANCE_PAGE) {
                draw_balance();
            } else if (page == WALLPAPER_PAGE) {
                draw_picture(PICKER + WALLPAPER, 0, 100);
                for (unsigned dot = 0; dot < WALLPAPERS; dot++)
                    draw_picture(DOT + (dot == WALLPAPER), 86 + dot * 20, 264);
            } else {
                draw_clock(page == TIME_PAGE ? 3 : 0);
            }
        }
    }
    end(style);
}

/* tools/settings.py reads these addresses and points the official code to them. */
__attribute__((section(".entries"), used)) static const void *const painters[] = {
    (const void *)paint_settings, (const void *)paint_page};
