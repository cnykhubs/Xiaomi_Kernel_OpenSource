#!/usr/bin/env python3
import importlib.util
from pathlib import Path
import unittest

script = Path(__file__).resolve().parent / 'compare-reference-headers.py'
spec = importlib.util.spec_from_file_location('reference_headers', script)
reference_headers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference_headers)


class ReferenceHeaderTest(unittest.TestCase):
    def test_normalization(self):
        normalize = reference_headers.normalized_lines
        self.assertEqual(normalize('/* comment */\n int x; // c\n'), ['int x;'])
        self.assertEqual(normalize(' int x;\n\n'), ['int x;'])

    def test_difference_retained(self):
        normalize = reference_headers.normalized_lines
        self.assertNotEqual(normalize('int x;'), normalize('int y;'))


if __name__ == '__main__':
    unittest.main()
