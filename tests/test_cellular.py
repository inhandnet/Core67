# SPDX-License-Identifier: Apache-2.0
"""Check the interface filters shared by the two PPP modem rules."""
from pathlib import Path
import re
import unittest

RULES = Path(__file__).resolve().parents[1] / "filesystem/overlay/etc/udev/rules.d"


def fields(name):
    rules = (RULES / name).read_text().replace("\\\n", " ")
    rows = [line for line in rules.splitlines() if line.strip() and not line.startswith("#")]
    assert len(rows) == 1
    return [item.strip() for item in rows[0].split(",")]


class ModemRules(unittest.TestCase):
    def test_only_disabled_ecm_functions_skip_module_loading(self):
        disable = fields("60-som-cellular.rules")
        skip = fields("61-som-ppp-ecm.rules")
        self.assertEqual(disable[-1], 'ATTR{authorized}="0"')
        self.assertEqual(skip[-1], 'ENV{MODALIAS}=""')
        self.assertCountEqual(skip[:-1], disable[:-1] + ['ATTR{authorized}=="0"'])
        patterns = {}
        for item in skip[:-1]:
            key, values = re.fullmatch(r'(.+?)=="([^"]+)"', item).groups()
            patterns[key] = values.split("|")
        self.assertEqual(patterns, {
            "ACTION": ["add"], "SUBSYSTEM": ["usb"], "ENV{DEVTYPE}": ["usb_interface"],
            "ATTRS{idVendor}": ["2c7c"], "ATTRS{idProduct}": ["6002", "0904"],
            "ATTR{bInterfaceClass}": ["02", "0a"], "ATTR{authorized}": ["0"],
        })
