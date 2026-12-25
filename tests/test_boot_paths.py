# SPDX-License-Identifier: Apache-2.0
"""Exercise the real firmware branches with stubbed hardware, without a board."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "board-support"


def run_c(code):
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "check"
        subprocess.run(["cc", "-std=gnu11", "-Wall", "-Werror", "-x", "c", "-", "-o", exe],
                       input="#include <assert.h>\n#include <errno.h>\n" + code,
                       text=True, check=True)
        subprocess.run([exe], check=True)


class BootPaths(unittest.TestCase):
    def evm(self, name):
        """One function of the board file, up to its closing brace."""
        text = (BOARD / "ti-u-boot-2025.01+git/board/ti/j722s/evm.c").read_text()
        begin = text.index("static void " + name + "(")
        return text[begin:text.index("\n}\n", begin) + 3]

    def test_unbacked_rtc(self):
        """Only a confirmed VL on the EVM clock skips the initial imports."""
        rtc = BOARD / 'ti-linux-kernel-6.12.57+git-ti/drivers/rtc'
        driver = (rtc / 'rtc-pcf8563.c').read_text()
        core = (rtc / 'class.c').read_text()
        start = driver.index('if (client->addr == 0x51')
        voltage = driver[start:driver.index('err = devm_rtc_register_device(', start)]
        start = core.index('if (!test_bit(RTC_INVALID_AT_PROBE')
        alarm = core[start:core.index('rtc_dev_prepare(rtc)', start)]
        start = core.index('if (!strcmp(dev_name(&rtc->dev), CONFIG_RTC_HCTOSYS_DEVICE))')
        clock = core[start:core.index('#endif', start)]
        run_c("""
#include <string.h>
#define PCF8563_REG_SC 2
#define PCF8563_SC_LV 128
#define RTC_INVALID_AT_PROBE 2
#define CONFIG_RTC_HCTOSYS_DEVICE "rtc0"
#define dev_name(d) ((d)->name)
#define dev_info(...) (notices++)
#define set_bit(i, f) (*(f) |= 1UL << (i))
#define test_bit(i, f) (*(f) & (1UL << (i)))
struct device { const char *name; int of_node; };
struct chip { int addr; struct device dev; };
struct timer { struct device dev; unsigned long flags; };
static int evm, seconds, reads, alarms, imports, notices, rtc_hctosys_ret;
static int of_machine_is_compatible(const char *s) {
    assert(!strcmp(s, "inhand,core67-evm")); return evm;
}
static int of_alias_get_id(int id, const char *s) { assert(!strcmp(s,"rtc")); return id; }
static int pcf8563_read_block_data(struct chip *c, int reg, int size, unsigned char *out) {
    assert(c->addr == 0x51 && reg == 2 && size == 1);
    reads++;
    *out = seconds;
    return seconds < 0 ? -EIO : 0;
}
static int __rtc_read_alarm(struct timer *r, void *a) { alarms++; return 0; }
static int rtc_valid_tm(void *a) { return 0; }
static void rtc_initialize_alarm(struct timer *r, void *a) { }
static void rtc_hctosys(struct timer *r) { imports++; rtc_hctosys_ret = seconds < 0 ? -EIO : 0; }
static void check(int addr, int alias, int first) {
    struct chip bus = {addr, {"i2c",alias}}, *client = &bus;
    struct timer t = {{first ? "rtc0" : "rtc1",0},0}, *rtc = &t;
    struct pcf { struct timer *rtc; } p = {rtc}, *pcf8563 = &p;
    struct { int time; } alrm;
    int err;
    unsigned char buf = 0xff;
    reads = alarms = imports = notices = 0;
    rtc_hctosys_ret = 47;
    """ + voltage + alarm + clock + """
    int target = evm && addr == 0x51 && alias == 0;
    int skip = target && seconds == 0x82;
    assert(reads == target && notices == skip);
    assert(alarms == !skip && imports == (first && !skip));
    assert(rtc_hctosys_ret == (!first ? 47 : skip ? -ENODATA : seconds < 0 ? -EIO : 0));
}
int main(void) {
    for (evm=0; evm<=1; evm++)
        for (int i=0; i<3; i++) {
            seconds = (int[]){0x02, 0x82, -EIO}[i];
            check(0x51,0,1);
            check(0x50,0,1);
            check(0x51,1,0);
            check(0x51,-1,1);
        }
}
""")

    def test_pmic_watchdog_hold(self):
        run_c("""
#include <stdio.h>
#include <string.h>
#define UCLASS_I2C 0
#define PMIC_WD_I2C_ADDR 0x12
#define PMIC_WD_MODE_REG 0x06
#define PMIC_WD_ERR_STATUS 0x08
#define PMIC_WD_PWRHOLD 4
#define PMIC_WD_LONGWIN_TIMEOUT_INT 1
struct udevice { int id; };
static struct udevice bus = {1}, chip = {2};
static int regs[16], locked, no_bus, dead, writes;
static char out[256];
#define printf(...) snprintf(out, sizeof(out), __VA_ARGS__)
#define puts(s) snprintf(out, sizeof(out), "%s", s)
static int uclass_get_device_by_name(int c, const char *n, struct udevice **d) {
    assert(!strcmp(n, "i2c@2b200000")); *d = &bus; return no_bus;
}
static int i2c_get_chip(struct udevice *b, int addr, int len, struct udevice **d) {
    assert(b == &bus && addr == 0x12 && len == 1); *d = &chip; return 0;
}
static int dm_i2c_reg_read(struct udevice *d, int r) { assert(d == &chip); return dead ? -EIO : regs[r]; }
static int dm_i2c_reg_write(struct udevice *d, int r, int v) {
    assert(d == &chip); writes++; if (!locked) regs[r] = v; return 0;
}
""" + self.evm("som_pmic_wdt_hold") + """
int main(void) {
    regs[6] = 0x02;
    som_pmic_wdt_hold();
    /* The other bits of the mode register stay as they are. */
    assert(regs[6] == 0x06 && regs[8] == 1 && strstr(out, "on hold"));
    regs[6] = 0x02; locked = 1;
    som_pmic_wdt_hold(); assert(strstr(out, "hold not set"));
    dead = 1; writes = 0;
    som_pmic_wdt_hold(); assert(!writes && strstr(out, "read failed"));
    no_bus = -ENODEV;
    som_pmic_wdt_hold(); assert(!writes && strstr(out, "no access"));
}
""")

    def test_boot_medium_record(self):
        run_c("""
#include <stdio.h>
#include <string.h>
enum { BOOT_DEVICE_MMC1 = 1, BOOT_DEVICE_MMC2, BOOT_DEVICE_UART };
static int device, foreign, full;
static const char *stored;
static int fdt_node_check_compatible(void *b, int n, const char *c) {
    assert(!strcmp(c, "inhand,core67")); return foreign;
}
static int spl_boot_device(void) { return device; }
static int fdt_find_or_add_subnode(void *b, int n, const char *name) { assert(!strcmp(name, "chosen")); return full ? -3 : 7; }
static int fdt_setprop_string(void *b, int n, const char *k, const char *v) {
    assert(n == 7 && !strcmp(k, "u-boot,spl-boot-device")); stored = v; return 0;
}
""" + self.evm("som_fixup_boot_device") + """
static const char *check(int d) { stored = 0; device = d; som_fixup_boot_device(0); return stored; }
int main(void) {
    assert(strstr(check(BOOT_DEVICE_MMC1), "mmc@fa10000"));
    assert(strstr(check(BOOT_DEVICE_MMC2), "mmc@fa00000"));
    assert(!check(BOOT_DEVICE_UART));
    foreign = 1; assert(!check(BOOT_DEVICE_MMC1));
    foreign = 0; full = 1; assert(!check(BOOT_DEVICE_MMC1));
}
""")
        # The boot code reads the same property and the same two addresses.
        hooks = (BOARD / "ti-u-boot-2025.01+git/board/ti/j722s/startup.c").read_text()
        for word in ("u-boot,spl-boot-device", "mmc@fa10000", "mmc@fa00000"):
            self.assertIn(word, hooks)

    def test_optional_panel_initial_read(self):
        path = BOARD / "ti-linux-kernel-6.12.57+git-ti/drivers/input/touchscreen/edt-ft5x06.c"
        text = path.read_text()
        begin = text.index("static int edt_ft5x06_read_id(")
        end = text.index("static int edt_ft5x06_ts_identify", begin)
        self.assertEqual(text.count("edt_ft5x06_read_id("), 2)
        run_c("""
typedef unsigned char u8;
struct device {};
struct regmap {};
#define EDT_NAME_LEN 23
#define dev_dbg(...) ((void)0)
#define msleep(ms) assert(ms == 20)
#define device_property_read_bool(dev, prop) optional
static int optional, calls, first, second;
static int regmap_bulk_read(struct regmap *m, int addr, u8 *buf, int len) {
    assert(addr == 0xbb && len == EDT_NAME_LEN-1);
    return calls++ ? second : first;
}
""" + text[begin:end] + """
static void check(int opt, int a, int b, int expect, int n) {
    calls = 0; optional = opt; first = a; second = b;
    assert(edt_ft5x06_read_id(0,0,0) == expect && calls == n);
}
int main(void) {
    check(1,0,0,0,1);
    check(1,-EREMOTEIO,0,0,2);
    check(1,-EREMOTEIO,-EREMOTEIO,-ENODEV,2);
    check(1,-ENXIO,-ENXIO,-ENODEV,2);
    check(1,-ETIMEDOUT,0,-ETIMEDOUT,1);
    check(1,-ENXIO,-EIO,-EIO,2);
    check(0,-EREMOTEIO,0,-EREMOTEIO,1);
}
""")

    def test_uart_statistics_resume_before_lock(self):
        path = BOARD / "ti-linux-kernel-6.12.57+git-ti/drivers/tty/serial/serial_core.c"
        text = path.read_text()
        begin = text.index("	if (capable(CAP_SYS_ADMIN)) {\n", text.index("static void uart_line_info("))
        end = text.index('		seq_printf(m, " tx:%u rx:%u"', begin)
        run_c("""
#define CAP_SYS_ADMIN 0
#define capable(x) 1
#define UART_PM_STATE_ON 0
struct device { int refs, active; };
struct uart_port;
struct uart_ops { unsigned (*get_mctrl)(struct uart_port *); };
struct uart_port { struct device *dev; const struct uart_ops *ops; };
struct uart_state { int pm_state; };
static int locked, resumes;
/* The resume callback restores registers under the port lock. */
static int pm_runtime_get_sync(struct device *d) {
    assert(d);
    if (!d->refs++ && !d->active) { assert(!locked); d->active = 1; resumes++; }
    return 0;
}
static int pm_runtime_put(struct device *d) {
    assert(d && d->refs > 0 && !locked);
    if (!--d->refs) d->active = 0;
    return 0;
}
static struct uart_port *current_port;
static void uart_change_pm(struct uart_state *s, int state) {
    if (current_port->dev) {
        pm_runtime_get_sync(current_port->dev);
        pm_runtime_put(current_port->dev);
    }
    s->pm_state = state;
}
static unsigned get_mctrl(struct uart_port *p) {
    assert(locked);
    if (p->dev) { pm_runtime_get_sync(p->dev); p->dev->refs--; }
    return 5;
}
#define uart_port_lock_irq(port) do { assert(!locked); locked = 1; } while (0)
#define uart_port_unlock_irq(port) do { assert(locked); locked = 0; } while (0)
static unsigned check(struct uart_state *state, struct uart_port *uport) {
    unsigned status = 0;
    int pm_state;
    current_port = uport;
""" + text[begin:end] + """
    }
    return status;
}
int main(void) {
    static const struct uart_ops ops = { get_mctrl };
    struct device dev = {0};
    struct uart_port port = { &dev, &ops }, legacy = { 0, &ops };
    struct uart_state closed = { 3 }, open = { UART_PM_STATE_ON };
    assert(check(&closed, &port) == 5 && resumes == 1);
    assert(closed.pm_state == 3 && !dev.refs && !dev.active);
    assert(check(&open, &port) == 5 && resumes == 2 && !dev.refs);
    assert(check(&closed, &legacy) == 5 && resumes == 2);
}
""")

    def test_failures_restart_the_board(self):
        """No external watchdog resets this module, so Linux must restart after a failure."""
        self.assertIn("CONFIG_PANIC_TIMEOUT=10", (ROOT / "configs/hardware.config").read_text().splitlines())
        init = (ROOT / "filesystem/initramfs/init").read_text()
        start = init.index("fatal() {")
        with tempfile.TemporaryDirectory() as folder:
            watchdog = Path(folder) / "watchdog0"
            body = init[start:init.index("\n}\n", start) + 3]
            for name, target in (("/dev/watchdog0", watchdog), ("/dev/kmsg", "/dev/null"), ("/dev/console", "/dev/null")):
                self.assertIn(name, body)
                body = body.replace(name, str(target))
            # The watchdog runs only while it stays open. The loop must not feed it.
            script = body + 'sleep() { readlink /proc/$$/fd/3; exit 0; }\nfatal test\n'
            result = subprocess.run(["sh", "-c", script], text=True, capture_output=True, timeout=10)
            self.assertEqual((result.stdout.strip(), watchdog.read_bytes()), (str(watchdog), b""))

    def test_uart_service_policy(self):
        etc = ROOT / "filesystem/overlay/etc/systemd"
        units = etc / "system"
        unit = (units / "som-enroll.service").read_text()
        for line in ("Type=exec", "Restart=on-failure", "TTYPath=/dev/ttyS2",
                     "TTYRows=24", "TTYColumns=80", "PrivateMounts=yes"):
            self.assertIn(line, unit.splitlines())
        self.assertNotIn("udev-trigger", unit)
        self.assertIn("OnSuccess=som-handover.service", unit.splitlines())
        self.assertNotIn("RemainAfterExit", unit)
        self.assertNotIn("network.target", (units / "systemd-user-sessions.service").read_text())
        self.assertIn("Type=simple", (units / "serial-getty@ttyS2.service.d/20-som-console.conf").read_text())
        self.assertIn("LogLevel=notice", (etc / "system.conf.d/60-som-console.conf").read_text())

    def test_optional_r5_firmware(self):
        path = BOARD / "ti-linux-kernel-6.12.57+git-ti/drivers/remoteproc/ti_k3_r5_remoteproc.c"
        text = path.read_text()
        begin = text.index('if (device_property_read_bool(cdev, "inhand,optional-firmware"))')
        # Already-running cores take the IPC path before optional image lookup.
        mode = text.index("ret = k3_r5_rproc_configure_mode(kproc);")
        self.assertIn("goto init_rmem;", text[mode:begin])
        lookup = text[begin:text.index("\ninit_rmem:", begin)]
        run_c("""
#include <stdbool.h>
#include <string.h>
struct firmware { int tag; };
static struct firmware blob;
static int optional, result, requests, releases;
static bool device_property_read_bool(int dev, const char *name) {
    assert(dev == 1 && !strcmp(name, "inhand,optional-firmware"));
    return optional;
}
static int request_firmware_direct(const struct firmware **fw, const char *name, int dev) {
    assert(dev == 1 && !strcmp(name, "app"));
    requests++;
    *fw = result ? NULL : &blob;
    return result;
}
static void release_firmware(const struct firmware *fw) {
    assert(fw == &blob);
    releases++;
}
static int probe(void) {
    struct state { bool auto_boot; } core = {true}, *rproc = &core;
    int cdev = 1, ret;
    const char *fw_name = "app";
""" + lookup + """
    return core.auto_boot;
}
int main(void) {
    result = -ENOENT;
    assert(probe() && !requests);
    optional = 1;
    assert(!probe() && requests == 1 && !releases);
    result = -EIO;
    assert(probe() && requests == 2 && !releases);
    result = 0;
    assert(probe() && requests == 3 && releases == 1);
}
""")

    def test_pcie_msi_only_root_port(self):
        path = BOARD / "ti-linux-kernel-6.12.57+git-ti/drivers/pci/controller/cadence/pci-j721e.c"
        text = path.read_text()
        start = text.index("static int core67_pcie_map_irq(")
        callback = text[start:text.index("\n}", start) + 2]
        start = text.index("if (data == &j722s_pcie_rc_data")
        install = text[start:text.index("bridge->map_irq = core67_pcie_map_irq;", start)
                       + len("bridge->map_irq = core67_pcie_map_irq;")]
        run_c("""
#include <string.h>
typedef unsigned char u8;
enum { PCI_EXP_TYPE_ROOT_PORT = 4 };
struct pci_dev { int bus, type, node, msi_cap, msix_cap; };
typedef int (*map_fn)(const struct pci_dev *, u8, u8);
static int board, msi, j722s_pcie_rc_data, calls;
static int of_machine_is_compatible(const char *name) {
    assert(!strcmp(name, "inhand,core67-evm"));
    return board;
}
static int of_property_present(int node, const char *key) {
    const char *names[] = {"msi-map", "interrupt-map", "interrupt-map-mask", "#interrupt-cells"};
    for (int i = 0; i < 4; ++i)
        if (!strcmp(key, names[i])) return node & (1 << i);
    assert(0);
}
static int pci_is_root_bus(int bus) { return bus == 0; }
static int pci_pcie_type(const struct pci_dev *dev) { return dev->type; }
static int pci_device_to_OF_node(const struct pci_dev *dev) { return dev->node; }
static int pci_msi_enabled(void) { return msi; }
static int of_irq_parse_and_map_pci(const struct pci_dev *dev, u8 slot, u8 pin) {
    assert(dev && slot == 3 && pin == 1);
    calls++;
    return 42;
}
""" + callback + """
static map_fn probe(int *data, int node) {
    struct host { map_fn map_irq; } obj = {of_irq_parse_and_map_pci}, *bridge = &obj;
""" + install + """
    return bridge->map_irq;
}
int main(void) {
    int *soc = &j722s_pcie_rc_data;
    assert(probe(soc, 1) == of_irq_parse_and_map_pci);
    board = 1;
    assert(probe(NULL, 1) == of_irq_parse_and_map_pci);
    for (int flags = 0; flags < 16; ++flags)
        if (flags != 1) assert(probe(soc, flags) == of_irq_parse_and_map_pci);
    map_fn map = probe(soc, 1);
    struct pci_dev rp = {0, PCI_EXP_TYPE_ROOT_PORT, 0, 1, 0};
    assert(map(&rp, 3, 1) == 42);
    msi = 1;
    assert(map(&rp, 3, 1) == 0 && calls == 1);
    rp.msi_cap = 0;
    assert(map(&rp, 3, 1) == 42);
    rp.msix_cap = 1;
    assert(map(&rp, 3, 1) == 0);
    rp.node = 1;
    assert(map(&rp, 3, 1) == 42);
    rp.node = 0;
    rp.bus = 1;
    assert(map(&rp, 3, 1) == 42);
    rp.bus = 0;
    rp.type = 0;
    assert(map(&rp, 3, 1) == 42 && calls == 5);
}
""")
