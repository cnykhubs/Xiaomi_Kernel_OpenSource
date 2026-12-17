#!/usr/bin/env python3
"""Find explicit module requests in an Android init rc and compare basenames.

Only direct insmod and the vendor modprobe -a form are recognized. Does not
resolve imports, aliases, dependency closure, or differently named built-ins.
"""
import argparse
import csv
import shlex
import sys
from pathlib import Path


def requests(text):
    event = '<none>'
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        tokens = shlex.split(line, comments=True)
        if not tokens:
            continue
        if tokens[0] in ('on', 'service'):
            event = line
        if tokens[0] == 'insmod' and len(tokens) >= 2:
            yield lineno, event, 'insmod', Path(tokens[1]).name
        elif '--' in tokens:
            pos = tokens.index('--')
            cmd = tokens[pos + 1:]
            if len(cmd) >= 4 and cmd[:4] == ['/vendor/bin/modprobe', '-a', '-d', '/vendor/lib/modules']:
                for name in cmd[4:]:
                    yield lineno, event, 'modprobe', name if name.endswith('.ko') else name + '.ko'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('init_rc', type=Path)
    p.add_argument('modules_order', type=Path)
    p.add_argument('modules_builtin', type=Path)
    args = p.parse_args()
    mods = {Path(s.strip()).name for s in args.modules_order.read_text().splitlines() if s.strip()}
    builtins = {Path(s.strip()).name for s in args.modules_builtin.read_text().splitlines() if s.strip()}
    out = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    out.writerow(['line', 'event', 'method', 'requested_module', 'candidate_same_basename_module', 'candidate_same_basename_builtin'])
    for line, event, method, name in requests(args.init_rc.read_text()):
        out.writerow([line, event, method, name, 'yes' if name in mods else 'no', 'yes' if name in builtins else 'no'])

if __name__ == '__main__':
    main()
