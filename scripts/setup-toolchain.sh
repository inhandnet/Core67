#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Install the pinned Arm GNU compilers into a new directory: one for the
# Cortex-A53 cores and one for the boot loader of the Cortex-R5F. GCC 13 is the
# series of the TI SDK. The compilers of the SDK itself only work in the
# directory where the 2.4 GB SDK was installed, so they are not used.
set -euo pipefail
umask 077

die() { printf 'setup-toolchain: %s\n' "$*" >&2; exit 1; }

if (( $# < 1 )) || [[ $1 != /* ]]; then
    die 'usage: setup-toolchain.sh /absolute/new-directory [local-archive.tar.xz ...]'
fi
target=${1%/}
shift
[[ -n $target && ! -e $target && ! -L $target ]] || die "target exists: $target"
version=13.3.rel1
declare -A sha256=(
    [aarch64-none-linux-gnu]=322f0b4482fc0d9fa0bb468134841f08d8c554c54ff5aa29a13a7a24bf7e1eb5
    [arm-none-eabi]=95c011cee430e64dd6087c75c800f04b9c49832cc1000127a92a97f9c8d83af4
)

# Stage on the same filesystem and install only after all checks succeed.
parent=$(dirname -- "$target")
mkdir -p -- "$parent"
stage=$(mktemp -d -- "$parent/.arm-gnu.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir "$stage/install"
for triple in aarch64-none-linux-gnu arm-none-eabi; do
    name=arm-gnu-toolchain-$version-x86_64-$triple
    archive="$stage/$triple.tar.xz"
    for file in "$@"; do
        if [[ ${file##*/} == "$name.tar.xz" ]]; then
            [[ -f $file ]] || die "local compiler archive is missing: $file"
            cp -- "$file" "$archive"
        fi
    done
    if [[ ! -e $archive ]]; then
        curl -q --fail --location --silent --show-error --proto '=https' \
            --proto-redir '=https' --retry 3 --connect-timeout 30 --max-time 900 \
            --output "$archive" "https://developer.arm.com/-/media/Files/downloads/gnu/$version/binrel/$name.tar.xz"
    fi
    printf '%s  %s\n' "${sha256[$triple]}" "$archive" | sha256sum --check --status - ||
        die "compiler archive SHA-256 mismatch: $name"
    tar --no-same-owner -xJf "$archive" -C "$stage/install"
    rm -- "$archive"
    compiler="$stage/install/$name/bin/$triple-gcc"
    [[ -x $compiler && $("$compiler" -dumpmachine) == "$triple" ]] || die "unexpected compiler target: $name"
    [[ $("$compiler" -dumpfullversion) == "${version%.rel*}".* ]] || die "unexpected compiler version: $name"
done
mv -T -n -- "$stage/install" "$target"
[[ ! -e $stage/install ]] || die "target appeared during installation: $target"
printf '%s\n' "$target/arm-gnu-toolchain-$version-x86_64-aarch64-none-linux-gnu/bin/aarch64-none-linux-gnu-gcc"
