# Core67 SDK

Board support package for the InHand Core67 system on module (SOM) and the Core67-EVM carrier, powered by the TI AM6734.

[中文](README_ZH.md) · [Downloads and changelog](https://github.com/inhandnet/Core67/releases) · [Contributing](CONTRIBUTING.md) · [Release procedure](RELEASING.md) · [Security](SECURITY.md)

> **Warning:** Starting the board with an accepted SDFLASH card erases the eMMC user area without a prompt. Read [Section 5](#5-building-and-flashing-firmware) first.

---

## Table of Contents

- [1. Overview](#1-overview)
  - [1.1 Components](#11-components)
  - [1.2 Directory Structure](#12-directory-structure)
  - [1.3 Version Numbers](#13-version-numbers)
- [2. Environment Setup](#2-environment-setup)
  - [2.1 Host System Requirements](#21-host-system-requirements)
  - [2.2 Clone This Repository](#22-clone-this-repository)
  - [2.3 Install Host Packages](#23-install-host-packages)
  - [2.4 Toolchain](#24-toolchain)
  - [2.5 Base Root Filesystem](#25-base-root-filesystem)
- [3. U-Boot and Boot Firmware](#3-u-boot-and-boot-firmware)
  - [3.1 Related Files](#31-related-files)
  - [3.2 Build Boot Firmware](#32-build-boot-firmware)
  - [3.3 Build Output](#33-build-output)
- [4. Linux Kernel](#4-linux-kernel)
  - [4.1 Related Files](#41-related-files)
  - [4.2 Build Kernel and Modules](#42-build-kernel-and-modules)
  - [4.3 Check a Device Tree Change](#43-check-a-device-tree-change)
  - [4.4 Verify the Components](#44-verify-the-components)
  - [4.5 Build Checklist by Change Type](#45-build-checklist-by-change-type)
- [5. Building and Flashing Firmware](#5-building-and-flashing-firmware)
  - [5.1 Build the Firmware](#51-build-the-firmware)
  - [5.2 Build Output](#52-build-output)
  - [5.3 Write the SDFLASH Card](#53-write-the-sdflash-card)
  - [5.4 Flash with the A/B Loader Installed](#54-flash-with-the-ab-loader-installed)
  - [5.5 Flash a Blank Board or Replace Other Firmware](#55-flash-a-blank-board-or-replace-other-firmware)
  - [5.6 Migrate from an Older Loader](#56-migrate-from-an-older-loader)
- [6. Partition Layout](#6-partition-layout)
- [7. First Boot and Login](#7-first-boot-and-login)
  - [7.1 First Login](#71-first-login)
  - [7.2 Network and Status Commands](#72-network-and-status-commands)
  - [7.3 Startup Messages](#73-startup-messages)
- [8. System Updates](#8-system-updates)
  - [8.1 Factory Reset](#81-factory-reset)
- [9. Security Configuration](#9-security-configuration)
  - [9.1 Policy](#91-policy)
  - [9.2 Signing Keys](#92-signing-keys)
  - [9.3 Replace Keys on Deployed Systems](#93-replace-keys-on-deployed-systems)
  - [9.4 Factory Provisioning](#94-factory-provisioning)
  - [9.5 Device Keys and Certificates in OP-TEE](#95-device-keys-and-certificates-in-op-tee)
- [10. Hardware Reference](#10-hardware-reference)
  - [10.1 Run Firmware on a Real-Time Core](#101-run-firmware-on-a-real-time-core)
- [11. Standalone SD Development Image](#11-standalone-sd-development-image)
  - [11.1 Build the Components](#111-build-the-components)
- [12. Local Checks and Releases](#12-local-checks-and-releases)
- [13. Troubleshooting](#13-troubleshooting)

---

## 1. Overview

The Core67-EVK kit combines the Core67 SOM with the Core67-EVM carrier. This SDK targets the AM6734 (four Arm Cortex-A53 and three Cortex-R5F cores) with 1 GiB LPDDR4 and 8 GB eMMC. The AM6734 has real-time cores but no AI accelerator, GPU or video codec.

Core67 V1.0.0 is based on [TI Processor SDK Linux for J722S 11.02.02.05](VENDOR_BASELINE.md). [Releases](https://github.com/inhandnet/Core67/releases) lists the checksums and the board test results of each published image. An image without test results in its release notes has not run on a board yet.

### 1.1 Components

- **Boot firmware** includes TF-A 2.13, OP-TEE 4.7.0 and U-Boot 2025.01 built from the TI SDK sources.
- **Linux kernel** uses TI Linux 6.12.57 with PREEMPT_RT enabled and the Core67 device trees.
- **Root filesystem**: Debian 13 (arm64) with Wi-Fi, cellular, CAN, GPIO and Docker support
- **Firmware images**: SD installer, eMMC image and signed A/B update bundle
- **Security**: Signed boot chain, dm-verity, configurable login policy and audit log

### 1.2 Directory Structure

```
Core67/
├── board-support/      # TF-A, OP-TEE, U-Boot and kernel sources, TI firmware
├── configs/            # Kernel fragments and security.toml
├── filesystem/         # Base package list, system overlay, initramfs, SD installer
├── layout/             # A/B partition layout
├── rootfs/             # Account setup
├── scripts/            # Build, image, signing and check entry points
├── tests/              # Host tests
├── .github/workflows/  # CI and release checks
└── .githooks/          # Commit message check
```

The build entry points are in `scripts/`. This SDK has no top-level Makefile.

> **Note:** InHand SOM products share the same commands, updates, configuration paths and build entry points. Shared names start with `som`. Product values such as the model, host name and image file names differ.

### 1.3 Version Numbers

| Item | Version | Where to check |
| --- | --- | --- |
| Firmware | `V1.0.1-dev1` | File name, `/etc/som-release` or `sudo somctl status` |
| U-Boot | `2025.01-core67-1.0.1` | First lines on the serial console |
| Linux | `6.12.57-core67` | `uname -r` after boot |

The TF-A build embeds `v2.13.0(release):11.02.02.05` in `bl31.bin`. Check the BL31 and TI firmware banners on the serial console when validating a board.

`VER` sets the firmware version. `LOADER_VERSION` sets the U-Boot suffix and defaults to `1.0.1`. Local test builds can add a `-devN` suffix, for example `V1.0.1-dev1`.

---

## 2. Environment Setup

### 2.1 Host System Requirements

| Item | Requirement |
| --- | --- |
| OS | Ubuntu 24.04 LTS (x86_64) |
| Filesystem | Case-sensitive, with symbolic link support |
| Paths | No whitespace in the source, tool or output paths |
| Privileges | Build as a normal user. Package installation and root filesystem assembly use sudo. |

Use Bash and the system Python. Exit any active Python virtual environment.

### 2.2 Clone This Repository

Changelog generation requires the full Git history.

```bash
git clone https://github.com/inhandnet/Core67.git
cd Core67
git config --local core.hooksPath .githooks
git config --local commit.template .github/commit-template.txt
```

Run all commands below from the repository root unless noted otherwise.

### 2.3 Install Host Packages

Review the package script before running it. The second script builds the RAUC 1.13 host tool used for update bundles:

```bash
cat scripts/ci-prepare-host.sh
bash scripts/ci-prepare-host.sh
export RAUC=$(bash scripts/setup-rauc.sh "$PWD/out/rauc")
```

To reuse RAUC in a new terminal, run `export RAUC="$PWD/out/rauc/bin/rauc"`.

### 2.4 Toolchain

The installer downloads Arm GNU Toolchain 13.3.Rel1 for AArch64 and for the Cortex-R5F, which runs the first boot stage. It verifies the SHA-256 of both. The TI SDK uses the same GCC series and does not have to be installed:

```bash
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
gcc=$(bash scripts/setup-toolchain.sh "$PWD/out/compiler")
export CROSS_COMPILE="${gcc%gcc}"
"${CROSS_COMPILE}gcc" -dumpmachine
"${CROSS_COMPILE}gcc" -dumpfullversion
```

Expect `aarch64-none-linux-gnu` and a 13.3.x version. The build finds the Cortex-R5F compiler next to this one. Set `CROSS_COMPILE_R5` only if you keep it elsewhere. To reuse the installed compiler in a new terminal:

```bash
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
export CROSS_COMPILE="$PWD/out/compiler/arm-gnu-toolchain-13.3.rel1-x86_64-aarch64-none-linux-gnu/bin/aarch64-none-linux-gnu-"
```

> **Note:** For an offline install, pass the two original Arm archives to `setup-toolchain.sh` after the directory. For an offline boot build, set `SOM_FIXTURE_CACHE` to a directory with the public inputs listed in [prepare-dev-inputs.sh](scripts/prepare-dev-inputs.sh). Both are checked against pinned digests.

### 2.5 Base Root Filesystem

The Debian 13 arm64 base archive `filesystem/debian/debian13-arm64-base.tar.zst` is stored with Git LFS. Download it after cloning:

```bash
git lfs install --skip-repo
git lfs pull
```

To use other packages, edit the [package list](filesystem/debian/packages.list) and run the [build script](filesystem/debian/build.sh) on an isolated host with network access, `mmdebstrap` and AArch64 QEMU binfmt. Then set `BASE` to the new archive:

```bash
sudo bash filesystem/debian/build.sh "$HOME/som-inputs/new-base.tar.zst"
```

Debian packages change over time, so a new archive has a different digest. Review its accounts, permissions, firmware and licenses before updating `base.sha256`. Do not change the digest only to pass the check.

---

## 3. U-Boot and Boot Firmware

The full build in [Section 5.1](#51-build-the-firmware) already includes these steps. Use this section to check boot firmware changes separately.

### 3.1 Related Files

| File | Description |
| --- | --- |
| `board-support/ti-u-boot-2025.01+git/configs/j722s_evm_{a53,r5}_defconfig` | Base U-Boot configurations of the two boot stages |
| `board-support/ti-u-boot-2025.01+git/board/ti/j722s/` | Core67 startup, module identity and environment |
| `board-support/ti-u-boot-2025.01+git/arch/arm/dts/k3-j722s-evm-u-boot.dtsi` | U-Boot device tree additions |
| `board-support/ti-u-boot-2025.01+git/arch/arm/dts/k3-j722s-ddr-core67-lp4-1gb-3733.dtsi` | LPDDR4 settings, used by the first boot stage |
| `board-support/trusted-firmware-a-2.13+git/` | TF-A source |
| `board-support/optee-os-4.7.0+git/` | OP-TEE source |
| `board-support/prebuilt-images/` | Three TI firmware inputs with pinned digests |

The TI EVM file names are kept for easier upstream comparison. The output is not intended for a TI evaluation board.

> **Note:** The first boot stage configures the memory before Linux starts. Its LPDDR4 register table is specific to the 1 GiB module. Changing the Linux memory node alone cannot support another memory size.

### 3.2 Build Boot Firmware

Set the toolchain prefix from Section 2.4 and choose a new output directory:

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

This builds a loader without the A/B boot flow, to check the components. The A/B loader uses [build-ab-uboot.sh](scripts/build-ab-uboot.sh) and is packaged by the full firmware build.

### 3.3 Build Output

| File under `$OUT/boot` | Description |
| --- | --- |
| `tiboot3.bin` | Cortex-R5F SPL, TI system firmware, board configuration and certificate |
| `tispl.bin` | BL31, BL32, TI device manager, SPL and its device tree, each with a certificate |
| `u-boot.img` | U-Boot, its device tree and FIT hashes |

---

## 4. Linux Kernel

### 4.1 Related Files

Device trees are in `board-support/ti-linux-kernel-6.12.57+git-ti/arch/arm64/boot/dts/ti/`:

| File | Description |
| --- | --- |
| `k3-j722s-core67.dtsi` | SOM hardware shared by both device trees |
| `k3-j722s-evm.dts` | Complete Core67-EVM device tree |
| `k3-j722s-core67.dts` | SOM-only device tree used by the SD installer |

Core67 enables real-time preemption through the SDK’s own `ti_rt.config` fragment. Measure application latency on the target board under the intended load. The build applies `defconfig`, `ti_arm64_prune.config`, `ti_rt.config`, [hardware.config](configs/hardware.config) and [runtime.config](configs/runtime.config) in that order. Put permanent configuration changes in one of the last two files.

### 4.2 Build Kernel and Modules

Continue in the terminal used for Section 3.2:

```bash
bash scripts/build-linux.sh
dtb="$OUT/linux/arch/arm64/boot/dts/ti/k3-j722s-evm.dtb"
/usr/bin/python3 -I scripts/check-linux.py "$dtb" AM6734
cat "$OUT/linux/include/config/kernel.release"
grep -Fx CONFIG_PREEMPT_RT=y "$OUT/linux/.config"
```

| File under `$OUT/linux` | Description |
| --- | --- |
| `arch/arm64/boot/Image` | Kernel image |
| `arch/arm64/boot/dts/ti/k3-j722s-{evm,core67}.dtb` | Core67 device trees |
| `modules.order`, `**/*.ko` | Module list and kernel modules |

### 4.3 Check a Device Tree Change

This builds only the device trees in a separate directory. It cannot be used to assemble an image.

```bash
(
  set -e
  export OUT="$PWD/out/dtb-only"
  bash scripts/build-linux.sh dtb
  /usr/bin/python3 -I scripts/check-linux.py \
    "$OUT/linux/arch/arm64/boot/dts/ti/k3-j722s-evm.dtb" AM6734
)
```

### 4.4 Verify the Components

```bash
bash scripts/check-components.sh "$OUT"
(cd "$OUT" && sha256sum --check --quiet components.sha256)
```

`--quiet` prints nothing on success. Check that the exit status is 0.

### 4.5 Build Checklist by Change Type

| Change type | Required steps for new firmware |
| --- | --- |
| Device tree, kernel source or configuration | Full build with a new `OUT` |
| DDR, TF-A, OP-TEE or U-Boot | Full build with a new `OUT` |
| Loader version, TA public key, provisioning or partition layout | Full build with a new `OUT` |
| System overlay, services or `security.toml` policy | `build-ab.sh images` with the existing `OUT` and a new `BUILD_DIR` |

---

## 5. Building and Flashing Firmware

### 5.1 Build the Firmware

The SDK is signed with the public TI `custMpk` development key by default. Without `KEYS`, the build uses it for the boot chain, the FIT images and RAUC. The boot chain verifies the embedded PKCS#11 application with BL32. The build disables loading additional trusted applications from Linux. The profile is stored in `${XDG_CACHE_HOME:-$HOME/.cache}/core67/ti-dev`.

> **Security note:** The TI development private key is public and cannot prove who built the firmware. Use the default images for evaluation and development. Before shipping a product, set your own keys as described in [Section 9.2](#92-signing-keys). Never use the TI key for production or eFuse programming.

Keep the toolchain settings from Section 2.4. Use a new `OUT` for every full build.

```bash
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
export RAUC="$PWD/out/rauc/bin/rauc"
unset BASE KEYS BUILD_DIR FACTORY_RECORD POLICY SDFLASH_LEGACY_PREFIX LOADER_VERSION
export OUT="$HOME/som-build-01"
export VER=V1.0.1-dev1 JOBS=4
bash scripts/build-ab.sh
(cd "$OUT/build/package/images" && sha256sum -c SHA256SUMS)
```

To rebuild only the images after a policy or root filesystem change, keep `OUT`, `BASE`, `VER` and any `KEYS` setting, then use a new `BUILD_DIR`:

```bash
export BUILD_DIR="$HOME/som-images-02"
export POLICY="$PWD/configs/security.toml"
bash scripts/build-ab.sh images
(cd "$BUILD_DIR/package/images" && sha256sum -c SHA256SUMS)
```

### 5.2 Build Output

| File | Purpose |
| --- | --- |
| `Core67-SDFLASH-*.img.xz` | SD card installer. Verifies the board, target and payload, then writes the eMMC. |
| `Core67-BURN-*.img` | Initial eMMC user area image. The same image is embedded in SDFLASH. |
| `Core67-*.raucb` | Signed update for a system that already uses this A/B layout |
| `SHA256SUMS` | Checksums for detecting transfer errors |

The build verifies the partition table, U-Boot environment, boot certificates, FIT signatures, dm-verity and RAUC contents. `PENDING-VALIDATION.txt` means that the build has not been tested on a board.

### 5.3 Write the SDFLASH Card

Writing erases the whole card. Compare `lsblk` before and after inserting the card, and replace `/dev/sdX` with the whole card device, not a partition:

```bash
lsblk -o NAME,SIZE,MODEL,TRAN,MOUNTPOINTS
sudo umount /dev/sdX?*
xz -dc Core67-SDFLASH-*.img.xz | sudo dd of=/dev/sdX bs=4M conv=fsync status=progress
sync
```

`umount` reports an error if the card is not mounted. You can also write the `.img.xz` file with Armbian Imager (**Use Custom Image**) or balenaEtcher.

**Optional: change the settings first.** Open the `SDFLASH` drive on your computer after writing the card, on Windows as well, and edit [sysconfig.txt](rootfs/sysconfig.txt) with a text editor. It holds the user name, password, SSH public key, host name and time zone. Keep the file name and safely eject the card. The installer copies the file to the new system, which reads and deletes it on its first boot. The card keeps its copy, so delete your password there if you store or pass on the card.

### 5.4 Flash with the A/B Loader Installed

> **Warning:** This erases the eMMC user area. Back up your data first. SDFLASH can also reinstall the same or an older version, so store installer cards safely.

1. Connect UART0 at 115200 8N1. Disconnect power, insert the card and power on.
2. Check the serial output for these lines:

   ```
   startup: boot medium eMMC (mmc0)
   startup: checking SD for flasher.itb
   startup: SDFLASH card; starting the flasher
   ```

3. Keep the power on until `done:` and `written to the eMMC` appear.
4. Remove the card. The board restarts from eMMC automatically.

An empty slot or a data card does not affect eMMC boot. If the installer signature is rejected, U-Boot prints `SDFLASH card not used` and continues from eMMC. If the ROM started from the SD card and the flasher fails to boot, U-Boot waits 30 seconds and restarts the board.

### 5.5 Flash a Blank Board or Replace Other Firmware

Use this method when the eMMC is empty or its loader does not check the SD card. The module sets the boot mode, so there is no jumper. The ROM tries the eMMC first and starts from the SD card when the eMMC has no loader.

If the eMMC loader stops before checking the SD card, the serial console may stay silent even with the card inserted. Disconnect power, check the module revision and contact support for its SD recovery procedure. Skip the erase command below in this situation.

> **Warning:** Write and check the SDFLASH card before step 1. Without a loader in the eMMC, the board starts only from that card. Confirm the card is suitable for this module before erasing a working loader.

1. If other firmware is installed, back up your data and erase its loader from the running system. Check with `lsblk` that `mmcblk0` is the eMMC. After this command the board starts only from the card:

   ```bash
   sudo dd if=/dev/zero of=/dev/mmcblk0 bs=1M count=16 conv=fsync
   ```

   Skip this step for an empty eMMC.
2. Disconnect power, insert the card and power on. Look for U-Boot `2025.01-core67-1.0.1` and the SD boot messages.

   ```
   Trying to boot from MMC2
   startup: boot medium SD card (mmc1)
   startup: SDFLASH card; starting the flasher
   ```

3. Wait for `done:` and `written to the eMMC`.
4. Remove the card. The board restarts from eMMC automatically.
5. Check for `startup: boot medium eMMC (mmc0)` and the new firmware version.

The installer reports the model as `InHand Core67 (core only)` because it uses only SOM hardware. The installed system reports `InHand Core67 on Core67-EVM`.

### 5.6 Migrate from an Older Loader

For boards running U-Boot 2026.01, back up your data and use the SDFLASH
installer in section 5.4 to switch to the J722S SDK. An A/B update with the same signing key and loader
version skips the loader. After removing the card, check for
`U-Boot 2025.01-core67-1.0.1` and `6.12.57-core67` during the eMMC boot.

If an older loader reports `installer boot required`, check `Kernel command line` on the serial console. The installer normally accepts only `som.flasher=1`. For an approved migration, set `SDFLASH_LEGACY_PREFIX` to the part before `.flasher=1` in the older argument, rebuild, then unset it.

> **Warning:** An older loader may erase the eMMC as soon as the board starts with this card inserted.

---

## 6. Partition Layout

The eMMC layout is defined in [layout.toml](layout/layout.toml):

| Partition | Start | Size | Contents |
| --- | ---: | ---: | --- |
| `loader` | 1 MiB | 15 MiB | `tiboot3.bin`, `tispl.bin`, `u-boot.img` |
| `boot_a` | 16 MiB | 32 MiB | Signed FIT for slot A |
| `rootfs_a` | 48 MiB | 384 MiB | Read-only EROFS and dm-verity data for slot A |
| `boot_b` | 432 MiB | 32 MiB | Signed FIT for slot B |
| `rootfs_b` | 464 MiB | 384 MiB | Read-only EROFS and dm-verity data for slot B |
| `audit` | 848 MiB | 32 MiB | Audit log |
| `persist` | 880 MiB | 32 MiB | Persistent system data |
| `userdata` | 912 MiB | Remaining space | Writable system layer and user data |

The initial image lists only `loader` in its partition table. U-Boot adds the other partitions at first boot. Slot A starts as the confirmed system and slot B starts empty.

---

## 7. First Boot and Login

### 7.1 First Login

The system sets itself up on the first boot, without a serial console or a restart. The initial login is:

| User name | Initial password |
| --- | --- |
| `debian` | `123456` |

1. Log in on UART0 (115200 8N1) or over SSH. The second Ethernet port has the fixed address `192.168.4.100`, for a direct connection to your computer. On this module it is a switch with five connections: `ssh debian@192.168.4.100`.
2. Enter the initial password. The system asks for the current password again, then for a new one. Use at least 12 characters from three of these classes: lowercase, uppercase, digits and symbols.
3. Over SSH, the connection closes after the change. Log in again with the new password.

Until you change it, the initial password gives no shell, runs no command and transfers no file. A password that you set in `sysconfig.txt` ([Section 5.3](#53-write-the-sdflash-card)) and that meets the rules is used as it is, without this step. A weaker one must be changed at the first login as well.

> **Warning:** The initial password is public, and whoever logs in first sets the new one. Complete the first login on a direct connection or a trusted network, or set your own password in `sysconfig.txt` before installation.

A mistake in `sysconfig.txt` is reported on the serial console, and the default settings apply. Each board creates its own SSH host keys, and root remains locked.

### 7.2 Network and Status Commands

| Port | Default configuration |
| --- | --- |
| First Ethernet port | IPv4 DHCP |
| Second Ethernet port (switch) | Static `192.168.4.100/24`, no default route |
| Cellular modem | Dials automatically when a supported modem and SIM are present. The APN follows the SIM operator. Ethernet is preferred. |

These commands only read the system status:

```bash
sudo somctl status
sudo somctl security
sudo somctl audit
nmcli device status
mmcli -L
```

> **Note:** Cellular data may cost money. To stop automatic dialing, run `sudo nmcli connection modify cellular connection.autoconnect no`. To set the APN yourself, run `sudo nmcli connection modify cellular gsm.auto-config no gsm.apn <apn>`.

Docker starts on first use, or after boot if containers already exist. The first user is not added to the `docker` group. It can read logs and use serial ports, GPIO, I2C and SPI devices without sudo. Diagnostic commands such as `ifconfig` also work directly, but changing network settings may need sudo.

### 7.3 Startup Messages

Use the serial console to investigate startup messages. Confirm the cause on the device before dismissing a warning.

| Message | Meaning and action |
| --- | --- |
| `RTC lost power, using firmware build time until synchronized` | Wait for network time after power loss. Check the RTC supply if the clock repeatedly loses time after synchronization and writeback. |
| `Use random MAC address` | Check the module identity record and run `ip link` to identify the address assigned to each interface. |
| `Direct firmware load for j722s-mcu-r5f0_0-fw failed` (or `main`) | If you need that core, check the firmware file name and path in Section 10.1. |
| `of_irq_parse_pci: failed with rc=-22` | Check the PCIe endpoint and its interrupt mode. Verify the drive with `lsblk` before relying on NVMe storage. |

The Core67-EVM uses a PCF8563-compatible JSM8563T on MCU_I2C0 at `0x51` (`/dev/rtc0`). The on-chip RTC is `/dev/rtc1`. The board has no backup battery and loses time when power is removed.

At boot, Linux reads `rtc0`. If the time is invalid after power loss, the system starts at the firmware build time. Once online, chrony synchronizes the system clock and the kernel periodically writes it back to `rtc0` while synchronized. For time-sensitive applications, ensure network access and confirm synchronization with `chronyc tracking`. Check both clocks with `date -u` and `sudo hwclock --show --utc --rtc /dev/rtc0`.

U-Boot has networking disabled. It reads the serial number and Ethernet addresses from eMMC boot0 or boot1 and passes them to Linux. A board without a valid record continues to start normally.

---

## 8. System Updates

Use [RAUC](https://rauc.io/) with a signed bundle for your target release. The example uses V1.0.1-dev1. `rauc install` writes to the inactive slot. Reboot separately to activate it.

```bash
sudo rauc install /path/to/Core67-V1.0.1-dev1.raucb
sudo reboot
```

After the restart, check the active slot and its status:

```bash
sudo rauc status
```

> **Note:** `sudo somctl update <bundle>` is an optional shortcut. It runs `rauc install` and also adds the result to the audit log. `sudo somctl status` shows the firmware version and the RAUC status together. RAUC checks the signature, product and version with either command.

The new slot is confirmed only when setup is complete, the mounts work and dm-verity is healthy. After three unconfirmed attempts, the next boot returns to the previous slot. The shared loader and user data are not rolled back.

- The default policy rejects firmware older than the running version. SDFLASH does not apply this limit.
- An older standalone SD system cannot install the `.raucb` file directly.
- The shared loader is replaced only when the bundle has a higher `LOADER_VERSION`. To replace an older loader that has the same version suffix, back up your data and reinstall with SDFLASH.

To upgrade V1.0.0 to a build with OP-TEE device keys, keep the original signing chain. The PKCS#11 trusted application is embedded in BL32, so use a fresh `OUT` for a full build and increase the loader version. After updating, run `tr -d '\0' < /proc/device-tree/chosen/u-boot,version` on the board to check the running loader.

### 8.1 Factory Reset

The V1.0.0 release lacks this feature. Use an eMMC A/B build that includes the reset command and matching initramfs. Run `sudo somctl factory-reset --help` to check availability safely.

> **Data loss.** Back up your files off the board and remove the SDFLASH card. A reset reformats `/userdata`. It removes local accounts, network settings, SSH host keys, installed software, Docker data and all other changes in the writable layer. Both firmware slots, `/persist` and `/audit` are kept. This operation does not securely erase the device.

Wait for the current slot to be confirmed and all updates to finish. Sign in as an administrator on the board to request a reset.

```bash
sudo somctl factory-reset
```

Press Enter to cancel. Enter `y` to confirm and reboot immediately. The system checks the slot and the original filesystem UUID, consumes the request and formats the partition before mounting it. Leave power connected until setup finishes. If startup fails, verify that `/persist` is mounted and `/persist/.som-factory-reset` is absent before writing new data. A pending file could trigger a reset on the next boot.

Follow [First Login](#71-first-login) on a trusted network or the serial console. The original `sysconfig.txt` is normally gone, so the default account is `debian` and you must change the initial password. Check the new SSH fingerprint on the console before reconnecting. Run `sudo somctl audit` and look for `factory-reset result=done` for this boot. A request alone does not confirm success. A `cancelled` result means the request was withdrawn. If you see `failed`, check the partitions and audit log before retrying.

A reset preserves [device keys and certificates in OP-TEE](#95-device-keys-and-certificates-in-op-tee). The first account created after a reset can sign with those keys. Revoke device credentials on the server and follow your key retirement procedure before transferring or retiring a device.

---

## 9. Security Configuration

### 9.1 Policy

Edit [security.toml](configs/security.toml), or set `POLICY` to a local copy. It is signed as part of the system initramfs.

| Section | Controls |
| --- | --- |
| `[ota]` | Downgrade policy: `current`, `minimum` or `none` |
| `[audit]` | Access event logging |
| `[ssh]` | SSH password login. Test public key and serial login before disabling it. |
| `[account]` | Password length, character classes and login lockout |
| `[provision]` | Factory provisioning, not available yet |

Audit events are written to the journal and `/audit/som.log`. The log rotates at 1 MiB and keeps 16 files. sudo command arguments are omitted.

### 9.2 Signing Keys

For a custom build, set `KEYS` to a directory outside the repository and check it before building:

```bash
export KEYS=/path/to/som-keys
python3 -IB scripts/sdk-security.py check --keys "$KEYS"
```

| Path under `KEYS` | Purpose |
| --- | --- |
| `boot/custMpk.key`, `boot/custMpk.crt` | Boot chain and SPL. RSA-4096, exponent 65537. |
| `fit/som.key`, `fit/som.crt` | System and installer FIT. Use a separate RSA-4096 pair. |
| `optee/ta-public.pem` | OP-TEE trusted application public key. RSA-3072 or 4096, exponent 65537. |
| `ota/signer.key`, `ota/signer.crt`, `ota/keyring.pem` | RAUC signing key, certificate and trusted certificates |

Use different keys for each purpose. Set the directory mode to 0700 and private key modes to 0600 or 0400. Never upload private keys, factory records or a full output directory.

The [sdk-security.py](scripts/sdk-security.py) tool also provides:

- `init-dev`: create a separate TI development profile. It uses `fit/custMpk.key` and `fit/custMpk.crt`.
- `init-test`: create independent 30-day test credentials.

### 9.3 Replace Keys on Deployed Systems

- **RAUC**: First ship an update signed by the old key that trusts both certificates. Verify the new signature and rollback before removing the old certificate.
- **FIT**: Both slots share one loader, so a normal update rejects a different FIT public key.
- **Boot root**: A locked device always requires the key already fused into the chip.

### 9.4 Factory Provisioning

Factory provisioning is not available for the AM6734 yet, and the build refuses to enable it. The images contain the TI firmware for devices that are not locked (type HS-FS). They do not start on a locked device.

> **Warning:** Locking a device is irreversible. Do not program eFuses with other tools to use these images.

### 9.5 Device Keys and Certificates in OP-TEE

Use the Core67-EVK eMMC A/B development build `V1.0.1-dev1` with loader `2025.01-core67-1.0.1`. V1.0.0 includes OP-TEE but does not provide `tee-key`. Test on a trusted network. On an unlocked chip, use only test keys.

In a Core67-EVK test, the board upgraded from V1.0.0 in slot A to V1.0.1-dev1 in slot B and confirmed the new slot. The existing account needed membership in `tee`. Encrypted import, on-board key generation, signing, verification, certificate storage and renewal passed. Both curl and the C client returned HTTP 200 over mutual TLS. The server rejected connections without a client certificate. After a normal reboot, both keys still signed and mutual TLS returned HTTP 200 again.

```text
Linux application (curl)
  ├─ ca.crt          → verify the server certificate
  ├─ certificate URI → OpenSSL reads the device certificate from OP-TEE for the server
  └─ client-01.pem   → OpenSSL → PKCS#11 → OP-TEE signs with the private key
                                            └─ tee-supplicant stores ciphertext in /persist/tee
```

`client-01.pem` contains a private key reference. Copying it cannot back up the private key. OP-TEE requests device key material through TI-SCI to protect objects in `/persist/tee`. This build does not use RPMB and cannot prevent replay of old data.

**Before starting, check access on the board as `debian`.** Initial setup adds the first account to the `tee` group, including after a factory reset. An OTA update preserves existing accounts and group memberships.

```bash
getent group tee
id debian
id -nG
systemctl is-active tee-supplicant
```

- If `getent` prints nothing, the `tee` group is missing. Stop here if the group is missing or the service is not `active`. An administrator should check the firmware and loader versions, run `mountpoint /persist` and inspect `sudo systemctl status tee-supplicant`. The service creates a missing group at startup. Keep access to `/dev/tee0` restricted.
- If `id debian` lists `tee` and `id -nG` does not, the current session needs a fresh login. If both list `tee`, go to step 1.
- Only if the group exists, `id debian` lacks `tee` and this account is explicitly authorized should an administrator run the following command on the board.

```bash
sudo usermod -aG tee debian
```

After a group change, log out and sign in again as `debian`. For SSH, open a new connection. Run `id -nG` again and check that it lists `tee`.

> **Access risk.** Both `root` and members of `tee` can sign with all application keys on the board, replace certificates and delete keys. Grant access only to trusted accounts. The first account created after a factory reset also gains access to retained keys.

**1. Computer, terminal 1, regular user.** Install OpenSSL 3 and the OpenSSH client. Copy the example files from [filesystem/tee-examples](filesystem/tee-examples) into an empty directory only you can access. Run one command there. Throughout this section replace `192.0.2.1` with the computer's address and `192.0.2.2` with the board's address.

Linux terminal

```bash
bash test-server.sh 192.0.2.1
```

Windows Command Prompt (Git for Windows includes OpenSSL)

```bat
test-server.bat 192.0.2.1
```

Leave the server running when you see `Waiting for the device`. Allow TCP port 8443 from the board. The script generates test credentials in `certs`. Keep `ca.key` and `server.key` on the computer.

**2. Computer, terminal 2, regular user, same directory.** In Windows Command Prompt or a Linux terminal, verify the SSH host fingerprint and check the board before sending a private key. The first `tee-key list` initializes the device token if needed.

```bash
ssh debian@192.0.2.2 "tee-key status && tee-key list"
```

Check that the service is `active` and `client-01` is absent from the key list. Transfer the test identity once. Run one line at a time and stop on error.

```bash
ssh debian@192.0.2.2 "mkdir -m 700 tee-demo /dev/shm/tee-demo"
scp certs/device.key debian@192.0.2.2:/dev/shm/tee-demo/
scp certs/device.crt certs/ca.crt update-cert.sh debian@192.0.2.2:tee-demo/
ssh debian@192.0.2.2
```

**3. Board, `debian` account.** Import the temporary key from `/dev/shm`, remove the board's plaintext copy, verify the key pair and store the single device certificate. The computer retains its test key. Import accepts unencrypted PEM or DER keys for EC P-256, P-384, P-521 and RSA 2048, 3072, 4096.

```bash
cd ~/tee-demo &&
tee-key import client-01 /dev/shm/tee-demo/device.key &&
shred -u /dev/shm/tee-demo/device.key &&
tee-key test client-01 device.crt &&
tee-key cert client-01 device.crt &&
tee-key list
```

The `client-01` row should end in `certificate`. If import fails, remove the temporary plaintext copy from `/dev/shm/tee-demo`. Never reimport an existing key. If only its certificate is missing, confirm the identity and run `tee-key test client-01 device.crt && tee-key cert client-01 device.crt` in `~/tee-demo`.

**4. Board, `debian` account.** Read the certificate from OP-TEE and pass it to curl for mutual TLS. This version of curl cannot use the certificate URI directly with `--cert`. If an older OpenSSL configuration is still active after an upgrade, first run `export OPENSSL_CONF=/etc/ssl/openssl-tee.cnf` in this terminal.

```bash
cd ~/tee-demo && openssl x509 -in 'pkcs11:token=device;object=client-01;type=cert' |
  curl -sS --cacert ca.crt --cert /dev/stdin --key client-01.pem \
  -o /dev/null -w '%{http_code}\n' https://192.0.2.1:8443/
```

Expect `200`. In the same board terminal, try connecting without client credentials.

```bash
curl -sS --cacert ca.crt -o /dev/null -w '%{http_code}\n' https://192.0.2.1:8443/
```

The server should reject the connection with `certificate required`. Press Ctrl+C in terminal 1 to stop the server. Next time start it in the same directory and repeat step 4. Use a separate directory and identity for each board.

**Optional C client.** Keep the test server running or restart it in the original directory. On a Debian 13 arm64 development machine with GCC, `libcurl4-openssl-dev` and `libssl-dev`, run these commands as a regular user from [filesystem/tee-examples](filesystem/tee-examples). The standard board image lacks a compiler.

```bash
gcc -Wall -O2 https-tee.c -o https-tee -lcurl -lcrypto &&
scp https-tee debian@192.0.2.2:tee-demo/
```

On the board as `debian`, pass the HTTPS URL, server CA, key name and private key reference, in that order.

```bash
cd ~/tee-demo && ./https-tee https://192.0.2.1:8443/ ca.crt client-01 client-01.pem
```

[https-tee.c](filesystem/tee-examples/https-tee.c) reads the certificate from OP-TEE by URI and passes it to libcurl in memory. It uses `client-01.pem` for signing. Expect `OP-TEE certificate: client-01` followed by `HTTP 200`.

**Renew a certificate.** On the board as `debian`, work in `~/tee-demo`. Confirm the new identity and permissions on the server. Save the single new PEM device certificate as `new.crt`. The test CA signs both server and client certificates. For deployment, pass the trusted client CA to this script.

```bash
bash update-cert.sh client-01 new.crt ca.crt device.crt
```

The script checks the trust chain, validity, purpose, key pair and previous certificate. It saves the old certificate as `device.crt.bak`, stores the new certificate, reads it back by URI and updates `device.crt` after comparison. Reload the application and retest. `tee-key cert` itself removes the previous certificate before writing and skips the key pair check. If interrupted, keep the backup and check both copies.

**Other options.** On the board, `tee-key new client-02 /CN=device-02` generates a private key and signing request. Use `tee-key csr client-02 /CN=device-02 -o renew.csr` to renew. For encrypted import, run `tee-key transport` on the board. Verify the transport public key and copy it to a Linux computer. Run `bash tee-encrypt transport.pem certs/device.key device.enc`, then transfer `device.enc` back to that board for `import`. Run `tee-key` for the full command list.

A [factory reset](#81-factory-reset) preserves the keys and certificates stored in OP-TEE. To keep using this identity, restore the references, CA and application settings. Revoke the identity on the server before transferring ownership. `tee-key reset` permanently erases the entire secure store.

---

## 10. Hardware Reference

This table describes the software configuration. Confirm the module revision, the carrier revision and the connectors before attaching equipment.

| Function | Configuration |
| --- | --- |
| Memory | 1 GiB LPDDR4 at `0x80000000` |
| Storage | `mmc0` eMMC, `mmc1` SD card, `mmc2` SDIO Wi-Fi. SD cards and USB sticks can use FAT32, exFAT or ext4. |
| Debug console | UART0, `ttyS2`, 115200 8N1 |
| Serial ports | Eight RS-485 ports on `ttyS0`, `ttyS1` and `ttyS3` to `ttyS8`. `ttyS5` and `ttyS8` switch direction automatically. The others use active-low RTS. |
| Ethernet | `ethernet0` is the 10/100/1000 Mbps RGMII port. `ethernet1` connects to the five-port switch at 100 Mbps. Check the interface names with `ip link`. |
| CAN | Six CAN FD ports. Device tree aliases `can0`–`can3` select the four on-chip controllers and `can4`–`can5` select the two SPI controllers. Verify Linux numbering with `ls -l /sys/class/net/can*/device`. |
| Wireless | RTL8821CS, SDIO Wi-Fi. Its Bluetooth part shares UART0 with the debug console on the EVM and is not enabled. |
| Cellular | USB modem support for EC200M, EC200S and EC200G |
| Display | 1024×600 LVDS panel |
| Touch | Optional I2C touch panel |
| USB | One USB 3.0 Type-A host port. The USB 2.0 host is wired to the Mini PCIe slot of the cellular modem. |
| PCIe | M.2 slot for an NVMe drive, Gen3 x1 |
| Audio | TLV320AIC3106 headphone and microphone |
| SPI | SPI NOR flash on SPI0 |
| RTC | JSM8563T (`rtc0`), SoC RTC (`rtc1`) |
| Watchdog | The R5 SPL requests a hold on the PMIC watchdog. Linux starts the SoC watchdog with a 60-second runtime setting. A hang before that point may require a power cycle. |
| Real-time cores | Two Cortex-R5F cores for your firmware, through remoteproc and RPMsg. See Section 10.1. |
| Not enabled | DSI display, cameras and the second LVDS output |

J1.37 (GPIO0_29) and J1.39 (GPIO0_30) also select BOOTMODE14 and BOOTMODE15 respectively. Ensure the carrier preserves their strap levels during reset.

Suspend is not supported. A driver or running service does not prove that an interface works. Test each required interface on the target carrier.

### 10.1 Run Firmware on a Real-Time Core

Two Cortex-R5F cores are free for your firmware. Build it with the TI MCU+ SDK for J722S.

| Core | Name | Firmware started at boot | DDR for firmware load segments |
| --- | --- | --- | --- |
| MCU R5F | `79000000.r5f` | `j722s-mcu-r5f0_0-fw` | `0xa1100000` to `0xa13effff` and `0xa1400000` to `0xa1ffffff` |
| MAIN R5F | `78400000.r5f` | `j722s-main-r5f0_0-fw` | `0xa2100000` to `0xa2ffffff` |

Linux reserves the first MiB of each core’s DDR area at `0xa1000000` and `0xa2000000` for DMA. The cores share 28 MiB from `0xa5000000` through `0xa6bfffff`. The TI device manager runs on `78000000.r5f` and its ELF places the stacks at `0xa0ffac00` through `0xa0ffffff`. Leave the device manager core and the separate 64 KiB reserved area at `0xa13f0000` through `0xa13fffff` untouched.

> **Warning** — Check each DDR load segment against the table, including its end address. Runtime writes outside the allocated ranges can corrupt other firmware or Linux.

1. Find the core. The number after `remoteproc` can differ:

   ```bash
   grep . /sys/class/remoteproc/remoteproc*/name
   ```
2. Copy the firmware and start it. This example uses `remoteproc2`:

   ```bash
   sudo cp my-firmware.xer5f /lib/firmware/
   echo my-firmware.xer5f | sudo tee /sys/class/remoteproc/remoteproc2/firmware
   echo start | sudo tee /sys/class/remoteproc/remoteproc2/state
   ```
3. Check that `state` shows `running`, then read the log of the firmware:

   ```bash
   cat /sys/class/remoteproc/remoteproc2/state
   sudo cat /sys/kernel/debug/remoteproc/remoteproc2/trace0
   ```
4. Stop the core:

   ```bash
   echo stop | sudo tee /sys/class/remoteproc/remoteproc2/state
   ```

To start firmware at each boot, save it in `/lib/firmware` under the name in the table. To exchange messages with Linux, use RPMsg. Load `rpmsg_ctrl` and `rpmsg_char` for access from an application.

The image ships without firmware for the two application cores. A core stays `offline` if its default file is missing at boot. For automatic startup, check the filename, symlink target and file availability at boot.

Before running a J722S IPC echo example, check its memory map and synchronize only with running peers. Repeated synchronization requests to inactive peers can fill a mailbox and stall later restarts. Core67 has no C75 cores. Linux uses MCU_UART0 as `ttyS1` (RS-485 P7). Disable logging on that UART in the example to avoid concurrent access.

---

## 11. Standalone SD Development Image

Core67 does not have the older image that runs Debian directly from the SD card. Use the A/B firmware in Section 5. This section only builds and checks the components, without images.

### 11.1 Build the Components

```bash
export JOBS=4
export OUT="$PWD/out/build-1"
bash scripts/build-bsp.sh
(cd "$OUT" && sha256sum --check --quiet components.sha256)
```

---

## 12. Local Checks and Releases

Run the tests and preview both changelogs before opening a PR:

```bash
/usr/bin/python3 -B -m unittest discover -s tests -v
/usr/bin/python3 -B scripts/changelog.py --preview --ref HEAD --output out/notes
cat out/notes/CHANGELOG.en.md
cat out/notes/CHANGELOG.zh.md
```

| Workflow | Purpose |
| --- | --- |
| [CI](.github/workflows/ci.yml) | Checks commits, runs tests, previews changelogs and builds the components. |
| [Release image](.github/workflows/release.yml) | Builds a version tag from source, generates both changelogs and publishes the release. A manual run only builds a candidate. |
| [Record board test](.github/workflows/record-board-test.yml) | Adds the board test result of a published image. |

Use an English conventional commit title, such as `fix(boot): check the module identity`. A passing CI run does not authorize a release.

See also the [TI source baseline](VENDOR_BASELINE.md) and [third-party notices](THIRD-PARTY-NOTICES.md).

---

## 13. Troubleshooting

| Symptom | What to check |
| --- | --- |
| Output or compiler directory already exists | Reuse the compiler. Choose a new `OUT` or `BUILD_DIR` for the build. |
| Wrong compiler target | Check the full `CROSS_COMPILE` path, including the final hyphen. |
| Cortex-R5F compiler is missing | Install both compilers with `setup-toolchain.sh`, or set `CROSS_COMPILE_R5`. |
| Development input is missing or rejected | Check network access or compare the cached files with the pinned digests. |
| Kernel option is missing | Check the fragment and the option's dependencies in the generated `linux/.config`. |
| Device tree, memory or module mismatch | Run a full build with a new `OUT`. |
| Base archive is rejected | Compare its digest with `filesystem/debian/base.sha256`. |
| Enabled unit list differs | Review the service change, then update `filesystem/debian/enabled-units.list`. |
| SDFLASH card is ignored | Check the loader version and boot medium on the serial console, then see Section 5.5. |
| `can't stop rproc: -16` | Check that the remote firmware acknowledges the stop request. Save its trace and the kernel log before restarting the board. |
