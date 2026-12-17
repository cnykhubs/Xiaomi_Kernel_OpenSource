#!/usr/bin/env python3
"""Inspect a single gzip-wrapped ARM64 Image; do not infer bootloader policy."""
import argparse
import hashlib
import struct
import sys
import zlib
from pathlib import Path


def inspect(data):
    stream = zlib.decompressobj(16 + zlib.MAX_WBITS)
    raw = stream.decompress(data) + stream.flush()
    if not stream.eof or stream.unused_data:
        raise ValueError('expected one complete gzip stream and no trailing bytes')
    if len(raw) < 64 or raw[56:60] != b'ARM\x64':
        raise ValueError('not an ARM64 Image header')
    text_offset, image_size, flags = struct.unpack_from('<QQQ', raw, 8)
    marker = b'\xd0\x0d\xfe\xed'
    offsets = []
    pos = 0
    while (pos := raw.find(marker, pos)) != -1:
        offsets.append(pos)
        pos += 1
    return raw, text_offset, image_size, flags, offsets


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('image', type=Path)
    args = ap.parse_args()
    try:
        data = args.image.read_bytes()
        raw, offset, size, flags, hits = inspect(data)
    except (OSError, ValueError, zlib.error) as exc:
        ap.exit(2, f'error: {exc}\n')
    print('input:', args.image)
    print('gzip bytes:', len(data))
    print('gzip sha256:', hashlib.sha256(data).hexdigest())
    print('payload bytes:', len(raw))
    print('payload sha256:', hashlib.sha256(raw).hexdigest())
    print(f'ARM64 Image: text_offset=0x{offset:x} image_size=0x{size:x} flags=0x{flags:x}')
    print('FDT magic hits:', len(hits))
    print('FDT magic offsets:', ', '.join(map(str, hits)) if hits else 'none')
    print('Note: magic hits alone do not validate FDT; no hits excludes an uncompressed FDT in this payload.')
    print('This does not establish bootloader DT selection, overlay application, or flash safety.')

if __name__ == '__main__':
    main()
