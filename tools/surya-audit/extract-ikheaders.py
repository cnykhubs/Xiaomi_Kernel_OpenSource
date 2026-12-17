#!/usr/bin/env python3
"""Extract an embedded XZ headers archive from a gzip-compressed kernel Image.

Only validates archive metadata and writes the XZ stream; never extracts tar
members, follows archive links, or executes anything from the archive.
"""
import argparse
import gzip
import hashlib
import io
import lzma
from pathlib import Path
import tarfile
import sys

XZ_MAGIC = b'\xfd7zXZ\x00'
LIMIT = 128 * 1024 * 1024
REQUIRED = {'include/linux/module.h', 'include/generated/autoconf.h',
            'include/generated/utsrelease.h'}


def find_headers(image):
    candidates = []
    offset = 0
    inspected = 0
    while True:
        pos = image.find(XZ_MAGIC, offset)
        if pos < 0:
            break
        inspected += 1
        if inspected > 256:
            raise ValueError('too many XZ candidates')
        offset = pos + 1
        try:
            decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=LIMIT)
            data = decoder.decompress(image[pos:], max_length=LIMIT + 1)
            if not decoder.eof or len(data) > LIMIT:
                continue
            consumed = len(image) - pos - len(decoder.unused_data)
            with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as archive:
                found = set()
                count = 0
                for member in archive:
                    count += 1
                    if count > 20000:
                        raise ValueError('too many archive members')
                    name = member.name.removeprefix('./')
                    if name in REQUIRED:
                        if not member.isfile() or name in found:
                            raise ValueError('invalid or duplicate required member: ' + name)
                        found.add(name)
                if found == REQUIRED:
                    candidates.append((pos, image[pos:pos + consumed], count))
        except (lzma.LZMAError, tarfile.TarError, EOFError):
            continue
    if len(candidates) != 1:
        raise ValueError('expected one embedded headers archive, found %d' % len(candidates))
    return candidates[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kernel', type=Path, help='gzip-compressed kernel Image')
    parser.add_argument('output', type=Path, help='output .tar.xz (must not already exist)')
    args = parser.parse_args()
    try:
        with gzip.open(args.kernel, 'rb') as stream:
            image = stream.read(LIMIT + 1)
        if len(image) > LIMIT:
            raise ValueError('decompressed kernel is too large')
        offset, archive, count = find_headers(image)
        # Exclusive creation avoids accidentally overwriting the original image.
        with args.output.open('xb') as output:
            output.write(archive)
        print('offset=%#x size=%d members=%d sha256=%s' %
              (offset, len(archive), count, hashlib.sha256(archive).hexdigest()))
        print('Archive may contain unsafe links: inspect it; do not extract blindly.')
        return 0
    except (ValueError, OSError, EOFError) as error:
        print('IKHEADERS extraction failed:', error, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
