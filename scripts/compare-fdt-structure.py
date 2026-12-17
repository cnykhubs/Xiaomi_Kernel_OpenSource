#!/usr/bin/env python3
"""Compare two flattened device trees as raw node/property data.

Inputs must be standalone FDT blobs, not concatenated images. Byte differences
include phandle renumbering and ordering and are NOT semantic incompatibilities.
A reconstructed tree is not necessarily the DT used by a bootloader.
"""
import argparse
import csv
import hashlib
import struct
import sys
from pathlib import Path

MAGIC = 0xd00dfeed


def load(path):
    data = path.read_bytes()
    if len(data) < 40:
        raise ValueError('short FDT header')
    magic, total, off_struct, off_strings, _, _, _, _, size_strings, size_struct = struct.unpack_from('>10I', data)
    if magic != MAGIC or total != len(data):
        raise ValueError('expected one complete standalone FDT')
    if off_struct + size_struct > total or off_strings + size_strings > total:
        raise ValueError('FDT block exceeds file')
    strings = data[off_strings:off_strings + size_strings]
    end = off_struct + size_struct
    pos = off_struct
    stack = []
    nodes = set()
    props = {}
    while pos + 4 <= end:
        token = struct.unpack_from('>I', data, pos)[0]
        pos += 4
        if token == 1:
            stop = data.find(b'\0', pos, end)
            if stop < 0:
                raise ValueError('unterminated node name')
            name = data[pos:stop].decode('utf-8')
            pos = (stop + 4) & ~3
            if not stack and name:
                raise ValueError('nonempty root node')
            if stack and (not name or '/' in name):
                raise ValueError('invalid child node name')
            stack.append(name)
            node = '/' + '/'.join(stack[1:])
            if node in nodes:
                raise ValueError('duplicate node')
            nodes.add(node)
        elif token == 2:
            if not stack:
                raise ValueError('unbalanced end node')
            stack.pop()
        elif token == 3:
            if not stack or pos + 8 > end:
                raise ValueError('invalid property header')
            length, nameoff = struct.unpack_from('>II', data, pos)
            pos += 8
            if pos + length > end or nameoff >= len(strings):
                raise ValueError('invalid property bounds')
            stop = strings.find(b'\0', nameoff)
            if stop < 0:
                raise ValueError('unterminated property name')
            name = strings[nameoff:stop].decode('utf-8')
            key = ('/' + '/'.join(stack[1:]), name)
            if key in props:
                raise ValueError('duplicate property')
            props[key] = data[pos:pos + length]
            pos = (pos + length + 3) & ~3
        elif token == 4:
            continue
        elif token == 9:
            if stack:
                raise ValueError('unclosed node')
            return nodes, props
        else:
            raise ValueError(f'unknown structure token {token}')
    raise ValueError('missing FDT_END')


def desc(value):
    if value is None:
        return ('<absent>', '<absent>')
    return (len(value), hashlib.sha256(value).hexdigest())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stock', type=Path)
    p.add_argument('candidate', type=Path)
    a = p.parse_args()
    try:
        left_nodes, left_props = load(a.stock)
        right_nodes, right_props = load(a.candidate)
    except (ValueError, OSError, UnicodeError) as exc:
        p.exit(2, f'error: {exc}\n')
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(['kind', 'path', 'property', 'status', 'stock_len', 'stock_sha256', 'candidate_len', 'candidate_sha256'])
    for node in sorted(left_nodes ^ right_nodes):
        writer.writerow(['node', node, '<none>', 'stock-only' if node in left_nodes else 'candidate-only', '<none>', '<none>', '<none>', '<none>'])
    for key in sorted(left_props.keys() | right_props.keys()):
        l, r = left_props.get(key), right_props.get(key)
        if l == r:
            continue
        status = 'candidate-only' if l is None else 'stock-only' if r is None else 'changed-bytes'
        writer.writerow(['property', *key, status, *desc(l), *desc(r)])

if __name__ == '__main__':
    main()
