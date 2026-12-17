#!/usr/bin/env python3
"""Verify detached PKCS#7 module signatures against a supplied public cert.

This tests signature integrity only, not kernel trust, ABI, or runtime behavior.
No stock module is executed. Requires openssl.
"""
import argparse
import csv
import struct
import subprocess
import tempfile
from pathlib import Path

MARKER = b'~Module signature appended~\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('modules', type=Path)
    ap.add_argument('certificate_pem', type=Path)
    args = ap.parse_args()
    modules = sorted(args.modules.glob('*.ko'))
    if not modules:
        ap.error('no modules found')
    writer = csv.writer(__import__('sys').stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(['module', 'signature_verification'])
    failed = False
    with tempfile.TemporaryDirectory(prefix='surya-verify-') as d:
        content, sig = Path(d)/'content', Path(d)/'signature'
        for path in modules:
            data = path.read_bytes()
            if not data.endswith(MARKER) or len(data) < len(MARKER)+12:
                result = 'missing-trailer'
            else:
                off = len(data)-len(MARKER)-12
                sig_len = struct.unpack('>I', data[off+8:off+12])[0]
                if sig_len > off:
                    result = 'invalid-length'
                else:
                    content.write_bytes(data[:off-sig_len])
                    sig.write_bytes(data[off-sig_len:off])
                    p = subprocess.run(['openssl', 'cms', '-verify', '-binary', '-inform', 'DER', '-in', str(sig), '-content', str(content), '-certfile', str(args.certificate_pem), '-noverify', '-out', '/dev/null'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    result = 'ok' if p.returncode == 0 else 'failed'
            failed |= result != 'ok'
            writer.writerow([path.name, result])
    return int(failed)

if __name__ == '__main__':
    raise SystemExit(main())
