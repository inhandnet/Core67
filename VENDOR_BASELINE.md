# Vendor baseline and board-specific changes

Core67 V1.0.0 uses [TI Processor SDK Linux for J722S, 11.02.02.05](https://www.ti.com/tool/download/PROCESSOR-SDK-LINUX-J722S/11.02.02.05)
for the AM6734. The source is the installed `board-support/` tree from
`ti-processor-sdk-linux-adas-j722s-evm-11_02_02_05-Linux-x86-Install.bin`.
The installer SHA-256 is `39e30cb85272d48af90a53b7215cdf784b8dff0b415aeac1e152517a306a3342`.

## Source provenance

The kit includes changes on top of the Git revisions listed below. In particular,
TI applies device tree changes to Linux and U-Boot and security fixes to OP-TEE.
The imported files retain those changes. The `patches/series` files in the
respective source directories describe the patches already applied by TI.

| Component | Git revision in the installed SDK |
| --- | --- |
| Linux 6.12.57 | `ca77f7291a4f1c5f6927fee4e47282b03a39ebfd` |
| U-Boot 2025.01 | `4ca322ca563a21cccad8c9ba65e386b9fd34dd16` |
| TF-A 2.13 | `e0c4d3903b382bf34f552af53e6d955fae5283ab` |
| OP-TEE 4.7.0 | `a9690ae39995af36a31b7a4f446f27ea0787e3a4` |

To review the board changes in this repository, locate the import and compare it with the current tree.

```bash
base=$(git log -1 --format=%H --fixed-strings --grep='sync(vendor): import TI J722S Processor SDK Linux 11.02.02.05' -- board-support)
test -n "$base" && git diff --stat "$base" HEAD -- board-support
```

The build uses Arm GNU Toolchain 13.3.Rel1, which
[setup-toolchain.sh](scripts/setup-toolchain.sh) downloads from Arm. The SDK itself comes with GCC 13.4.0.
Its compilers are not part of this repository.

The import excludes nested Git metadata, empty directories, development keys,
test certificates and key fixtures, including the bundled mbedTLS test suite.
[prepare-dev-inputs.sh](scripts/prepare-dev-inputs.sh) checks the public
development inputs against pinned digests outside the source tree. These inputs
are for evaluation only.

## TI firmware

The two HS-FS system firmware files and the device manager come from this
same SDK's `board-support/prebuilt-images/`. Their repository paths are
relative to `board-support/prebuilt-images/j722s-evm/`.
[soc.sh](scripts/soc.sh) verifies all three digests before packaging.

| File | SHA-256 |
| --- | --- |
| `ti-sysfw/ti-fs-firmware-j722s-hs-fs-enc.bin` | `77ebd74ba0a87acfd1baac71f8852a740f2981eb1f820d1be082bf5474633034` |
| `ti-sysfw/ti-fs-firmware-j722s-hs-fs-cert.bin` | `a8a38ec69cb5709a74e906adc32f13b8853c3830bd4ea835d971a4b3a6df0bbf` |
| `ti-dm/j722s/ipc_echo_testb_mcu1_0_release_strip.xer5f` | `017fa5cc85df190a141b72d66a3a92940d2a80da8b71bc3f396f950ed40b34f3` |

The SDK's `licenses/j722s_evm/` lists recipe versions `11.02.05` for
`ti-sci-fw` and `11.02.15` for `ti-dm-fw`. The device manager binary contains
`11.2.2-REL.MCUSDK.11.02.02.01`. Record the runtime firmware versions from
the serial console during board validation. See the [license notices](THIRD-PARTY-NOTICES.md).

## Board adaptations

| Component | Changes |
| --- | --- |
| Linux | Separate Core67-EVM and installer trees. Configure the EVM RGMII PHY for RX delay only. Enable PREEMPT_RT with TI's `ti_rt.config`. Resume the UART before taking its lock, handle an optional touchscreen and support the EC200G modem. Apply eMMC workarounds for i2312 and i2478 and wait after PCIe Gen3 training. Resume the PMIC bus before the power-off trigger. Leave the two application Cortex-R5F cores offline without a message when their firmware is not installed, and keep user space from stopping the core of the TI device manager. Do not look up a legacy interrupt for the PCIe Root Port of the EVM, which uses MSI. Skip the time of the EVM clock after a loss of power. |
| U-Boot | Use the J722S EVM entry points for the Core67 memory and MMC setup. Describe the TF-A and OP-TEE reservations in the control tree. Enable early PMIC access and hold its watchdog in the R5 SPL. Report the boot medium, pass module identity to Linux and check GPT and signed FIT images for A/B boot. Pass a random KASLR seed from OP-TEE to Linux. The host tool uses `fit_check_sign -s` for the certificate-wrapped firmware and control tree, and its usual OS mode for Linux and the installer. |
| TF-A | Build BL31 from the supplied source with the SDK version in the build string. |
| OP-TEE | Omit the OTP programming PTA for this target. Limit DDR registration to the module bank via `CFG_SOM_DDR_SIZE`. Build BL32 from `tee-pager_v2.bin`. |

## Memory and storage

The R5 SPL uses `k3-j722s-ddr-core67-lp4-1gb-3733.dtsi` for the fitted 1 GiB
LPDDR4 at 3733 MT/s. A different memory size or type needs a matching loader.
The bank starts at `0x80000000`. The EVM device tree reserves the following fixed ranges. It also requests a 256 MiB reusable CMA pool with a dynamic address.

| User | DDR range, inclusive | Size |
| --- | --- | --- |
| TF-A | `0x80000000` to `0x8007ffff` | 512 KiB |
| OP-TEE | `0x9e800000` to `0x9fffffff` | 24 MiB, including 4 MiB shared |
| TI device manager | `0xa0000000` to `0xa0ffffff` | 16 MiB |
| MCU R5F | `0xa1000000` to `0xa13effff` and `0xa1400000` to `0xa1ffffff` | 16 MiB minus the 64 KiB reserved area |
| Core67 guard area (former device manager stacks) | `0xa13f0000` to `0xa13fffff` | 64 KiB |
| MAIN R5F | `0xa2000000` to `0xa2ffffff` | 16 MiB |
| Shared by MCU and MAIN R5F | `0xa5000000` to `0xa6bfffff` | 28 MiB |

The J722S 11.02.02.05 device manager ELF places its stacks at
`0xa0ffac00` through `0xa0ffffff`. The 64 KiB area in the MCU address
range remains reserved independently of the device manager's ELF layout.
The first MiB in each application R5F range is for DMA. Keep firmware load
segments out of the DMA and device manager ranges. See the
[real-time core guide](README.md#101-run-firmware-on-a-real-time-core).

MMC0 uses an eight-bit bus for the nominal 8 GB eMMC. The MMC driver detects
the capacity at runtime. The Core67 trees limit eMMC operation to HS200.
