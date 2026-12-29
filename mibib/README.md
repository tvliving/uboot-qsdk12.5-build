# Xiaomi BE6500 Pro MIBIB 分区表

真机（IPQ5332 / AP-MI01.2，512 MiB SPI-NAND，擦除块 128 KiB）分区表二进制，
可直接通过 9008 或 U-Boot `mibib` 命令刷入 `0:MIBIB`（0x00300000，1 MiB）。

| 文件 | 对应分区布局 | 分区数 | rootfs 范围 |
| --- | --- | --- | --- |
| `mibib-xiaomi_be6500-pro-stock.bin` | 原厂默认双槽（rootfs / rootfs_1） | 29 | `0x01540000..0x04240000`（45 MiB） + `0x04240000..0x06f40000`（45 MiB） |
| `mibib-xiaomi_be6500-pro-merged.bin` | 合并大分区 | 20 | `0x01540000..0x20000000`（490.75 MiB） |

## 格式

- 两份 128 KiB 副本（偏移 `0x00000` 主、`0x20000` 备），总长 1048576 字节，其余为 `0xFF`。
- `0x00000`：`ac9f56fe7a127fcd` 主 magic，version=4，copy_index=0/1。
- `0x00800`：`aa73ee55dbbd5ee3` 分区表 magic，version=4，count，随后每条 28 字节：
  `char name[16] + uint32 start_block + uint32 size_block + uint32 flags`，
  块大小为 `0x20000`（128 KiB），零填充至 0x390 字节表区结束。
- `0x01000`：`9a1b7daabc487d1f` 容量/属性表（同样 28 字节/条，2 KiB 页为单位）。
- `0x01800`：`a1be419dead2def1` + `01 00 00 00` + CRC32，覆盖 `0x00000..0x01800`。
  CRC32 为 MSB-first 非反射多项式 `0x04C11DB7`，init=0，xorout=0。

真机 stock 双副本 CRC：`fff4908e` / `5202f013`；merged 双副本 CRC：`f3a90617` / `5e5f668a`。

## 合并分区表（20 项）

前 19 项与原厂完全一致（`0:SBL1` ~ `0:LICENSE`），第 20 项为单一 `rootfs`：
`start=0x01540000`（block 170），`size=0x1EAC0000`（3926 blocks = 490.75 MiB）。
原 `rootfs_1 / bdata / crash / crash_syslog / overlay / central / docker / app_data / other`
已全部并入该大分区。

需搭配 U-Boot `xiaomi_be6500-pro-merged` 与 OpenWrt `IPQ53XX-BE6500-PRO-MERGED` 使用。
