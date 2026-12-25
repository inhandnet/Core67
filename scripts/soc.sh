# SPDX-License-Identifier: Apache-2.0
# Inputs of the J722S loader. Sourced by the build scripts from the repository root.
uboot="$PWD/board-support/ti-u-boot-2025.01+git"
fw="$PWD/board-support/prebuilt-images/j722s-evm"
ddr="$uboot/arch/arm/dts/k3-j722s-ddr-core67-lp4-1gb-3733.dtsi"

# The R5 SPL initializes the memory and starts the TI firmware. Both are pinned.
check_loader_inputs() {
    sha256sum --check --quiet - <<SUM
77ebd74ba0a87acfd1baac71f8852a740f2981eb1f820d1be082bf5474633034  $fw/ti-sysfw/ti-fs-firmware-j722s-hs-fs-enc.bin
a8a38ec69cb5709a74e906adc32f13b8853c3830bd4ea835d971a4b3a6df0bbf  $fw/ti-sysfw/ti-fs-firmware-j722s-hs-fs-cert.bin
017fa5cc85df190a141b72d66a3a92940d2a80da8b71bc3f396f950ed40b34f3  $fw/ti-dm/j722s/ipc_echo_testb_mcu1_0_release_strip.xer5f
0dd98980349b8271e4623ba93e7073f781ac6c8262a9ee9516f5a4655b66ddb5  $ddr
SUM
}

# setup-toolchain.sh installs the compiler for the Cortex-R5F next to the main one,
# in a directory of the same name except for the target.
r5_prefix() {
    local prefix=${CROSS_COMPILE_R5:-}
    if [[ -z $prefix ]]; then
        : "${CROSS_COMPILE:?set CROSS_COMPILE}"
        prefix=${CROSS_COMPILE//aarch64-none-linux-gnu/arm-none-eabi}
    fi
    [[ $("${prefix}gcc" -dumpmachine 2> /dev/null) == arm* ]] ||
        { echo "Missing Cortex-R5F compiler: set CROSS_COMPILE_R5" >&2; return 1; }
    printf '%s\n' "$prefix"
}
