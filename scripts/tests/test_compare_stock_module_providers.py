import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('stock_provider_crc', Path(__file__).resolve().parents[1] / 'compare-stock-module-providers.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class StockProviderCRC(unittest.TestCase):
    def test_only_exported_absolute_crcs_are_counted(self):
        class Result:
            stdout = ''' 1: 0000000000000000 16 OBJECT LOCAL DEFAULT 9 __ksymtab_foo
 2: 0000000000000000 16 OBJECT LOCAL DEFAULT 9 __ksymtab_missing
 3: 000000001234abcd 0 NOTYPE GLOBAL DEFAULT ABS __crc_foo
 4: 00000000deadbeef 0 NOTYPE GLOBAL DEFAULT ABS __crc_other
 5: 0000000099999999 0 NOTYPE GLOBAL DEFAULT UND __crc_missing
'''
        with patch.object(mod.subprocess, 'run', return_value=Result()):
            self.assertEqual(mod.read_exports(Path('a.ko')), {'foo': 0x1234abcd, 'missing': None})

    def test_reject_conflicting_crcs(self):
        class Result:
            stdout = ''' 1: 0000000000000001 0 NOTYPE GLOBAL DEFAULT ABS __crc_foo
 2: 0000000000000002 0 NOTYPE GLOBAL DEFAULT ABS __crc_foo
'''
        with patch.object(mod.subprocess, 'run', return_value=Result()):
            with self.assertRaises(ValueError):
                mod.read_exports(Path('a.ko'))

if __name__ == '__main__':
    unittest.main()
