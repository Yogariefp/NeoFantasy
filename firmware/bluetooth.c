/* The NeoFantasy list of Bluetooth devices: the ones that were found, or the one that is connected.
 *
 * The official code searches, connects and reads the buttons. It calls this function in its main
 * loop. */
#include "fosi.h"
#include "art.h"
#include "rows.h"

enum { ADDRESS_BYTES = 6, NAME_BYTES = 32 };
typedef struct { uint8_t address[ADDRESS_BYTES]; char name[NAME_BYTES]; } Device;

void decode_name(const char *name, uint16_t *out, int *bytes); /* from UTF-8 */

#define DEVICES ((volatile Device *)0x030247F0)
#define DEVICE_COUNT VALUE(int8_t, 0x030247C4)
#define DEVICE_CHOSEN VALUE(int8_t, 0x030247C5) /* from 1 */
#define IS_CONNECTED VALUE(uint8_t, 0x03023573)
#define CONNECTED_ADDRESS ((volatile uint8_t *)0x03023467)
#define CONNECTED_NAME ((volatile char *)0x03023551)
#define SEARCH_STATE VALUE(uint8_t, 0x0300411C) /* 1 searching, 2 connecting */
#define DEVICES_POPUP VALUE(uint32_t, 0x030247D4)
enum { DEVICES_CHANGED = 0x1B4, CONNECTING = 0x1BD };
enum { T_SEARCHING = 125, T_CONNECTING = 126, T_SEARCH = 170, T_PAIRED = 171 };

/* The official code expects the connected device alone in the list, and no address without a name. */
static void keep_connected_only(void)
{
    if (!CONNECTED_NAME[0] && !CONNECTED_NAME[1])
        CONNECTED_ADDRESS[0] = 0;
    DEVICE_CHOSEN = 1;
    if (DEVICE_COUNT > 1) {
        DEVICE_COUNT = 1;
        for (unsigned at = 0; at < NAME_BYTES; at++)
            DEVICES[0].name[at] = CONNECTED_NAME[at];
        for (unsigned at = 0; at < ADDRESS_BYTES; at++)
            DEVICES[0].address[at] = CONNECTED_ADDRESS[at];
    }
}

static uint16_t scrolled[NAME_BYTES + 3];

static void draw_device(unsigned row, const volatile char *name, int chosen)
{
    char bytes[NAME_BYTES + 3]; /* room for a character that was cut in the middle */
    uint16_t other[NAME_BYTES + 3], *text = chosen ? scrolled : other;
    int length;
    for (unsigned at = 0; at < sizeof bytes; at++)
        bytes[at] = at < NAME_BYTES ? name[at] : 0;
    decode_name(bytes, text, &length);
    if (draw_row(row, BINDRUNE, text[0] ? text : u"BT Music", 0, chosen, 0))
        post_message(SCROLL_TEXT);
}

void paint_devices(void)
{
    if (is_covered(DEVICES_POPUP))
        return;
    Style style = begin();
    int everything = take_message(DEVICES_CHANGED) | (has_message(REDRAW) != 0);
    if (everything)
        fill(0, 0, 239, LIST_TOP - 1, THEME_BACK);
    draw_status_bar(everything);
    if (everything) {
        int connected = IS_CONNECTED, alone = connected || has_message(CONNECTING);
        unsigned state = SEARCH_STATE, rows = 0;
        int had_devices = DEVICE_COUNT > 0;
        if (alone)
            keep_connected_only();
        unsigned count = alone ? 1 : DEVICE_COUNT > 0 ? DEVICE_COUNT : 0;
        unsigned chosen = DEVICE_CHOSEN > 0 ? DEVICE_CHOSEN - 1 : 0;
        unsigned first = chosen / ROWS * ROWS;
        draw_menu_heading(connected ? T_PAIRED : state == 1 ? T_SEARCHING
                          : state == 2 ? T_CONNECTING : T_SEARCH, count);
        draw_place(count ? chosen + 1 : 0, count);
        clear_message(SCROLL_TEXT);
        for (; rows < ROWS && first + rows < count; rows++)
            draw_device(rows, alone ? CONNECTED_NAME : DEVICES[first + rows].name,
                        had_devices && DEVICE_CHOSEN > 0 && first + rows == chosen);
        clear_below(rows);
        post_message(SHOW_BATTERY);
    }
    keep_scrolling(SCROLL_TEXT, scrolled);
    end(style);
}
