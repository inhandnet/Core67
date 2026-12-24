# Components and licensing

The root [Apache-2.0 license](LICENSE) covers original project scripts,
configuration and documentation unless marked otherwise. Each upstream component
retains its own terms, copyright notices and file-specific exceptions.

| Source under board-support | License entry point |
| --- | --- |
| ti-linux-kernel-6.18.38+git-ti-rt | COPYING and LICENSES/, including the syscall exception |
| ti-u-boot-2026.01+git | Licenses/ and individual SPDX notices |
| trusted-firmware-a-2.15+git | license.rst and component-specific notices |
| optee-os-4.10.0+git | LICENSE and component-specific notices |

The [vendor baseline](VENDOR_BASELINE.md) names the public commit of each
source. The board changes reuse the EVM entry points. Upstream development
credentials and test fixtures are unsuitable for deployment. Never use them
to authenticate a release. The external toolchains, firmware, Debian packages
and binary images have separate terms. Redistribution of each item requires
its own provenance and license review. A release must include the
corresponding notices, software inventory, and a verified route to
corresponding sources.

## TI System Firmware 11.02.13 and TI Device Manager 11.02.00.30

The two J722S ti-fs-firmware files under prebuilt-images/j722s-evm/ti-sysfw
and the device manager under prebuilt-images/j722s-evm/ti-dm are distributed
unchanged, only for use with TI devices. See
[LICENSE.ti](LICENSES/LICENSE.ti) for all conditions, including the binary
distribution and reverse engineering restrictions. Include the complete
notice and license with any permitted binary distribution. See the upstream
[firmware inventory](https://github.com/TexasInstruments/ti-linux-firmware/blob/8fe6c3d6cab73545d14e8c0969d19c8d434843fe/WHENCE).

## OP-TEE

This build compiles OP-TEE from source. For an OP-TEE binary distribution
include the complete Linaro notice in
[LICENSE](board-support/optee-os-4.10.0+git/LICENSE) and all other applicable
notices. The TI firmware files and OP-TEE use separate licenses.
