#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Build U-Boot into the output directory and the R5 SPL into "<output>-r5".
set -euo pipefail
U=$(realpath "${1:?U-Boot source}")
O=$(realpath -m "${2:?empty output directory}")
chip=${3:?AM6734}
case "$chip" in AM6734) ;; *) exit 2;; esac
if [[ -e $O/.config ]]; then echo 'Use a fresh output directory.' >&2; exit 2; fi
export GIT_CEILING_DIRECTORIES="$(dirname "$U")" KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=local
export SOURCE_DATE_EPOCH=1767225600
build=(make -C "$U" O="$O" ARCH=arm CROSS_COMPILE="${CROSS_COMPILE:?cross compiler prefix}" -j"${JOBS:-6}")
if [[ -n ${AARCH64_SYSROOT:-} ]]; then build+=("CC=${CROSS_COMPILE}gcc --sysroot=$AARCH64_SYSROOT"); fi
"${build[@]}" j722s_evm_a53_defconfig
"${build[@]}" u-boot.bin spl/u-boot-spl.bin
bash "$(dirname "$0")/build-r5-spl.sh" "$O-r5"
