import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'compare-module-crcs.py'


class CompareModuleCRCs(unittest.TestCase):
    def test_match_mismatch_missing(self):
        with tempfile.TemporaryDirectory() as d:
            stock = Path(d) / 'stock.tsv'
            symvers = Path(d) / 'Module.symvers'
            stock.write_text('module\tsymbol\tcrc\na.ko\ta\t0x00000001\na.ko\tb\t0x00000002\na.ko\tc\t0x00000003\n')
            symvers.write_text('0x00000001\ta\tvmlinux\tEXPORT_SYMBOL\n0x00000004\tb\tvmlinux\tEXPORT_SYMBOL_GPL\n')
            p = subprocess.run([sys.executable, str(SCRIPT), str(stock), str(symvers)], capture_output=True, text=True, check=True)
            rows = list(csv.DictReader(io.StringIO(p.stdout), delimiter='\t'))
            self.assertEqual([x['comparison'] for x in rows], ['match', 'mismatch', 'not-in-symvers'])
            self.assertEqual(rows[1]['candidate_export'], 'EXPORT_SYMBOL_GPL')

    def test_conflicting_symbol_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            stock = Path(d) / 'stock.tsv'
            symvers = Path(d) / 'Module.symvers'
            stock.write_text('module\tsymbol\tcrc\na.ko\ta\t0x00000001\n')
            symvers.write_text('0x00000001\ta\tvmlinux\tEXPORT_SYMBOL\n0x00000002\ta\tvmlinux\tEXPORT_SYMBOL\n')
            p = subprocess.run([sys.executable, str(SCRIPT), str(stock), str(symvers)], capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn('duplicate conflicting symbol', p.stderr)

if __name__ == '__main__':
    unittest.main()
