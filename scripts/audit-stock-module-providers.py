#!/usr/bin/env python3
"""Locate candidate-missing symbol names in stock modules' __ksymtab entries.

A provider name is not proof of compatible CRC or successful loading. Does not
inspect kernel vmlinux exports; modules.dep is treated as recorded, not as a
complete proof of the runtime load sequence.
"""
import argparse
import csv
import re
import subprocess
from collections import defaultdict
from pathlib import Path


def exports(path):
    result = subprocess.run(['readelf', '-Ws', str(path)], check=True, capture_output=True, text=True)
    out = set()
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) < 8 or fields[3] != 'OBJECT' or fields[6] == 'UND':
            continue
        name = fields[7]
        if name.startswith('__ksymtab_') and name != '__ksymtab_strings':
            out.add(name[len('__ksymtab_'):])
    return out


def dependencies(path):
    result = {}
    for line in path.read_text().splitlines():
        name, sep, deps = line.partition(':')
        if not sep:
            raise ValueError(f'invalid modules.dep line: {line!r}')
        module = Path(name).name
        if module in result:
            raise ValueError(f'duplicate module in modules.dep: {module}')
        result[module] = {Path(dep).name for dep in deps.split()}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module_dir', type=Path)
    parser.add_argument('comparison', type=Path)
    args = parser.parse_args()
    modules = sorted(args.module_dir.glob('*.ko'))
    if not modules:
        parser.error('no .ko files found')
    providers = defaultdict(set)
    for module in modules:
        for symbol in exports(module):
            providers[symbol].add(module.name)
    deps = dependencies(args.module_dir / 'modules.dep')
    with args.comparison.open(newline='') as f:
        rows = [r for r in csv.DictReader(f, delimiter='\t') if r['comparison'] == 'not-in-symvers']
    out = csv.writer(__import__('sys').stdout, delimiter='\t', lineterminator='\n')
    out.writerow(['consumer', 'symbol', 'stock_crc', 'stock_module_providers', 'providers_in_modules_dep'])
    for row in rows:
        owners = providers[row['symbol']]
        recorded = owners & deps.get(row['module'], set())
        out.writerow([row['module'], row['symbol'], row['stock_crc'], ','.join(sorted(owners)) or '<none>', ','.join(sorted(recorded)) or '<none>'])

if __name__ == '__main__':
    main()
