#!/usr/bin/env python3
import importlib.util
import io
from pathlib import Path
import tarfile
import unittest

path = Path(__file__).resolve().parent / 'compare-stock-headers.py'
spec = importlib.util.spec_from_file_location('headers', path)
headers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(headers)


class HeaderComparisonTest(unittest.TestCase):
    def test_nested_struct_and_comments(self):
        source = 'struct x { /* ignored */ union { int a; };\n int b; } aligned;'
        self.assertEqual(headers.struct_text(source, 'x'),
                         'struct x {  union { int a; };\nint b; }')

    def test_incomplete_struct(self):
        with self.assertRaises(ValueError):
            headers.struct_text('struct x { int a;', 'x')

    def test_tar_link_rejected(self):
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode='w') as archive:
            entry = tarfile.TarInfo('./header')
            entry.type = tarfile.SYMTYPE
            entry.linkname = '/etc/passwd'
            archive.addfile(entry)
        output.seek(0)
        with tarfile.open(fileobj=output) as archive:
            with self.assertRaises(ValueError):
                headers.read_member(archive, 'header')

    def test_duplicate_member_rejected(self):
        output = io.BytesIO()
        with tarfile.open(fileobj=output, mode='w') as archive:
            archive.addfile(tarfile.TarInfo('header'))
            archive.addfile(tarfile.TarInfo('./header'))
        output.seek(0)
        with tarfile.open(fileobj=output) as archive:
            with self.assertRaises(ValueError):
                headers.read_member(archive, 'header')


if __name__ == '__main__':
    unittest.main()
