#!/usr/bin/env python3
"""Static regression checks for the binderfs IDA exclusive minor bound.

These tests inspect source and model integer boundaries; they do not mount
binderfs or replace a kernel runtime/concurrency test.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
BINDERFS = ROOT / 'drivers/android/binderfs.c'
KDEV = ROOT / 'include/linux/kdev_t.h'
IDR = ROOT / 'lib/idr.c'


def allocation_ends(text):
    return re.findall(r'\bida_simple_get\s*\(\s*&binderfs_minors\s*,\s*0\s*,'
                      r'\s*(.*?)\s*,\s*GFP_KERNEL\s*\)', text, re.S)


def normalize(text):
    return re.sub(r'\s+', '', text)


class BinderfsMinorBoundsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = BINDERFS.read_text()
        cls.kdev = KDEV.read_text()
        cls.idr = IDR.read_text()

    def test_both_allocations_use_exclusive_bounds(self):
        ends = allocation_ends(self.source)
        self.assertEqual(len(ends), 2, 'control and device allocator must both be checked')
        for end in ends:
            self.assertEqual(normalize(end),
                             'use_reserve?BINDERFS_MAX_MINOR:BINDERFS_MAX_MINOR_CAPPED')

    def test_registered_range_and_ida_contract(self):
        self.assertRegex(self.source, r'alloc_chrdev_region\s*\(\s*&binderfs_dev\s*,\s*0\s*,'
                                      r'\s*BINDERFS_MAX_MINOR\s*,')
        self.assertRegex(self.idr, r'@end:\s*the maximum id \(exclusive')
        self.assertRegex(self.idr, r'max\s*=\s*end\s*-\s*1\s*;')
        self.assertRegex(self.source, r'#define\s+BINDERFS_MAX_MINOR\s+\(1U\s*<<\s*MINORBITS\)')
        self.assertRegex(self.source, r'#define\s+BINDERFS_MAX_MINOR_CAPPED\s+'
                                      r'\(BINDERFS_MAX_MINOR\s*-\s*4\)')

    def test_control_dentry_failure_releases_reserved_minor(self):
        match = re.search(r'dentry\s*=\s*d_alloc_name\(root,\s*"binder-control"\);'
                          r'\s*if\s*\(!dentry\)\s*\{(.*?)\}\s*'
                          r'inode->i_private\s*=\s*device;', self.source, re.S)
        self.assertIsNotNone(match, 'minor must be released before inode takes ownership')
        block = match.group(1)
        lock = block.find('mutex_lock(&binderfs_minors_mutex)')
        remove = block.find('ida_remove(&binderfs_minors, minor)')
        unlock = block.find('mutex_unlock(&binderfs_minors_mutex)')
        fail = block.find('goto out')
        self.assertTrue(0 <= lock < remove < unlock < fail)

    def test_boundary_and_four_reserved_minors(self):
        match = re.search(r'^#define\s+MINORBITS\s+(\d+)\s*$', self.kdev, re.M)
        self.assertIsNotNone(match)
        bits = int(match.group(1))
        total = 1 << bits
        non_initial_end = total - 4
        self.assertLess(total - 1, total)  # largest valid initial-namespace ID
        self.assertEqual((total - 1) & (total - 1), total - 1)
        self.assertEqual(total & (total - 1), 0)  # would escape the minor field
        self.assertEqual(total - non_initial_end, 4)
        self.assertEqual((non_initial_end - 1) + 1, non_initial_end)


if __name__ == '__main__':
    unittest.main()
