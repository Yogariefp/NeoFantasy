/* Functions and variables of Fosi Audio's official V1.37 firmware that NeoFantasy uses.
 * fosi.ld holds the addresses of the functions. */
#ifndef FOSI_H
#define FOSI_H
#include <stdint.h>

typedef struct { int16_t left, top, right, bottom; } Box;

#define VALUE(type, address) (*(volatile type *)(address))

/* Messages tell a screen what to draw again. */
int take_message(unsigned);
int has_message(unsigned);
void post_message(unsigned);
void clear_message(unsigned);

/* The next button or wheel step, or 0. */
uint32_t official_button(void);
#define BUTTON_SELECT 0x40004000u

void fill(int left, int top, int right, int bottom, unsigned color);
void set_window(unsigned left, unsigned top, unsigned right, unsigned bottom);
void push_pixel(unsigned color);
void draw_picture(unsigned picture, int left, int top);
void draw_masked(unsigned picture, int left, int top);
void draw_mode_icon(unsigned picture, int left, int top);
/* Part of a picture, at its own place in the picture moved by move_x and move_y. */
void draw_part(unsigned picture, int move_x, int x, int width, int move_y, int y, int height);
void draw_digits(unsigned picture, const uint16_t *, int step, int left, int top);
void send_screen(void);
void finish_redraw(void);
int draw_status_bar(unsigned everything);

/* Reading a cover from the open song, as Now Playing does it. The decoder is module 18, in memory
 * that is kept free for it while music is open. */
void load_module(unsigned module, unsigned parts);
int open_song(const void *names, uint32_t folder, uint32_t entry, unsigned kind, const void *mode);
void close_file(int file);
int find_cover(int file, int *kind);
int start_cover(int file, int kind);
int draw_cover_line(void); /* 0 after the last line */
void set_cover_mode(int);
void set_cover_top(int);
void raise_speed(unsigned reason);
void lower_speed(unsigned reason);

unsigned set_text_mode(unsigned);
unsigned set_font(unsigned);
unsigned text_width(const uint16_t *);
void draw_text(Box *, Box *, const uint16_t *, unsigned align);
void draw_string(int left, int top, const uint16_t *);
void draw_menu_text(int left, int top, int width, int height, unsigned align, unsigned text);
int is_open(uint32_t windows, uint32_t window);

#define TICKS VALUE(uint32_t, 0x03023298) /* 100 a second */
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
#define HOME_POPUP VALUE(uint32_t, 0x030247C4) /* the window on top of home, or 0 */
#define HOME_SUBLIST VALUE(uint8_t, 0x03023168) /* home shows the list of playlists */
#define LIBRARY_SONGS VALUE(uint16_t, 0x030232CA)

/* The lock screen. The official code adds a step for each turn and takes steps away when idle. */
#define UNLOCK_STEPS VALUE(uint16_t, 0x030230A6)
#define WALLPAPER VALUE(uint8_t, 0x03023575)
#define HOUR VALUE(uint8_t, 0x030230A8)
#define MINUTE VALUE(uint8_t, 0x030230A9)
#define SECONDS VALUE(uint8_t, 0x030235BC)
#define YEAR VALUE(uint16_t, 0x030230AC)
#define MONTH VALUE(uint8_t, 0x030230AE)
#define DAY VALUE(uint8_t, 0x030230AF)
#define VOLUME VALUE(uint8_t, 0x030232B2)
#define PLAY_MODE VALUE(uint8_t, 0x03023301)
#define BATTERY VALUE(uint16_t, 0x03023904)

#define WINDOWS VALUE(uint32_t, 0x03023D38)
#define MUSIC_WINDOW 0x03036988
#define PLAY_ICON VALUE(uint8_t, 0x0302312E)
/* Only while music is open. The title and artist come from the file's tags and can be empty. */
#define SONG_FILE ((const volatile uint16_t *)0x0304ADF4)
#define SONG_TITLE ((const volatile uint16_t *)0x0304AF84)
#define SONG_ARTIST ((const volatile uint16_t *)0x0304B082)

#define SCAN_WINDOW 0x0302596C  /* these two use the decoder's memory */
#define SCAN_WINDOW_2 0x03025944
#define SONG_NAMES ((const void *)0x03023994)
#define SONG_FOLDER VALUE(uint32_t, 0x030239B4)
#define SONG_ENTRY VALUE(uint32_t, 0x030239B8)
#define SONG_IN_CUE VALUE(uint32_t, 0x030239C4)
#define SONG_SOURCE VALUE(uint16_t, 0x03023A72)
#define READ_MODE ((const void *)0x030056BC)
#define COVER_WIDTH VALUE(uint32_t, 0x0302598C)
#define COVER_HEIGHT VALUE(uint32_t, 0x03025990)
#define COVER_X VALUE(uint32_t, 0x03025994)
#define COVER_Y VALUE(uint32_t, 0x03025998)
enum { COVER_MODULE = 18, COVER_SPEED = 0x1A };

enum { REDRAW = 0x24, REDRAW_AFTER_POPUP = 0x2F, HOME_REDRAW = 0x32, HOME_MOVED = 0x33,
       SHOW_BATTERY = 0x1F, CHARGING = 0x1C, LOCKED = 0x25, UNLOCK_MOVED = 0x95,
        SHOW_VOLUME = 0x19A, SCROLL_TEXT = 0x148 };
#endif
