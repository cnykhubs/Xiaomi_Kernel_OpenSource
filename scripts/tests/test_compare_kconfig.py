# SPDX-License-Identifier: GPL-2.0
"""Tests for the configuration comparator; no kernel build is required."""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "compare-kconfig.py"
spec = importlib.util.spec_from_file_location("compare_kconfig", SCRIPT)
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)


class CompareTests(unittest.TestCase):
    def test_unset_is_not_missing_and_values_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stock = root / "stock"
            candidate = root / "candidate"
            stock.write_text('# CONFIG_A is not set\nCONFIG_B="a=b"\nCONFIG_C=y\n')
            candidate.write_text('# CONFIG_A is not set\nCONFIG_B="a=b"\nCONFIG_D=m\n')
            self.assertEqual(list(compare.differences(compare.load(stock), compare.load(candidate))),
                             [("CONFIG_C", "y", "<absent>"),
                              ("CONFIG_D", "<absent>", "m")])

    def test_duplicate_and_empty_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config"
            path.write_text("CONFIG_A=y\n# CONFIG_A is not set\n")
            with self.assertRaises(ValueError):
                compare.load(path)
            path.write_text("# no config\n")
            with self.assertRaises(ValueError):
                compare.load(path)

    def test_cli_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stock, candidate = root / "stock", root / "candidate"
            stock.write_text("CONFIG_F2FS_FS=y\nCONFIG_OTHER=y\n")
            candidate.write_text("# CONFIG_F2FS_FS is not set\nCONFIG_OTHER=m\n")
            result = subprocess.run([sys.executable, str(SCRIPT), str(stock), str(candidate),
                                     "--prefix", "CONFIG_F2FS"],
                                    check=True, capture_output=True, text=True)
            self.assertIn("CONFIG_F2FS_FS\ty\tn", result.stdout)
            self.assertNotIn("CONFIG_OTHER", result.stdout)


if __name__ == "__main__":
    unittest.main()
