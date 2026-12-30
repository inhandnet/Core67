# Core67 SDK

映翰通 Core67 核心板（SOM）和 Core67-EVM 开发底板的板级支持包，采用 TI AM6734 处理器。

[English](README.md) · [下载与变更记录](https://github.com/inhandnet/Core67/releases) · [参与开发](CONTRIBUTING.md) · [发布流程](RELEASING.md) · [安全问题反馈](SECURITY.md)

> **警告：** 插着验签通过的 SDFLASH 卡上电，会直接清除 eMMC 用户区，没有二次确认。操作前请先阅读[第 5 节](#5-构建与烧录固件)。

---

## 目录

- [1. 概述](#1-概述)
  - [1.1 组件](#11-组件)
  - [1.2 目录结构](#12-目录结构)
  - [1.3 版本号](#13-版本号)
- [2. 环境搭建](#2-环境搭建)
  - [2.1 主机系统要求](#21-主机系统要求)
  - [2.2 克隆仓库](#22-克隆仓库)
  - [2.3 安装主机依赖](#23-安装主机依赖)
  - [2.4 工具链](#24-工具链)
  - [2.5 基础根文件系统](#25-基础根文件系统)
- [3. U-Boot 与启动固件](#3-u-boot-与启动固件)
  - [3.1 相关文件](#31-相关文件)
  - [3.2 编译启动固件](#32-编译启动固件)
  - [3.3 编译产物](#33-编译产物)
- [4. Linux 内核](#4-linux-内核)
  - [4.1 相关文件](#41-相关文件)
  - [4.2 编译内核与模块](#42-编译内核与模块)
  - [4.3 检查设备树修改](#43-检查设备树修改)
  - [4.4 校验组件](#44-校验组件)
  - [4.5 不同改动的构建要求](#45-不同改动的构建要求)
- [5. 构建与烧录固件](#5-构建与烧录固件)
  - [5.1 构建固件](#51-构建固件)
  - [5.2 构建产物](#52-构建产物)
  - [5.3 制作 SDFLASH 卡](#53-制作-sdflash-卡)
  - [5.4 已安装 A/B 启动器时烧录](#54-已安装-ab-启动器时烧录)
  - [5.5 烧录空板或替换其他固件](#55-烧录空板或替换其他固件)
  - [5.6 从旧启动器迁移](#56-从旧启动器迁移)
- [6. 分区布局](#6-分区布局)
- [7. 首次启动与登录](#7-首次启动与登录)
  - [7.1 首次登录](#71-首次登录)
  - [7.2 网络与状态命令](#72-网络与状态命令)
  - [7.3 启动日志说明](#73-启动日志说明)
- [8. 系统升级](#8-系统升级)
  - [8.1 恢复出厂](#81-恢复出厂)
- [9. 安全配置](#9-安全配置)
  - [9.1 安全策略](#91-安全策略)
  - [9.2 签名密钥](#92-签名密钥)
  - [9.3 更换存量设备的密钥](#93-更换存量设备的密钥)
  - [9.4 工厂锁定](#94-工厂锁定)
  - [9.5 使用 OP-TEE 存储设备私钥和证书](#95-使用-op-tee-存储设备私钥和证书)
- [10. 硬件参考](#10-硬件参考)
  - [10.1 在实时核上运行固件](#101-在实时核上运行固件)
- [11. 独立 SD 开发镜像](#11-独立-sd-开发镜像)
  - [11.1 编译组件](#111-编译组件)
- [12. 本地检查与发布](#12-本地检查与发布)
- [13. 常见问题](#13-常见问题)

---

## 1. 概述

Core67-EVK 套件由 Core67 核心板和 Core67-EVM 开发底板组成。本 SDK 面向 AM6734（四个 Arm Cortex-A53 核和三个 Cortex-R5F 核）、1 GiB LPDDR4 和 8 GB eMMC。AM6734 有实时核，没有 AI 加速器、GPU 和视频编解码器。

Core67 V1.0.0 基于 [TI J722S Linux SDK 11.02.02.05](VENDOR_BASELINE.md)。各版镜像的校验值和板测结果见 [Releases](https://github.com/inhandnet/Core67/releases)。发布说明里没有板测结果的镜像，还没有上板运行过。

### 1.1 组件

- **启动固件**包括 TF-A 2.13、OP-TEE 4.7.0 和 U-Boot 2025.01，均从 TI SDK 源码构建。
- **Linux 内核**采用 TI Linux 6.12.57，启用 PREEMPT_RT，并加载 Core67 设备树。
- **根文件系统**：Debian 13（arm64），支持 Wi-Fi、蜂窝网络、CAN、GPIO 和 Docker
- **固件镜像**：SD 安装盘、eMMC 镜像和签名的 A/B 升级包
- **安全功能**：启动链签名、dm-verity、可配置的登录策略和审计日志

### 1.2 目录结构

```
Core67/
├── board-support/      # TF-A、OP-TEE、U-Boot、内核源码和 TI 固件
├── configs/            # 内核配置片段和 security.toml
├── filesystem/         # 基础软件包清单、系统文件、initramfs、SD 安装器
├── layout/             # A/B 分区布局
├── rootfs/             # 账号设置
├── scripts/            # 构建、镜像、签名和检查入口
├── tests/              # 主机端测试
├── .github/workflows/  # CI 和发布检查
└── .githooks/          # 提交信息检查
```

构建入口集中在 `scripts/`，本 SDK 没有顶层 Makefile。

> **说明：** 映翰通核心板产品使用相同的命令、升级方式、配置路径和构建入口。共用名称以 `som` 开头，只有型号、主机名和镜像文件名等产品信息不同。

### 1.3 版本号

| 项目 | 版本 | 查看位置 |
| --- | --- | --- |
| 固件 | `V1.0.1-dev1` | 文件名、`/etc/som-release` 或 `sudo somctl status` |
| U-Boot | `2025.01-core67-1.0.1` | 串口最先输出的几行 |
| Linux | `6.12.57-core67` | 启动后运行 `uname -r` |

本次编译的 `bl31.bin` 包含版本标记 `v2.13.0(release):11.02.02.05`。板测时请从串口启动日志核实 BL31 和 TI 固件的实际版本。

`VER` 设置固件版本。`LOADER_VERSION` 设置 U-Boot 版本后缀，默认为 `1.0.1`。本地测试构建可加 `-devN` 后缀，例如 `V1.0.1-dev1`。

---

## 2. 环境搭建

### 2.1 主机系统要求

| 项目 | 要求 |
| --- | --- |
| 操作系统 | Ubuntu 24.04 LTS（x86_64） |
| 文件系统 | 区分大小写，支持符号链接 |
| 路径 | 源码、工具和输出路径不能有空格 |
| 权限 | 使用普通用户构建。安装软件包和组装根文件系统时使用 sudo。 |

使用 Bash 和系统自带的 Python，并退出 Python 虚拟环境。

### 2.2 克隆仓库

生成变更记录需要完整的 Git 历史。

```bash
git clone https://github.com/inhandnet/Core67.git
cd Core67
git config --local core.hooksPath .githooks
git config --local commit.template .github/commit-template.txt
```

除非另有说明，以下命令均在仓库根目录运行。

### 2.3 安装主机依赖

请先审阅软件包脚本再运行。第二个脚本编译制作升级包所需的 RAUC 1.13 主机工具：

```bash
cat scripts/ci-prepare-host.sh
bash scripts/ci-prepare-host.sh
export RAUC=$(bash scripts/setup-rauc.sh "$PWD/out/rauc")
```

在新终端中复用 RAUC 时，运行 `export RAUC="$PWD/out/rauc/bin/rauc"`。

### 2.4 工具链

安装脚本会下载 Arm GNU Toolchain 13.3.Rel1 的两个版本：AArch64 版，以及第一级启动程序所用的 Cortex-R5F 版。两者都校验 SHA-256。TI SDK 用的也是 GCC 13，但不需要安装 SDK：

```bash
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
gcc=$(bash scripts/setup-toolchain.sh "$PWD/out/compiler")
export CROSS_COMPILE="${gcc%gcc}"
"${CROSS_COMPILE}gcc" -dumpmachine
"${CROSS_COMPILE}gcc" -dumpfullversion
```

预期输出 `aarch64-none-linux-gnu` 和 13.3.x 版本。构建时会自动找到装在旁边的 Cortex-R5F 编译器，只有把它放到别处时才需要设置 `CROSS_COMPILE_R5`。在新终端中复用已安装的编译器：

```bash
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
export CROSS_COMPILE="$PWD/out/compiler/arm-gnu-toolchain-13.3.rel1-x86_64-aarch64-none-linux-gnu/bin/aarch64-none-linux-gnu-"
```

> **说明：** 离线安装时，把两个 Arm 原始压缩包的路径写在 `setup-toolchain.sh` 的目录参数后面。离线编译启动固件时，将 `SOM_FIXTURE_CACHE` 设为存放公开输入文件的目录，文件列表见 [prepare-dev-inputs.sh](scripts/prepare-dev-inputs.sh)。两者都会按固定摘要校验。

### 2.5 基础根文件系统

Debian 13 arm64 基础压缩包 `filesystem/debian/debian13-arm64-base.tar.zst` 使用 Git LFS 存储。克隆后下载：

```bash
git lfs install --skip-repo
git lfs pull
```

需要更换软件包时，修改[软件包清单](filesystem/debian/packages.list)，再到能联网、装有 `mmdebstrap` 和 AArch64 QEMU binfmt 的隔离主机上运行[构建脚本](filesystem/debian/build.sh)，然后将 `BASE` 设为新压缩包的路径：

```bash
sudo bash filesystem/debian/build.sh "$HOME/som-inputs/new-base.tar.zst"
```

Debian 软件包会更新，新压缩包的摘要也会变化。更新 `base.sha256` 前，请检查其中的账号、权限、固件和许可证。不要只为通过校验而修改摘要。

---

## 3. U-Boot 与启动固件

[第 5.1 节](#51-构建固件)的完整构建已包含这些步骤。本节用于单独检查启动固件的改动。

### 3.1 相关文件

| 文件 | 说明 |
| --- | --- |
| `board-support/ti-u-boot-2025.01+git/configs/j722s_evm_{a53,r5}_defconfig` | 两级启动程序的 U-Boot 基础配置 |
| `board-support/ti-u-boot-2025.01+git/board/ti/j722s/` | Core67 启动流程、模块身份和环境变量 |
| `board-support/ti-u-boot-2025.01+git/arch/arm/dts/k3-j722s-evm-u-boot.dtsi` | U-Boot 设备树补充 |
| `board-support/ti-u-boot-2025.01+git/arch/arm/dts/k3-j722s-ddr-core67-lp4-1gb-3733.dtsi` | LPDDR4 参数，由第一级启动程序使用 |
| `board-support/trusted-firmware-a-2.13+git/` | TF-A 源码 |
| `board-support/optee-os-4.7.0+git/` | OP-TEE 源码 |
| `board-support/prebuilt-images/` | 三件固定摘要的 TI 固件 |

为便于和上游对比，保留了 TI EVM 文件名。产物不适用于 TI 原厂评估板。

> **说明：** 第一级启动程序在 Linux 启动前初始化内存，其 LPDDR4 寄存器表只适用于 1 GiB 核心板。更换内存规格时，只改 Linux 内存节点无法完成适配。

### 3.2 编译启动固件

按第 2.4 节设置工具链，并选择新的输出目录：

```bash
export OUT="$PWD/out/steps-1"
export JOBS=4
mkdir -p "$OUT"
bash scripts/prepare-dev-inputs.sh "$OUT/fixtures"
bash scripts/build-atf.sh
bash scripts/build-optee.sh
u="$PWD/board-support/ti-u-boot-2025.01+git"
bash scripts/build-uboot.sh "$u" "$OUT/uboot" AM6734
/usr/bin/python3 -I scripts/check-uboot.py "$OUT/uboot" AM6734
bash scripts/build-boot.sh
```

以上命令生成不带 A/B 启动流程的启动器，用来检查组件。A/B 启动器使用 [build-ab-uboot.sh](scripts/build-ab-uboot.sh)，由完整固件构建流程打包。

### 3.3 编译产物

| `$OUT/boot` 下的文件 | 说明 |
| --- | --- |
| `tiboot3.bin` | Cortex-R5F SPL、TI system firmware、板级配置和证书 |
| `tispl.bin` | BL31、BL32、TI device manager、SPL 及其设备树，每个部件都带证书 |
| `u-boot.img` | U-Boot、U-Boot 设备树和 FIT 摘要 |

---

## 4. Linux 内核

### 4.1 相关文件

设备树位于 `board-support/ti-linux-kernel-6.12.57+git-ti/arch/arm64/boot/dts/ti/`：

| 文件 | 说明 |
| --- | --- |
| `k3-j722s-core67.dtsi` | 两份设备树共用的核心板硬件 |
| `k3-j722s-evm.dts` | 完整的 Core67-EVM 设备树 |
| `k3-j722s-core67.dts` | SD 安装器使用的核心板设备树 |

Core67 使用 SDK 自带的 `ti_rt.config` 启用实时抢占。应用延迟需在目标板和实际负载下测量。构建时依次应用 `defconfig`、`ti_arm64_prune.config`、`ti_rt.config`、[hardware.config](configs/hardware.config) 和 [runtime.config](configs/runtime.config)。需要长期保留的配置改动应写入最后两个文件之一。

### 4.2 编译内核与模块

在第 3.2 节使用的终端中继续执行：

```bash
bash scripts/build-linux.sh
dtb="$OUT/linux/arch/arm64/boot/dts/ti/k3-j722s-evm.dtb"
/usr/bin/python3 -I scripts/check-linux.py "$dtb" AM6734
cat "$OUT/linux/include/config/kernel.release"
grep -Fx CONFIG_PREEMPT_RT=y "$OUT/linux/.config"
```

| `$OUT/linux` 下的文件 | 说明 |
| --- | --- |
| `arch/arm64/boot/Image` | 内核镜像 |
| `arch/arm64/boot/dts/ti/k3-j722s-{evm,core67}.dtb` | Core67 设备树 |
| `modules.order`、`**/*.ko` | 模块清单和内核模块 |

### 4.3 检查设备树修改

以下命令只在单独目录中编译设备树，结果不能用于组装镜像。

```bash
(
  set -e
  export OUT="$PWD/out/dtb-only"
  bash scripts/build-linux.sh dtb
  /usr/bin/python3 -I scripts/check-linux.py \
    "$OUT/linux/arch/arm64/boot/dts/ti/k3-j722s-evm.dtb" AM6734
)
```

### 4.4 校验组件

```bash
bash scripts/check-components.sh "$OUT"
(cd "$OUT" && sha256sum --check --quiet components.sha256)
```

带 `--quiet` 的命令成功时没有输出，请确认退出码为 0。

### 4.5 不同改动的构建要求

| 改动类型 | 生成新固件所需步骤 |
| --- | --- |
| 设备树、内核源码或配置 | 换新 `OUT` 完整构建 |
| DDR、TF-A、OP-TEE 或 U-Boot | 换新 `OUT` 完整构建 |
| 启动器版本、TA 公钥、工厂锁定或分区布局 | 换新 `OUT` 完整构建 |
| 系统文件、服务或 `security.toml` 策略 | 沿用 `OUT`，换新 `BUILD_DIR` 后执行 `build-ab.sh images` |

---

## 5. 构建与烧录固件

### 5.1 构建固件

SDK 默认使用 TI 公开的 `custMpk` 开发密钥签名。未设置 `KEYS` 时，启动链、FIT 镜像和 RAUC 都使用该密钥。内置 PKCS#11 可信应用随 BL32 一起验证，已关闭从 Linux 加载额外可信应用的入口。开发密钥目录为 `${XDG_CACHE_HOME:-$HOME/.cache}/core67/ti-dev`。

> **安全说明：** TI 开发私钥是公开的，无法证明固件由谁构建。默认镜像用于评估和开发。产品出货前，请按[第 9.2 节](#92-签名密钥)换成自己的密钥。禁止将 TI 密钥用于生产或烧写 eFuse。

保留第 2.4 节设置的工具链环境变量。每次完整构建都使用新的 `OUT`。

```bash
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
export RAUC="$PWD/out/rauc/bin/rauc"
unset BASE KEYS BUILD_DIR FACTORY_RECORD POLICY SDFLASH_LEGACY_PREFIX LOADER_VERSION
export OUT="$HOME/som-build-01"
export VER=V1.0.1-dev1 JOBS=4
bash scripts/build-ab.sh
(cd "$OUT/build/package/images" && sha256sum -c SHA256SUMS)
```

只修改策略或根文件系统时，保留 `OUT`、`BASE`、`VER` 和已有的 `KEYS` 设置，换用新的 `BUILD_DIR` 重新生成镜像：

```bash
export BUILD_DIR="$HOME/som-images-02"
export POLICY="$PWD/configs/security.toml"
bash scripts/build-ab.sh images
(cd "$BUILD_DIR/package/images" && sha256sum -c SHA256SUMS)
```

### 5.2 构建产物

| 文件 | 用途 |
| --- | --- |
| `Core67-SDFLASH-*.img.xz` | SD 卡安装盘。校验板型、目标介质和载荷后写入 eMMC。 |
| `Core67-BURN-*.img` | eMMC 用户区初始镜像，SDFLASH 内含同一份镜像。 |
| `Core67-*.raucb` | 签名升级包，适用于已使用本 A/B 布局的系统 |
| `SHA256SUMS` | 用于发现传输错误的校验值 |

构建过程会校验分区表、U-Boot 环境、启动证书、FIT 签名、dm-verity 和 RAUC 内容。`PENDING-VALIDATION.txt` 表示该构建尚未经过板测。

### 5.3 制作 SDFLASH 卡

写卡会清除整张卡。对比插卡前后的 `lsblk` 输出，将 `/dev/sdX` 替换为整张卡的设备名，不要使用分区名：

```bash
lsblk -o NAME,SIZE,MODEL,TRAN,MOUNTPOINTS
sudo umount /dev/sdX?*
xz -dc Core67-SDFLASH-*.img.xz | sudo dd of=/dev/sdX bs=4M conv=fsync status=progress
sync
```

如果卡没有挂载，`umount` 会报错，可以继续。也可以用 Armbian Imager（**Use Custom Image**）或 balenaEtcher 直接写入 `.img.xz` 文件。

**可选：先改好设置。** 写完卡以后，在电脑上（Windows 也可以）打开 `SDFLASH` 盘，用文本编辑器修改 [sysconfig.txt](rootfs/sysconfig.txt)，可以设置用户名、密码、SSH 公钥、主机名和时区。不要改文件名，改完安全弹出。安装程序会把它带进新系统，第一次开机读取后删除。卡上的那份会保留，保存或转交安装卡之前，请删掉里面的密码。

### 5.4 已安装 A/B 启动器时烧录

> **警告：** 此操作会清除 eMMC 用户区，请先备份数据。SDFLASH 也能重装相同或更旧的版本，请妥善保管安装卡。

1. 连接 UART0，参数为 115200 8N1。断电插卡，再上电。
2. 确认串口出现以下内容：

   ```
   startup: boot medium eMMC (mmc0)
   startup: checking SD for flasher.itb
   startup: SDFLASH card; starting the flasher
   ```

3. 保持供电，直到出现 `done:` 和 `written to the eMMC`。
4. 拔出 SD 卡，板子会自动从 eMMC 重启。

无卡或插入普通数据卡不影响 eMMC 启动。安装器签名被拒绝时，U-Boot 会输出 `SDFLASH card not used` 并继续从 eMMC 启动。如果 ROM 从 SD 卡启动且安装器启动失败，U-Boot 会等待 30 秒后重启板子。

### 5.5 烧录空板或替换其他固件

eMMC 为空，或板上启动器不检查 SD 卡时，使用本方法。启动模式由核心板固定，没有跳线。芯片先从 eMMC 启动；eMMC 上没有启动器时，转到 SD 卡启动。

如果 eMMC 上的启动器在检查 SD 卡之前停止运行，插卡重启可能仍然没有串口输出。请断电，核对核心板硬件版本，联系技术支持确认该版本的强制 SD 启动方法。此时不要执行下面的擦除命令。

> **警告：** 先写好 SDFLASH 卡并校验，再执行第 1 步。eMMC 上没有启动器后，板子只能从这张卡启动。擦除现有启动器前，请确认安装卡与核心板匹配。

1. 如果板上已有其他固件，请先备份数据，再在正在运行的系统里擦除它的启动器。先用 `lsblk` 确认 `mmcblk0` 是 eMMC。执行下面的命令后，板子只能从 SD 卡启动：

   ```bash
   sudo dd if=/dev/zero of=/dev/mmcblk0 bs=1M count=16 conv=fsync
   ```

   eMMC 为空时跳过这一步。
2. 完全断电，插卡后上电。请核对 U-Boot 版本 `2025.01-core67-1.0.1` 和 SD 启动提示。

   ```
   Trying to boot from MMC2
   startup: boot medium SD card (mmc1)
   startup: SDFLASH card; starting the flasher
   ```

3. 等待出现 `done:` 和 `written to the eMMC`。
4. 拔出 SD 卡，板子会自动从 eMMC 重启。
5. 确认出现 `startup: boot medium eMMC (mmc0)` 和新固件版本。

安装器只使用核心板硬件，因此型号显示为 `InHand Core67 (core only)`。安装后的系统显示 `InHand Core67 on Core67-EVM`。

### 5.6 从旧启动器迁移

板上使用 U-Boot 2026.01 时，先备份数据，再按第 5.4 节用 SDFLASH 重装。签名密钥和启动器版本相同时，A/B 升级会跳过启动器。拔卡后，从 eMMC 启动日志核对 `U-Boot 2025.01-core67-1.0.1` 和 `6.12.57-core67`。

如果旧启动器报 `installer boot required`，请查看串口中的 `Kernel command line`。安装器默认只接受 `som.flasher=1`。迁移获批后，将 `SDFLASH_LEGACY_PREFIX` 设为旧参数中 `.flasher=1` 前的部分，重新构建，完成后取消该变量。

> **警告：** 插着此卡上电后，旧启动器可能立即擦除 eMMC。

---

## 6. 分区布局

eMMC 布局由 [layout.toml](layout/layout.toml) 定义：

| 分区 | 起始位置 | 大小 | 内容 |
| --- | ---: | ---: | --- |
| `loader` | 1 MiB | 15 MiB | `tiboot3.bin`、`tispl.bin`、`u-boot.img` |
| `boot_a` | 16 MiB | 32 MiB | A 槽签名 FIT |
| `rootfs_a` | 48 MiB | 384 MiB | A 槽只读 EROFS 和 dm-verity 数据 |
| `boot_b` | 432 MiB | 32 MiB | B 槽签名 FIT |
| `rootfs_b` | 464 MiB | 384 MiB | B 槽只读 EROFS 和 dm-verity 数据 |
| `audit` | 848 MiB | 32 MiB | 审计日志 |
| `persist` | 880 MiB | 32 MiB | 持久化系统数据 |
| `userdata` | 912 MiB | 剩余空间 | 可写系统层和用户数据 |

初始镜像的分区表只有 `loader`，U-Boot 会在首次启动时添加其他分区。A 槽初始为已确认系统，B 槽为空。

---

## 7. 首次启动与登录

### 7.1 首次登录

系统在第一次开机时自动完成设置，不需要串口，也不用重启。初始账号：

| 用户名 | 初始密码 |
| --- | --- |
| `debian` | `123456` |

1. 用 UART0（115200 8N1）或 SSH 登录。第二个网口的地址固定为 `192.168.4.100`，可以直连电脑。在这款核心板上，它是一个带五路网口的交换机：`ssh debian@192.168.4.100`。
2. 输入初始密码。系统会要求再输入一次当前密码，然后设置新密码。新密码至少 12 个字符，并包含小写字母、大写字母、数字、符号中的至少三类。
3. 用 SSH 改完密码后，连接会断开，请用新密码重新登录。

改密码之前，初始密码不能进入命令行，不能执行命令，也不能传输文件。在 `sysconfig.txt`（[第 5.3 节](#53-制作-sdflash-卡)）里设置了符合要求的密码时，直接使用该密码，没有这一步。不符合要求的密码，首次登录时也必须修改。

> **警告：** 初始密码是公开的，谁先登录，谁就能设置新密码。请在直连或可信的网络里完成首次登录，或者在安装前用 `sysconfig.txt` 设好自己的密码。

`sysconfig.txt` 有错误时，串口会提示，并使用默认设置。每块板会生成自己的 SSH 主机密钥，root 保持锁定。

### 7.2 网络与状态命令

| 接口 | 默认配置 |
| --- | --- |
| 第一网口 | IPv4 DHCP |
| 第二网口（交换机） | 静态地址 `192.168.4.100/24`，无默认路由 |
| 蜂窝模组 | 插入支持的模组和 SIM 卡后自动拨号。APN 按 SIM 卡运营商选择，优先使用以太网。 |

以下命令只读取系统状态：

```bash
sudo somctl status
sudo somctl security
sudo somctl audit
nmcli device status
mmcli -L
```

> **说明：** 蜂窝数据可能产生费用。如需关闭自动拨号，运行 `sudo nmcli connection modify cellular connection.autoconnect no`。如需手动设置 APN，运行 `sudo nmcli connection modify cellular gsm.auto-config no gsm.apn <apn>`。

Docker 在首次使用时启动。已有容器时，会在开机后自动启动。首个用户默认不加入 `docker` 组。该用户无需 sudo 即可查看日志，使用串口、GPIO、I2C 和 SPI 设备，也可直接运行 `ifconfig` 等诊断命令。修改网络设置可能仍需 sudo。

### 7.3 启动日志说明

从串口查看内核和服务的启动信息。遇到警告时，请在设备上核实原因。

| 消息 | 含义与处理 |
| --- | --- |
| `RTC lost power, using firmware build time until synchronized` | 掉电后时间失效。请等待联网校时。若校时并写回后仍反复失效，请检查 RTC 供电。 |
| `Use random MAC address` | 核对模块身份记录，用 `ip link` 查看各网口实际地址。 |
| `Direct firmware load for j722s-mcu-r5f0_0-fw failed`（或 `main`） | 若需要该实时核，请按第 10.1 节检查固件名称和路径。 |
| `of_irq_parse_pci: failed with rc=-22` | 检查 PCIe 设备和中断模式。使用 NVMe 前请通过 `lsblk` 确认硬盘已识别。 |

Core67-EVM 的 JSM8563T 兼容 PCF8563，接在 MCU_I2C0 的 `0x51`，对应 `/dev/rtc0`。片内 RTC 为 `/dev/rtc1`。板上没有备用电池，断电后无法保持时间。

启动时内核读取 `rtc0`。若掉电后时间无效，系统从固件构建时间开始计时。联网后 chrony 自动校时，内核在同步期间定期将时间写回 `rtc0`。对时间敏感的应用请先确认网络可用，用 `chronyc tracking` 确认同步，再用 `date -u` 和 `sudo hwclock --show --utc --rtc /dev/rtc0` 核对时间。

U-Boot 已关闭网络功能。它从 eMMC 的 boot0 或 boot1 读取序列号和网口地址，再传给 Linux。没有有效记录的板子仍会正常启动。

---

## 8. 系统升级

使用 [RAUC](https://rauc.io/) 安装目标版本的签名升级包，下面以 V1.0.1-dev1 为例。`rauc install` 将升级包写入非活动槽，单独重启后启用新版本。

```bash
sudo rauc install /path/to/Core67-V1.0.1-dev1.raucb
sudo reboot
```

重启后检查活动槽和状态：

```bash
sudo rauc status
```

> **说明：** `sudo somctl update <升级包>` 是可选的快捷命令，内部运行 `rauc install`，并把结果写入审计日志。`sudo somctl status` 会同时显示固件版本和 RAUC 状态。两种方式都由 RAUC 检查签名、产品和版本。

只有首次设置已完成、挂载正常且 dm-verity 健康，新槽才会被确认。连续三次启动未确认后，下一次启动会回到原来的槽。共享启动器和用户数据不会回退。

- 默认策略禁止安装比当前运行版本更旧的固件，SDFLASH 不受此限制。
- 旧的独立 SD 系统不能直接安装 `.raucb` 文件。
- 只有升级包中的 `LOADER_VERSION` 更高时，才会更新共享启动器。如需替换版本后缀相同的旧启动器，请先备份数据，再使用 SDFLASH 重装。

从 V1.0.0 升级到支持 OP-TEE 私钥的开发固件时，沿用原签名信任链。PKCS#11 可信应用内置在 BL32 中，需要用新 `OUT` 全量编译并提高启动器版本。升级后在设备上用 `tr -d '\0' < /proc/device-tree/chosen/u-boot,version` 核对运行中的启动器版本。

### 8.1 恢复出厂

仅适用于同时包含重置命令和配套 initramfs 的 eMMC A/B 固件。已发布的 V1.0.0 没有此功能。可在板上执行 `sudo somctl factory-reset --help` 查看用法，这条命令不会申请重置。

> **数据会丢失。** 请先将需要的文件备份到板外，拔掉 SDFLASH 卡。恢复出厂会重新格式化 `/userdata`，清除本地账户、网络配置、SSH 主机密钥、后装软件、Docker 数据和系统可写层的其他改动。A/B 两槽的固件、`/persist` 和 `/audit` 保留。该操作无法保证安全擦除整机数据。

等当前槽确认成功、升级结束后，用管理员账户登录设备，执行以下命令申请重置。

```bash
sudo somctl factory-reset
```

直接回车取消。输入 `y` 确认后立即重启。系统核对槽位和原文件系统 UUID，清除本次请求标记后再格式化分区。设置完成前请保持供电。如果启动异常，请先确认 `/persist` 已挂载且 `/persist/.som-factory-reset` 不存在，再写入新数据。残留的请求可能在下次启动时触发重置。

按[首次登录](#71-首次登录)在可信网络或串口上重新登录。原来的 `sysconfig.txt` 通常已删除，系统将使用默认账户 `debian`，首次登录须修改初始密码。重新连接 SSH 前，先通过串口核对新的主机指纹。执行 `sudo somctl audit`，查看本次启动是否有 `factory-reset result=done`。只有请求记录无法确认重置成功。`cancelled` 表示请求已撤销。如果看到 `failed`，请先检查分区和审计日志。

恢复出厂会保留 [OP-TEE 中的密钥和证书](#95-使用-op-tee-存储设备私钥和证书)。重建的首个账户可使用原设备密钥签名。转交或退役设备前，先在服务端吊销设备凭证，再按交接流程清理密钥。

---

## 9. 安全配置

### 9.1 安全策略

编辑 [security.toml](configs/security.toml)，或用 `POLICY` 指定本地副本。策略随系统 initramfs 一起签名。

| 配置段 | 控制内容 |
| --- | --- |
| `[ota]` | 降级策略：`current`、`minimum` 或 `none` |
| `[audit]` | 访问事件日志 |
| `[ssh]` | SSH 密码登录。关闭前先测试公钥登录和串口登录。 |
| `[account]` | 密码长度、字符种类和登录失败锁定 |
| `[provision]` | 工厂锁定，暂未提供 |

审计事件同时写入 journal 和 `/audit/som.log`。日志按 1 MiB 轮转，保留 16 份，不记录 sudo 命令参数。

### 9.2 签名密钥

自定义构建时，将 `KEYS` 设为仓库外的目录，并在构建前检查：

```bash
export KEYS=/path/to/som-keys
python3 -IB scripts/sdk-security.py check --keys "$KEYS"
```

| `KEYS` 下的路径 | 用途 |
| --- | --- |
| `boot/custMpk.key`、`boot/custMpk.crt` | 启动链和 SPL，RSA-4096，指数 65537 |
| `fit/som.key`、`fit/som.crt` | 系统和安装器 FIT，使用另一对 RSA-4096 密钥 |
| `optee/ta-public.pem` | OP-TEE 可信应用公钥，RSA-3072 或 4096，指数 65537 |
| `ota/signer.key`、`ota/signer.crt`、`ota/keyring.pem` | RAUC 签名密钥、证书和信任证书 |

不同用途使用不同密钥。目录权限设为 0700，私钥权限设为 0600 或 0400。不要上传私钥、工厂记录或整个输出目录。

[sdk-security.py](scripts/sdk-security.py) 还提供：

- `init-dev`：单独创建 TI 开发密钥目录，FIT 文件名为 `fit/custMpk.key` 和 `fit/custMpk.crt`。
- `init-test`：创建有效期 30 天的独立测试凭据。

### 9.3 更换存量设备的密钥

- **RAUC**：先用旧密钥签发一个同时信任新旧证书的升级包。验证新签名和回退后，再移除旧证书。
- **FIT**：两个槽共用一个启动器，因此普通升级会拒绝不同的 FIT 公钥。
- **启动根密钥**：已锁定的设备始终需要芯片中已烧写的密钥。

### 9.4 工厂锁定

AM6734 暂不提供工厂锁定，构建脚本会拒绝启用它。镜像内是用于未锁定芯片（HS-FS）的 TI 固件，在已锁定的芯片上无法启动。

> **警告：** 芯片锁定不可逆。请勿为了使用这些镜像而用其他工具烧写 eFuse。

### 9.5 使用 OP-TEE 存储设备私钥和证书

本节使用 Core67-EVK 的 eMMC A/B 开发固件 `V1.0.1-dev1`，需同时使用启动器 `2025.01-core67-1.0.1`。已发布的 V1.0.0 包含 OP-TEE，但没有 `tee-key` 命令。请在可信网络中测试。芯片未锁定时仅用测试密钥。

实测从 V1.0.0 的 A 槽升级到 V1.0.1-dev1 的 B 槽并确认启动后，原账户需补加 `tee` 组。加密导入、板上生成私钥、签名验签、存证和换证均通过。curl 与 C 客户端双向认证均返回 HTTP 200，不带客户端证书时连接被拒绝。正常重启后，两把私钥仍可签名，双向认证仍返回 HTTP 200。

```text
Linux 应用 (curl)
  ├─ ca.crt          → 验证服务器证书
  ├─ 设备证书 URI    → OpenSSL 读取 OP-TEE 中的设备证书，发给服务器
  └─ client-01.pem   → OpenSSL → PKCS#11 → OP-TEE 用私钥签名，返回签名
                                            └─ tee-supplicant 将密文保存在 /persist/tee
```

`client-01.pem` 只保存私钥引用，复制它无法备份私钥。OP-TEE 通过 TI-SCI 获取本机的密钥材料，保护 `/persist/tee` 中的对象。此构建未启用 RPMB，无法防止旧数据回放。

**开始前，在板上用 `debian` 账户检查权限。** 全新安装或恢复出厂后，首次设置创建的账户自动加入 `tee` 组。旧系统 OTA 升级会保留原账户和组成员关系。

```bash
getent group tee
id debian
id -nG
systemctl is-active tee-supplicant
```

- `getent` 无输出表示系统没有 `tee` 组。服务未显示 `active` 时也应先停下。请管理员核对固件和启动器版本、`mountpoint /persist` 及 `sudo systemctl status tee-supplicant`。服务启动时会补建缺少的组，不要放开 `/dev/tee0` 的权限。
- `id debian` 已有 `tee` 而 `id -nG` 没有，说明当前会话尚未获得新权限，退出后重新登录即可。两处都有 `tee` 时直接进入第 1 步。
- 仅当组存在、`id debian` 没有 `tee` 且已明确授权该账户时，由设备管理员在板上执行下面的命令。

```bash
sudo usermod -aG tee debian
```

加组后退出原会话，用 `debian` 重新登录。使用 SSH 时请建立新连接。再次运行 `id -nG`，确认含有 `tee`。

> **权限风险。** `root` 和 `tee` 组成员能用设备上的所有业务私钥签名，也能替换证书、删除密钥。请只授权可信账户。恢复出厂后，重新创建的首个账户也能使用保留的密钥。

**1. 电脑窗口 1，普通账户。** 安装 OpenSSL 3 和 OpenSSH 客户端。将 [filesystem/tee-examples](filesystem/tee-examples) 的示例文件复制到只有自己能访问的空目录，在该目录运行下列一条命令。把本节中的 `192.0.2.1` 换成电脑地址，`192.0.2.2` 换成板子地址。

Linux 终端

```bash
bash test-server.sh 192.0.2.1
```

Windows 命令提示符（可用 Git for Windows 自带的 OpenSSL）

```bat
test-server.bat 192.0.2.1
```

看到 `Waiting for the device` 后保持窗口打开，允许板子连接 TCP 8443。脚本会在 `certs` 中生成测试证书。`ca.key` 和 `server.key` 只留在电脑。

**2. 电脑窗口 2，普通账户，同一目录。** Windows 命令提示符与 Linux 终端相同。传输私钥前先核对 SSH 主机指纹并检查板子。首次执行 `tee-key list` 会初始化空的设备令牌。

```bash
ssh debian@192.0.2.2 "tee-key status && tee-key list"
```

确认服务显示 `active`，密钥列表中没有 `client-01`。只在首次使用时传输测试身份。逐行执行，失败就停下。

```bash
ssh debian@192.0.2.2 "mkdir -m 700 tee-demo /dev/shm/tee-demo"
scp certs/device.key debian@192.0.2.2:/dev/shm/tee-demo/
scp certs/device.crt certs/ca.crt update-cert.sh debian@192.0.2.2:tee-demo/
ssh debian@192.0.2.2
```

**3. 板子，`debian` 账户。** 明文私钥暂存在 `/dev/shm`。导入后删除板上临时副本，再验证配对并写入单张设备证书。电脑仍保留测试私钥。导入支持无密码 PEM 或 DER，类型为 EC P-256、P-384、P-521 或 RSA 2048、3072、4096。

```bash
cd ~/tee-demo &&
tee-key import client-01 /dev/shm/tee-demo/device.key &&
shred -u /dev/shm/tee-demo/device.key &&
tee-key test client-01 device.crt &&
tee-key cert client-01 device.crt &&
tee-key list
```

`client-01` 行末应出现 `certificate`。如果导入失败，请清理刚上传到 `/dev/shm/tee-demo` 的明文副本。已有同名私钥时不要重复导入。如果仅缺少证书，核实身份后在 `~/tee-demo` 执行 `tee-key test client-01 device.crt && tee-key cert client-01 device.crt`。

**4. 板子，`debian` 账户。** 从 OP-TEE 读取证书，交给 curl 完成双向认证。本版 curl 的 `--cert` 不能直接接收证书 URI。若升级后旧的 OpenSSL 配置仍生效，先在当前终端执行 `export OPENSSL_CONF=/etc/ssl/openssl-tee.cnf`。

```bash
cd ~/tee-demo && openssl x509 -in 'pkcs11:token=device;object=client-01;type=cert' |
  curl -sS --cacert ca.crt --cert /dev/stdin --key client-01.pem \
  -o /dev/null -w '%{http_code}\n' https://192.0.2.1:8443/
```

应返回 `200`。在板上同一终端再试一次，这次不带客户端证书和私钥。

```bash
curl -sS --cacert ca.crt -o /dev/null -w '%{http_code}\n' https://192.0.2.1:8443/
```

服务器应拒绝连接，提示 `certificate required`。电脑窗口 1 按 Ctrl+C 停止服务。下次用原目录启动服务器，再做第 4 步。每台板子用独立的测试目录和身份。

**可选的 C 客户端。** 保持测试服务器运行，已停止时在原目录重新启动。板上默认没有编译器。请在装有 GCC、`libcurl4-openssl-dev` 和 `libssl-dev` 的 Debian 13 arm64 开发机上，以普通账户进入 [filesystem/tee-examples](filesystem/tee-examples) 后编译并传输。

```bash
gcc -Wall -O2 https-tee.c -o https-tee -lcurl -lcrypto &&
scp https-tee debian@192.0.2.2:tee-demo/
```

板上以 `debian` 执行，四个参数依次为 HTTPS 地址、验证服务器的 CA、设备密钥名、私钥引用文件。

```bash
cd ~/tee-demo && ./https-tee https://192.0.2.1:8443/ ca.crt client-01 client-01.pem
```

[https-tee.c](filesystem/tee-examples/https-tee.c) 按 URI 从 OP-TEE 读取设备证书，在内存中交给 libcurl，通过 `client-01.pem` 调用私钥签名。成功时先显示 `OP-TEE certificate: client-01`，再显示 `HTTP 200`。

**换证。** 在板上以 `debian` 进入 `~/tee-demo`。先核实新证书的设备身份和平台授权。将新签发的单张 PEM 设备证书保存为 `new.crt`。本例的 `ca.crt` 同时签发了客户端和服务器证书，实际部署应给脚本传入受信任的客户端 CA。

```bash
bash update-cert.sh client-01 new.crt ca.crt device.crt
```

脚本检查信任链、有效期、用途、私钥配对及旧证书一致性，备份为 `device.crt.bak`，写入后按 URI 读回比对，再更新 `device.crt`。重载应用并重新验证连接。`tee-key cert` 本身先删除旧证书再写入，不检查配对。中途失败时保留备份并核对两处证书。

**其他方式。** 在板上用 `tee-key new client-02 /CN=device-02` 直接生成私钥和签名请求，续签用 `tee-key csr client-02 /CN=device-02 -o renew.csr`。需要加密导入时，在板上用 `tee-key transport` 导出传输公钥，核对后转到 Linux 电脑，用 `bash tee-encrypt transport.pem certs/device.key device.enc` 加密，再将 `device.enc` 传到原板作为 `import` 的输入。用 `tee-key` 查看全部命令。

[恢复出厂](#81-恢复出厂)保留已存入 OP-TEE 的密钥和证书。继续使用原身份时，请恢复引用文件、CA 和应用配置。转交设备前须在业务平台吊销原身份。`tee-key reset` 会清空整套安全存储，无法撤销。

---

## 10. 硬件参考

下表列出软件配置。连接设备前，请确认核心板版本、底板版本和接口位置。

| 功能 | 配置 |
| --- | --- |
| 内存 | 1 GiB LPDDR4，起始地址 `0x80000000` |
| 存储 | `mmc0` eMMC、`mmc1` SD 卡、`mmc2` SDIO Wi-Fi。SD 卡和 U 盘可用 FAT32、exFAT 或 ext4。 |
| 调试串口 | UART0，`ttyS2`，115200 8N1 |
| 串口 | 八路 RS-485 使用 `ttyS0`、`ttyS1` 和 `ttyS3` 至 `ttyS8`。`ttyS5` 和 `ttyS8` 自动切换方向，其余由低电平有效的 RTS 控制。 |
| 以太网 | `ethernet0` 为 10/100/1000 Mbps RGMII 网口，`ethernet1` 以 100 Mbps 连接五口交换机。用 `ip link` 查看实际网口名。 |
| CAN | 六路 CAN FD。设备树别名 `can0` 至 `can3` 对应芯片内四路，`can4`、`can5` 对应 SPI 扩展的两路。用 `ls -l /sys/class/net/can*/device` 核对 Linux 实际编号。 |
| 无线 | RTL8821CS，SDIO Wi-Fi。EVM 上它的蓝牙与调试串口共用 UART0，没有启用。 |
| 蜂窝网络 | 支持 EC200M、EC200S 和 EC200G USB 模组 |
| 显示 | 1024×600 LVDS 屏 |
| 触摸 | 可选的 I2C 触摸屏 |
| USB | 一个 USB 3.0 Type-A 主机口。USB 2.0 接在蜂窝模组的 Mini PCIe 插槽上。 |
| PCIe | M.2 接口，可接 NVMe 硬盘，Gen3 x1 |
| 音频 | TLV320AIC3106 耳机和麦克风 |
| SPI | SPI0 连接 SPI NOR Flash |
| RTC | JSM8563T（`rtc0`）、SoC RTC（`rtc1`） |
| 看门狗 | R5 SPL 请求保持 PMIC 看门狗的长窗口。Linux 启动芯片内置看门狗，运行期超时设置为 60 秒。此前卡死可能需要重新上电。 |
| 实时核 | 两个 Cortex-R5F 核可运行自己的固件，通过 remoteproc 和 RPMsg 使用，见 10.1 节。 |
| 未启用 | DSI 显示、摄像头和第二路 LVDS |

J1.37（GPIO0_29）和 J1.39（GPIO0_30）分别兼作 BOOTMODE14、BOOTMODE15。复位时底板电路应保持这两脚的启动配置电平。

不支持休眠。驱动或服务正常运行不能证明接口可用。请在目标底板上逐项测试所需接口。

### 10.1 在实时核上运行固件

两个 Cortex-R5F 核可运行自己的固件。用 TI 的 J722S MCU+ SDK 编译固件。

| 核 | 名称 | 开机自动启动的固件名 | 固件可装载的 DDR 地址 |
| --- | --- | --- | --- |
| MCU R5F | `79000000.r5f` | `j722s-mcu-r5f0_0-fw` | `0xa1100000` 至 `0xa13effff` 和 `0xa1400000` 至 `0xa1ffffff` |
| MAIN R5F | `78400000.r5f` | `j722s-main-r5f0_0-fw` | `0xa2100000` 至 `0xa2ffffff` |

Linux 在 `0xa1000000` 和 `0xa2000000` 处各预留 1 MiB 供 DMA 使用。两核共享 `0xa5000000` 至 `0xa6bfffff` 的 28 MiB。TI 设备管理固件在 `78000000.r5f` 上运行，本版 ELF 中的栈位于 `0xa0ffac00` 至 `0xa0ffffff`。请勿更改该核。MCU 地址范围内另有一段 64 KiB 预留区（`0xa13f0000` 至 `0xa13fffff`），请勿占用。

> **警告**　请对照上表核对 DDR 中每个装载段的起止地址。运行期间越界写入会破坏其他固件或 Linux。

1. 找到要用的核，`remoteproc` 后面的编号可能不同：

   ```bash
   grep . /sys/class/remoteproc/remoteproc*/name
   ```
2. 复制固件并启动，下面以 `remoteproc2` 为例：

   ```bash
   sudo cp my-firmware.xer5f /lib/firmware/
   echo my-firmware.xer5f | sudo tee /sys/class/remoteproc/remoteproc2/firmware
   echo start | sudo tee /sys/class/remoteproc/remoteproc2/state
   ```
3. 确认 `state` 显示 `running`，再看固件的日志：

   ```bash
   cat /sys/class/remoteproc/remoteproc2/state
   sudo cat /sys/kernel/debug/remoteproc/remoteproc2/trace0
   ```
4. 停止这个核：

   ```bash
   echo stop | sudo tee /sys/class/remoteproc/remoteproc2/state
   ```

需要开机自动启动时，把固件按表中的名字保存到 `/lib/firmware`。与 Linux 收发消息使用 RPMsg；应用程序访问时，先加载 `rpmsg_ctrl` 和 `rpmsg_char`。

本镜像不预装两个应用核的固件。启动时若找不到默认文件，应用核会保持 `offline`。需要自动启动时，请检查文件名、符号链接的目标和启动时的可用性。

使用 J722S IPC 回显示例前，请核对内存布局，只与实际运行的核同步。向未运行的核反复发送同步消息可能填满邮箱，导致多次停止和启动后卡住。Core67 不提供 C75 核。Linux 将 MCU_UART0 用作 `ttyS1`（RS-485 P7），请关闭示例中该串口的日志，避免两个核同时操作此接口。

---

## 11. 独立 SD 开发镜像

Core67 没有直接从 SD 卡运行 Debian 的旧版镜像，请使用第 5 节的 A/B 固件。本节只编译和检查组件，不生成镜像。

### 11.1 编译组件

```bash
export JOBS=4
export OUT="$PWD/out/build-1"
bash scripts/build-bsp.sh
(cd "$OUT" && sha256sum --check --quiet components.sha256)
```

---

## 12. 本地检查与发布

提交 PR 前，请运行测试并预览中英文变更记录：

```bash
/usr/bin/python3 -B -m unittest discover -s tests -v
/usr/bin/python3 -B scripts/changelog.py --preview --ref HEAD --output out/notes
cat out/notes/CHANGELOG.en.md
cat out/notes/CHANGELOG.zh.md
```

| 流程 | 用途 |
| --- | --- |
| [CI](.github/workflows/ci.yml) | 检查提交、运行测试、预览变更记录并编译组件。 |
| [Release image](.github/workflows/release.yml) | 从源码构建版本标签，生成中英文变更记录并自动发布。手动运行时只构建候选镜像。 |
| [Record board test](.github/workflows/record-board-test.yml) | 为已发布的镜像补充板测结果。 |

提交标题使用英文约定式格式，例如 `fix(boot): check the module identity`。CI 通过不代表可以发布。

另见 [TI 源码基线](VENDOR_BASELINE.md)和[第三方许可](THIRD-PARTY-NOTICES.md)。

---

## 13. 常见问题

| 现象 | 检查方法 |
| --- | --- |
| 输出目录或编译器目录已存在 | 复用编译器，为本次构建换用新的 `OUT` 或 `BUILD_DIR`。 |
| 编译器目标架构不对 | 检查完整的 `CROSS_COMPILE` 路径，包括末尾的连字符。 |
| 缺少 Cortex-R5F 编译器 | 用 `setup-toolchain.sh` 安装两个编译器，或设置 `CROSS_COMPILE_R5`。 |
| 开发输入缺失或被拒绝 | 检查网络，或对照固定摘要核对缓存文件。 |
| 缺少内核选项 | 检查配置片段，以及生成的 `linux/.config` 中该选项的依赖。 |
| 设备树、内存或模块不匹配 | 换用新的 `OUT` 完整构建。 |
| 基础压缩包被拒绝 | 用 `filesystem/debian/base.sha256` 核对摘要。 |
| 启用的服务清单不一致 | 审阅服务变化，再更新 `filesystem/debian/enabled-units.list`。 |
| SDFLASH 卡没有生效 | 从串口确认启动器版本和启动介质，再参阅第 5.5 节。 |
| `can't stop rproc: -16` | 检查实时核固件是否响应停止请求。重启板子前请保存固件跟踪记录和内核日志。 |
