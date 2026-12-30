# Components and licensing

The root [Apache-2.0 license](LICENSE) covers original project scripts,
configuration and documentation unless marked otherwise. Each upstream component
retains its own terms, copyright notices and file-specific exceptions.

| Source under `board-support/` | License entry point |
| --- | --- |
| `ti-linux-kernel-6.12.57+git-ti` | [COPYING](board-support/ti-linux-kernel-6.12.57+git-ti/COPYING) and [LICENSES/](board-support/ti-linux-kernel-6.12.57+git-ti/LICENSES/), including the syscall exception |
| `ti-u-boot-2025.01+git` | [Licenses/README](board-support/ti-u-boot-2025.01+git/Licenses/README) and individual SPDX notices |
| `trusted-firmware-a-2.13+git` | [license.rst](board-support/trusted-firmware-a-2.13+git/license.rst) and component-specific notices |
| `optee-os-4.7.0+git` | [LICENSE](board-support/optee-os-4.7.0+git/LICENSE) and component-specific notices |

The [vendor baseline](VENDOR_BASELINE.md) identifies TI Processor SDK Linux
for J722S 11.02.02.05, the included source revisions and the board changes.
Upstream development credentials and test fixtures are unsuitable for
deployment. Never use them to authenticate a production release. External
toolchains, Debian packages and binary images have separate terms.
Redistribution of each item requires its own provenance and license review.
A release must include the corresponding notices, software inventory and a
verified route to corresponding sources.

## TI system firmware and device manager

The two J722S HS-FS files under `prebuilt-images/j722s-evm/ti-sysfw` and
the device manager under `prebuilt-images/j722s-evm/ti-dm` are distributed
unchanged, only for use with TI devices. TI supplies the same
[LICENSE.ti](LICENSES/LICENSE.ti) in both `licenses/j722s_evm/ti-sci-fw/`
and `licenses/j722s_evm/ti-dm-fw/` in the SDK. It specifies the binary
distribution and reverse engineering restrictions. Include the complete
notice and license with any permitted binary distribution.

## OP-TEE

This build compiles OP-TEE from source. For an OP-TEE binary distribution
include the complete Linaro notice in
[LICENSE](board-support/optee-os-4.7.0+git/LICENSE) and all other applicable
notices. The TI firmware files and OP-TEE use separate licenses.

## A/B OpenSSL provider

Debian 13 supplies the OP-TEE client packages and the stock OpenSSL
`pkcs11-provider`. The A/B overlay also contains `pkcs11-tee.so` for ARM64.
This separate module is built from [Debian pkcs11-provider 1.0-3](https://sources.debian.org/src/pkcs11-provider/1.0-3/)
with the [local change](filesystem/pkcs11-provider/keep-public-keys-out.patch)
that keeps external public keys out of the token. Preserve the
[Debian copyright notice](filesystem/pkcs11-provider/copyright), the
[Apache-2.0 license](LICENSE) and the change notice when redistributing.
See the [build notes and checksum](filesystem/pkcs11-provider) for the
overlay binary. The release package list describes Debian packages only.
