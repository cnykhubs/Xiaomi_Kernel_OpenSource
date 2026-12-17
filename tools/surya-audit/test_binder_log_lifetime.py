#!/usr/bin/env python3
"""Exercise binder transaction-log name ownership with a host ASan harness.

The harness compiles the actual log-entry declaration and name-write statement
with stubs. It does not exercise kernel races, debugfs, or binderfs itself.
"""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


def extract_declaration(text):
    match = re.search(r'struct binder_transaction_log_entry\s*\{.*?\n\};', text, re.S)
    if not match:
        raise ValueError('transaction log entry declaration not found')
    return match.group(0)


def extract_name_write(text):
    match = re.search(r'\bstrscpy\s*\(\s*e->context_name\s*,\s*proc->context->name\s*,'
                      r'\s*sizeof\s*\(\s*e->context_name\s*\)\s*\)\s*;', text)
    if not match:
        raise ValueError('bounded log-owned name write not found')
    return match.group(0)


class BinderLogLifetimeTest(unittest.TestCase):
    def test_log_owns_name_and_printer_is_bounded(self):
        header = (ROOT / 'drivers/android/binder_internal.h').read_text()
        code = (ROOT / 'drivers/android/binder.c').read_text()
        declaration = extract_declaration(header)
        write = extract_name_write(code)
        self.assertRegex(declaration, r'char\s+context_name\s*\[\s*BINDERFS_MAX_NAME\s*\+\s*1\s*\]')
        self.assertRegex(code, r'context %\.\*s node')
        self.assertRegex(code, r'\(int\)\s*sizeof\(e->context_name\),\s*e->context_name')
        harness = r'''
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
#define BINDERFS_MAX_NAME 255
static long strscpy(char *dest, const char *src, size_t size) {
    size_t i = 0;
    if (!size) return -1;
    while (i + 1 < size && src[i]) { dest[i] = src[i]; i++; }
    dest[i] = 0;
    return src[i] ? -1 : (long)i;
}
''' + declaration + r'''
struct binder_context { const char *name; };
struct binder_proc { struct binder_context *context; };
static void log_name(struct binder_transaction_log_entry *e, struct binder_proc *proc) {
''' + write + r'''
}
int main(void) {
    char *name = malloc(256);
    struct binder_context context = { .name = name };
    struct binder_proc proc = { .context = &context };
    struct binder_transaction_log_entry entry = {0}, copied;
    char output[300];
    assert(name);
    memset(name, 'x', 255); name[255] = 0;
    log_name(&entry, &proc);
    copied = entry;
    free(name);
    snprintf(output, sizeof(output), "%.*s", (int)sizeof(entry.context_name), entry.context_name);
    assert(strlen(output) == 255 && !strcmp(output, copied.context_name));
    memset(entry.context_name, 'y', sizeof(entry.context_name));
    assert(snprintf(output, sizeof(output), "%.*s", (int)sizeof(entry.context_name),
                    entry.context_name) == (int)sizeof(entry.context_name));
    puts("owned, copied and bounded log name passed");
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            source, exe = Path(tmp) / 'test.c', Path(tmp) / 'test'
            source.write_text(harness)
            subprocess.run(['gcc', '-std=c99', '-Wall', '-Werror', '-fsanitize=address',
                            '-fno-omit-frame-pointer', str(source), '-o', str(exe)], check=True)
            result = subprocess.run([str(exe)], capture_output=True, text=True, check=True)
            self.assertIn('owned, copied and bounded log name passed', result.stdout)

    def test_borrowed_pointer_write_is_rejected(self):
        with self.assertRaises(ValueError):
            extract_name_write('e->context_name = proc->context->name;')


if __name__ == '__main__':
    unittest.main()
