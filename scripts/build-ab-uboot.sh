#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")/.."
u="$PWD/board-support/ti-u-boot-2025.01+git"
o="${OUT:?}/uboot"
loader=${LOADER_VERSION:-1.0.0}
[[ $loader =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
export GIT_CEILING_DIRECTORIES="$PWD/board-support" KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=local
build=(make -C "$u" O="$o" ARCH=arm CROSS_COMPILE="${CROSS_COMPILE:?}" -j"${JOBS:-6}")
if [[ -n ${AARCH64_SYSROOT:-} ]]; then build+=("CC=${CROSS_COMPILE}gcc --sysroot=$AARCH64_SYSROOT"); fi
"${build[@]}" j722s_evm_a53_defconfig
"$u/scripts/config" --file "$o/.config" --set-str LOCALVERSION "-core67-$loader" -d LOCALVERSION_AUTO -e SOM_AB -e SPL_FIT_SIGNATURE -e SPL_RSA -e SPL_RSA_VERIFY -e LZ4 \
    -d BOOTSTD -d EFI_LOADER -d CMD_BOOTEFI_SELFTEST -e USE_BOOTCOMMAND \
    --set-str BOOTCOMMAND startup --set-val BOOTDELAY -2 --set-str ENV_SOURCE_FILE som-ab \
    -d ENV_IS_NOWHERE -e ENV_IS_IN_MMC -e SYS_REDUNDAND_ENVIRONMENT -e ENV_WRITEABLE_LIST \
    -e ENV_ACCESS_IGNORE_FORCE -e PARTITION_TYPE_GUID -e SYS_CONSOLE_IS_IN_ENV -e SYS_DEVICE_NULLDEV \
    --set-val ENV_SIZE 0x2000 --set-val ENV_OFFSET 0x40000 --set-val ENV_OFFSET_REDUND 0x60000
case ${SOM_PROVISION:-0} in
    0) ;;
    1) echo 'Factory provisioning is not available for this processor yet' >&2; exit 1 ;;
    *) echo 'Invalid provisioning profile' >&2; exit 1 ;;
esac
"${build[@]}" olddefconfig
! grep -Eq '^CONFIG_(SOM_PROVISION|CMD_FUSE|CMD_FUSE_WRITEBUFF|K3_FUSE)=y' "$o/.config" || exit 1
for opt in NO_NET SOM_AB SPL_FIT_SIGNATURE SPL_RSA_VERIFY FIT_SIGNATURE ENV_IS_IN_MMC SYS_REDUNDAND_ENVIRONMENT ENV_WRITEABLE_LIST PARTITION_TYPE_GUID LZ4; do
    grep -Fx "CONFIG_$opt=y" "$o/.config"
done
"${build[@]}" u-boot.bin spl/u-boot-spl.bin
bash scripts/build-r5-spl.sh "$o-r5" "-core67-$loader"
