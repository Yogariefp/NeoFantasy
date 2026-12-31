"""Run a home screen from an update image on the computer and save what it draws.

    python tools/emulator.py release/DP3_V210.IMG folder

Fosi Audio's own drawing code runs unchanged in an ARM emulator. Only reading the flash is replaced.
It shows drawing mistakes and crashes, but not everything a real player does.
"""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_MCLASS, UC_MODE_THUMB, Uc
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP)

from dapimage import DapImage, to_rgb

RAM, RAM_SIZE = 0x03000000, 0x200000
STACK_TOP, STACK_SIZE = 0x031F0000, 0x4000
RETURN = 0x031F8000
READ_FLASH, SET_DIRECTION, APPLY_THEME = 0x03067510, 0x03063186, 0x030655BC
SCREEN_TOP, SCREEN_BOTTOM, SCREEN = 0x030065A8, 0x0306F224, 0x030238B8
HOME_MODULE, HOME_PAINT, HOME_BUTTONS = 21, 0x0307E524, 0x0307DAC0
NEXT_BUTTON, WHEEL_DOWN, WHEEL_UP = 0x03061B16, 0x40000004, 0x40000008
HOME_CHOSEN, TICKS, MESSAGES = 0x03024860, 0x03023298, 0x03023CF8
MUSIC_WINDOW = 0x03036988


class Player:
    def __init__(self, data, language=2):
        self.image = DapImage(data)
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        self.cpu.mem_map(RAM, RAM_SIZE)
        self.cpu.mem_map(0xE000E000, 0x1000)
        self.cpu.hook_add(UC_HOOK_CODE, self._read_flash, begin=READ_FLASH, end=READ_FLASH)
        self.cpu.hook_add(UC_HOOK_CODE, self._give_button, begin=NEXT_BUTTON, end=NEXT_BUTTON)
        self.button = 0
        self.load(0)
        self.load(HOME_MODULE)
        word, half, byte = (self.writer(kind) for kind in "IHB")
        word(0x0302328C, self.image.word(0x14C))
        word(0x03023288, self.image.word(0xF8))
        word(0x03023284, self.image.word(0xCC))
        word(0x03023274, self.image.word(0x80))
        word(0x03023270, self.image.word(0x78))
        word(0x03023280, self.image.word(0x78))
        byte(0x030232B0, language)
        byte(0x030232BF, 1)
        byte(0x030232B2, 87)  # volume, as shown in the corner
        byte(0x03023578, 0)  # dark theme
        self.call(APPLY_THEME)
        half(0x0302385C, 0xFFFF)
        half(0x0302385E, 0xFFFF)
        half(0x03023144, 0xFFFF)
        half(0x0302386C, 0xEF)
        half(0x0302386E, 0x13F)
        self.call(SET_DIRECTION, 0)
        half(0x0302387A, 0xEF)
        word(SCREEN + 8, 1)
        word(TICKS, 5000)

    def writer(self, kind):
        return lambda address, value: self.cpu.mem_write(address, struct.pack("<" + kind, value))

    def read(self, address, kind="I"):
        return struct.unpack("<" + kind, self.cpu.mem_read(address, struct.calcsize(kind)))[0]

    def load(self, number):
        base, entry = self.image.word(0x200), 0x208 + 32 * number
        words = struct.unpack_from("<8I", self.image.data, entry)
        for load, address, length in (words[:3], words[3:6]):
            offset = load - base + 0x200
            self.cpu.mem_write(address, bytes(self.image.data[offset:offset + length]))
        self.cpu.mem_write(words[6], bytes(words[7]))

    def _read_flash(self, cpu, address, size, _):
        offset, length, target = (cpu.reg_read(register) for register in
                                  (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3))
        if cpu.reg_read(UC_ARM_REG_R0) != 0x30000 or offset + length > len(self.image.data):
            raise ValueError(f"bad flash read at {offset:#x}, {length} bytes")
        cpu.mem_write(target, bytes(self.image.data[offset:offset + length]))
        cpu.reg_write(UC_ARM_REG_R0, 0)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def _give_button(self, cpu, address, size, _):
        cpu.reg_write(UC_ARM_REG_R0, self.button)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def call(self, address, argument=0):
        self.cpu.reg_write(UC_ARM_REG_SP, STACK_TOP)
        self.cpu.reg_write(UC_ARM_REG_LR, RETURN | 1)
        self.cpu.reg_write(UC_ARM_REG_R0, argument)
        self.cpu.emu_start(address | 1, RETURN, count=60_000_000)
        if self.cpu.reg_read(UC_ARM_REG_PC) != RETURN:
            raise RuntimeError(f"stopped at {self.cpu.reg_read(UC_ARM_REG_PC):#x}")

    def post(self, message):
        address = MESSAGES + message // 32 * 4
        self.writer("I")(address, self.read(address) | 1 << message % 32)

    def open_home(self, chosen=0):
        self.load(HOME_MODULE)
        self.cpu.mem_write(MESSAGES, bytes(64))
        self.post(0x32)
        half, byte = self.writer("H"), self.writer("B")
        half(HOME_CHOSEN, chosen)
        byte(0x03023168, 0)
        byte(0x0300589D, int(chosen > 6))
        byte(0x0300589E, min(chosen, 6))

    def press(self, button):
        """Let the official home screen handle one button or wheel step."""
        self.button = button
        self.call(HOME_BUTTONS)

    def play(self, title, playing=True):
        """Pretend that the music window is open with this song."""
        self.writer("I")(0x03023D38, MUSIC_WINDOW)
        self.writer("B")(0x0302312E, int(playing))
        self.cpu.mem_write(0x0304B082, title.encode("utf-16-le") + b"\0\0")

    def run(self, milliseconds, step=15):
        """Paint again and again, like the player's main loop."""
        for _ in range(0, milliseconds, step):
            self.writer("I")(TICKS, self.read(TICKS) + step)
            self.call(HOME_PAINT)

    def screen(self):
        top = np.frombuffer(self.cpu.mem_read(SCREEN_TOP, 240 * 240 * 2), "<u2")
        bottom = np.frombuffer(self.cpu.mem_read(SCREEN_BOTTOM, 240 * 80 * 2), "<u2")
        pixels = np.concatenate([top, bottom]).reshape(320, 240)
        return Image.fromarray(to_rgb(pixels.astype(np.uint16)))


def main():
    data, folder = Path(sys.argv[1]).read_bytes(), Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    player = Player(data)
    player.open_home()
    player.run(2500)
    player.screen().save(folder / "home.png")


if __name__ == "__main__":
    main()
