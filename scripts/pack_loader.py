#!/usr/bin/python3
# SPDX-License-Identifier: Apache-2.0
"""Pack tiboot3.bin, tispl.bin and u-boot.img, then compare every embedded component.

All intermediate files, including the links to external keys, stay in a temporary directory.
Make's permissive options for missing blobs are not used.
"""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SDK = Path(__file__).resolve().parents[1]
SRC = SDK / "board-support/ti-u-boot-2025.01+git"
FW = SDK / "board-support/prebuilt-images/j722s-evm"
KEYDIR = Path("arch/arm/mach-k3/keys")


def table(image):
    rows = []
    for line in Path(str(image) + ".map").read_text().splitlines()[1:]:
        position, _, size, name = line.split()
        rows.append((int(position, 16), int(size, 16), name))
    return rows


def part(data, rows, name):
    entries = [(pos, size) for pos, size, key in rows if key == name]
    if len(entries) != 1:
        sys.exit("Invalid map entry: " + name)
    start, length = entries[0]
    if length <= 0 or start + length > len(data):
        sys.exit("Invalid map range: " + name)
    return data[start:start + length]


def verify(image, sources):
    data = image.read_bytes()
    rows = table(image)
    if part(data, rows, image.name) != data:
        sys.exit("Incorrect image size: " + image.name)
    for name, source in sources.items():
        if part(data, rows, name) != source.read_bytes():
            sys.exit("Embedded component differs: " + name)
    if image.name == "u-boot.img":
        for node in ("uboot", "fdt-0"):
            value = subprocess.check_output(
                ["fdtget", "-t", "bx", image, "/images/" + node + "/hash", "value"], text=True)
            expected = bytes(int(b, 16) for b in value.split())
            if hashlib.sha512(part(data, rows, node)).digest() != expected:
                sys.exit("FIT digest mismatch: " + node)
    print(image.name, len(data), hashlib.sha256(data).hexdigest(), "checked", *sources)


def binman(work, obj, tree, keys, dtb, extra=()):
    work.mkdir()
    (work / KEYDIR).mkdir(parents=True)
    for ext in ("key", "crt", "pem"):
        source = keys / ("custMpk." + ("key" if ext == "pem" else ext))
        (work / KEYDIR / ("custMpk." + ext)).symlink_to(source)
    (work / "u-boot.dtb").write_bytes(tree.read_bytes())
    env = dict(PATH=os.environ["PATH"], HOME=str(work), TMPDIR=str(work), LANG="C", TZ="UTC",
               SOURCE_DATE_EPOCH="1767225600", PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH=str(obj / "scripts/dtc/pylibfdt"))
    command = [SRC / "tools/binman/binman", "--toolpath", obj / "tools", "build", "-u",
               "-d", "u-boot.dtb", "-O", ".", "-m", "-I", ".", "-I", obj, "-I", SRC,
               "-I", SRC / "board/ti/j722s", "-I", FW,
               "-a", "of-list=" + dtb, "-a", "default-dt=" + dtb, "-a", "spl-dtb=y", *extra]
    result = subprocess.run(command, cwd=work, env=env, stderr=subprocess.STDOUT, stdout=subprocess.PIPE)
    sys.stdout.buffer.write(result.stdout)
    sys.stdout.flush()
    if result.returncode or any(word in result.stdout.lower() for word in (b"missing", b"fake blob")):
        sys.exit("Binman did not produce a complete result")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="component directory of the build")
    parser.add_argument("dest", type=Path, help="existing directory for the three images")
    parser.add_argument("--keys", type=Path, required=True, help="directory with custMpk.key and custMpk.crt")
    parser.add_argument("--control-dtb", type=Path, help="U-Boot tree with the FIT key, for the A/B loader")
    args = parser.parse_args()
    out, dest, keys = (p.resolve(strict=True) for p in (args.out, args.dest, args.keys))
    r5, a53, boot = out / "uboot-r5", out / "uboot", out / "boot"
    control = (args.control_dtb or a53 / "dts/dt.dtb").resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="binman-", dir=out) as tmp:
        first, second = Path(tmp) / "r5", Path(tmp) / "a53"
        binman(first, r5, r5 / "dts/dt.dtb", keys, "k3-j722s-r5-evm")
        binman(second, a53, control, keys, "ti/k3-j722s-evm",
               ("-a", f"atf-bl31-path={boot}/bl31.bin", "-a", f"tee-os-path={boot}/bl32.bin"))
        nodtb = a53 / "spl/u-boot-spl-nodtb.bin"
        # The R5 SPL puts the device tree right behind this part and needs it aligned.
        if nodtb.stat().st_size % 8:
            sys.exit("The size of the A53 SPL is not a multiple of 8 bytes")
        verify(first / "tiboot3.bin", {
            "u-boot-spl": r5 / "spl/u-boot-spl.bin",
            "tifs-enc.bin": FW / "ti-sysfw/ti-fs-firmware-j722s-hs-fs-enc.bin",
            "sysfw-data.bin": first / "combined-tifs-cfg.bin",
            "tifs-cert.bin": FW / "ti-sysfw/ti-fs-firmware-j722s-hs-fs-cert.bin",
            "dm-data.bin": first / "combined-dm-cfg.bin"})
        verify(second / "tispl.bin", {
            "atf-bl31": boot / "bl31.bin", "tee-os": boot / "bl32.bin",
            "ti-dm": FW / "ti-dm/j722s/ipc_echo_testb_mcu1_0_release_strip.xer5f",
            "u-boot-spl-nodtb": nodtb,
            **({} if args.control_dtb else {"u-boot-spl-dtb": a53 / "spl/dts/dt-spl.dtb"})})
        verify(second / "u-boot.img", {"blob": a53 / "u-boot-nodtb.bin", "blob-ext": control})
        if args.control_dtb:
            # U-Boot must carry a required signature that the tree of the SPL accepts.
            data = (second / "tispl.bin").read_bytes()
            trusted = dest.parent / "spl-control.dtb"
            trusted.write_bytes(part(data, table(second / "tispl.bin"), "u-boot-spl-pubkey-dtb"))
            if subprocess.check_output(["fdtget", trusted, "/signature/key-custMpk", "required"]).strip() != b"conf":
                sys.exit("missing SPL required key")
            subprocess.run([a53 / "tools/fit_check_sign", "-s", "-f", second / "u-boot.img", "-k", trusted], check=True)
        for image in (first / "tiboot3.bin", second / "tispl.bin", second / "u-boot.img"):
            with (dest / image.name).open("xb") as output:
                output.write(image.read_bytes())
            if args.control_dtb:
                (dest.parent / (image.name + ".map")).write_bytes(Path(str(image) + ".map").read_bytes())


if __name__ == "__main__":
    main()
