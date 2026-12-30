#!/usr/bin/env python3
"""Verify U-Boot/MIBIB build artifacts before publishing a GitHub Release.

Rejects placeholder text files like 'uboot_release_assets\\<name>' (a few dozen
bytes) that were accidentally published in an earlier release, and validates
MIBIB v4 dual-copy headers and CRC32 checksums.
"""

import glob
import hashlib
import os
import struct
import sys

MAGIC_HDR = bytes.fromhex("ac9f56fe7a127fcd")
MAGIC_PART = bytes.fromhex("aa73ee55dbbd5ee3")
MAGIC_ATTR = bytes.fromhex("9a1b7daabc487d1f")
MAGIC_CRC = bytes.fromhex("a1be419dead2def1")


def crc32_msb(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
    return crc


def fail(msg: str) -> None:
    print("::error::" + msg, file=sys.stderr)
    sys.exit(1)


def check_uboot(path: str):
    size = os.path.getsize(path)
    if size < 4096 or size > 1048576:
        fail(f"{os.path.basename(path)} U-Boot 大小异常: {size} bytes (应为 4KiB..1MiB，典型 640KiB)")
    with open(path, "rb") as f:
        head = f.read(64)
    if not head:
        fail(f"{os.path.basename(path)} 为空文件")
    if b"uboot_release_assets" in head or all(32 <= c < 127 for c in head):
        fail(f"{os.path.basename(path)} 是占位文本文件，不是真实 U-Boot 二进制")
    print(f"OK uboot {os.path.basename(path)}: {size} bytes")


def check_mibib(path: str):
    size = os.path.getsize(path)
    if size != 1048576:
        fail(f"{os.path.basename(path)} MIBIB 必须为 1048576 bytes，实际 {size}")
    with open(path, "rb") as f:
        data = f.read()
    for off in (0x00000, 0x20000):
        if data[off:off + 8] != MAGIC_HDR:
            fail(f"{os.path.basename(path)} MIBIB 副本 @{hex(off)} 主 magic 错误")
        if data[off + 0x800:off + 0x808] != MAGIC_PART:
            fail(f"{os.path.basename(path)} MIBIB 副本 @{hex(off)} 分区表 magic 错误")
        if data[off + 0x1000:off + 0x1008] != MAGIC_ATTR:
            fail(f"{os.path.basename(path)} MIBIB 副本 @{hex(off)} 属性表 magic 错误")
        if data[off + 0x1800:off + 0x1808] != MAGIC_CRC:
            fail(f"{os.path.basename(path)} MIBIB 副本 @{hex(off)} CRC 头错误")
        expected = struct.unpack_from("<I", data, off + 0x180c)[0]
        actual = crc32_msb(data[off:off + 0x1800])
        if expected != actual:
            fail(f"{os.path.basename(path)} MIBIB 副本 @{hex(off)} CRC32 不匹配: {expected:08x} != {actual:08x}")
    print(f"OK mibib {os.path.basename(path)}: {size} bytes, crc=0x{struct.unpack_from('<I', data, 0x180c)[0]:08x}")


def main():
    if len(sys.argv) != 2:
        fail("用法: verify_release_assets.py <输出目录>")
    out_dir = sys.argv[1]
    uboots = sorted(glob.glob(os.path.join(out_dir, "uboot-*.bin")))
    mibibs = sorted(glob.glob(os.path.join(out_dir, "mibib-*.bin")))
    if not uboots:
        fail(f"{out_dir} 未找到任何 uboot-*.bin 产物")
    for p in uboots:
        check_uboot(p)
    for p in mibibs:
        check_mibib(p)

    # 生成 sha256 清单随 Release 发布，便于校验远端与本地构建一致
    manifest = os.path.join(out_dir, "sha256-verified.txt")
    with open(manifest, "w", encoding="utf-8") as f:
        for p in uboots + mibibs:
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            f.write(f"{h}  {os.path.basename(p)}\n")
    print(f"OK 已生成 {os.path.basename(manifest)} ({len(uboots)} uboot, {len(mibibs)} mibib)")


if __name__ == "__main__":
    main()
