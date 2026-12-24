#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Offline development build only. Never use these fixtures for production trust.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
source scripts/soc.sh
out=$(realpath -m "${OUT:-$PWD/out}")
obj="$out/uboot"
boot="$out/boot"
keys="$out/fixtures"
[[ "$out/" != "$PWD/board-support/"* && ! -L $boot && ! -L $obj ]]
for file in tiboot3.bin tispl.bin u-boot.img; do
    [[ ! -e $boot/$file && ! -L $boot/$file ]] || { echo "Use fresh build outputs." >&2; exit 2; }
done
for file in "$boot"/{bl31,bl32}.bin "$obj"/{dts/dt.dtb,u-boot-nodtb.bin,spl/u-boot-spl.bin} \
            "$obj-r5"/{dts/dt.dtb,spl/u-boot-spl.bin} "$keys"/custMpk.{key,crt}; do
    [[ -f $file && -s $file && ! -L $file ]] || { echo "Missing or invalid input: $file" >&2; exit 2; }
done
# TI and upstream U-Boot publish the .key and .pem names as the same blob.
[[ $(git hash-object --no-filters "$keys/custMpk.key") == adba378c80085350d4f79523eae11b6139111f32 &&
   $(git hash-object --no-filters "$keys/custMpk.crt") == 01bd64aae577f87d2d0d1e4f737cd6715a8d59e1 ]] ||
    { echo "Unexpected development fixture." >&2; exit 2; }
check_loader_inputs
cmp "$boot/bl31.bin" "$out/tfa/k3/lite/release/bl31.bin"
cmp "$boot/bl32.bin" "$out/optee/core/tee-pager_v2.bin"
grep -Fxq CFG_TEE_CORE_LOG_LEVEL=1 "$out/optee/conf.mk"
grep -Fxq CONFIG_K3_OPTEE_LOAD_ADDR=0x9e800000 "$obj/.config"
python3 -I scripts/check-uboot.py "$obj" AM6734
python3 -I scripts/pack_loader.py "$out" "$boot" --keys "$keys"
