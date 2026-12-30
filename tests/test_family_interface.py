# SPDX-License-Identifier: Apache-2.0
"""Modules of one family share commands, paths, services and build variables.

Only values may name the product: model, host name, artifact and board file names.
"""
import hashlib
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAYERS = ("filesystem", "rootfs")
# The product compatible string is a value read from the device tree.
VALUE = re.compile(r"inhand,core67(?:-evm)?")


class FamilyInterface(unittest.TestCase):
    def files(self, *paths):
        names = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard", "-z", *paths],
                                        cwd=ROOT, text=True).split("\0")
        return [name for name in names if name and (ROOT / name).is_symlink() or (ROOT / name).is_file()]

    def test_names(self):
        found = [name for name in self.files(*LAYERS, "scripts", "configs", "layout")
                 if re.search("core67", name, re.I)]
        self.assertEqual(found, [], "Name commands, units and scripts for the family (som)")

    def test_system_content(self):
        for name in self.files(*LAYERS):
            path = ROOT / name
            text = str(path.readlink()) if path.is_symlink() else path.read_text(errors="ignore")
            for number, line in enumerate(text.splitlines(), 1):
                self.assertNotRegex(VALUE.sub("", line), "core67", f"{name}:{number}")

    def test_build_variables(self):
        for name in self.files("scripts"):
            self.assertNotRegex((ROOT / name).read_text(errors="ignore"), r"\bCORE67_[A-Z0-9_]+", name)

    def test_entry_points(self):
        """The guides of all modules name the same commands."""
        for name in ("build-ab.sh", "build-atf.sh", "build-boot.sh", "build-bsp.sh", "build-linux.sh", "build-optee.sh",
                     "build-uboot.sh", "check-components.sh", "ci-prepare-host.sh", "prepare-dev-inputs.sh",
                     "setup-rauc.sh", "setup-toolchain.sh"):
            self.assertTrue((ROOT / "scripts" / name).stat().st_mode & 0o100, name)
        for name in ("check-linux.py", "check-uboot.py", "changelog.py", "sdk-security.py"):
            self.assertTrue((ROOT / "scripts" / name).is_file(), name)
        for name in ("bin/tee-key", "sbin/somctl", "sbin/factory-reset", "sbin/efuse", "local/sbin/som-setup"):
            path = ROOT / "filesystem/overlay/usr" / name
            self.assertTrue(path.is_file() and path.stat().st_mode & 0o100, name)

    def test_shared_files(self):
        """These files equal those of Core62L. Change both repositories, then this list."""
        lines = (ROOT / "tests/family-shared.sha256").read_text().splitlines()
        self.assertGreater(len(lines), 60)
        # Product-specific sources and their callers have a distinct SDK baseline.
        kit = (ROOT / "tests/j722s.sha256").read_text().splitlines()
        self.assertGreaterEqual(len(kit), 17)
        for line in lines + kit:
            digest, name = line.split("  ", 1)
            data = (ROOT / name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)


if __name__ == "__main__":
    unittest.main()
