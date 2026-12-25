#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cross-check the 1 GiB configuration in the generated boot and OS artifacts."""
from pathlib import Path
import re
import struct
import subprocess
import sys

from elftools.elf.elffile import ELFFile

BASE, SIZE = 0x80000000, 0x40000000
TEE, TEE_SIZE = 0x9e800000, 0x1400000
SDK = Path(__file__).resolve().parents[1] / "board-support"
DDR = SDK / "ti-u-boot-2025.01+git/arch/arm/dts/k3-j722s-ddr-core67-lp4-1gb-3733.dtsi"
FW = SDK / "prebuilt-images/j722s-evm"


def need(value, reason):
    if not value:
        raise ValueError(reason)


def check_tee(path):
    with path.open("rb") as f:
        elf = ELFFile(f)
        need(elf["e_machine"] == "EM_AARCH64" and elf.little_endian and elf.elfclass == 64
             and elf["e_entry"] == TEE, "BL32 target")
        banks = []
        for s in elf.get_section_by_name(".symtab").iter_symbols():
            if s.name.endswith("phys_ddr_overall") and s["st_size"]:
                need(s["st_size"] == 32, "unknown OP-TEE DDR descriptor layout")
                section = elf.get_section(s["st_shndx"])
                offset = s["st_value"] - section["sh_addr"]
                need(0 <= offset <= section.data_size - 32, "DDR descriptor offset")
                banks.append(struct.unpack_from("<QQ", section.data(), offset + 16))
        need(banks == [(BASE, SIZE)], "unexpected OP-TEE DDR banks")
        loads = [p for p in elf.iter_segments() if p["p_type"] == "PT_LOAD"]
        need(loads and all(TEE <= p["p_paddr"] < p["p_paddr"] + p["p_memsz"]
                          <= TEE + TEE_SIZE for p in loads), "BL32 load range")


def get(tree, node, key, fmt="s"):
    return subprocess.check_output(["fdtget", "-t", fmt, tree, node, key], text=True).strip()


def check_dt(tree):
    need(get(tree, "/memory@80000000", "reg", "x") == "0 80000000 0 40000000", "DT memory range")
    mmc = get(tree, "/aliases", "mmc0")
    need(mmc.endswith("/mmc@fa10000") and get(tree, mmc, "status") == "okay" and
         get(tree, mmc, "bus-width", "u") == "8" and get(tree, mmc, "non-removable", "x") == "",
         "eMMC controller")


def check_ddr(tree):
    """The register table in the tree of the R5 SPL is the pinned one of this module."""
    values = dict(re.findall(r"^#define (DDRSS_\w+) (\w+)$", DDR.read_text(), re.M))
    node = "/bus@f0000/memory-controller@f300000"
    for part in ("CTL", "PI", "PHY"):
        rows = sorted((int(m[1]), int(v, 0)) for k, v in values.items()
                      if (m := re.fullmatch(rf"DDRSS_{part}_(\d+)_DATA", k)))
        need([i for i, _ in rows] == list(range(len(rows))) and len(rows) > 300, "DDR table " + part)
        found = [int(v, 16) for v in get(tree, node, f"ti,{part.lower()}-data", "x").split()]
        need(found == [v for _, v in rows], "R5 SPL uses other DDR values: " + part)
    need([int(v, 16) for v in get(tree, node, "ti,ddr-freq1", "x").split()] == [int(values["DDRSS_PLL_FREQUENCY_1"])],
         "DDR frequency")


def check_dm(trees, firmware):
    """Linux must not use any memory of the device manager, in any of our device trees."""
    with firmware.open("rb") as f:
        used = [(p["p_paddr"], p["p_paddr"] + p["p_memsz"]) for p in ELFFile(f).iter_segments()
                if p["p_type"] == "PT_LOAD" and p["p_paddr"] >= BASE]
    need(used, "device manager without memory")
    for name in ("k3-j722s-evm.dtb", "k3-j722s-core67.dtb"):
        ranges = []
        for node in subprocess.check_output(["fdtget", "-l", trees / name, "/reserved-memory"], text=True).split():
            path = "/reserved-memory/" + node
            if "no-map" in subprocess.check_output(["fdtget", "-p", trees / name, path], text=True).split():
                cell = [int(v, 16) for v in get(trees / name, path, "reg", "x").split()]
                ranges.append((cell[1], cell[1] + cell[3]))
        # Preserve the Core67 guard area independently of DM segment placement.
        # The current J722S DM stacks fit inside its main allocation.
        need((0xa13f0000, 0xa1400000) in ranges, f"{name} missing MCU guard area")
        for start, end in used:
            need(any(a <= start and end <= b for a, b in ranges),
                 f"{name} does not reserve device manager memory {start:#x}-{end:#x}")


def check(out):
    linux, uboot, first, boot, tee = (out / name for name in ("linux", "uboot", "uboot-r5", "boot", "optee"))
    check_tee(tee / "core/tee.elf")
    check_ddr(first / "spl/dts/dt-spl.dtb")
    for file, part, source in [("tiboot3.bin", None, first / "spl/u-boot-spl.bin"),
                               ("tispl.bin", "bl31.bin", out / "tfa/k3/lite/release/bl31.bin"),
                               ("tispl.bin", "bl32.bin", tee / "core/tee-pager_v2.bin"),
                               ("tispl.bin", None, FW / "ti-dm/j722s/ipc_echo_testb_mcu1_0_release_strip.xer5f")]:
        data = source.read_bytes()
        need(data and (not part or (boot / part).read_bytes() == data) and
             (boot / file).read_bytes().count(data) == 1, "boot payload mismatch " + source.name)
    dtb = linux / "arch/arm64/boot/dts/ti/k3-j722s-evm.dtb"
    for tree in (dtb, uboot / "dts/dt.dtb", uboot / "spl/dts/dt-spl.dtb", first / "spl/dts/dt-spl.dtb"):
        check_dt(tree)
    cfg = dict(line.split("=", 1) for line in (uboot / ".config").read_text().splitlines()
               if line.startswith("CONFIG_"))
    need(cfg["CONFIG_OF_SYSTEM_SETUP"] == "y", "TI system FDT fixups")

    def value(key):
        return int(cfg["CONFIG_" + key], 0)

    # This K3 release reads the carveout sizes from the control tree.
    def carveout(name, address, size):
        node = f"/reserved-memory/{name}@{address:x}"
        for tree in (dtb, uboot / "dts/dt.dtb"):
            need(get(tree, node, "reg", "x") == f"0 {address:x} 0 {size:x}", node)
            need(get(tree, node, "no-map", "x") == "", node + " no-map")

    start, size = value("K3_ATF_LOAD_ADDR"), 0x80000
    carveout("tfa", BASE, size)
    carveout("optee", TEE, TEE_SIZE + 0x400000)
    need(start == BASE and start + size == value("SPL_TEXT_BASE") and
         0 < (boot / "bl31.bin").stat().st_size <= size, "TF-A carveout")
    need(value("K3_OPTEE_LOAD_ADDR") == TEE,
         "OP-TEE carveout")
    conf = (tee / "conf.mk").read_text().replace(" ", "").splitlines()
    need({f"CFG_TZDRAM_START={TEE:#010x}", f"CFG_TZDRAM_SIZE={TEE_SIZE:#010x}",
          f"CFG_SHMEM_START=({TEE:#010x}+{TEE_SIZE:#010x})", "CFG_SHMEM_SIZE=0x00400000"} <= set(conf),
         "OP-TEE secure and shared ranges")
    # Everything that U-Boot loads must stay clear of the reserved ranges.
    reserved = []
    for name in subprocess.check_output(["fdtget", "-l", dtb, "/reserved-memory"], text=True).split():
        if "@" in name:
            cell = [int(v, 16) for v in get(dtb, "/reserved-memory/" + name, "reg", "x").split()]
            reserved.append((cell[1], cell[1] + cell[3], name))
            need(BASE <= cell[1] and cell[1] + cell[3] <= BASE + SIZE, "reserved range outside of the memory: " + name)
    reserved.sort()
    check_dm(linux / "arch/arm64/boot/dts/ti", FW / "ti-dm/j722s/ipc_echo_testb_mcu1_0_release_strip.xer5f")
    need(all(a[1] <= b[0] for a, b in zip(reserved, reserved[1:])), "overlapping reserved ranges")
    env = (uboot / "include/generated/environment.h").read_text()

    def address(key):
        return int(re.search(r"\\0" + key + r"=(0x[a-fA-F0-9]+)\\0", env)[1], 16)

    image = linux / "arch/arm64/boot/Image"
    with image.open("rb") as f:
        offset, size, flags = struct.unpack_from("<QQQ", f.read(64), 8)
    if cfg.get("CONFIG_SOM_AB") == "y":
        load, tree = address("kernel_addr_r"), address("fdt_addr_r")
        need(load == 0x82400000 and tree == 0x84f00000 and
             load + max(size, image.stat().st_size) <= address("ramdisk_addr_r") == 0x84000000,
             "FIT load addresses")
    else:
        load, tree = address("loadaddr"), address("fdtaddr")
    need(flags & 8 and (load - offset) % (2 << 20) == 0 and size > 0, "Linux Image header")
    ranges = sorted([(load, load + max(size, image.stat().st_size), "Linux"),
                     (tree, tree + dtb.stat().st_size + (1 << 20), "FDT"), *reserved])
    need(all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])) and ranges[-1][1] <= BASE + SIZE,
         "Linux Image or FDT placement")
    print("PASS 1 GiB R5 SPL DDR table, OP-TEE, SPL, U-Boot, Linux and 8-bit eMMC controller")
    print("Static layout only. No boot or storage capacity test.")


if __name__ == "__main__":
    try:
        check(Path(sys.argv[1]))
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit("FAIL: " + str(exc))
