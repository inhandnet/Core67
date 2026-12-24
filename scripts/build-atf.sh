#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")/.."
src="$PWD/board-support/trusted-firmware-a-2.15+git"
out=$(realpath -m "${OUT:-$PWD/out}")
export SOURCE_DATE_EPOCH=1767225600
obj="$out/tfa"
mkdir -p "$obj" "$out/boot"
make -C "$src" -j"${JOBS:-4}" ARCH=aarch64 CROSS_COMPILE="${CROSS_COMPILE:?set CROSS_COMPILE}" \
  BUILD_BASE="$obj" PLAT=k3 K3_PM_SYSTEM_SUSPEND=1 TARGET_BOARD=lite SPD=opteed \
  BUILD_STRING=12.01.00.05
bin="$obj/k3/lite/release/bl31.bin"
test -s "$bin"
install -m 0644 "$bin" "$out/boot/bl31.bin"
