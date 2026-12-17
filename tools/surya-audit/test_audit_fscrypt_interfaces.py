#!/usr/bin/env python3
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = HERE / 'audit-fscrypt-interfaces.py'
spec = importlib.util.spec_from_file_location('audit_fscrypt', SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class FscryptInterfacesTest(unittest.TestCase):
    def test_exact_token(self):
        self.assertTrue(audit.contains_token('#define FSCRYPT_POLICY_V2 2', 'FSCRYPT_POLICY_V2'))
        self.assertFalse(audit.contains_token('XFSCRYPT_POLICY_V2_EXTRA', 'FSCRYPT_POLICY_V2'))

    def test_archive_missing_marker_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / 'test.tar.xz'
            with tarfile.open(archive, 'w:xz') as tar:
                entry = tarfile.TarInfo(audit.MARKERS[0][1])
                data = b'unrelated'
                entry.size = len(data)
                tar.addfile(entry, io.BytesIO(data))
            with self.assertRaises(ValueError):
                audit.inventory(archive, root)

    def test_full_marker_match_still_inconclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            candidate = root / 'candidate'
            contents = {}
            for _, path, token in audit.MARKERS:
                contents.setdefault(path, []).append(token)
            archive = root / 'test.tar.xz'
            with tarfile.open(archive, 'w:xz') as tar:
                for path, tokens in contents.items():
                    data = ('\n'.join(tokens) + '\n').encode()
                    entry = tarfile.TarInfo(path)
                    entry.size = len(data)
                    tar.addfile(entry, io.BytesIO(data))
                    target = candidate / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
            result = subprocess.run([sys.executable, str(SCRIPT), str(archive),
                                     '--source-root', str(candidate)],
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 1)
            self.assertIn('RESULT: INCONCLUSIVE', result.stdout)

    def test_candidate_is_blocked_against_supplied_stock(self):
        archive = Path('/tmp/surya-kheaders.tar.xz')
        if not archive.exists():
            self.skipTest('optional locally extracted stock archive not present')
        items = audit.inventory(archive, ROOT)
        self.assertTrue(any(status != 'marker found' for _, _, _, status in items))
        result = subprocess.run([sys.executable, str(SCRIPT), str(archive)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn('RESULT: BLOCKED', result.stdout)


if __name__ == '__main__':
    unittest.main()
