#!/usr/bin/env python3
"""Generate Qualcomm MIBIB v4 big-partition tables for IPQ5018 128MiB NAND boards.

Layout verified against the on-device /proc/mtd dumps of Xiaomi AX6000 (RA72),
Redmi AX5400 (RA74) and Xiaomi AX3000T v2 (RD03v2), and against the format of
the exported Xiaomi BE6500 Pro MIBIB binaries in mibib/.

Binary format (1048576 bytes, two 128KiB copies at 0x00000 and 0x20000):
  0x00000: ac9f56fe7a127fcd, version=4, copy_index (0/1), 0xFF padded
  0x00800: aa73ee55dbbd5ee3, version=4, count, 28-byte entries (128KiB blocks)
  0x01000: 9a1b7daabc487d1f, version=4, count, 28-byte entries (2KiB units)
  0x01800: a1be419dead2def1, 01 00 00 00, CRC32 (MSB-first 0x04C11DB7, init=0)
"""

import struct

MAGIC_HDR = bytes.fromhex("ac9f56fe7a127fcd")
MAGIC_PART = bytes.fromhex("aa73ee55dbbd5ee3")
MAGIC_ATTR = bytes.fromhex("9a1b7daabc487d1f")
MAGIC_CRC = bytes.fromhex("a1be419dead2def1")

# 128KiB erase blocks; 0x54 + 0x3ac = 0x400 blocks = 128MiB
# First 18 entries match all three boards; rootfs covers the whole UBI area.
PARTITIONS = [
    ("0:SBL1",        0x00, 0x04),
    ("0:MIBIB",       0x04, 0x04),
    ("0:BOOTCONFIG",  0x08, 0x02),
    ("0:BOOTCONFIG1", 0x0a, 0x02),
    ("0:QSEE",        0x0c, 0x08),
    ("0:QSEE_1",      0x14, 0x08),
    ("0:DEVCFG",      0x1c, 0x02),
    ("0:DEVCFG_1",    0x1e, 0x02),
    ("0:CDT",         0x20, 0x02),
    ("0:CDT_1",       0x22, 0x02),
    ("0:APPSBLENV",   0x24, 0x04),
    ("0:APPSBL",      0x28, 0x0a),
    ("0:APPSBL_1",    0x32, 0x0a),
    ("0:ART",         0x3c, 0x08),
    ("0:TRAINING",    0x44, 0x04),
    ("bdata",         0x48, 0x04),
    ("crash",         0x4c, 0x04),
    ("crash_syslog",  0x50, 0x04),
    ("rootfs",        0x54, 0x3ac),
]


def crc32_msb(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
    return crc


def build_copy(copy_index: int) -> bytes:
    buf = bytearray(b"\xff" * 0x20000)

    buf[0x000:0x008] = MAGIC_HDR
    struct.pack_into("<II", buf, 0x008, 4, copy_index)

    # 0x800 partition table (128KiB blocks)
    buf[0x800:0x808] = MAGIC_PART
    struct.pack_into("<II", buf, 0x808, 4, len(PARTITIONS))
    for i, (name, start, size) in enumerate(PARTITIONS):
        off = 0x810 + i * 28
        buf[off:off + 16] = name.encode("ascii").ljust(16, b"\x00")
        struct.pack_into("<III", buf, off + 16, start, size, 0xffff)

    # 0x1000 capacity/attribute table (2KiB units)
    buf[0x1000:0x1008] = MAGIC_ATTR
    struct.pack_into("<II", buf, 0x1008, 4, len(PARTITIONS))
    for i, (name, _start, size) in enumerate(PARTITIONS):
        off = 0x1010 + i * 28
        buf[off:off + 16] = name.encode("ascii").ljust(16, b"\x00")
        pages = size * 64  # 128KiB / 2KiB = 64
        struct.pack_into("<III", buf, off + 16, pages, 0 if name == "rootfs" else pages, 0xff00ffff)

    # 0x1800 CRC header
    buf[0x1800:0x1808] = MAGIC_CRC
    struct.pack_into("<I", buf, 0x1808, 1)
    struct.pack_into("<I", buf, 0x180c, crc32_msb(bytes(buf[0x0000:0x1800])))
    return bytes(buf)


def build_mibib() -> bytes:
    out = bytearray(b"\xff" * 1048576)
    out[0x00000:0x20000] = build_copy(0)
    out[0x20000:0x40000] = build_copy(1)
    return bytes(out)


if __name__ == "__main__":
    data = build_mibib()
    assert len(data) == 1048576
    for off in (0x00000, 0x20000):
        assert data[off:off + 8] == MAGIC_HDR
        assert data[off + 0x800:off + 0x808] == MAGIC_PART
        assert struct.unpack_from("<I", data, off + 0x180c)[0] == crc32_msb(data[off:off + 0x1800])
    print("size=%d crc0=%08x crc1=%08x" % (
        len(data),
        struct.unpack_from("<I", data, 0x180c)[0],
        struct.unpack_from("<I", data, 0x2180c)[0],
    ))
