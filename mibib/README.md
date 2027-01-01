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

## IPQ5018 小米三机型大分区 MIBIB（128 MiB NAND）

| 文件 | 对应 U-Boot 目标 | 分区数 | rootfs 范围 |
| --- | --- | --- | --- |
| `mibib-xiaomi_ax3000t-v2-bigpart.bin` | `xiaomi_ax3000t-v2-bigpart` | 19 | `0x0A80000..0x8000000`（117.5 MiB） |
| `mibib-xiaomi_ax6000-merged.bin` | `xiaomi_ax6000-merged` | 19 | `0x0A80000..0x8000000`（117.5 MiB） |
| `mibib-redmi_ax5400-merged.bin` | `redmi_ax5400-merged` | 19 | `0x0A80000..0x8000000`（117.5 MiB） |

- 三款机型（AX3000T v2 / RD03v2、AX6000 / RA72、Redmi AX5400 / RA74）均为 IPQ5018 + 128 MiB SPI-NAND，
  前 18 个引导/保留分区完全一致（合计 `0x0A80000`），第 19 项为合并后的单一 `rootfs`（`0x3AC` 个 128 KiB 块）。
- 分区表依据上述机型真机 `/proc/mtd`（原厂 + OpenWrt 大分区）实测数据构造，二进制格式与 BE6500 Pro MIBIB v4
  完全一致（双副本、主/分区/属性/CRC 头、MSB-first CRC32 `0x04C11DB7`），可用 `gen_ipq5018_bigpart.py` 复现，
  双副本 CRC：`239d7312` / `8e6b138f`。
- 专属构建工作流 `Build IPQ5018 Xiaomi Big-Partition U-Boot` 会在编译后一并复制对应 MIBIB，
  并用 `scripts/verify_release_assets.py` 校验大小与 CRC32，再按 SHA256 一致性发布 Release。

## Xiaomi BE3600 2.5G (RD15, IPQ5332/AP-MI04.1-C2, 128MiB SPI-NAND)

真机 `0:MIBIB` 位于 `0x00200000`（1 MiB），擦除块 128 KiB，格式同上（24 分区）。

| 文件 | 对应分区布局 | 分区数 | rootfs 范围 |
| --- | --- | --- | --- |
| `mibib-xiaomi_be3600-2p5g-stock.bin` | 原厂默认双槽（rootfs / rootfs_1） | 24 | `0x01040000..0x03a40000`（42 MiB） + `0x03a40000..0x06440000`（42 MiB） |
| `mibib-xiaomi_be3600-2p5g-merged.bin` | 合并大分区 | 20 | `0x01040000..0x08000000`（111.75 MiB） |

真机 stock 双副本 CRC：`43150c2a` / `eee36cb7`；merged 双副本 CRC：`86342979` / `2bc249e4`。

## Xiaomi BE3600 Pro (RN01, IPQ5332/AP-MI04.1-C2, 128MiB SPI-NAND)

真机 0:MIBIB 与 BE3600 2.5G (RD15) 字节完全一致（主副本 CRC `0x43150c2a`、备副本 `0xeee36cb7`）。

| 文件 | 说明 | 分区数 | rootfs 范围 |
| --- | --- | --- | --- |
| `mibib-xiaomi_be3600-pro-rn01-stock.bin` | 原厂默认双槽 | 24 | `0x01040000..0x03a40000`（42 MiB） + `0x03a40000..0x06440000`（42 MiB） |
| `mibib-xiaomi_be3600-pro-rn01-merged.bin` | 合并大分区 | 20 | `0x01040000..0x08000000`（111.75 MiB） |

### Xiaomi BE3600 标准版 (RD16)
- `mibib-xiaomi_be3600-rd16-stock.bin`：真机 `0:MIBIB` 原厂备份（24 项，双副本 CRC32 校验通过）。
- `mibib-xiaomi_be3600-rd16-merged.bin`：合并大分区（20 项，rootfs 0x01040000..0x08000000；属性表容量按 1KiB/页 = 128 LEB/块修正）。
