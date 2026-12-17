#!/usr/bin/env python3
"""Compare selected stock fscrypt/inline-crypto interface markers.

A marker is not proof of an implementation, enabled config, policy in use,
correct encryption, compatible keys, or safe boot. This is static triage only.
"""
import argparse
import importlib.util
from pathlib import Path
import re
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('headers', ROOT / 'tools/surya-audit/compare-stock-headers.py')
headers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(headers)

# These are paths in the extracted stock kheaders, not assertions about /data.
MARKERS = (
    ('v2 policy', 'include/uapi/linux/fscrypt.h', 'FSCRYPT_POLICY_V2'),
    ('add key ioctl', 'include/uapi/linux/fscrypt.h', 'FS_IOC_ADD_ENCRYPTION_KEY'),
    ('remove key ioctl', 'include/uapi/linux/fscrypt.h', 'FS_IOC_REMOVE_ENCRYPTION_KEY'),
    ('wrapped-key UAPI flag', 'include/uapi/linux/fscrypt.h', '__FSCRYPT_ADD_KEY_FLAG_HW_WRAPPED'),
    ('fscrypt inline query', 'include/linux/fscrypt.h', 'fscrypt_inode_uses_inline_crypto'),
    ('block crypto key init', 'include/linux/blk-crypto.h', 'blk_crypto_init_key'),
    ('block wrapped-key marker', 'include/linux/bio-crypt-ctx.h', 'is_hw_wrapped'),
    ('keyslot secret derivation', 'include/linux/keyslot-manager.h', 'keyslot_manager_derive_raw_secret'),
)


def contains_token(text, token):
    return re.search(r'(?<!\w)' + re.escape(token) + r'(?!\w)', text) is not None


def inventory(archive, root):
    items = []
    with tarfile.open(archive, 'r:xz') as tar:
        for label, path, token in MARKERS:
            stock_text = headers.read_member(tar, path)
            if not contains_token(stock_text, token):
                raise ValueError('stock marker missing from archive: ' + token)
            local = root / path
            text = local.read_text(encoding='utf-8') if local.is_file() else None
            status = ('file absent' if text is None else
                      'marker found' if contains_token(text, token) else 'marker absent')
            items.append((label, path, token, status))
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='trusted stock IKHEADERS XZ archive')
    parser.add_argument('--source-root', type=Path, default=ROOT,
                        help='candidate source root (default: this checkout)')
    args = parser.parse_args()
    try:
        items = inventory(args.archive, args.source_root)
        for label, path, token, status in items:
            print('%s: stock=marker found candidate=%s (%s in %s)' % (label, status, token, path))
        missing = sum(status != 'marker found' for _, _, _, status in items)
        print('candidate markers missing in selected files: %d/%d' % (missing, len(items)))
        print('This is a raw token inventory, not proof of implementation or of the policy on /data.')
        print('RESULT: BLOCKED' if missing else 'RESULT: INCONCLUSIVE')
        return 1  # Even a complete token match is not a safety certificate.
    except (OSError, UnicodeError, ValueError, tarfile.TarError) as error:
        print('audit failed:', error, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
