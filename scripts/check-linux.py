#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a compiled Core67 Linux DTB with fdtget, without booting a board."""

import argparse
from pathlib import Path
import subprocess
import sys


def require(actual, expected, field):
    if actual != expected:
        raise ValueError(f"{field}: expected {expected!r}, got {actual!r}")


def check(tree, installer=False):
    def read(*args):
        result = subprocess.run(["fdtget", *args], text=True, capture_output=True)
        if result.returncode:
            raise ValueError(f"fdtget {' '.join(args)}: {result.stderr.strip()}")
        return result.stdout.strip()

    def string(node, key):
        return read("-t", "s", tree, node, key)

    def cells(node, key):
        return [int(v) for v in read("-t", "u", tree, node, key).split()]

    def expect(node, key, value):
        getter = string if isinstance(value, str) else cells
        require(getter(node, key), value, f"{node} {key}")

    def status(node):
        # Without this a misspelled node would count as enabled.
        properties = read("-p", tree, node).split()
        return string(node, "status") if "status" in properties else "okay"

    def alias(name, node):
        expect("/aliases", name, node)
        require(status(node), "okay", node + " status")

    def switched(node, on):
        require(status(node), "okay" if on else "disabled", node + " status")

    children = lambda node: read("-l", tree, node).split()
    memory = [n for n in children("/") if n.startswith("memory@") or n == "memory"]
    require(memory, ["memory@80000000"], "RAM nodes")
    expect("/memory@80000000", "device_type", "memory")
    expect("/memory@80000000", "reg", [0, 0x80000000, 0, 0x40000000])
    if installer:
        expect("/", "model", "InHand Core67 (core only)")
        expect("/", "compatible", "inhand,core67 ti,j722s")
        require(sorted(read("-p", tree, "/aliases").split()), ["mmc0", "mmc1", "serial2"], "installer aliases")
    else:
        expect("/", "model", "InHand Core67 on Core67-EVM")
        expect("/", "compatible", "inhand,core67-evm inhand,core67 ti,j722s")
    expect("/firmware/optee", "compatible", "linaro,optee-tz")
    expect("/firmware/optee", "method", "smc")
    switched("/firmware/optee", True)
    # TF-A, OP-TEE and the device manager run from these ranges.
    ranges = [("tfa@80000000", 0x80000000, 0x80000), ("optee@9e800000", 0x9e800000, 0x1800000),
              ("memory@a0000000", 0xa0000000, 0x100000), ("memory@a0100000", 0xa0100000, 0xf00000),
              ("memory@a13f0000", 0xa13f0000, 0x10000)]
    if not installer:  # The firmware of the application cores and their shared memory
        ranges += [("memory@a1000000", 0xa1000000, 0x100000), ("memory@a1100000", 0xa1100000, 0x2f0000),
                   ("memory@a1400000", 0xa1400000, 0xc00000), ("memory@a2000000", 0xa2000000, 0x100000),
                   ("memory@a2100000", 0xa2100000, 0xf00000), ("memory@a5000000", 0xa5000000, 0x1c00000)]
    for name, start, size in ranges:
        expect("/reserved-memory/" + name, "reg", [0, start, 0, size])
        expect("/reserved-memory/" + name, "no-map", [])
    cpus = sorted(n for n in children("/cpus") if n.startswith("cpu@"))
    require(cpus, [f"cpu@{i}" for i in range(4)], "CPU nodes")
    cluster = "/cpus/cpu-map/cluster0"
    require(sorted(children(cluster)), [f"core{i}" for i in range(4)], "CPU map")
    for i, name in enumerate(cpus):
        node = "/cpus/" + name
        require(status(node), "okay", node + " status")
        expect(node, "compatible", "arm,cortex-a53")
        expect(node, "reg", [i])
        expect(f"{cluster}/core{i}", "cpu", cells(node, "phandle"))

    bus = "/bus@f0000"
    uart = bus + "/serial@2800000"
    alias("serial2", uart)
    expect("/chosen", "stdout-path", uart)
    require("kaslr-seed" in read("-p", tree, "/chosen").split(), False, "static KASLR seed")
    hosts = [("fa10000", 8), ("fa00000", 4)]
    if not installer:
        hosts.append(("fa20000", 4))
    for i, (address, width) in enumerate(hosts):
        mmc = f"{bus}/mmc@{address}"
        alias(f"mmc{i}", mmc)
        expect(mmc, "bus-width", [width])
        expect(mmc, "no-1-8-v" if i == 1 else "non-removable", [])
        if i == 1:
            expect(mmc, "max-frequency", [50000000])
    # Erratum i2478: this eMMC controller has no HS400 mode.
    require("mmc-hs400-1_8v" in read("-p", tree, bus + "/mmc@fa10000").split(), False, "eMMC HS400")

    # One watchdog, which becomes watchdog0. Blocks that the AM6734 lacks stay off.
    require(status(bus + "/watchdog@e000000"), "okay", "watchdog0 status")
    require(cells(bus + "/watchdog@e000000", "assigned-clock-parents")[1:], [125, 4], "watchdog0 clock")
    for name in ("watchdog@e010000", "watchdog@e020000", "watchdog@e030000", "watchdog@e0f0000",
                 "gpu@fd80000", "video-codec@30210000", "e5010@fd20000"):
        switched(f"{bus}/{name}", False)
    pmic_bus = bus + "/bus@b00000/i2c@2b200000"
    require(status(pmic_bus), "okay", "PMIC bus status")
    expect(pmic_bus + "/pmic@48", "compatible", "ti,tps65224-q1")
    expect(pmic_bus + "/pmic@48", "system-power-controller", [])
    dm = bus + "/bus@b00000/r5fss@78000000/r5f@78000000"
    require(status(dm), "okay", "device manager core")
    expect(dm, "ti,rproc-attach-only", [])
    require("inhand,optional-firmware" in read("-p", tree, dm).split(), False, "optional DM firmware")
    # The switch on the module needs its reset and link lines on every carrier.
    for name, line in (("switch-link-hog", 0), ("switch-reset-hog", 4)):
        expect(f"{bus}/gpio@600000/{name}", "gpios", [line, 0])
        expect(f"{bus}/gpio@600000/{name}", "output-high", [])
    cpsw = bus + "/ethernet@8000000"
    port2 = cpsw + "/ethernet-ports/port@2"
    require(status(port2), "okay", "switch port")
    expect(port2, "phy-mode", "rmii")
    expect(port2 + "/fixed-link", "speed", [100])
    can = bus + "/spi@20110000/can@0"
    expect(can, "compatible", "microchip,mcp2518fd")

    carrier = ("usb@f900000", "usb@f920000", "mmc@fa20000", "dss@30200000", "i2c@20000000", "i2c@20010000",
               "can@20701000", "can@20711000", "bus@4000000/can@4e08000", "bus@4000000/can@4e18000",
               "bus@4000000/spi@4b00000", "bus@4000000/i2c@4900000", "spi@20100000", "pcie@f102000",
               "bus@4000000/r5fss@79000000", "r5fss@78400000", "audio-controller@2b00000",
               *(f"serial@28{n}0000" for n in range(1, 7)), "bus@4000000/serial@4a00000")
    for name in carrier:
        switched(f"{bus}/{name}", not installer)
    if installer:
        print("PASS: Core67 AM6734 SDFLASH, core only, UART, SD, eMMC, watchdog and PMIC")
        return
    port1, phy = cpsw + "/ethernet-ports/port@1", cpsw + "/mdio@f00/ethernet-phy@f"
    alias("ethernet0", port1)
    alias("ethernet1", port2)
    expect(port1, "phy-mode", "rgmii-rxid")
    expect(phy, "ti,rx-internal-delay", [7])  # DP83867, 2 ns
    require("ti,tx-internal-delay" in read("-p", tree, phy).split(), False, "PHY TX delay")
    expect(port1, "phy-handle", cells(phy, "phandle"))
    expect(phy, "reg", [15])
    alias("rtc0", bus + "/bus@4000000/i2c@4900000/rtc@51")
    alias("rtc1", bus + "/bus@b00000/rtc@2b1f0000")
    expect(bus + "/bus@4000000/i2c@4900000/rtc@51", "reg", [0x51])
    expect(bus + "/bus@4000000/i2c@4900000/rtc@51", "compatible", "nxp,pcf8563")
    touch = bus + "/i2c@20000000/i2c-mux@70/i2c@1/touchscreen@38"
    expect(touch, "compatible", "edt,edt-ft5406")
    expect(touch, "inhand,optional-touchscreen", [])
    ports = [bus + "/bus@b00000/target-module@2b300050/serial@0", bus + "/bus@4000000/serial@4a00000",
             *(f"{bus}/serial@28{n}0000" for n in (1, 2, 4, 5))]
    for node in ports:
        expect(node, "linux,rs485-enabled-at-boot-time", [])
        expect(node, "rs485-rts-active-low", [])
    for path, domain, count in (("bus@4000000/r5fss@79000000/r5f@79000000", "mcu", 3),
                                ("r5fss@78400000/r5f@78400000", "main", 2)):
        core = f"{bus}/{path}"
        require(status(core), "okay", core + " status")
        expect(core, "inhand,optional-firmware", [])
        require("ti,rproc-attach-only" in read("-p", tree, core).split(), False, core + " must support boot")
        expect(core, "firmware-name", f"j722s-{domain}-r5f0_0-fw")
        require(len(cells(core, "memory-region")), count, core + " memory")
    # Without this phandle the whole display driver fails to probe.
    oldi = bus + "/dss@30200000/oldi-transmitters/oldi@0"
    require(status(oldi), "okay", "LVDS transmitter")
    expect(oldi, "ti,oldi-io-ctrl", cells(bus + "/bus@100000/dss-oldi-io-ctrl@8600", "phandle"))
    print("PASS: Core67-EVM AM6734, 4 CPU(s), 1 GiB DT layout, UART, MMC, PMIC, watchdog, RGMII and switch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dtb", type=Path)
    parser.add_argument("soc", choices=("AM6734",))
    parser.add_argument("--installer", action="store_true", help="check the core-only SDFLASH DTB")
    args = parser.parse_args()
    try:
        check(str(args.dtb.resolve(strict=True)), args.installer)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)
