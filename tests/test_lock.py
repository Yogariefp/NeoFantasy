"""Runs the lock screen inside the emulator, with the official wheel code. Needs stock/DP3_V137.img."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import lock  # noqa: E402
from emulator import LOCKED, REDRAW, UNLOCK_STEPS, Player  # noqa: E402

STOCK = ROOT / "stock" / "DP3_V137.img"
OPENING_MS = 400


class LockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.build(STOCK)

    def locked(self, **options):
        player = Player(self.data)
        player.lock(**options)
        player.run_locked(30)
        return player

    def awake(self, player):
        """How many of the six ring parts are lit."""
        screen, shapes = np.asarray(player.screen()).astype(int), lock._shapes()[0]
        return sum(screen[shape].max() > 180 for shape in shapes)

    def test_each_step_wakes_two_runes(self):
        player = self.locked()
        self.assertEqual(self.awake(player), 0)
        for step in range(1, 6):
            player.run_locked(50, turns=1)
            self.assertEqual(self.awake(player), step)
        self.assertTrue(player.has(LOCKED))

    def test_the_sixth_step_opens_the_gate_quickly(self):
        player = self.locked()
        player.run_locked(OPENING_MS, turns=6)
        self.assertFalse(player.has(LOCKED))
        self.assertTrue(player.has(REDRAW))
        self.assertEqual(player.read(UNLOCK_STEPS, "H"), 0)

    def test_runes_fall_asleep_and_leave_no_trace(self):
        player = self.locked()
        before = np.asarray(player.screen()).copy()
        player.run_locked(50, turns=3)
        player.run_locked(3000)
        self.assertTrue(np.array_equal(before, np.asarray(player.screen())))
        self.assertTrue(player.has(LOCKED))

    def test_a_new_battery_level_leaves_the_rest_alone(self):
        player = self.locked()
        before = np.asarray(player.screen()).copy()
        player.writer("H")(0x03023904, 0)
        player.post(0x1F)
        player.run_locked(20)
        rows, columns = np.nonzero((before != np.asarray(player.screen())).any(2))
        self.assertTrue(197 <= columns.min() and columns.max() < 223)
        self.assertTrue(7 <= rows.min() and rows.max() < 21)

    def test_switching_the_screen_off_during_the_animation_keeps_it_locked(self):
        player = self.locked()
        player.run_locked(150, turns=6)
        self.assertTrue(player.has(LOCKED))
        player.lock()
        player.run_locked(2000)
        self.assertTrue(player.has(LOCKED))
        self.assertEqual(self.awake(player), 0)

    def test_the_animation_works_again_after_unlocking(self):
        player = self.locked()
        for _ in range(3):
            player.run_locked(OPENING_MS, turns=6)
            self.assertFalse(player.has(LOCKED))
            player.lock()
            player.run_locked(500)
            self.assertTrue(player.has(LOCKED))

    def test_every_wallpaper_and_time(self):
        seen = set()
        for wallpaper in (1, 2, 3):
            for clock in ((0, 0), (23, 59)):
                seen.add(self.locked(wallpaper=wallpaper, clock=clock).screen().tobytes())
        self.assertEqual(len(seen), 6)

    def test_home_stays_still_behind_the_lock(self):
        player = self.locked()
        before = player.screen().tobytes()
        player.run(1000)
        self.assertEqual(before, player.screen().tobytes())

    def test_code_read_by_the_function_before_is_untouched(self):
        stock = STOCK.read_bytes()
        player = Player(self.data)
        offset, address, _ = player.image.module(0)
        start, end = (offset + where - address for where in lock.SHARED_WORDS)
        self.assertEqual(self.data[start:end], stock[start:end])
        end = offset + lock.PAINT_END - address
        self.assertEqual(self.data[end:end + 512], stock[end:end + 512])


if __name__ == "__main__":
    unittest.main()
