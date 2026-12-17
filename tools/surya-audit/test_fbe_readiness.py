#!/usr/bin/env python3
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = HERE / 'check-fbe-readiness.py'
FSTAB = ROOT / 'stock-surya-V14.0.1.0.SJGMIXM/vendor/etc/fstab.default'
STOCK = ROOT / 'stock-surya-V14.0.1.0.SJGMIXM/bootRE/ikconfig'
spec = importlib.util.spec_from_file_location('fbe_audit', SCRIPT)
fbe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fbe)


class FbeAuditTest(unittest.TestCase):
    def test_stock_data_flags(self):
        entry = fbe.data_entry(FSTAB)
        self.assertEqual(entry[2], 'f2fs')
        self.assertIn('inlinecrypt', entry[3].split(','))
        self.assertIn('wrappedkey', entry[4].split(','))
        self.assertIn('formattable', entry[4].split(','))

    def test_matching_options_still_block_without_runtime_validation(self):
        proc = subprocess.run([sys.executable, str(SCRIPT), str(FSTAB), str(STOCK), str(STOCK)],
                              capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 1)
        self.assertIn('wrappedkey behavior', proc.stdout)
        self.assertIn('RESULT: BLOCKED', proc.stdout)

    def test_missing_inline_configs_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'config'
            config.write_text('CONFIG_F2FS_FS=y\nCONFIG_F2FS_FS_ENCRYPTION=y\nCONFIG_FS_ENCRYPTION=y\n')
            proc = subprocess.run([sys.executable, str(SCRIPT), str(FSTAB), str(STOCK), str(config)],
                                  capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 1)
            self.assertIn('build does not have CONFIG_BLK_INLINE_ENCRYPTION=y', proc.stdout)
            self.assertIn('build does not have CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y', proc.stdout)

    def test_ambiguous_fstab_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / 'fstab'
            bad.write_text('/dev/a /data f2fs inlinecrypt wait\n/dev/b /data f2fs inlinecrypt wait\n')
            with self.assertRaises(ValueError):
                fbe.data_entry(bad)

    def test_duplicate_config_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / 'config'
            bad.write_text('CONFIG_X=y\nCONFIG_X=n\n')
            with self.assertRaises(ValueError):
                fbe.read_config(bad)


if __name__ == '__main__':
    unittest.main()
