#!/usr/bin/env python3
"""Host fault-injection test of binderfs_binder_ctl_create with kernel stubs.

Tests the actual source function on forced dentry allocation failure and
success. This is not kernel execution or a concurrency/runtime safety test.
"""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('remount_test', HERE / 'test_binderfs_remount.py')
remount = importlib.util.module_from_spec(spec)
spec.loader.exec_module(remount)


class BinderfsControlFailureTest(unittest.TestCase):
    def test_dentry_failure_releases_id(self):
        function = remount.extract_function((ROOT / 'drivers/android/binderfs.c').read_text(),
                                            'binderfs_binder_ctl_create')
        harness = r'''
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>
#define GFP_KERNEL 0
#define S_IFCHR 0020000
#define BINDERFS_MAX_MINOR (1U << 20)
#define BINDERFS_MAX_MINOR_CAPPED (BINDERFS_MAX_MINOR - 4)
#define SECOND_INODE 2
#define MAJOR(x) (123 + (x) * 0)
#define MKDEV(major, minor) ((major) + (minor))
struct dentry { int unused; };
struct inode { int i_ino, i_mtime, i_atime, i_ctime, i_uid, i_gid;
               const void *i_fop; void *i_private; };
struct super_block { struct dentry *s_root; void *s_fs_info; };
struct binder_device { int ref; struct inode *binderfs_inode; struct { int minor; } miscdev; };
struct binderfs_info { struct dentry *control_dentry; int root_uid, root_gid; };
static int binderfs_minors_mutex, binderfs_minors, binderfs_dev, binder_ctl_fops;
static int allocated, locked, fail_dentry = 1, last_end;
static struct inode *created_inode;
static void mutex_lock(int *m) { (void)m; assert(!locked); locked = 1; }
static void mutex_unlock(int *m) { (void)m; assert(locked); locked = 0; }
static int ida_simple_get(int *i, int start, int end, int gfp) {
    (void)i; (void)start; (void)gfp; assert(locked && !allocated);
    allocated = 1; last_end = end; return 17;
}
static __attribute__((unused)) void ida_remove(int *i, int n) { (void)i; assert(locked && allocated && n == 17); allocated = 0; }
static void *kzalloc(size_t n, int gfp) { (void)gfp; return calloc(1, n); }
static void kfree(void *p) { free(p); }
static struct inode *new_inode(struct super_block *sb) { (void)sb; return calloc(1, sizeof(struct inode)); }
static void iput(struct inode *i) { if (i) { assert(!i->i_private); free(i); } }
static int current_time(struct inode *i) { (void)i; return 0; }
static void init_special_inode(struct inode *i, int mode, int dev) { (void)i; (void)mode; (void)dev; }
static void refcount_set(int *ref, int value) { *ref = value; }
static struct dentry *d_alloc_name(struct dentry *root, const char *name) {
    (void)root; (void)name; return fail_dentry ? NULL : calloc(1, sizeof(struct dentry));
}
static void d_add(struct dentry *d, struct inode *i) { (void)d; created_inode = i; }
''' + function + r'''
int main(void) {
    struct dentry root = {0};
    struct binderfs_info info = {0};
    struct super_block sb = { .s_root = &root, .s_fs_info = &info };
    assert(binderfs_binder_ctl_create(&sb) == -ENOMEM);
    assert(!allocated && !locked && !info.control_dentry);
    assert(last_end == BINDERFS_MAX_MINOR);
    fail_dentry = 0;
    assert(binderfs_binder_ctl_create(&sb) == 0);
    assert(allocated && !locked && info.control_dentry && created_inode);
    assert(last_end == BINDERFS_MAX_MINOR);
    free(created_inode->i_private); free(created_inode); free(info.control_dentry);
    puts("control allocation failure and success passed");
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            source, exe = Path(tmp) / 'test.c', Path(tmp) / 'test'
            source.write_text(harness)
            subprocess.run(['gcc', '-std=c99', '-Wall', '-Werror', '-Wno-unused-parameter',
                            str(source), '-o', str(exe)], check=True)
            result = subprocess.run([str(exe)], capture_output=True, text=True, check=True)
            self.assertIn('control allocation failure and success passed', result.stdout)


if __name__ == '__main__':
    unittest.main()
