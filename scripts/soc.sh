# SPDX-License-Identifier: Apache-2.0
# Inputs of the J722S loader. Sourced by the build scripts from the repository root.
uboot="$PWD/board-support/ti-u-boot-2026.01+git"
fw="$PWD/board-support/prebuilt-images/j722s-evm"
ddr="$uboot/arch/arm/dts/k3-j722s-ddr-core67-lp4-1gb-3733.dtsi"

# The R5 SPL initializes the memory and starts the TI firmware. Both are pinned.
check_loader_inputs() {
    sha256sum --check --quiet - <<SUM
5e99c9b715f50b8b9d8e17ced06b0e198fecb8040d4d0ee55233ad6eeedabd87  $fw/ti-sysfw/ti-fs-firmware-j722s-hs-fs-enc.bin
78e7b201d3099caeda67d5e609b909068fe98e7413e712408859bea6c26352a8  $fw/ti-sysfw/ti-fs-firmware-j722s-hs-fs-cert.bin
412e2805a03d2057f5570e47320e81df7db04a3f6ebe91c7044622a5f134e096  $fw/ti-dm/j722s/ipc_echo_testb_mcu1_0_release_strip.xer5f
0dd98980349b8271e4623ba93e7073f781ac6c8262a9ee9516f5a4655b66ddb5  $ddr
SUM
}

# setup-toolchain.sh installs the compiler for the Cortex-R5F next to the main one.
r5_prefix() {
    local prefix=${CROSS_COMPILE_R5:-}
    if [[ -z $prefix ]]; then
        prefix=$(dirname -- "${CROSS_COMPILE:?set CROSS_COMPILE}")/../..
        prefix=$(realpath -m -- "$prefix")/arm-gnu-toolchain-15.2.rel1-x86_64-arm-none-eabi/bin/arm-none-eabi-
    fi
    [[ -x ${prefix}gcc ]] || { echo "Missing Cortex-R5F compiler: ${prefix}gcc" >&2; return 1; }
    printf '%s\n' "$prefix"
}
