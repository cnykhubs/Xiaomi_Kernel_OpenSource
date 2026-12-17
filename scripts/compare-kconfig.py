#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Compare generated kernel configurations without equating missing and unset.

Usage: python3 scripts/compare-kconfig.py STOCK_IKCONFIG CANDIDATE_CONFIG
Only configuration-file differences are reported; neither ABI nor behavior is
validated. Build-generated .config files should be compared, not defconfigs.
"""

import argparse
import re
from pathlib import Path

ASSIGNMENT = re.compile(r'^(CONFIG_[A-Za-z0-9_]+)=(.*)$')
UNSET = re.compile(r'^# (CONFIG_[A-Za-z0-9_]+) is not set$')


def load(path):
    values = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = ASSIGNMENT.fullmatch(line)
        if match:
            key, value = match.groups()
        else:
            match = UNSET.fullmatch(line)
            if not match:
                continue
            key, value = match.group(1), "n"
        if key in values:
            raise ValueError(f"{path}:{number}: duplicate {key}")
        values[key] = value
    if not values:
        raise ValueError(f"{path}: no CONFIG entries found")
    return values


def differences(stock, candidate):
    for key in sorted(stock.keys() | candidate.keys()):
        old, new = stock.get(key), candidate.get(key)
        if old != new:
            yield key, old if old is not None else "<absent>", new if new is not None else "<absent>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--prefix", default="CONFIG_", help="only show symbols starting with this prefix")
    args = parser.parse_args()
    try:
        stock, candidate = load(args.stock), load(args.candidate)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print("symbol\tstock\tcandidate")
    for symbol, old, new in differences(stock, candidate):
        if symbol.startswith(args.prefix):
            print(f"{symbol}\t{old}\t{new}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
