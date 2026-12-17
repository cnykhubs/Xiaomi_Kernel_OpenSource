#!/usr/bin/env python3
"""Test stock-compatible binderfs UAPI width guards with a host C harness.

The real guard is compiled with stubs; kernel ioctl/device behavior still needs
runtime testing. This test does not change or validate the phone's ROM policy.
"""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'drivers/android/binderfs.c'
UAPI = ROOT / 'include/uapi/linux/android/binderfs.h'


def extract_guard(text):
    pattern = (r'if\s*\(\s*userp\s*&&\s*\(\s*MAJOR\(binderfs_dev\)\s*>\s*U8_MAX\s*\|\|'
               r'\s*minor\s*>\s*U8_MAX\s*\)\s*\)\s*\{\s*ret\s*=\s*-EOVERFLOW\s*;'
               r'\s*goto err\s*;\s*\}')
    match = re.search(pattern, text)
    if not match:
        raise ValueError('expected UAPI width guard not found')
    return match


class BinderfsUapiBoundsTest(unittest.TestCase):
    def test_uapi_remains_eight_bit_and_guard_precedes_copy(self):
        uapi = UAPI.read_text()
        self.assertRegex(uapi, r'__u8\s+major\s*;')
        self.assertRegex(uapi, r'__u8\s+minor\s*;')
        source = SOURCE.read_text()
        guard = extract_guard(source)
        self.assertLess(guard.end(), source.index('req->major ='))
        self.assertLess(guard.end(), source.index('copy_to_user(userp'))
        cleanup = source[source.index('\nerr:', guard.end()):]
        self.assertIn('ida_remove(&binderfs_minors, minor);', cleanup)
        self.assertIn('--info->device_count;', cleanup)

    def test_actual_guard_boundary_and_kernel_internal_creation(self):
        guard = extract_guard(SOURCE.read_text()).group(0)
        harness = r'''
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#define U8_MAX ((unsigned char)~0U)
#define MAJOR(dev) (major)
static int test_guard(unsigned int major, int minor, int userp)
{
    int ret;
''' + guard + r'''
    return 0;
err:
    return ret;
}
int main(void)
{
    assert(test_guard(0, 0, 1) == 0);
    assert(test_guard(255, 255, 1) == 0);
    assert(test_guard(256, 0, 1) == -EOVERFLOW);
    assert(test_guard(254, 256, 1) == -EOVERFLOW);
    assert(test_guard(511, 1048575, 0) == 0);
    puts("binderfs UAPI bounds passed");
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            source, exe = Path(tmp) / 'test.c', Path(tmp) / 'test'
            source.write_text(harness)
            subprocess.run(['gcc', '-std=c99', '-Wall', '-Werror',
                            str(source), '-o', str(exe)], check=True)
            result = subprocess.run([str(exe)], capture_output=True, text=True, check=True)
            self.assertIn('binderfs UAPI bounds passed', result.stdout)

    def test_missing_guard_rejected(self):
        with self.assertRaises(ValueError):
            extract_guard('req->major = MAJOR(binderfs_dev);')


if __name__ == '__main__':
    unittest.main()
