#!/usr/bin/env python3
"""Compare stock module __versions with a candidate kernel Module.symvers.

A missing symbol here may be supplied by another module, not the kernel.
Matching CRCs do not prove ABI or loadability. Signature and dependencies are
separate checks. The input stock TSV is produced by audit-stock-modules.py.
"""
import argparse
import csv
import sys
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stock_crcs', type=Path)
    p.add_argument('candidate_symvers', type=Path)
    args = p.parse_args()
    symbols = {}
    with args.candidate_symvers.open() as f:
        for line in f:
            fields = line.rstrip('\n').split('\t')
            if len(fields) < 4:
                raise ValueError('malformed Module.symvers')
            crc, name, owner, kind = fields[:4]
            value = (int(crc, 16), owner, kind)
            if name in symbols and symbols[name] != value:
                raise ValueError(f'duplicate conflicting symbol: {name}')
            symbols[name] = value
    w = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    w.writerow(['module', 'symbol', 'stock_crc', 'candidate_crc', 'candidate_owner', 'candidate_export', 'comparison'])
    with args.stock_crcs.open(newline='') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            value = symbols.get(row['symbol'])
            if value is None:
                w.writerow([row['module'], row['symbol'], row['crc'], '', '', '', 'not-in-symvers'])
            else:
                crc, owner, kind = value
                comparison = 'match' if int(row['crc'], 16) == crc else 'mismatch'
                w.writerow([row['module'], row['symbol'], row['crc'], f'0x{crc:08x}', owner, kind, comparison])

if __name__ == '__main__':
    main()
