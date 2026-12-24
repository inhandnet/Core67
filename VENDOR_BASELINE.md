# Vendor baseline and board-specific changes

Core67 uses the sources of TI Processor SDK Linux RT 12.01.00.05 for the AM62L, the same versions as
[Core62L](https://github.com/inhandnet/Core62L). Their device trees and drivers for the J722S family cover the AM6734.
The first commit of this repository that contains `board-support` holds the sources without any change, so
`git log -- board-support` shows every later one.

| Component | Public source |
| --- | --- |
| Linux RT 6.18.38 | [ti-linux-kernel](https://github.com/TexasInstruments/ti-linux-kernel) `8933766be737ed2cabb9466fce497b8bc8c1ce21`, tag cicd.wrynose.202607100005 |
| U-Boot 2026.01 | [ti-u-boot](https://github.com/TexasInstruments/ti-u-boot) `5fb29434232110fb5a176136086d26ecb299932e`, tag 12.01.00.05 |
| TF-A 2.15 | [arm-trusted-firmware](https://github.com/TexasInstruments/arm-trusted-firmware) `b54338ab6ee648bb9bef2e9dab7550a9a1d11d54` |
| OP-TEE 4.10.0 | [optee_os](https://github.com/OP-TEE/optee_os) `753afbbee1682f5d16fd30e87b31058a4fd4f4b8` |
| TI system firmware 11.02.13 | [ti-linux-firmware](https://github.com/TexasInstruments/ti-linux-firmware) `8fe6c3d6cab73545d14e8c0969d19c8d434843fe` |
| TI device manager 11.02.00.30 | [ti-linux-firmware](https://github.com/TexasInstruments/ti-linux-firmware) `ebd86725adc666941e26b35d76e12212862f4b97` |

Some upstream files are left out: signing keys and certificates for tests, the mbedTLS test suites, empty submodule
directories, and self-tests of the kernel that an ignore rule excludes. No other file differs. The build fetches two
digest-pinned public development keys outside the source tree.

| Component | Changes |
| --- | --- |
| Linux | One k3-j722s-evm.dts for the carrier and the module, and a module-only tree for the installer. Driver changes shared with Core62L: quieter messages, one locking fix, the Quectel EC200G modem and a touch panel that may be absent. An eMMC erratum (i2312) and the wait after PCIe Gen3 link training. The PMIC driver resumes its I2C bus before the board is switched off. The kernel fragments stay outside the vendor tree. |
| U-Boot | Reuses the EVM file names for the device tree, configurations, board Kconfig and environment. The A/B boot flow, the module identity and the checks of partition tables and FIT images are shared with Core62L. The R5 SPL gets the LPDDR4 table of the module and holds the watchdog of the PMIC. The loader images are signed. |
| TF-A | None. |
| OP-TEE | Leaves out the OTP programming PTA for this platform in plat-k3/conf.mk. Limits DDR registration to the 1 GiB module when CFG_SOM_DDR_SIZE is set. Uses the source-built tee-pager_v2.bin. |
| TI firmware | None. All three files are checked against pinned SHA-256 values before assembly. |

See [notices](THIRD-PARTY-NOTICES.md) for the licenses.

## Memory and storage

The R5 SPL initializes the memory before any other device tree is used. The file
k3-j722s-ddr-core67-lp4-1gb-3733.dtsi in the U-Boot tree has the values for the fitted 1 GiB LPDDR4 at 3733 MT/s.
They come from the TI register configuration tool. Do not use a loader for another memory size or type. U-Boot, SPL,
OP-TEE and Linux use a single 1 GiB bank starting at 0x80000000. TF-A uses the first 512 KiB, OP-TEE 24 MiB from
0x9e800000 and the device manager 16 MiB from 0xa0000000 and 64 KiB from 0xa13f0000 for its stacks. The EVM device
tree reserves about 33 MiB more for the two other Cortex-R5F cores and their shared memory. The first of them must not
use the 64 KiB of the device manager.

The fitted eMMC is nominally 8 GB. MMC0 uses an eight-bit bus and the MMC driver detects the capacity at runtime.
