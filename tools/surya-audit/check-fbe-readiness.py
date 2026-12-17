#!/usr/bin/env python3
"""Read-only, conservative FBE prerequisites audit. Never modifies a device."""
import argparse
from pathlib import Path
import re
import sys


CONFIG_RE = re.compile(r'^CONFIG_([A-Za-z0-9_]+)=(.*)$')


def read_config(path):
    values = {}
    for line in Path(path).read_text().splitlines():
        match = CONFIG_RE.fullmatch(line)
        if match:
            name, value = match.groups()
            if name in values:
                raise ValueError('duplicate CONFIG_' + name)
            values[name] = value
    if not values:
        raise ValueError('config contains no enabled or valued symbols')
    return values


def data_entry(path):
    entries = []
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        fields = line.split()
        if len(fields) < 2 or fields[1] != '/data':
            continue
        if len(fields) != 5:
            raise ValueError('unsupported /data fstab syntax on line %d' % number)
        entries.append(fields)
    if len(entries) != 1:
        raise ValueError('expected exactly one /data entry, found %d' % len(entries))
    return entries[0]


def audit(fstab, stock, built):
    entry = data_entry(fstab)
    _, mountpoint, filesystem, mount_flags, manager_flags = entry
    mount = set(mount_flags.split(','))
    manager = set(manager_flags.split(','))
    stock_config, config = read_config(stock), read_config(built)
    required = []
    if filesystem == 'f2fs':
        required.extend(['F2FS_FS', 'F2FS_FS_ENCRYPTION', 'FS_ENCRYPTION'])
    elif filesystem == 'ext4':
        required.extend(['EXT4_FS', 'EXT4_FS_ENCRYPTION', 'FS_ENCRYPTION'])
    else:
        raise ValueError('unsupported /data filesystem: ' + filesystem)
    if 'inlinecrypt' in mount or any(x.startswith('fileencryption=ice') for x in manager):
        required.extend(['BLK_INLINE_ENCRYPTION', 'FS_ENCRYPTION_INLINE_CRYPT'])
    required = list(dict.fromkeys(required))
    print('reference /data: filesystem=%s mount_options=%s fs_mgr_options=%s' %
          (filesystem, mount_flags, manager_flags))
    blockers = []
    for name in required:
        expected = stock_config.get(name, 'n')
        actual = config.get(name, 'n')
        print('CONFIG_%s: stock=%s build=%s' % (name, expected, actual))
        if expected != 'y':
            blockers.append('reference config does not confirm CONFIG_%s=y' % name)
        if actual != 'y':
            blockers.append('build does not have CONFIG_%s=y' % name)
    if 'wrappedkey' in manager:
        blockers.append('wrappedkey behavior and hardware key compatibility are not validated')
    if any(x.startswith('fileencryption=') for x in manager):
        blockers.append('existing encrypted data compatibility is not validated')
    if 'formattable' in manager:
        print('WARNING: reference fstab marks /data formattable; boot may change data')
    for reason in blockers:
        print('BLOCKER:', reason)
    print('RESULT: BLOCKED' if blockers else 'RESULT: NO CHECKED BLOCKERS (not a safety certification)')
    return 1 if blockers else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fstab', type=Path)
    parser.add_argument('stock_config', type=Path)
    parser.add_argument('build_config', type=Path)
    args = parser.parse_args()
    try:
        return audit(args.fstab, args.stock_config, args.build_config)
    except (ValueError, OSError, UnicodeError) as error:
        print('FBE audit failed:', error, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
