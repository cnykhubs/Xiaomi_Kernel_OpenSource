#!/usr/bin/env python3
"""Inventory ELF modinfo, version CRCs and PKCS#7 signer metadata.

Requires pyelftools and the openssl command. This is static analysis, not
signature verification or proof that a module loads. On-disk files are never
executed. Output is TSV with one row per module and one row per CRC entry.
"""
import argparse
import csv
import hashlib
import re
import struct
import subprocess
import sys
from pathlib import Path

try:
    from elftools.elf.elffile import ELFFile
except ImportError:
    sys.exit('Install pyelftools to run this inventory.')

MARKER = b'~Module signature appended~\n'


def signature(data):
    if not data.endswith(MARKER):
        return ('no-recognized-trailer', '', '', '', '')
    end = len(data) - len(MARKER)
    if end < 12:
        raise ValueError('truncated signature header')
    algo, digest, ident, signer_len, key_len, p1, p2, p3, length = struct.unpack('>8BI', data[end-12:end])
    if length > end-12 or (p1, p2, p3) != (0, 0, 0):
        raise ValueError('invalid signature header')
    der = data[end-12-length:end-12]
    proc = subprocess.run(['openssl', 'cms', '-cmsout', '-inform', 'DER', '-print'], input=der, capture_output=True, check=True)
    text = proc.stdout.decode('utf-8', 'replace')
    def match(pattern):
        found = re.search(pattern, text, re.MULTILINE)
        return found.group(1).strip() if found else ''
    return (f'present:id={ident},sigbytes={length}', match(r'^\s*issuer: (.*)$'),
            match(r'^\s*serialNumber: (.*)$'), match(r'^\s*algorithm: (.*)$'),
            'absent' if re.search(r'certificates:\s*<ABSENT>', text) else 'present-or-unknown')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('module_dir', type=Path)
    ap.add_argument('inventory', type=Path)
    ap.add_argument('versions', type=Path)
    args = ap.parse_args()
    modules = sorted(args.module_dir.glob('*.ko'))
    if not modules:
        ap.error('no .ko files found')
    with args.inventory.open('w', newline='') as out, args.versions.open('w', newline='') as vout:
        writer = csv.writer(out, delimiter='\t', lineterminator='\n')
        vw = csv.writer(vout, delimiter='\t', lineterminator='\n')
        writer.writerow(['module', 'sha256', 'vermagic', 'name', 'depends', 'signature', 'issuer', 'serial', 'digest', 'embedded_certificates', 'versions', 'module_layout_crc'])
        vw.writerow(['module', 'symbol', 'crc'])
        for path in modules:
            data = path.read_bytes()
            with path.open('rb') as f:
                elf = ELFFile(f)
                if elf.elfclass != 64 or not elf.little_endian:
                    raise ValueError(f'{path}: expected little-endian ELF64')
                section = elf.get_section_by_name('.modinfo')
                if section is None:
                    raise ValueError(f'{path}: missing .modinfo')
                info = {}
                for entry in section.data().split(b'\0'):
                    key, sep, val = entry.partition(b'=')
                    if sep:
                        info.setdefault(key.decode('utf-8', 'replace'), val.decode('utf-8', 'replace'))
                section = elf.get_section_by_name('__versions')
                versions = section.data() if section else b''
                if len(versions) % 64:
                    raise ValueError(f'{path}: unexpected __versions size')
                layout = ''
                for i in range(0, len(versions), 64):
                    crc = struct.unpack_from('<Q', versions, i)[0]
                    if crc > 0xffffffff:
                        raise ValueError(f'{path}: unexpected 64-bit CRC')
                    name = versions[i+8:i+64].split(b'\0', 1)[0].decode('ascii')
                    value = f'0x{crc:08x}'
                    vw.writerow([path.name, name, value])
                    if name == 'module_layout':
                        layout = value
                writer.writerow([path.name, hashlib.sha256(data).hexdigest(), info.get('vermagic', ''), info.get('name', ''), info.get('depends', ''), *signature(data), len(versions)//64, layout])

if __name__ == '__main__':
    main()
