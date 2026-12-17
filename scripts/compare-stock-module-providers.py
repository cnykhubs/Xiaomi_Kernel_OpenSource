#!/usr/bin/env python3
"""Compare imported stock-module CRCs against stock-module ELF export CRCs.

The stock kernel's own exports are not inspected. A match does not establish
loadability on a different kernel, signature trust, or runtime behavior.
"""
import argparse
import csv
import subprocess
import sys
from collections import defaultdict
from pathlib import Path


def read_exports(path):
    text = subprocess.run(['readelf', '-Ws', str(path)], check=True,
                          capture_output=True, text=True).stdout
    exports = set()
    crcs = {}
    for line in text.splitlines():
        fields = line.split()
        if len(fields) < 8:
            continue
        value, kind, index, name = fields[1], fields[3], fields[6], fields[7]
        if kind == 'OBJECT' and index != 'UND' and name.startswith('__ksymtab_') and name != '__ksymtab_strings':
            exports.add(name[len('__ksymtab_'):])
        if name.startswith('__crc_') and index == 'ABS':
            symbol = name[len('__crc_'):]
            crc = int(value, 16)
            if crc > 0xffffffff or (symbol in crcs and crcs[symbol] != crc):
                raise ValueError(f'invalid or conflicting CRC for {symbol} in {path}')
            crcs[symbol] = crc
    return {name: crcs.get(name) for name in exports}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('module_dir', type=Path)
    ap.add_argument('versions', type=Path)
    args = ap.parse_args()
    modules = sorted(args.module_dir.glob('*.ko'))
    if not modules:
        ap.error('no .ko files found')
    providers = defaultdict(list)
    for module in modules:
        for name, crc in read_exports(module).items():
            providers[name].append((module.name, crc))
    output = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    output.writerow(['consumer', 'symbol', 'consumer_crc', 'provider', 'provider_crc', 'comparison'])
    with args.versions.open(newline='') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            for owner, crc in sorted(providers.get(row['symbol'], [])):
                if owner == row['module']:
                    continue
                value = int(row['crc'], 16)
                status = 'unknown' if crc is None else 'match' if value == crc else 'mismatch'
                output.writerow([row['module'], row['symbol'], row['crc'], owner,
                                 f'0x{crc:08x}' if crc is not None else '<unknown>', status])

if __name__ == '__main__':
    main()
