#!/usr/bin/env python3
"""Compare selected stock IKHEADERS structures/config without extracting tar."""
import argparse
from pathlib import Path
import re
import sys
import tarfile

PAIRS = [('include/linux/module.h', 'module'),
         ('include/linux/module.h', 'module_layout'),
         ('include/linux/module.h', 'modversion_info'),
         ('include/linux/moduleparam.h', 'kernel_param'),
         ('include/linux/export.h', 'kernel_symbol'),
         ('include/linux/tracepoint-defs.h', 'tracepoint'),
         ('include/linux/device.h', 'device'),
         ('include/linux/blk_types.h', 'bio')]
ROOT = Path(__file__).resolve().parents[2]


def read_member(archive, name):
    matches = [m for m in archive.getmembers() if m.name.removeprefix('./') == name]
    if len(matches) != 1 or not matches[0].isfile() or matches[0].size > 4 * 1024 * 1024:
        raise ValueError('missing, duplicate, non-regular or oversized member: ' + name)
    return archive.extractfile(matches[0]).read().decode('utf-8')


def struct_text(text, name):
    text = re.sub(r'/\*.*?\*/|//[^\n]*', '', text, flags=re.S)
    match = re.search(r'\bstruct\s+' + re.escape(name) + r'\s*\{', text)
    if not match:
        raise ValueError('struct not found: ' + name)
    depth, i = 1, match.end()
    while depth and i < len(text):
        depth += (text[i] == '{') - (text[i] == '}')
        i += 1
    if depth or not re.match(r'[^;{}]*;', text[i:]):
        raise ValueError('incomplete struct: ' + name)
    return '\n'.join(line.strip() for line in text[match.start():i].splitlines() if line.strip())


def config_values(text):
    return dict(re.findall(r'^(CONFIG_\w+)=(.*)$', text, re.M))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('build_config', type=Path)
    args = parser.parse_args()
    try:
        with tarfile.open(args.archive, 'r:xz') as archive:
            autoconf = dict(re.findall(r'^#define (CONFIG_\w+) (.+)$',
                                       read_member(archive, 'include/generated/autoconf.h'), re.M))
            stock = config_values((ROOT / 'stock-surya-V14.0.1.0.SJGMIXM/bootRE/ikconfig').read_text())
            expected = {(k + '_MODULE' if v == 'm' else k): ('1' if v in ('y', 'm') else v)
                        for k, v in stock.items()}
            print('stock ikconfig vs archive autoconf: %d keys, %d differences' %
                  (len(expected), len(set(expected.items()) ^ set(autoconf.items()))))
            build = config_values(args.build_config.read_text())
            for path, name in PAIRS:
                local = struct_text((ROOT / path).read_text(), name)
                remote = struct_text(read_member(archive, path), name)
                print('struct %-16s %s' % (name, 'same text' if local == remote else 'DIFFERENT'))
                if name == 'module':
                    options = sorted(set(re.findall(r'CONFIG_\w+', remote)))
                    for option in options:
                        a, b = stock.get(option, 'n'), build.get(option, 'n')
                        if a != b:
                            print('  %s stock=%s build=%s' % (option, a, b))
                    print('  direct CONFIG references: %d; differing values: %d' %
                          (len(options), sum(stock.get(o, 'n') != build.get(o, 'n') for o in options)))
        print('Text/config comparison is not a preprocessed ABI or CRC comparison.')
        return 0
    except (OSError, ValueError, tarfile.TarError) as error:
        print('comparison failed:', error, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
