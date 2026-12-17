#!/usr/bin/env python3
"""Reconstruct module_layout genksyms inputs for stock and candidate.

Diagnostic only: uses the candidate module.c with two header/config sets, not
stock module.c. Matching CRCs do not prove full ABI or runtime compatibility.
Requires Python 3.9+, gcc, and a configured candidate output directory.
"""
import argparse
import hashlib
import importlib.util
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections import deque

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_ARCHIVE = '05c8b3586cd51fe45dbadc1ceaaa3452716a1a050d5de29fc591f2e1c7247d8a'
MODVERSIONS = ROOT / 'tools/surya-audit/compare-modversions.py'
MODULE = ROOT / 'stock-surya-V14.0.1.0.SJGMIXM/vendor/lib/modules/audio_apr.ko'
REFS = re.compile(r'(?<!\w)[tesuE]#[A-Za-z_]\w*')


def read_symtypes(path):
    result = {}
    for line in path.read_text().splitlines():
        name, sep, _ = line.partition(' ')
        if not sep or name in result:
            raise ValueError('invalid or duplicate symtypes entry: ' + name)
        result[name] = line.rstrip()
    return result


def reference_paths(types, root):
    if root not in types:
        raise ValueError('symbol absent from symtypes: ' + root)
    paths, pending = {root: [root]}, deque([root])
    while pending:
        name = pending.popleft()
        for dependency in REFS.findall(types.get(name, '')):
            if dependency not in paths:
                paths[dependency] = paths[name] + [dependency]
                pending.append(dependency)
    return paths


def reachable(types, root):
    return set(reference_paths(types, root))


def extract_regular(archive, dest):
    # Archive hash is verified before calling. Never create archive symlinks.
    seen, total = set(), 0
    with tarfile.open(archive, 'r:xz') as tar:
        for member in tar:
            if not member.isfile():
                continue
            path = PurePosixPath(member.name)
            if path.is_absolute() or '..' in path.parts or not path.parts:
                raise ValueError('unsafe archive path: ' + member.name)
            if path in seen:
                raise ValueError('duplicate archive member: ' + member.name)
            seen.add(path)
            total += member.size
            if len(seen) > 10000 or member.size > 4 * 1024 * 1024 or total > 128 * 1024 * 1024:
                raise ValueError('archive resource limit exceeded')
            target = dest.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as output:
                shutil.copyfileobj(tar.extractfile(member), output)


def run(command, **kwargs):
    return subprocess.run(command, check=True, cwd=ROOT, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='verified XZ from extract-ikheaders.py')
    parser.add_argument('build_dir', type=Path, help='configured candidate O= directory')
    parser.add_argument('--show-types', action='store_true', help='print changed type definitions')
    parser.add_argument('--show-paths', action='store_true', help='print shortest reference paths')
    args = parser.parse_args()
    archive, build = args.archive.resolve(), args.build_dir.resolve()
    try:
        if hashlib.sha256(archive.read_bytes()).hexdigest() != EXPECTED_ARCHIVE:
            raise ValueError('unexpected IKHEADERS archive SHA-256')
        if not (build / 'include/generated/autoconf.h').is_file():
            raise ValueError('candidate output has no include/generated/autoconf.h')
        spec = importlib.util.spec_from_file_location('modversions', MODVERSIONS)
        modversions = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modversions)
        stock_crc = modversions.read_versions(modversions.module_sections(MODULE)['__versions'])['module_layout']
        with tempfile.TemporaryDirectory(prefix='surya-modlayout-') as tmp:
            tmp = Path(tmp)
            stock = tmp / 'stock'
            stock.mkdir()
            extract_regular(archive, stock)
            gen = tmp / 'genksyms'
            src = ROOT / 'scripts/genksyms'
            # Supply the generated header without modifying the source tree.
            shutil.copyfile(src / 'parse.tab.h_shipped', tmp / 'parse.tab.h')
            run(['gcc', '-w', '-I' + str(tmp), '-I' + str(src),
                 str(src / 'genksyms.c'), '-x', 'c', str(src / 'parse.tab.c_shipped'),
                 str(src / 'lex.lex.c_shipped'), '-o', str(gen)])
            results = {}
            for label in ('stock', 'candidate'):
                if label == 'stock':
                    includes = [stock / 'arch/arm64/include', stock / 'arch/arm64/include/generated',
                                stock / 'include', stock / 'arch/arm64/include/uapi',
                                stock / 'arch/arm64/include/generated/uapi', stock / 'include/uapi',
                                stock / 'include/generated/uapi']
                    kconfig = stock / 'include/linux/kconfig.h'
                else:
                    includes = [ROOT / 'arch/arm64/include', build / 'arch/arm64/include/generated',
                                stock / 'arch/arm64/include/generated', build / 'include',
                                ROOT / 'include', stock / 'include', ROOT / 'arch/arm64/include/uapi',
                                stock / 'arch/arm64/include/generated/uapi', ROOT / 'include/uapi',
                                build / 'include/generated/uapi', stock / 'include/generated/uapi']
                    kconfig = ROOT / 'include/linux/kconfig.h'
                preprocessed = tmp / (label + '.i')
                cmd = ['gcc', '-E', '-D__KERNEL__', '-D__GENKSYMS__', '-D__aarch64__',
                       '-DKBUILD_MODNAME="module"', '-DKBUILD_BASENAME="module"',
                       '-include', str(kconfig)]
                cmd += ['-I' + str(p) for p in includes]
                run(cmd + [str(ROOT / 'kernel/module.c'), '-o', str(preprocessed)])
                symtypes = tmp / (label + '.symtypes')
                with preprocessed.open('rb') as inp:
                    proc = run([str(gen), '-T', str(symtypes), '-r', '/dev/null'],
                               stdin=inp, stdout=subprocess.PIPE, text=True)
                match = re.search(r'__crc_module_layout = 0x([0-9a-fA-F]+);', proc.stdout)
                if not match:
                    raise ValueError('genksyms did not emit module_layout for ' + label)
                crc = int(match.group(1), 16)
                results[label] = (crc, read_symtypes(symtypes))
                print('%s reconstructed module_layout CRC: %08x' % (label, crc))
            print('stock audio module imported CRC:      %08x' % stock_crc)
            if results['stock'][0] != stock_crc:
                raise ValueError('stock reconstruction does not match module CRC; do not interpret differences')
            a, b = results['stock'][1], results['candidate'][1]
            ap, bp = reference_paths(a, 'module_layout'), reference_paths(b, 'module_layout')
            ac, bc = set(ap), set(bp)
            print('reachable type references: stock=%d candidate=%d' % (len(ac), len(bc)))
            print('shared changed definitions:')
            for name in sorted(ac & bc):
                if a.get(name) != b.get(name):
                    print(' ', name)
                    if args.show_paths:
                        print('    stock path:    ', ' -> '.join(ap[name]))
                        print('    candidate path:', ' -> '.join(bp[name]))
                    if args.show_types:
                        print('    stock:    ', a.get(name, '<absent>'))
                        print('    candidate:', b.get(name, '<absent>'))
            print('stock-only references:', ', '.join(sorted(ac - bc)))
            print('candidate-only references:', ', '.join(sorted(bc - ac)))
            print('Candidate CRC must be checked against the actual build Module.symvers.')
            print('Matching CRCs do not establish ABI, FBE, or runtime safety.')
        return 0
    except (OSError, ValueError, KeyError, tarfile.TarError, subprocess.CalledProcessError) as error:
        print('audit failed:', error, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
