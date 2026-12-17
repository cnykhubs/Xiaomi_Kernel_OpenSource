#!/usr/bin/env python3
import gzip
import hashlib
import importlib.util
import io
import lzma
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = HERE / 'extract-ikheaders.py'
KERNEL = ROOT / 'stock-surya-V14.0.1.0.SJGMIXM/boot/kernel'
spec = importlib.util.spec_from_file_location('ikheaders', SCRIPT)
ikheaders = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ikheaders)


def fake_archive(missing=None):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode='w') as archive:
        for name in sorted(ikheaders.REQUIRED - {missing}):
            data = b'header\n'
            entry = tarfile.TarInfo('./' + name)
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    return lzma.compress(output.getvalue())


class ExtractIkheadersTest(unittest.TestCase):
    def test_stock_archive(self):
        with gzip.open(KERNEL, 'rb') as stream:
            image = stream.read()
        offset, archive, count = ikheaders.find_headers(image)
        self.assertEqual(offset, 0x1194718)
        self.assertEqual(count, 8567)
        self.assertEqual(hashlib.sha256(archive).hexdigest(),
                         '05c8b3586cd51fe45dbadc1ceaaa3452716a1a050d5de29fc591f2e1c7247d8a')

    def test_synthetic_candidate(self):
        payload = fake_archive()
        offset, extracted, _ = ikheaders.find_headers(b'prefix' + payload + b'trailing')
        self.assertEqual(offset, 6)
        self.assertEqual(extracted, payload)

    def test_incomplete_archive_rejected(self):
        with self.assertRaises(ValueError):
            ikheaders.find_headers(fake_archive('include/linux/module.h'))

    def test_ambiguous_archive_rejected(self):
        with self.assertRaises(ValueError):
            ikheaders.find_headers(fake_archive() + b'padding' + fake_archive())

    def test_output_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'existing'
            output.write_text('preserve')
            proc = subprocess.run([sys.executable, str(SCRIPT), str(KERNEL), str(output)],
                                  capture_output=True, text=True, check=False)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(output.read_text(), 'preserve')


if __name__ == '__main__':
    unittest.main()
