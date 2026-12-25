# SPDX-License-Identifier: Apache-2.0
"""Both compilers come from Arm and belong to the GCC series of the TI SDK."""
from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
A53, R5 = "aarch64-none-linux-gnu", "arm-none-eabi"


class Toolchain(unittest.TestCase):
    def test_version(self):
        version = re.search(r"^version=([\w.]+)$", (ROOT / "scripts/setup-toolchain.sh").read_text(), re.M)[1]
        sdk = re.search(r"The SDK itself comes with GCC (\d+)\.", (ROOT / "VENDOR_BASELINE.md").read_text())[1]
        self.assertEqual(version.split(".")[0], sdk)
        for name in ("README.md", "README_ZH.md"):
            with self.subTest(name):
                text = (ROOT / name).read_text()
                self.assertEqual(set(re.findall(r"arm-gnu-toolchain-([\w.]+)-x86_64", text)), {version})
                self.assertIn(f"Arm GNU Toolchain {version.replace('rel', 'Rel')}", text)

    def test_finds_the_second_compiler(self):
        def find(**env):
            return subprocess.run(["bash", "-euc", "source scripts/soc.sh; r5_prefix"], cwd=ROOT, text=True,
                                  capture_output=True, env={"PATH": os.environ["PATH"], **env})
        with tempfile.TemporaryDirectory() as folder:
            prefix = {}
            for target in (A53, R5):
                path = Path(folder).resolve() / f"arm-gnu-toolchain-1.2.rel3-x86_64-{target}/bin"
                path.mkdir(parents=True)
                prefix[target] = f"{path}/{target}-"
                (path / f"{target}-gcc").write_text(f"#!/bin/sh\necho {target}\n")
                (path / f"{target}-gcc").chmod(0o755)
            self.assertEqual(find(CROSS_COMPILE=prefix[A53]).stdout, prefix[R5] + "\n")
            self.assertEqual(find(CROSS_COMPILE_R5=prefix[R5]).stdout, prefix[R5] + "\n")
            for wrong in ({"CROSS_COMPILE_R5": prefix[A53]}, {"CROSS_COMPILE": "/usr/bin/other-"}):
                with self.subTest(wrong):
                    result = find(**wrong)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("set CROSS_COMPILE_R5", result.stderr)


if __name__ == "__main__":
    unittest.main()
