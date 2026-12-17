import gzip
import importlib.util
import struct
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('arm64_image_audit', Path(__file__).resolve().parents[1] / 'audit-arm64-gzip-image.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def payload(extra=b''):
    h = bytearray(64)
    struct.pack_into('<QQQ', h, 8, 0x80000, 0x1234, 10)
    h[56:60] = b'ARM\x64'
    return bytes(h) + extra


class Arm64ImageTest(unittest.TestCase):
    def test_valid_image_and_fdt_marker(self):
        raw, offset, size, flags, hits = mod.inspect(gzip.compress(payload(b'\xd0\x0d\xfe\xed')))
        self.assertEqual((offset, size, flags, hits), (0x80000, 0x1234, 10, [64]))
        self.assertEqual(len(raw), 68)

    def test_no_fdt(self):
        self.assertEqual(mod.inspect(gzip.compress(payload()))[-1], [])

    def test_reject_trailing_concatenated_or_non_image(self):
        good = gzip.compress(payload())
        for data in (good + b'garbage', good + good, gzip.compress(b'not an image'), good[:-4]):
            with self.assertRaises((ValueError, EOFError)):
                mod.inspect(data)

if __name__ == '__main__':
    unittest.main()
