"""Read and rebuild Fosi Audio DAP Neo update images.

The layout was worked out from the official V1.37 file:

  0x000  header (512 bytes), repeated at the offset stored in 0x1F4
  0x0F8  offset and length of the text table
  0x14C  offset and length of the picture table
  end    CRC-32 of everything before it (polynomial 0x04C10DB7, no reflection)
"""
import hashlib
import struct
from dataclasses import dataclass

import numpy as np

STOCK_SHA256 = "fcc1cd3e35b46f1f8dbcb8da39fcc5eb3f1d469cdfade5e9c6ea3bd71ac6deef"
HEADER = 512
PICTURE_MAGIC = b"ROCK26IMAGERES  "


def _crc_table():
    table = []
    for byte in range(256):
        value = byte << 24
        for _ in range(8):
            value = (value << 1 & 0xFFFFFFFF) ^ (0x04C10DB7 if value >> 31 else 0)
        table.append(value)
    return table


_TABLE = _crc_table()


def crc32(data):
    value = 0
    for byte in data:
        value = (value << 8 & 0xFFFFFFFF) ^ _TABLE[value >> 24 ^ byte]
    return value


@dataclass(frozen=True)
class Picture:
    index: int
    width: int
    height: int
    size: int
    offset: int  # from the start of the file


class DapImage:
    def __init__(self, data):
        self.data = bytearray(data)
        if self.data[0x1F8:0x200] != b"RKnanoFW":
            raise ValueError("not a DAP Neo update image")
        self.copy_offset = self.word(0x1F4)
        self.text_offset, self.text_length = self.word(0xF8), self.word(0xFC)
        self.picture_offset, self.picture_length = self.word(0x14C), self.word(0x150)
        self.pictures = self._read_pictures()
        self.used_until = 0

    @classmethod
    def open_stock(cls, path):
        with open(path, "rb") as file:
            data = file.read()
        if hashlib.sha256(data).hexdigest() != STOCK_SHA256:
            raise ValueError(f"{path} is not the official V1.37 image this project was made for")
        return cls(data)

    def word(self, offset):
        return struct.unpack_from("<I", self.data, offset)[0]

    def _read_pictures(self):
        base = self.picture_offset
        if self.data[base:base + 16] != PICTURE_MAGIC:
            raise ValueError("picture table not found")
        pictures = []
        for index in range(self.word(base + 16)):
            width, height, _, size, offset = struct.unpack_from("<HHIII", self.data,
                                                                base + 32 + 16 * index)
            if base + offset + size > len(self.data) - 4:
                raise ValueError(f"picture {index} ends outside the file")
            pictures.append(Picture(index, width, height, size, base + offset))
        return pictures

    def pixels(self, index):
        """The picture as RGB565 values (big-endian in the file), or None if it isn't stored that way."""
        picture = self.pictures[index]
        if picture.size != picture.width * picture.height * 2:
            return None
        raw = np.frombuffer(self.data, ">u2", picture.width * picture.height, picture.offset)
        return raw.reshape(picture.height, picture.width).astype(np.uint16)

    def set_pixels(self, index, pixels):
        picture = self.pictures[index]
        if pixels.shape != (picture.height, picture.width):
            raise ValueError(f"picture {index} must stay {picture.width}x{picture.height}")
        self.data[picture.offset:picture.offset + picture.size] = pixels.astype(">u2").tobytes()

    def free_space(self):
        """Where the unused end of the file begins and ends. The updater writes it to flash too."""
        return self.copy_offset + HEADER, len(self.data) - 4

    def append(self, data):
        """Store data in the unused end of the file, on a sector boundary, and return its offset."""
        start, end = self.free_space()
        start = max(start, self.used_until)
        if start + len(data) > end or any(self.data[start:start + len(data)]):
            raise ValueError("the unused end of the file is too small")
        self.data[start:start + len(data)] = data
        self.used_until = (start + len(data) + 511) // 512 * 512
        return start

    def replace_placeholder(self, index, pixels):
        """Give one of the 1x1 placeholder pictures a real picture."""
        if (self.pictures[index].width, self.pictures[index].height) != (1, 1):
            raise ValueError(f"picture {index} is in use")
        height, width = pixels.shape
        offset = self.append(pixels.astype(">u2").tobytes())
        entry = self.picture_offset + 32 + 16 * index
        struct.pack_into("<HH", self.data, entry, width, height)
        struct.pack_into("<II", self.data, entry + 8, width * height * 2,
                         offset - self.picture_offset)
        self.pictures[index] = Picture(index, width, height, width * height * 2, offset)

    def module(self, number):
        """A code module's place in the file, its address in memory and its length."""
        base = self.word(0x200)
        load, address, length = struct.unpack_from("<III", self.data, 0x208 + 32 * number)
        return load - base + 0x200, address, length

    def module_data(self, number, where):
        """The place in the file of an address in a module's data."""
        load, address, length = struct.unpack_from("<III", self.data, 0x208 + 32 * number + 12)
        if not address <= where < address + length:
            raise ValueError(f"{where:#x} is not in the data of module {number}")
        return load - self.word(0x200) + 0x200 + where - address

    def move_module(self, number, code):
        """Store a longer version of a module at the end of the file. Its address stays the same."""
        offset = self.append(code)
        entry = 0x208 + 32 * number
        struct.pack_into("<I", self.data, entry, offset - 0x200 + self.word(0x200))
        struct.pack_into("<I", self.data, entry + 8, len(code))

    def is_valid(self):
        copy = self.data[self.copy_offset:self.copy_offset + HEADER]
        return copy == self.data[:HEADER] and crc32(self.data[:-4]) == self.word(len(self.data) - 4)

    def finish(self):
        """Refresh the header copy and the checksum, and return the finished file."""
        self.data[self.copy_offset:self.copy_offset + HEADER] = self.data[:HEADER]
        struct.pack_into("<I", self.data, len(self.data) - 4, crc32(self.data[:-4]))
        return bytes(self.data)


def to_rgb(pixels):
    red, green, blue = pixels >> 11 & 31, pixels >> 5 & 63, pixels & 31
    return np.stack([red * 255 // 31, green * 255 // 63, blue * 255 // 31], -1).astype(np.uint8)


def to_565(rgb):
    rgb = rgb.astype(np.uint16)
    return (rgb[..., 0] >> 3) << 11 | (rgb[..., 1] >> 2) << 5 | rgb[..., 2] >> 3
