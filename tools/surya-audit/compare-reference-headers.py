#!/usr/bin/env python3
"""Compare selected stock IKHEADERS members with files in a reference tree.

Text-only triage, not C preprocessing, API/ABI validation, or proof of origin.
Use the verified archive and a trusted reference tree; never extracts tar files.
"""
import argparse
import importlib.util
from pathlib import Path
import re
import sys
import tarfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('stock_headers', HERE / 'compare-stock-headers.py')
headers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(headers)

PATHS = ('include/linux/blk-crypto.h', 'include/linux/keyslot-manager.h',
         'include/linux/blk_types.h', 'include/linux/blkdev.h',
         'include/linux/fscrypt.h', 'include/linux/bio.h',
         'include/crypto/ice.h', 'include/linux/module.h')

MODULE_LAYOUT_PATHS = ('include/linux/module.h', 'include/linux/pm.h',
                       'include/linux/cgroup-defs.h', 'include/linux/fs.h',
                       'include/linux/cred.h', 'include/linux/trace_events.h',
                       'include/linux/blk_types.h', 'include/linux/fscrypt.h',
                       'include/linux/blkdev.h', 'include/linux/sched.h',
                       'arch/arm64/include/asm/thread_info.h')


def normalized_lines(text):
    # A deliberately simple lexical heuristic: it does not parse C strings.
    text = re.sub(r'/\*.*?\*/|//[^\n]*', '', text, flags=re.S)
    return [line.strip() for line in text.splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('reference', type=Path, help='root of the reference source tree')
    parser.add_argument('--profile', choices=('encryption', 'module-layout'),
                        default='encryption', help='header set to compare')
    args = parser.parse_args()
    paths = PATHS if args.profile == 'encryption' else MODULE_LAYOUT_PATHS
    try:
        with tarfile.open(args.archive, 'r:xz') as archive:
            for path in paths:
                stock = normalized_lines(headers.read_member(archive, path))
                candidate = normalized_lines((args.reference / path).read_text(encoding='utf-8'))
                result = 'same' if stock == candidate else 'DIFFERENT'
                print('%-38s %s (stock=%d reference=%d lines)' %
                      (path, result, len(stock), len(candidate)))
        print('Heuristic only: not proof of matching implementations, ABI or FBE safety.')
        return 0
    except (OSError, UnicodeError, ValueError, tarfile.TarError) as error:
        print('comparison failed:', error, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
