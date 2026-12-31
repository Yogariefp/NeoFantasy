/* Functions and variables of Fosi Audio's official V1.37 firmware that NeoFantasy uses. */
#ifndef FOSI_H
#define FOSI_H
#include <stdint.h>

typedef struct { int16_t left, top, right, bottom; } Box;

#define CALL(address, result, ...) ((result (*)(__VA_ARGS__))((address) | 1))
#define VALUE(type, address) (*(volatile type *)(address))

/* Messages tell a screen what to draw again. */
#define take_message CALL(0x03067258, int, unsigned)
#define has_message CALL(0x0306729C, int, unsigned)
#define post_message CALL(0x0306723C, void, unsigned)
#define clear_message CALL(0x0306727E, void, unsigned)

#define fill CALL(0x030632FA, void, int left, int top, int right, int bottom, unsigned color)
#define set_window CALL(0x03063F10, void, unsigned left, unsigned top, unsigned right, unsigned bottom)
#define push_pixel CALL(0x03063E60, void, unsigned color)
#define draw_picture CALL(0x0306354A, void, unsigned picture, int left, int top)
#define draw_status_bar CALL(0x03063A32, int, unsigned everything)

#define set_text_mode CALL(0x0306316E, unsigned, unsigned)
#define set_font CALL(0x0306314A, unsigned, unsigned)
#define text_width CALL(0x0306295A, unsigned, const uint16_t *)
#define draw_text CALL(0x03062CEE, void, Box *, Box *, const uint16_t *, unsigned align)
#define draw_menu_text CALL(0x03063242, void, int left, int top, int width, int height, unsigned align, unsigned text)
#define is_open CALL(0x030570E8, int, uint32_t windows, uint32_t window)

#define TICKS VALUE(uint32_t, 0x03023298)
#define TEXT_COLOR VALUE(uint16_t, 0x0302385C)
#define TEXT_BACK VALUE(uint16_t, 0x0302385E)
#define THEME_BACK VALUE(uint16_t, 0x030235B4)
#define THEME_TEXT VALUE(uint16_t, 0x030235B6)
#define THEME_ACCENT VALUE(uint16_t, 0x030235B8)
#define MENU_BACK VALUE(uint16_t, 0x03023144)

/* The home menu: eight entries, and the chosen one. */
#define HOME_TEXT(entry) VALUE(uint16_t, 0x030247E6 + 8 * (entry))
#define HOME_CHOSEN VALUE(uint16_t, 0x03024860)
#define HOME_ENTRIES 8

#define WINDOWS VALUE(uint32_t, 0x03023D38)
#define MUSIC_WINDOW 0x03036988
#define PLAY_ICON VALUE(uint8_t, 0x0302312E)
#define SONG_TITLE ((const volatile uint16_t *)0x0304B082) /* only while music is open */

enum { REDRAW = 0x24, REDRAW_AFTER_POPUP = 0x2F, HOME_REDRAW = 0x32, HOME_MOVED = 0x33,
       SHOW_BATTERY = 0x1F, SHOW_VOLUME = 0x19A, SCROLL_TEXT = 0x148 };
#endif
