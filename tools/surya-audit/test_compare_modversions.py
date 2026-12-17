#!/usr/bin/env python3
"""Tests for the stock module ABI reader; no device or build output needed."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = HERE / 'compare-modversions.py'
STOCK = ROOT / 'stock-surya-V14.0.1.0.SJGMIXM/vendor/lib/modules/audio_apr.ko'
spec = importlib.util.spec_from_file_location('surya_module_audit', SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class ModuleAuditTest(unittest.TestCase):
    def setUp(self):
        self.stock = audit.read_versions(audit.module_sections(STOCK)['__versions'])

    def write_symvers(self, path, values):
        path.write_text(''.join('0x%08x\t%s\tvmlinux\n' % (crc, name)
                                for name, crc in values.items()))

    def run_audit(self, symvers, *extra):
        return subprocess.run([sys.executable, str(SCRIPT), str(STOCK), str(symvers), *extra],
                              capture_output=True, text=True, check=False)

    def test_extract_known_stock_crc(self):
        self.assertEqual(len(self.stock), 41)
        self.assertEqual(self.stock['module_layout'], 0x6968ee15)

    def test_match_and_release_mismatch(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            symvers, release = root / 'Module.symvers', root / 'kernel.release'
            self.write_symvers(symvers, self.stock)
            release.write_text('4.14.190-perf-g9365b7d6fb08\n')
            result = self.run_audit(symvers, '--kernel-release', str(release))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('total=41 matching=41 mismatched=0 missing=0', result.stdout)
            release.write_text('4.14.117-test\n')
            result = self.run_audit(symvers, '--kernel-release', str(release))
            self.assertEqual(result.returncode, 1)
            self.assertIn('release match: False', result.stdout)

    def test_crc_mismatch_and_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            symvers = Path(folder) / 'Module.symvers'
            versions = self.stock.copy()
            versions['module_layout'] = 0
            del versions['system_wq']
            self.write_symvers(symvers, versions)
            result = self.run_audit(symvers)
            self.assertEqual(result.returncode, 1)
            self.assertIn('MISMATCH module_layout', result.stdout)
            self.assertIn('NOT_IN_BUILD_SYMVERS system_wq', result.stdout)

    def test_reject_truncated_input(self):
        with tempfile.TemporaryDirectory() as folder:
            fake = Path(folder) / 'bad.ko'
            fake.write_bytes(b'\x7fELF\x02\x01')
            with self.assertRaises(ValueError):
                audit.module_sections(fake)
            with self.assertRaises(ValueError):
                audit.read_versions(b'\0' * 63)

    def test_reject_conflicting_symvers(self):
        with tempfile.TemporaryDirectory() as folder:
            symvers = Path(folder) / 'Module.symvers'
            symvers.write_text('0x1\tdup\tvmlinux\n0x2\tdup\tvmlinux\n')
            result = self.run_audit(symvers)
            self.assertEqual(result.returncode, 2)
            self.assertIn('conflicting CRC', result.stderr)


if __name__ == '__main__':
    unittest.main()
