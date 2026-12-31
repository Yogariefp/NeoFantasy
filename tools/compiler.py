"""Compile the C code in firmware/ for the player's processor."""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

FIRMWARE = Path(__file__).resolve().parents[1] / "firmware"


def compile_c(name, entry, art_header):
    """Compile firmware/NAME.c. Return its parts as {address: code} and the address of the entry."""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "art.h").write_text(art_header)
        output = folder / f"{name}.elf"
        subprocess.run(
            [sys.executable, "-m", "ziglang", "cc", "-target", "thumb-freestanding-eabi",
             "-mcpu=cortex_m3", "-Os", "-std=c11", "-Wall", "-Wextra", "-Werror", "-ffreestanding",
             "-fno-sanitize=all", "-fno-stack-protector", "-fno-unwind-tables", "-nostdlib",
             "-ffunction-sections", "-I", str(folder), "-I", str(FIRMWARE),
             f"-Wl,-T,{FIRMWARE / f'{name}.ld'}", f"-Wl,-e,{entry}", "-o", str(output),
             str(FIRMWARE / f"{name}.c")], cwd=FIRMWARE, check=True)
        elf = output.read_bytes()
    start, headers = struct.unpack_from("<II", elf, 24)
    size, count = struct.unpack_from("<HH", elf, 42)
    parts = {}
    for number in range(count):
        kind, offset, address, _, stored, length = struct.unpack_from("<6I", elf,
                                                                      headers + size * number)
        if kind != 1 or not length:
            continue
        if stored != length:
            raise ValueError(f"{name}.c must be stored in full")
        parts[address] = elf[offset:offset + stored]
    return parts, start & ~1


def jump(source, target, call=False):
    """A Thumb-2 B.W instruction, or BL for a call."""
    distance = target - source - 4
    sign = distance >> 31 & 1
    j1, j2 = (1 ^ (distance >> bit & 1) ^ sign for bit in (23, 22))
    return struct.pack("<HH", 0xF000 | sign << 10 | distance >> 12 & 0x3FF,
                       (0xD000 if call else 0x9000) | j1 << 13 | j2 << 11 | distance >> 1 & 0x7FF)
