#!/usr/bin/env python3
"""Host-test the actual binderfs_remount function with stubbed kernel helpers.

This exercises state transitions and lock balance, not a running kernel or the
real mount-option parser, namespace security, and concurrent execution.
"""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'drivers/android/binderfs.c'


def extract_function(text, name):
    start = text.index('static int ' + name + '(')
    opening = text.index('{', start)
    depth = 1
    end = opening + 1
    while depth and end < len(text):
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    if depth:
        raise ValueError('unclosed function')
    return text[start:end]


class BinderfsRemountTest(unittest.TestCase):
    def test_actual_remount_state_transitions(self):
        function = extract_function(SOURCE.read_text(), 'binderfs_remount')
        harness = r'''
#include <assert.h>
#include <errno.h>
#include <stdio.h>
struct binderfs_mount_opts { int max; int stats_mode; };
struct binderfs_info { struct binderfs_mount_opts mount_opts; };
struct super_block { void *s_fs_info; };
static int binderfs_minors_mutex __attribute__((unused));
static int locked;
static __attribute__((unused)) void mutex_lock(int *m) { (void)m; assert(!locked); locked = 1; }
static __attribute__((unused)) void mutex_unlock(int *m) { (void)m; assert(locked); locked = 0; }
#define pr_err(...) ((void)0)
static int binderfs_parse_mount_opts(char *data, struct binderfs_mount_opts *opts)
{
    opts->max = 7;
    opts->stats_mode = data[0] == 's';
    return data[0] == 'e' ? -EINVAL : 0;
}
''' + function + r'''
int main(void)
{
    struct binderfs_info info = { .mount_opts = { .max = 3, .stats_mode = 0 } };
    struct super_block sb = { .s_fs_info = &info };
    int flags = 0;
    assert(binderfs_remount(&sb, &flags, "error") == -EINVAL);
    assert(info.mount_opts.max == 3 && info.mount_opts.stats_mode == 0 && !locked);
    assert(binderfs_remount(&sb, &flags, "stats") == -EINVAL);
    assert(info.mount_opts.max == 3 && info.mount_opts.stats_mode == 0 && !locked);
    assert(binderfs_remount(&sb, &flags, "ok") == 0);
    assert(info.mount_opts.max == 7 && info.mount_opts.stats_mode == 0 && !locked);
    puts("remount state transitions passed");
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            source, exe = Path(tmp) / 'test.c', Path(tmp) / 'test'
            source.write_text(harness)
            subprocess.run(['gcc', '-std=c99', '-Wall', '-Werror', '-Wno-unused-parameter',
                            str(source), '-o', str(exe)], check=True)
            result = subprocess.run([str(exe)], capture_output=True, text=True, check=True)
            self.assertIn('remount state transitions passed', result.stdout)

    def test_missing_or_incomplete_function_rejected(self):
        with self.assertRaises((ValueError, IndexError)):
            extract_function('static int binderfs_remount(void) {', 'binderfs_remount')


if __name__ == '__main__':
    unittest.main()
