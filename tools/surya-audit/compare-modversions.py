#!/usr/bin/env python3
"""Compare a stock arm64 module's vermagic and CRCs with a kernel build.

This is only a diagnostic: matching CRCs/vermagic do not establish signature,
complete ABI, hardware, encryption or runtime compatibility.
"""
import argparse
from pathlib import Path
import struct
import sys


def module_sections(path):
    data = Path(path).read_bytes()
    if len(data) < 64 or data[:6] != b'\x7fELF\x02\x01':
        raise ValueError('expected ELF64 little-endian module')
    if struct.unpack_from('<H', data, 18)[0] != 183:
        raise ValueError('expected AArch64 module')
    off = struct.unpack_from('<Q', data, 40)[0]
    entsize, count, stridx = struct.unpack_from('<HHH', data, 58)
    if entsize < 64 or not count or stridx >= count or off + entsize * count > len(data):
        raise ValueError('invalid ELF section table')
    headers = [struct.unpack_from('<IIQQQQIIQQ', data, off + entsize * i)
               for i in range(count)]

    def section(h):
        start, size = h[4], h[5]
        if start + size > len(data):
            raise ValueError('ELF section extends past file')
        return data[start:start + size]

    names = section(headers[stridx])
    sections = {}
    for h in headers:
        if h[0] >= len(names):
            raise ValueError('invalid section name offset')
        name = names[h[0]:].split(b'\0', 1)[0].decode('ascii', 'replace')
        if name in ('.modinfo', '__versions'):
            if name in sections:
                raise ValueError('duplicate ' + name + ' section')
            sections[name] = section(h)
    return sections


def read_versions(data):
    # arm64's struct modversion_info: 8-byte unsigned long and 56-byte name.
    if not data or len(data) % 64:
        raise ValueError('invalid or absent __versions section')
    versions = {}
    for pos in range(0, len(data), 64):
        crc = struct.unpack_from('<Q', data, pos)[0]
        name = data[pos + 8:pos + 64].split(b'\0', 1)[0].decode('ascii')
        if not name or name in versions or crc > 0xffffffff:
            raise ValueError('invalid module symbol version')
        versions[name] = crc
    return versions


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('module', type=Path)
    p.add_argument('symvers', type=Path, help='Module.symvers from built kernel')
    p.add_argument('--kernel-release', type=Path,
                   help='include/config/kernel.release from built kernel')
    a = p.parse_args()
    sections = module_sections(a.module)
    modinfo = sections.get('.modinfo', b'').split(b'\0')
    vermagics = [v[9:].decode('ascii') for v in modinfo if v.startswith(b'vermagic=')]
    if len(vermagics) != 1:
        raise ValueError('expected exactly one vermagic in module')
    print('stock vermagic:', vermagics[0])
    if a.kernel_release:
        release = a.kernel_release.read_text().strip()
        print('built kernel release:', release)
        print('release match:', vermagics[0].split()[0] == release)
    stock = read_versions(sections.get('__versions', b''))
    built = {}
    for line in a.symvers.read_text().splitlines():
        fields = line.split()
        if len(fields) >= 2:
            try:
                crc = int(fields[0], 16)
            except ValueError as exc:
                raise ValueError('invalid Module.symvers CRC') from exc
            name = fields[1]
            if name in built and built[name] != crc:
                raise ValueError('conflicting CRC entries for ' + name)
            built[name] = crc
    if not built:
        raise ValueError('Module.symvers has no symbols')
    matches, mismatch, missing = [], [], []
    for name, crc in sorted(stock.items()):
        if name not in built:
            missing.append(name)
        elif built[name] != crc:
            mismatch.append((name, crc, built[name]))
        else:
            matches.append(name)
    print('symbol CRCs: total=%d matching=%d mismatched=%d missing=%d' %
          (len(stock), len(matches), len(mismatch), len(missing)))
    for name, old, new in mismatch:
        print('MISMATCH %s stock=%08x built=%08x' % (name, old, new))
    for name in missing:
        print('NOT_IN_BUILD_SYMVERS', name)
    print('Missing from this build symvers is not proof of absence from other modules.')
    print('Diagnostic only: signature and runtime ABI are not verified.')
    return 1 if mismatch or missing or (a.kernel_release and vermagics[0].split()[0] != release) else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, UnicodeError, struct.error) as exc:
        print('audit failed:', exc, file=sys.stderr)
        sys.exit(2)
