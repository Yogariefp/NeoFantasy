"""Run a home screen from an update image on the computer and save what it draws.

    python tools/emulator.py release/DP3_V210.IMG folder

Fosi Audio's own drawing code runs unchanged in an ARM emulator. Only the hardware
is replaced: the flash, the display, the memory card and the processor speed.
It shows drawing mistakes and crashes, but not everything a real player does.
"""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from unicorn import UC_ARCH_ARM, UC_HOOK_BLOCK, UC_HOOK_CODE, UC_MODE_MCLASS, UC_MODE_THUMB, Uc
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R7,
                               UC_ARM_REG_R8, UC_ARM_REG_SP)

from dapimage import DapImage, to_rgb

RAM, RAM_SIZE = 0x03000000, 0x200000
STACK_TOP, STACK_SIZE = 0x031F0000, 0x4000
RETURN = 0x031F8000
READ_FLASH, SET_DIRECTION, APPLY_THEME = 0x03067510, 0x03063186, 0x030655BC
SCREEN_TOP, SCREEN_BOTTOM, SCREEN = 0x030065A8, 0x0306F224, 0x030238B8
HOME_MODULE, HOME_PAINT, HOME_BUTTONS = 21, 0x0307E524, 0x0307DAC0
NEXT_BUTTON, WHEEL_DOWN, WHEEL_UP, SELECT = 0x03061B16, 0x40000004, 0x40000008, 0x40004000
OPEN_ENTRY = 0x0307D688
HOME_CHOSEN, TICKS, MESSAGES = 0x03024860, 0x03023298, 0x03023CF8
MUSIC_WINDOW, NOW_PLAYING = 0x03036988, 27
OPEN_FILE, READ_FILE, SEEK_FILE, CLOSE_FILE = 0x030589B6, 0x03058FA8, 0x030594A0, 0x03058E8E
SONG_FILE_CALLS = 0x030545F8
RAISE_SPEED, LOWER_SPEED = 0x030670E0, 0x0306712C
SONG_ENTRY = 0x030239B8
SONG_FILE, SONG_TITLE, SONG_ARTIST = 0x0304ADF4, 0x0304AF84, 0x0304B082
SEND_SCREEN = 0x0306448A
LOCK_PAINT, WHEEL_STEPS, UNLOCK_STEPS = 0x03065B62, 0x03023178, 0x030230A6
REDRAW, LOCKED = 0x24, 0x25
NOW_PAINT, NOW_BUTTONS, SONG_INFO, SONG_MEMORY = 0x0307EF4E, 0x03080AF4, 0x0304AD78, 0x031E0000
SONG_ALBUM, FIND_LYRICS, OPEN_LYRICS, UPDATE_LYRICS = 0x0304B180, 0x0307DBA0, 0x0307DD92, 0x0307D640
IS_FAVORITE, TAG_MODULE = 0x030640BC, 18
MENU_MODULE, MENU_PAINT, MENU_BUTTONS = 22, 0x0307D950, 0x0307D5A8
LIST_MODULE, LIST_PAINT, LIST_BUTTONS = 23, 0x0307E5C2, 0x0307DFE8
LIST_RESET, LIST_LEVELS, LIST_FILL = 0x0307D418, 0x0307DE14, 0x0307DBF4
ENTRY_NAME, READ_INDEX, LIST_LEVEL = 0x0307D4E2, 0x0307DDA8, 0x03024F82
FOLDER_MODULE, FOLDER_PAINT, FOLDERS = 31, 0x0307E8F2, 0x030228A8
NODES, NODE_SIZE = 0x031E1000, 0x270
SETTINGS_MODULE, SETTINGS_OPEN, SETTINGS_POPUP = 32, 0x0307D164, 0x030247C4
SETTINGS_WINDOW, PAGE_WINDOW, MESSAGE_WINDOW = 0x030247C4, 0x030247E0, 0x03005658
SET_BRIGHTNESS, READ_CLOCK, WRITE_CLOCK = 0x03064964, 0x0306153A, 0x030614D4
SAVE_SETTINGS, LANGUAGE_COUNT = 0x0306CA10, 21
BLUETOOTH_MODULE, BLUETOOTH_PAINT, DEVICES = 81, 0x0307D8AA, 0x030247F0
LIBRARY_MODULE, READ_TAGS, TAGS_STORED, READ_FILE_NAME = 38, 0x0307EE54, 0x0307EF9A, 0x0305B004
LIBRARY_SONG, LIBRARY_RECORDS, OPEN_FILE_TABLE = 0x03025E38, 0x03026394, 0x0307AB68


class Player:
    def __init__(self, data, language=2):
        self.image = DapImage(data)
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        self.cpu.mem_map(RAM, RAM_SIZE)
        self.cpu.mem_map(0xE000E000, 0x1000)
        self.cpu.mem_map(0x40120000, 0x1000)  # the watchdog
        self.cpu.hook_add(UC_HOOK_CODE, self._read_flash, begin=READ_FLASH, end=READ_FLASH)
        self.cpu.hook_add(UC_HOOK_CODE, self._give_button, begin=NEXT_BUTTON, end=NEXT_BUTTON)
        self.cpu.hook_add(UC_HOOK_CODE, self._skip, begin=SEND_SCREEN, end=SEND_SCREEN)
        for address, action in ((OPEN_FILE, self._open), (READ_FILE, self._read),
                                (SEEK_FILE, self._seek), (CLOSE_FILE, self._close),
                                (RAISE_SPEED, self._raise), (LOWER_SPEED, self._lower)):
            self.cpu.hook_add(UC_HOOK_CODE, self._file_call, begin=address, end=address,
                              user_data=action)
        self.song, self.position, self.open_files, self.raised = None, 0, 0, 0
        self.button, self.replaced, self.library = 0, {}, b""
        self.load(0)
        self.load(HOME_MODULE)
        word, half, byte = (self.writer(kind) for kind in "IHB")
        word(0x0302328C, self.image.word(0x14C))
        word(0x03023288, self.image.word(0xF8))
        word(0x03023284, self.image.word(0xCC))
        word(0x03023274, self.image.word(0x80))
        word(0x03023270, self.image.word(0x78))
        word(0x03023280, self.image.word(0x78))
        word(0x0302327C, 0x200)  # the module table
        byte(0x030232B0, language)
        byte(0x030232BF, 1)
        byte(0x030232B2, 87)  # volume, as shown in the corner
        byte(0x03023578, 0)  # dark theme
        self.call(APPLY_THEME)
        half(0x0302385C, 0xFFFF)
        half(0x0302385E, 0xFFFF)
        half(0x03023144, 0xFFFF)
        word(0x03023160, 0xFF000000)  # no touch of the wheel waiting
        half(0x0302386C, 0xEF)
        half(0x0302386E, 0x13F)
        self.call(SET_DIRECTION, 0)
        half(0x0302387A, 0xEF)
        word(SCREEN + 8, 1)
        word(TICKS, 5000)
        self.call(SONG_FILE_CALLS)  # the official code does this before it reads tags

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
        self.cpu.ctl_flush_tb()  # another module may have run at the same address

    def _read_flash(self, cpu, address, size, _):
        offset, length, target = (cpu.reg_read(register) for register in
                                  (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3))
        if cpu.reg_read(UC_ARM_REG_R0) == 0x30001 and offset + length <= len(self.library):
            cpu.mem_write(target, self.library[offset:offset + length])
            cpu.reg_write(UC_ARM_REG_R0, 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        if cpu.reg_read(UC_ARM_REG_R0) != 0x30000 or offset + length > len(self.image.data):
            raise ValueError(f"bad flash read at {offset:#x}, {length} bytes, "
                             f"from {cpu.reg_read(UC_ARM_REG_LR):#x}")
        cpu.mem_write(target, bytes(self.image.data[offset:offset + length]))
        cpu.reg_write(UC_ARM_REG_R0, 0)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def _give_button(self, cpu, address, size, _):
        if self.button is None:  # let the official code read the wheel
            return
        cpu.reg_write(UC_ARM_REG_R0, self.button)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def _file_call(self, cpu, address, size, action):
        arguments = [cpu.reg_read(register) for register in
                     (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)]
        cpu.reg_write(UC_ARM_REG_R0, action(*arguments) & 0xFFFFFFFF)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def _open(self, *_):
        if self.song is None:
            return -1
        self.position = 0
        self.open_files += 1
        return 1

    def _read(self, target, length, _):
        part = self.song[self.position:self.position + length]
        self.cpu.mem_write(target, bytes(part))
        self.position += len(part)
        return len(part)

    def _seek(self, offset, whence, _):
        offset = offset - (1 << 32) if offset >> 31 else offset
        self.position = (0, self.position, len(self.song))[whence] + offset
        return 0

    def _close(self, *_):
        self.open_files -= 1
        return 0

    def _raise(self, *_):
        self.raised += 1
        return 0

    def _lower(self, *_):
        self.raised -= 1
        return 0

    def _skip(self, cpu, address, size, _):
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

    def has(self, message):
        return self.read(MESSAGES + message // 32 * 4) >> message % 32 & 1

    def lock(self, wallpaper=1, clock=(21, 47), date=(2026, 12, 31)):
        self.cpu.mem_write(MESSAGES, bytes(64))
        self.post(REDRAW)
        self.post(LOCKED)
        half, byte = self.writer("H"), self.writer("B")
        half(UNLOCK_STEPS, 0)
        byte(0x03023575, wallpaper)
        byte(0x030230A8, clock[0])
        byte(0x030230A9, clock[1])
        half(0x030230AC, date[0])
        byte(0x030230AE, date[1])
        byte(0x030230AF, date[2])
        half(0x03023904, 4)

    def run_locked(self, milliseconds, turns=0, step=10):
        """The main loop on the lock screen: the official wheel code, then the painting."""
        self.button = None
        for _ in range(0, milliseconds, step):
            if turns:
                turns -= 1
                self.writer("B")(WHEEL_STEPS, 1)
                self.writer("I")(WHEEL_STEPS + 4, 1)
            self.writer("I")(TICKS, self.read(TICKS) + step // 10)
            self.call(NEXT_BUTTON)
            if self.has(LOCKED):
                self.call(LOCK_PAINT)

    def press(self, button):
        """Let the official home screen handle one button or wheel step."""
        self.button = button
        self.call(HOME_BUTTONS)

    def select(self, limit=1000):
        """Press select. Return the milliseconds until the official code opens the entry, or None."""
        opened, waited = [], 0

        def note(cpu, address, size, _):
            opened.append(cpu.reg_read(UC_ARM_REG_LR))
            cpu.reg_write(UC_ARM_REG_R0, 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

        hook = self.cpu.hook_add(UC_HOOK_CODE, note, begin=OPEN_ENTRY, end=OPEN_ENTRY)
        self.press(SELECT)
        while not opened and waited < limit:
            self.run(10)
            waited += 10
            self.press(0)
        self.cpu.hook_del(hook)
        return waited if opened else None

    def play(self, title, playing=True, artist="", file="01. track.flac",
             song=None, entry=5):
        """Pretend that the music window is open with this song."""
        self.song = song  # the bytes of the file, for its cover
        self.writer("I")(SONG_ENTRY, entry)
        self.write_text(SONG_FILE, file)
        self.write_text(SONG_ARTIST, artist)
        self.write_text(SONG_TITLE, title)
        self.writer("I")(0x03023D38, MUSIC_WINDOW)
        self.writer("B")(0x0302312E, int(playing))

    def write_text(self, address, text):
        self.cpu.mem_write(address, text.encode("utf-16-le") + b"\0\0")

    def read_text(self, address):
        return bytes(self.cpu.mem_read(address, 256)).decode("utf-16-le", "replace").split("\0")[0]

    def replace(self, address, action):
        """Answer calls of an official function with a Python function of its first registers."""
        if address in self.replaced:
            self.cpu.hook_del(self.replaced[address])
        self.replaced[address] = self.cpu.hook_add(UC_HOOK_CODE, self._file_call, begin=address, end=address,
                                 user_data=action)

    def open_now(self, view=0, album="", length=215_000, position=0, codec=6, rate=44100, bits=24,
                 kbps=1411, number=2, count=5, lyrics=()):
        """Open Now Playing with the song that play() has set."""
        self.load(NOW_PLAYING)
        self.load(TAG_MODULE)
        self.cpu.mem_write(MESSAGES, bytes(64))
        word, half, byte = (self.writer(kind) for kind in "IHB")
        word(SONG_INFO, SONG_MEMORY)
        self.cpu.mem_write(SONG_MEMORY, struct.pack("<4I", length, position, rate, kbps * 1000))
        word(SONG_MEMORY + 0x9C, bits)
        word(0x0304B4D4, codec)
        self.write_text(SONG_ALBUM, album)
        half(0x03023982, number)
        half(0x03023980, count)
        byte(0x030232BA, view)
        byte(0x03023924, 0 if self.read(0x0302312E, "B") == 1 else 3)
        byte(0x0302314A, 4)
        byte(0x0302314B, 0)
        word(0x0304ADB0, 0xFFFFFFFF)
        self.lyrics = lyrics  # texts that change every ten seconds
        for address, action in ((IS_FAVORITE, lambda *_: 0), (OPEN_LYRICS, lambda *_: 0),
                                (FIND_LYRICS, lambda *_: 0 if self.lyrics else -1),
                                (UPDATE_LYRICS, self._update_lyrics)):
            self.replace(address, action)
        self.post(0x39)

    def _update_lyrics(self, time, *_):
        times = struct.pack("<2I", *(self.read(0x03024958 + step) for step in (0, 4)))
        line = (time or self.read(SONG_MEMORY + 4)) // 10_000
        now = struct.pack("<2I", line * 10_000, (line + 1) * 10_000)
        if time or now != times:
            self.cpu.mem_write(0x03024958, now)
            self.write_text(0x03024D78, self.lyrics[line] if line < len(self.lyrics) else "")
            self.post(0x50)
        return 0

    def count(self, action):
        """How many instructions an action takes."""
        total = [0]

        def add(cpu, address, size, _):
            total[0] += size // 2

        hook = self.cpu.hook_add(UC_HOOK_BLOCK, add)
        action()
        self.cpu.hook_del(hook)
        return total[0]

    def run_now(self, milliseconds, step=10):
        self._run(NOW_PAINT, milliseconds, step, SONG_MEMORY + 4)

    def _run(self, paint, milliseconds, step=10, position=None):
        for moment in range(0, milliseconds, step):
            self.writer("I")(TICKS, self.read(TICKS) + step // 10)
            if position:
                self.writer("I")(position, self.read(position) + step)
                if moment % 400 == 0:
                    self.post(0x40)
            self.call(paint)
            address = MESSAGES + REDRAW // 32 * 4
            self.writer("I")(address, self.read(address) & ~(1 << REDRAW % 32))

    def press_now(self, button):
        self.button = button
        self.call(NOW_BUTTONS)

    def open_menu(self, chosen=0):
        self.load(MENU_MODULE)
        self.cpu.mem_write(MESSAGES, bytes(64))
        self.cpu.mem_write(0x0302480C, bytes((7, 0, chosen, 0, 0, 0)))
        self.post(0x15F)

    def run_menu(self, milliseconds=10):
        self._run(MENU_PAINT, milliseconds)

    def add_to_library(self, name, song):
        """Let the official library scanner read a file, or None if it does not open.

        Returns the 2048 bytes it would store in flash.
        """
        self.load(LIBRARY_MODULE)
        self.song, self.position, self.open_files = song, 0, song is not None
        stack = STACK_TOP - 0x700
        self.cpu.mem_write(stack, b"\x41\0" * 0x380)  # what earlier code left there
        word = self.writer("I")
        word(stack, 1 if song is not None else 0xFFFFFFFF)
        word(stack + 0x56C, 3)  # the folder
        word(stack + 0x570, 5)  # the number in it
        self.cpu.mem_write(stack + 0x5C0, name.rsplit(".")[-1][:3].upper().encode() + b"\0")
        self.cpu.mem_write(LIBRARY_SONG, bytes(0x560))
        self.cpu.mem_write(LIBRARY_RECORDS, bytes(0x1000))
        self.writer("B")(0x0307A024, 0)
        self.writer("B")(OPEN_FILE_TABLE + 638, 1)
        word(OPEN_FILE_TABLE + 638 + 0x10, len(song or b""))

        def give_name(*_):
            self.cpu.mem_write(self.cpu.reg_read(UC_ARM_REG_R3),
                               name.encode("utf-16-le").ljust(0x100, b"\0"))
            return 0

        self.replace(READ_FILE_NAME, give_name)
        for register, value in ((UC_ARM_REG_SP, stack), (UC_ARM_REG_R4, LIBRARY_SONG),
                                (UC_ARM_REG_R7, 0), (UC_ARM_REG_R8, 0)):
            self.cpu.reg_write(register, value)
        self.cpu.emu_start(READ_TAGS | 1, TAGS_STORED, count=5_000_000)
        if self.cpu.reg_read(UC_ARM_REG_PC) != TAGS_STORED:
            raise RuntimeError(f"stopped at {self.cpu.reg_read(UC_ARM_REG_PC):#x}")
        return bytes(self.cpu.mem_read(LIBRARY_RECORDS, 0x800))

    def open_list(self, kind, entries, heading=None):
        """Open a library list. entries(level) gives the names at that level."""
        self.load(LIST_MODULE)
        self.cpu.mem_write(MESSAGES, bytes(64))
        self.writer("H")(0x030235C0, kind)
        self.writer("H")(0x030247F8, heading or 80 + kind)
        self.entries = entries
        self.replace(ENTRY_NAME, self._entry_name)
        self.replace(READ_INDEX, self._read_index)
        half = self.writer("H")
        for address in range(0x030232CA, 0x030232D8, 2):
            half(address, len(entries(0)))
        for function in (LIST_RESET, LIST_LEVELS, LIST_FILL):
            self.call(function)
        self.post(0x162)

    def keep_library(self, songs, favorites):
        """Songs are (folder, number, title). Favourites are positions in that list."""
        self.library = b"".join(
            (struct.pack("<2I", folder, number).ljust(0x400, b"\0")
             + title.encode("utf-16-le")).ljust(0x800, b"\0") for folder, number, title in songs
        ) + bytes(0x800)
        self.writer("I")(0x0302329C, 0)
        self.writer("H")(0x030232CC, len(songs))
        for row, song in enumerate(favorites):
            self.cpu.mem_write(0x03078824 + 8 * row, struct.pack("<2I", *songs[song][:2]))

    def _entry_name(self, target, number, _):
        names = self.entries(self.read(LIST_LEVEL, "H"))
        self.write_text(target, names[number] if number < len(names) else "")
        return 0

    def _read_index(self, _, number, what):
        level = self.read(LIST_LEVEL, "H")
        extra = self.read(0x0302480C + 2 * level, "H") == 0x600 and level > 0
        return len(self.entries(level)) + extra if what == 2 else 0

    def run_list(self, milliseconds=10):
        self._run(LIST_PAINT, milliseconds)

    def press_list(self, button):
        self.button = button
        self.call(LIST_BUTTONS)

    def open_folder(self, names, chosen=0, first=0):
        """Open a folder. Names that end with / are folders."""
        self.load(FOLDER_MODULE)
        self.cpu.mem_write(MESSAGES, bytes(64))
        word, half = self.writer("I"), self.writer("H")
        for row, name in enumerate(names[first:first + 7]):
            node = NODES + row * NODE_SIZE
            word(node + 4, node + NODE_SIZE)
            self.cpu.mem_write(node + 0x4E, bytes((0 if name.endswith("/") else 4,)))
            self.write_text(node + 0x70, name.rstrip("/"))
        word(FOLDERS, NODES)
        half(0x03022A74, 1)
        half(0x030228B4 + 56, len(names))
        half(0x03022A78, first)
        half(0x03022A96, chosen)
        half(0x03022A98, chosen)
        half(0x03025930, 0)
        self.post(0x141)

    def run_folder(self, milliseconds=10):
        self._run(FOLDER_PAINT, milliseconds)

    def open_settings(self):
        """Open the settings as home does."""
        self.load(SETTINGS_MODULE)
        self.cpu.mem_write(MESSAGES, bytes(64))
        for address in (SET_BRIGHTNESS, READ_CLOCK, WRITE_CLOCK, SAVE_SETTINGS):
            self.replace(address, lambda *_: 1)
        byte = self.writer("B")
        byte(0x030237ED, LANGUAGE_COUNT)
        for number in range(LANGUAGE_COUNT):
            byte(0x030237D7 + number, number)
        byte(0x03023588, 12)  # the balance in the middle
        self.writer("I")(0x031E0000, 0)
        self.call(SETTINGS_OPEN, 0x031E0000)
        self.post(REDRAW)
        self.run_settings()

    def settings_windows(self):
        """The open windows, from the front."""
        windows, window = [], SETTINGS_WINDOW
        while window:
            windows.insert(0, window)
            window = self.read(window)
        return windows

    def run_settings(self, times=2):
        """The official main loop: every open window runs and is painted, the front one first."""
        for _ in range(times):
            self.writer("I")(TICKS, self.read(TICKS) + 1)
            for part in (8, 16):
                for window in self.settings_windows():
                    self.call(self.read(window + part) & ~1)
            address = MESSAGES + REDRAW // 32 * 4
            self.writer("I")(address, self.read(address) & ~(1 << REDRAW % 32))

    def press_settings(self, button):
        self.button = button
        self.call(self.read(self.settings_windows()[0] + 12) & ~1)
        self.run_settings()

    def open_devices(self, names, chosen=1, state=1, connected=None):
        """Open the Bluetooth list with these devices. State 1 searches, 2 connects."""
        self.load(BLUETOOTH_MODULE)
        self.cpu.mem_write(MESSAGES, bytes(64))
        byte = self.writer("B")
        byte(0x0300411C, state)
        byte(0x030247C4, len(names))
        byte(0x030247C5, chosen)
        byte(0x03023573, int(connected is not None))
        self.cpu.mem_write(0x03023551, (connected or "").encode().ljust(32, b"\0"))
        for row, name in enumerate(names):
            self.cpu.mem_write(DEVICES + 38 * row, bytes((row + 1,)) * 6
                               + name.encode().ljust(32, b"\0")[:32])
        self.post(0x1B4)

    def run_devices(self, milliseconds=10):
        self._run(BLUETOOTH_PAINT, milliseconds)

    def run(self, milliseconds, step=10):
        """Paint again and again, like the player's main loop. A tick is 10 ms."""
        for _ in range(0, milliseconds, step):
            self.writer("I")(TICKS, self.read(TICKS) + step // 10)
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
