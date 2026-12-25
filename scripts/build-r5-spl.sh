#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Build the first stage loader for the Cortex-R5F. The U-Boot scripts call this.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/soc.sh
o=$(realpath -m "${1:?empty output directory}")
version=${2:-}
if [[ -e $o/.config ]]; then echo 'Use a fresh output directory.' >&2; exit 2; fi
prefix=$(r5_prefix)
export GIT_CEILING_DIRECTORIES="$PWD/board-support" KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=local
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-1767225600}
build=(make -C "$uboot" O="$o" ARCH=arm CROSS_COMPILE="$prefix" -j"${JOBS:-6}")
if [[ -n ${R5_SYSROOT:-} ]]; then build+=("CC=${prefix}gcc --sysroot=$R5_SYSROOT"); fi
"${build[@]}" j722s_evm_r5_defconfig
"$uboot/scripts/config" --file "$o/.config" --set-str LOCALVERSION "$version" -d LOCALVERSION_AUTO
"${build[@]}" olddefconfig
grep -Fx CONFIG_SOM_PMIC_WDT_HOLD=y "$o/.config"
"${build[@]}" spl/u-boot-spl.bin
