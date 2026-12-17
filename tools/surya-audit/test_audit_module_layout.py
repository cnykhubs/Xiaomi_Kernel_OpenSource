#!/usr/bin/env python3
import importlib.util
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

script = Path(__file__).resolve().parent / 'audit-module-layout.py'
spec = importlib.util.spec_from_file_location('audit_layout', script)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def make_tar(path, entries):
    with tarfile.open(path, 'w:xz') as tar:
        for name, kind in entries:
            entry = tarfile.TarInfo(name)
            if kind == 'symlink':
                entry.type = tarfile.SYMTYPE
                entry.linkname = '/etc/passwd'
                tar.addfile(entry)
            else:
                entry.size = 1
                tar.addfile(entry, io.BytesIO(b'x'))


class ModuleLayoutAuditTest(unittest.TestCase):
    def test_reachable_handles_cycles_and_unknown(self):
        types = {'module_layout': 'module_layout s#one *',
                 's#one': 's#one struct one { s#one * p ; s#unknown * q ; }'}
        self.assertEqual(audit.reachable(types, 'module_layout'),
                         {'module_layout', 's#one', 's#unknown'})

    def test_shortest_reference_path(self):
        types = {'module_layout': 'module_layout s#a * s#b *',
                 's#a': 's#a s#b *', 's#b': 's#b s#target *'}
        self.assertEqual(audit.reference_paths(types, 'module_layout')['s#target'],
                         ['module_layout', 's#b', 's#target'])

    def test_missing_root(self):
        with self.assertRaises(ValueError):
            audit.reachable({}, 'module_layout')

    def test_duplicate_type_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'types'
            p.write_text('s#x first\ns#x second\n')
            with self.assertRaises(ValueError):
                audit.read_symtypes(p)

    def test_symlinks_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tar(root / 'a.xz', [('header', 'file'), ('badlink', 'symlink')])
            (root / 'out').mkdir()
            audit.extract_regular(root / 'a.xz', root / 'out')
            self.assertEqual((root / 'out/header').read_bytes(), b'x')
            self.assertFalse((root / 'out/badlink').exists())

    def test_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tar(root / 'a.xz', [('../outside', 'file')])
            (root / 'out').mkdir()
            with self.assertRaises(ValueError):
                audit.extract_regular(root / 'a.xz', root / 'out')
            self.assertFalse((root / 'outside').exists())

    def test_duplicate_member_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_tar(root / 'a.xz', [('same', 'file'), ('./same', 'file')])
            (root / 'out').mkdir()
            with self.assertRaises(ValueError):
                audit.extract_regular(root / 'a.xz', root / 'out')


if __name__ == '__main__':
    unittest.main()
