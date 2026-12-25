#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Collect the checked images, changelogs and metadata of one release.
# usage: VER=Vx.y.z release-files.sh BUILD_DIR NEW_OUTPUT
set -euo pipefail
: "${VER:?}"
build=$(realpath -e "$1")
out=$2
images="$build/package/images"
[[ ! -e $out ]] || { echo "already exists: $out" >&2; exit 1; }
(cd "$images" && sha256sum --check --quiet SHA256SUMS)
python3 -B scripts/changelog.py --version "$VER" --output "$out"
cp "$images"/Core67-SDFLASH-"$VER"-*.img.xz "$images/Core67-$VER.raucb" "$out/"
# The installer already carries the compressed eMMC image.
burn=$(basename "$images"/Core67-BURN-"$VER"-*.img)
mcopy -n -i "$build/package/installer.img@@1048576" "::$burn.xz" "$out/"
xz -dc "$out/$burn.xz" | cmp - "$images/$burn"
cp "$build/root/rootfs.packages.tsv" "$out/Core67-$VER-packages.tsv"
# Keep the vendor terms together with redistributable binary releases.
{
    printf 'Core67 %s\nCorresponding BSP source: https://github.com/inhandnet/Core67/tree/%s\n' \
        "$VER" "$(git rev-parse HEAD)"
    for notice in THIRD-PARTY-NOTICES.md LICENSE LICENSES/LICENSE.ti \
        board-support/optee-os-4.7.0+git/LICENSE \
        board-support/trusted-firmware-a-2.13+git/docs/license.rst \
        board-support/ti-linux-kernel-6.12.57+git-ti/{COPYING,LICENSES/preferred/GPL-2.0,LICENSES/exceptions/Linux-syscall-note} \
        board-support/ti-u-boot-2025.01+git/Licenses/{README,*.txt}; do
        test -s "$notice"
        printf '\n--- %s ---\n\n' "$notice"
        cat "$notice"
    done
} > "$out/Core67-$VER-notices.txt"
chmod 644 "$out"/*
python3 -B scripts/release.py assets --version "$VER" --folder "$out" \
    --raw-size "$(stat -c %s "$build/package/installer.img")"
(cd "$out" && sha256sum --check SHA256SUMS)
