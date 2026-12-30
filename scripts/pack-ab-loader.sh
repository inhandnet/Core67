#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Pack the A/B loader with external keys and a pinned FIT verification DTB.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
source scripts/soc.sh
out=$(realpath -e "${OUT:?}")
obj="$out/uboot"
boot="$out/boot"
package=$(realpath -e "${PACKAGE:?}")
fit_label=$(python3 -IB scripts/sdk-security.py fit-name --keys "$KEYS")
grep -qx CONFIG_SPL_FIT_SIGNATURE=y "$obj/.config"
grep -qx CONFIG_SOM_AB=y "$obj/.config"
test "$(fdtget "$package/control.dtb" "/signature/key-$fit_label" required)" = conf
mkdir "$package/loader"
check_loader_inputs
python3 -IB scripts/check-uboot.py "$obj" AM6734
cmp "$boot/bl31.bin" "$out/tfa/k3/lite/release/bl31.bin"
cmp "$boot/bl32.bin" "$out/optee/core/tee-pager_v2.bin"
grep -Fxq CFG_TEE_CORE_LOG_LEVEL=1 "$out/optee/conf.mk"
# Image-only builds must not reuse a loader from before the embedded token.
if ! grep -Fxq CFG_EARLY_TA=y "$out/optee/conf.mk" ||
   ! test -s "$out/optee/ta/pkcs11/fd02c9da-306c-48c7-a49c-bbd827ae86ee.stripped.elf"; then
    echo 'The loader lacks the built-in PKCS#11 application. Run a full build with a fresh OUT.' >&2
    exit 1
fi
grep -Fxq CONFIG_K3_OPTEE_LOAD_ADDR=0x9e800000 "$obj/.config"

# Repacking with another TA public key requires rebuilding BL32.
check=$(mktemp)
trap 'rm -f "$check"' EXIT
python3 -IB board-support/optee-os-4.7.0+git/scripts/pem_to_pub_c.py --prefix ta_pub_key \
    --key "$KEYS/optee/ta-public.pem" --out "$check"
cmp "$check" "$out/optee/core/ta_pub_key.c" || { echo 'TA key changed, run a full build' >&2; exit 1; }
python3 -I scripts/pack_loader.py "$out" "$package/loader" --keys "$(realpath -e "${KEYS:?}/boot")" \
    --control-dtb "$package/control.dtb"
