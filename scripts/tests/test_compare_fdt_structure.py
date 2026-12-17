import csv
import importlib.util
import io
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'compare-fdt-structure.py'
spec = importlib.util.spec_from_file_location('compare_fdt_structure', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def fdt(value):
    def word(x):
        return struct.pack('>I', x)
    def pad(x):
        return x + b'\x00' * (-len(x) % 4)
    strings = b'prop\0'
    tree = word(1) + pad(b'\0') + word(1) + pad(b'node\0')
    if value is not None:
        tree += word(3) + word(len(value)) + word(0) + pad(value)
    tree += word(2) + word(2) + word(9)
    reserve = b'\0' * 16
    off = 40 + len(reserve)
    header = struct.pack('>10I', mod.MAGIC, off + len(tree) + len(strings), off,
                         off + len(tree), 40, 17, 16, 0, len(strings), len(tree))
    return header + reserve + tree + strings


class FDTTests(unittest.TestCase):
    def test_parse_empty_property(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.dtb'
            p.write_bytes(fdt(b''))
            nodes, props = mod.load(p)
            self.assertEqual(nodes, {'/', '/node'})
            self.assertEqual(props[('/node', 'prop')], b'')

    def test_empty_vs_missing_and_changed(self):
        with tempfile.TemporaryDirectory() as d:
            left, right = Path(d) / 'a', Path(d) / 'b'
            left.write_bytes(fdt(b''))
            right.write_bytes(fdt(None))
            result = subprocess.run([sys.executable, str(SCRIPT), str(left), str(right)], check=True, capture_output=True, text=True)
            rows = list(csv.DictReader(io.StringIO(result.stdout), delimiter='\t'))
            self.assertEqual(rows[0]['status'], 'stock-only')
            self.assertEqual(rows[0]['stock_len'], '0')
            right.write_bytes(fdt(b'1234'))
            result = subprocess.run([sys.executable, str(SCRIPT), str(left), str(right)], check=True, capture_output=True, text=True)
            rows = list(csv.DictReader(io.StringIO(result.stdout), delimiter='\t'))
            self.assertEqual(rows[0]['status'], 'changed-bytes')

    def test_reject_concatenated_or_truncated(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x'
            for data in (fdt(b'1') + b'extra', fdt(b'1')[:20]):
                p.write_bytes(data)
                with self.assertRaises(ValueError):
                    mod.load(p)

if __name__ == '__main__':
    unittest.main()
