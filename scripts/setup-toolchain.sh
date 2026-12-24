#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Install the pinned Arm GNU compilers into a new directory: one for the
# Cortex-A53 cores and one for the boot loader of the Cortex-R5F.
set -euo pipefail
umask 077

die() { printf 'setup-toolchain: %s\n' "$*" >&2; exit 1; }

if (( $# < 1 )) || [[ $1 != /* ]]; then
    die 'usage: setup-toolchain.sh /absolute/new-directory [local-archive.tar.xz ...]'
fi
target=${1%/}
shift
[[ -n $target && ! -e $target && ! -L $target ]] || die "target exists: $target"
version=15.2.rel1
declare -A sha256=(
    [aarch64-none-linux-gnu]=9a685b335bd709d683a8c782253c37e8c36c10e6924e59e39d4769b02132eb43
    [arm-none-eabi]=597893282ac8c6ab1a4073977f2362990184599643b4c5ee34870a8215783a16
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
    [[ $("$compiler" -dumpfullversion) == 15.2.* ]] || die "unexpected compiler version: $name"
done
mv -T -n -- "$stage/install" "$target"
[[ ! -e $stage/install ]] || die "target appeared during installation: $target"
printf '%s\n' "$target/arm-gnu-toolchain-$version-x86_64-aarch64-none-linux-gnu/bin/aarch64-none-linux-gnu-gcc"
