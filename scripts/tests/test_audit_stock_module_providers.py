import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('provider_audit', Path(__file__).resolve().parents[1] / 'audit-stock-module-providers.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ProviderTest(unittest.TestCase):
    def test_export_filter(self):
        class Result:
            stdout = ''' 1: 0000000000000000 16 OBJECT LOCAL DEFAULT 9 __ksymtab_real_export
 2: 0000000000000000 0 SECTION LOCAL DEFAULT 15 __ksymtab_strings
 3: 0000000000000000 0 OBJECT GLOBAL DEFAULT UND __ksymtab_undefined
'''
        with patch.object(mod.subprocess, 'run', return_value=Result()):
            self.assertEqual(mod.exports(Path('module.ko')), {'real_export'})

    def test_dependencies_and_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'modules.dep'
            p.write_text('/vendor/a.ko: /vendor/b.ko /vendor/c.ko\n/vendor/b.ko:\n')
            self.assertEqual(mod.dependencies(p)['a.ko'], {'b.ko', 'c.ko'})
            p.write_text('/vendor/a.ko:\n/vendor/a.ko:\n')
            with self.assertRaises(ValueError):
                mod.dependencies(p)

if __name__ == '__main__':
    unittest.main()
