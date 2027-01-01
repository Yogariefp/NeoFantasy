"""Runs the settings, their pages and the Bluetooth list in the emulator. Needs stock/DP3_V137.img."""
import random
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import artwork  # noqa: E402
import build  # noqa: E402
import font  # noqa: E402
import settings  # noqa: E402
from dapimage import DapImage, to_rgb  # noqa: E402
from emulator import (DEVICES, LOCKED, MESSAGE_WINDOW, PAGE_WINDOW, SELECT,  # noqa: E402
                      SETTINGS_POPUP, SETTINGS_WINDOW, WHEEL_DOWN, WHEEL_UP, Player)

STOCK = ROOT / "stock" / "DP3_V137.img"
BACK, NEXT, BEFORE = 0x40000040, 0x40000200, 0x40000400
MUSIC, SYSTEM = 0, 1  # entries of the first menu
BALANCE, EQUALIZER, WALLPAPER, CLOCK, BRIGHTNESS, LANGUAGES, VERSION = 2, 3, 5, 6, 8, 12, 15
EQUALIZER_SETTING, WALLPAPER_SETTING, BALANCE_SETTING = 0x03023308, 0x03023575, 0x03023588
ALL_ROWS = 0xC5


class SettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.build(STOCK)

    def open(self, *path, language=2):
        player = Player(self.data, language)
        player.open_settings()
        for entry in path:
            self.press(player, WHEEL_DOWN, entry)
            self.press(player, SELECT)
        return player

    @staticmethod
    def press(player, button, times=1):
        for _ in range(times):
            player.press_settings(button)

    @staticmethod
    def pixels(player):
        return np.asarray(player.screen()).astype(int)

    def chosen(self, player):
        rows = self.pixels(player)[41:320:40, 3]
        return np.flatnonzero(abs(rows - artwork.GEM).max(-1) < 9).tolist()

    def assert_same_after_redraw(self, player):
        before = self.pixels(player)
        player.cpu.mem_write(0x030065A8, b"\x55" * (240 * 240 * 2))
        player.post(0x24)
        player.run_settings()
        self.assertTrue(np.array_equal(self.pixels(player)[24:], before[24:]))

    def test_wheel_moves_through_every_entry_and_back(self):
        player = self.open(SYSTEM)
        for step in range(1, 16):
            self.press(player, WHEEL_DOWN)
            self.assertEqual(len(self.chosen(player)), 1)
            self.assert_same_after_redraw(player)
        last = self.pixels(player)
        self.press(player, WHEEL_DOWN)
        self.assertTrue(np.array_equal(self.pixels(player), last))
        for _ in range(15):
            self.press(player, WHEEL_UP)
            self.assert_same_after_redraw(player)
        self.assertEqual(self.chosen(player), [0])

    def test_a_new_choice_is_saved_and_shown_in_the_menu(self):
        player = self.open(SYSTEM)
        self.press(player, WHEEL_DOWN, EQUALIZER)
        before = self.pixels(player)[40 * 4:40 * 5]
        self.press(player, SELECT)
        self.assertEqual(self.chosen(player), [0])
        self.press(player, WHEEL_DOWN, 2)
        self.press(player, SELECT)
        self.assertEqual(player.read(EQUALIZER_SETTING, "B"), 2)
        self.assertEqual(self.chosen(player), [EQUALIZER])
        after = self.pixels(player)[40 * 4:40 * 5]
        self.assertTrue(np.array_equal(after[:19], before[:19]))  # the name
        self.assertFalse(np.array_equal(after[19:], before[19:]))  # the value
        self.press(player, SELECT)
        self.assertEqual(self.chosen(player), [2])

    def test_values_fit_in_every_language(self):
        for language in range(21):
            for path in ((MUSIC,), (SYSTEM,)):
                player = self.open(*path, language=language)
                for _ in range(1 if path == (MUSIC,) else 3):
                    # Nothing between the text and the arrow, and nothing behind it.
                    screen = self.pixels(player)
                    for top in range(40, 320, 40):
                        ground = screen[top + 1, 3]
                        self.assertTrue((screen[top:top + 39, 232:] == ground).all())
                        self.assertTrue((screen[top:top + 39, 28:36] == ground).all())
                    self.press(player, WHEEL_DOWN, 7)

    def test_hebrew_menus_show_the_same_letters_as_the_official_firmware(self):
        stock = DapImage.open_stock(STOCK)
        font.add_font(stock)  # the spaces and digits are narrower in our font
        font.add_letters(stock)
        build.change_code(stock, font.SAME_WIDTH + font.LETTER_KIND)
        official = Player(stock.data, 17)
        official.open_settings()
        ours = self.open(language=17)

        def letters(player, left):
            rows = self.pixels(player)[80:120, left:left + 174].max(-1) > 200
            return rows[np.flatnonzero(rows.any(1))]

        for player in (official, ours):  # the second entry has no value, so it is on one line
            player.writer("H")(0x030235B6, 0xFFFF)
            player.post(0x24)
            player.run_settings()
        self.assertGreater(letters(ours, 37).sum(), 100)
        self.assertTrue(np.array_equal(letters(ours, 37), letters(official, 11)))

    def test_pages_open_and_close(self):
        for path in ((SYSTEM, 0), (SYSTEM, BALANCE), (SYSTEM, WALLPAPER), (SYSTEM, CLOCK, 0),
                     (SYSTEM, CLOCK, 1), (SYSTEM, VERSION)):
            with self.subTest(path=path):
                player = self.open(*path[:-1])
                self.press(player, WHEEL_DOWN, path[-1])
                menu = self.pixels(player)
                self.press(player, SELECT)
                self.assertEqual(player.settings_windows(), [PAGE_WINDOW, SETTINGS_WINDOW])
                self.assertFalse(np.array_equal(self.pixels(player), menu))
                self.assert_same_after_redraw(player)
                self.press(player, BACK)
                self.assertEqual(player.settings_windows(), [SETTINGS_WINDOW])
                if path[-2:] not in ((CLOCK, 0), (CLOCK, 1)):  # those go back to the clock's menu
                    self.assertEqual(self.pixels(player)[41:].tolist(), menu[41:].tolist())

    def test_balance_lights_one_block_for_each_step(self):
        player = self.open(SYSTEM, BALANCE)

        def lit():
            row = self.pixels(player)[155]
            blocks = [20 + block * 8 + (0 if block < 12 else 8) for block in range(24)]
            return [number for number, left in enumerate(blocks)
                    if abs(row[left] - artwork.GEM).max() < 9]

        self.assertEqual(lit(), [])
        self.press(player, WHEEL_DOWN, 3)
        self.assertEqual(lit(), [12, 13, 14])
        self.press(player, WHEEL_UP, 5)
        self.assertEqual(lit(), [10, 11])
        self.press(player, WHEEL_UP, 20)
        self.assertEqual(player.read(BALANCE_SETTING, "B"), 0)
        self.assertEqual(lit(), list(range(12)))

    def test_wallpaper_page_follows_the_choice(self):
        player = self.open(SYSTEM, WALLPAPER)
        seen = []
        for _ in range(4):
            seen.append(self.pixels(player)[100:228].tobytes())
            self.press(player, NEXT)
        self.assertEqual(len(set(seen)), 4)
        self.assertEqual(player.read(WALLPAPER_SETTING, "B"), 3)

    def test_messages_and_the_lock_screen_stay_in_front(self):
        player = self.open(SYSTEM)
        player.writer("I")(SETTINGS_POPUP, MESSAGE_WINDOW)
        before = self.pixels(player)
        player.post(ALL_ROWS)
        player.cpu.mem_write(0x030065A8, bytes(240 * 240 * 2))
        player.call(settings.PAINT_SETTINGS)
        self.assertEqual(self.pixels(player)[:240].max(), 0)
        player.writer("I")(SETTINGS_POPUP, 0)
        player.post(LOCKED)
        player.call(settings.PAINT_SETTINGS)
        self.assertEqual(self.pixels(player)[:240].max(), 0)
        player.cpu.mem_write(0x03023CF8, bytes(64))
        player.post(0x24)
        player.run_settings()
        self.assertTrue(np.array_equal(self.pixels(player)[24:], before[24:]))

    def test_the_same_buttons_change_the_same_settings_as_in_the_official_firmware(self):
        stock = STOCK.read_bytes()
        names = {0x030232A0: 0x150, 0x03023570: 0x20, 0x03024834: 0x120, 0x03022AA4: 12,
                 0x0300441C: 4}
        ranges = [(start, size) for start, size in names.items()]
        for seed in range(3):
            dice = random.Random(seed)
            players = [Player(data) for data in (stock, self.data)]
            for player in players:
                player.open_settings()
            for step in range(70):
                # Formatting and resetting need a card and the flash, so stay away from them.
                level = 0x03024844 + 12 * players[0].read(0x03024840)
                menu = players[0].read(level + 8)
                entry = players[0].read(level + 5, "B")
                text = players[0].read(menu + 16 + 2 * entry, "H")
                allowed = [WHEEL_DOWN] * 5 + [WHEEL_UP, WHEEL_UP, BACK, NEXT, BEFORE]
                if text not in (168, 169, 170, 171, 241, 242):
                    allowed += [SELECT] * 4
                if players[0].read(0x03024840) == 0 and len(players[0].settings_windows()) == 1:
                    allowed = [button for button in allowed if button != BACK]
                button = dice.choice(allowed)
                for player in players:
                    player.press_settings(button)
                states = [[bytes(player.cpu.mem_read(*part)) for part in ranges]
                          + [player.settings_windows()] for player in players]
                self.assertEqual(states[0], states[1], f"seed {seed}, step {step}, {button:#x}")

    def test_only_drawing_code_is_replaced(self):
        stock, image = DapImage(STOCK.read_bytes()), DapImage(self.data)
        for number, places, jumps in (
                (32, settings.SETTINGS_PLACES, (settings.PAINT_SETTINGS, 0x0307E868)),
                (81, settings.BLUETOOTH_PLACES, (settings.PAINT_DEVICES,))):
            (offset, start, length), (new, _, new_length) = stock.module(number), image.module(number)
            self.assertLessEqual(start + new_length, settings.FREE_END)
            old = np.frombuffer(stock.data[offset:offset + length], "u1")
            now = np.frombuffer(image.data[new:new + length], "u1")
            for place in np.flatnonzero(old != now) + start:
                self.assertTrue(any(first <= place < end for first, end in places)
                                or any(jump <= place < jump + 4 for jump in jumps), hex(place))

    def test_messages_have_our_pictures(self):
        image = DapImage(self.data)
        for index in (build.MESSAGE, build.QUESTION, build.LOW_BATTERY, *build.BUTTONS):
            pixels = image.pixels(index)
            self.assertFalse((pixels == build.KEY).any())
            edge = to_rgb(pixels)[0].astype(int)
            self.assertTrue((edge == edge[0]).all())

    def devices(self, names, **options):
        player = Player(self.data)
        player.open_devices(names, **options)
        player.run_devices(30)
        return player

    def test_devices_come_in_pages_of_seven(self):
        names = [f"Device {number}" for number in range(9)]
        for chosen in range(1, 10):
            player = self.devices(names, chosen=chosen)
            self.assertEqual(self.chosen(player), [(chosen - 1) % 7])
            rows = self.pixels(player)[40:].reshape(7, 40, 240, 3)[:, :38, 37:212]
            drawn = [int((row != row[0, 0]).any()) for row in rows]
            self.assertEqual(sum(drawn), 7 if chosen <= 7 else 2)

    def test_empty_search_shows_no_rows(self):
        player = self.devices([], chosen=0)
        self.assertEqual(self.pixels(player)[41:].max(), 0)
        self.assertGreater(self.pixels(player)[23:38].max(), 150)

    def test_long_device_name_scrolls_and_stays_in_its_row(self):
        player = self.devices(["A pair of headphones, long name", "Short"])
        first = self.pixels(player)
        player.run_devices(1500)
        later = self.pixels(player)
        self.assertFalse(np.array_equal(first[40:79], later[40:79]))
        self.assertTrue(np.array_equal(first[80:], later[80:]))
        self.assertTrue((later[41:78, 214:] == later[41, 3]).all())

    def test_connected_device_stands_alone_as_in_the_official_firmware(self):
        for name in ("Ember Buds", ""):
            states = []
            for data in (STOCK.read_bytes(), self.data):
                player = Player(data)
                player.open_devices(["One", "Two", "Three"], chosen=2, connected=name)
                player.run_devices(30)
                states.append((bytes(player.cpu.mem_read(0x030247C4, 3)),
                               bytes(player.cpu.mem_read(DEVICES, 38 * 3)),
                               bytes(player.cpu.mem_read(0x03023467, 6))))
            self.assertEqual(states[0], states[1])
            self.assertEqual(self.chosen(player), [0])


if __name__ == "__main__":
    unittest.main()
