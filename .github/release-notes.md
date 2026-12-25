> **Warning:** Starting the board with the SDFLASH card erases the eMMC user area without a prompt. Back up your data first.

> **Signing key:** These images use the public TI `custMpk` development key. Use them for evaluation and development. Set your own keys before shipping a product.

> **Validation:** GitHub Actions built and checked these files. Without a board test section below, they have not run on a board yet.

| File | Use |
| --- | --- |
| `Core67-SDFLASH-*.img.xz` | Write to an SD card to install the eMMC |
| `Core67-BURN-*.img.xz` | eMMC user area image. Decompress before use. |
| `Core67-@VERSION@.raucb` | Update for the J722S A/B system. Use SDFLASH to migrate from U-Boot 2026.01. |
| `Core67-@VERSION@-packages.tsv` | Debian packages and source versions |
| `Core67-@VERSION@-notices.txt` | BSP source revision and component license notices |
| `release.json`, `SHA256SUMS` | Release metadata and checksums |

[Flashing](https://github.com/inhandnet/Core67/blob/@VERSION@/README.md#5-building-and-flashing-firmware) · [First login](https://github.com/inhandnet/Core67/blob/@VERSION@/README.md#7-first-boot-and-login) · [Debian source packages](https://snapshot.debian.org/)

<details>
<summary>中文说明</summary>

**警告：** 插着 SDFLASH 卡上电会直接清除 eMMC 用户区，没有二次确认，请先备份数据。

板上使用 U-Boot 2026.01 时，请备份后用 SDFLASH 重装。仅使用升级包会保留旧启动器。

**签名密钥：** 镜像使用 TI 公开的 `custMpk` 开发密钥签名，用于评估和开发。产品出货前请换成自己的密钥。

**验证：** 文件由 GitHub Actions 构建并自动检查。下方没有板测结果时，表示还没有上板运行过。

[烧录步骤](https://github.com/inhandnet/Core67/blob/@VERSION@/README_ZH.md#5-构建与烧录固件) · [首次登录](https://github.com/inhandnet/Core67/blob/@VERSION@/README_ZH.md#7-首次启动与登录)

</details>
