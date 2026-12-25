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
