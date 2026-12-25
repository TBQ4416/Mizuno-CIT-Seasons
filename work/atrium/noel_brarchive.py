"""Build and audit the optional Snow Town 1.0 archive using Windows BDS 1.26.70.3."""
import argparse
import hashlib
import json
import math
import os
import struct
import subprocess
from copy import copy
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'outputs/水野四季馆/Mizuno_Snow_Town_1.0.0.mcworld'
RESULT = SOURCE.with_name(SOURCE.stem + '_brarchive.mcworld')
DIGEST = 'c719a44ce11bdec2c1130d81abfdc85ba543dfa30c9cb1763417878130afba4f'
SERVER = ROOT / 'work/server/dedicated/bedrock_server.exe'
PACKS = ('behavior_packs/', 'resource_packs/')
HEADER = struct.Struct('<8sII')
RECORD = struct.Struct('<248pII')


def require(ok, key):
    if not ok:
        raise ValueError(f'Snow Town archive mismatch: {key}')


def entries(raw):
    """Read the BDS v1 directory table. Offsets are relative to the payload."""
    magic, count, version = HEADER.unpack_from(raw)
    start = HEADER.size + count * RECORD.size
    require(magic == bytes.fromhex('7d2725b1a0527026') and version == 1 and start <= len(raw),
            'brarchive header')
    for i in range(count):
        name, offset, size = RECORD.unpack_from(raw, HEADER.size + i * RECORD.size)
        pos = start + offset
        require(pos + size <= len(raw), name)
        yield name.decode('utf8'), raw[pos:pos + size]


def equivalent(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equivalent(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(equivalent(x, y) for x, y in zip(a, b))
    if isinstance(a, float):
        # BDS shortens decimals such as 0.11499999999999999 to 0.115.
        return math.isclose(a, b, rel_tol=2e-15) and struct.pack('<f', a) == struct.pack('<f', b)
    return a == b


def verify(source, result):
    require(hashlib.sha256(source.read_bytes()).hexdigest() == DIGEST, source)
    with ZipFile(source) as src, ZipFile(result) as out:
        expected, outer = set(src.namelist()), set(out.namelist())
        require(len(outer) == len(out.infolist()), 'duplicate ZIP paths')
        packed, optimized, manifests = set(), set(), set()
        archives = 0

        def compare(key, data):
            require(key in expected, key)
            original = src.read(key)
            if key.endswith('/manifest.json'):
                manifest = json.loads(data)
                require(manifest['header'].pop('pack_optimization_version') == '0.1.0', key)
                require(manifest == json.loads(original), key)
                manifests.add(key.removesuffix('/manifest.json'))
            elif data != original:
                require(key.startswith(PACKS) and key.endswith('.json') and
                        equivalent(json.loads(original), json.loads(data)), key)

        for path in out.namelist():
            raw = out.read(path)
            if '/__brarchive/' not in path:
                compare(path, raw)
                continue
            pack, directory = path.split('/__brarchive/', 1)
            require(path.endswith('.brarchive') and pack + '/manifest.json' in expected, path)
            optimized.add(pack)
            archives += 1
            for name, data in entries(raw):
                key = pack + '/' + directory.removesuffix('.brarchive') + '/' + name
                require(key not in packed and key in expected, key)
                packed.add(key)
                if data:
                    compare(key, data)
                else:
                    # BDS leaves e.g. OGG and structure data in separate files.
                    require(key in outer, key)
        require(optimized == manifests and len(manifests) == 5, 'optimized pack set')
        missing = expected - outer - packed
        require(not missing, sorted(missing)[:5])
        print(f'{len(expected)} source entries, {len(outer)} output entries, {archives} archives')
    print(result.stat().st_size, hashlib.sha256(result.read_bytes()).hexdigest())


def assemble(source, baked, target):
    with ZipFile(source) as src, ZipFile(target, 'x', ZIP_DEFLATED, compresslevel=9) as out:
        for item in src.infolist():
            if not item.filename.startswith(PACKS):
                out.writestr(copy(item), src.read(item), ZIP_DEFLATED, compresslevel=9)
        for path in sorted(baked.rglob('*')):
            if path.is_file():
                pack, subpath = path.relative_to(baked).as_posix().split('/', 1)
                key = pack.replace('-', '/', 1) + '/' + subpath
                info = ZipInfo(key, (2026, 12, 23, 0, 0, 0))
                out.writestr(info, path.read_bytes(), ZIP_DEFLATED, compresslevel=9)
    verify(source, target)


def build(server):
    # Only accept the known official ZIP before extracting pack paths.
    require(hashlib.sha256(SOURCE.read_bytes()).hexdigest() == DIGEST, SOURCE)
    with TemporaryDirectory(prefix='snow-br-', dir=ROOT / 'work') as folder:
        work = Path(folder)
        inputs, baked = work / 'packs', work / 'optimized'
        with ZipFile(SOURCE) as src:
            for name in src.namelist():
                if name.startswith(PACKS):
                    path = inputs / name.replace('/', '-', 1)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(src.read(name))
        config = work / 'optimizer.json'
        config.write_text(json.dumps({'input_directory': inputs.as_posix(),
                                      'output_directory': baked.as_posix(),
                                      'mode': 'brarchive', 'verbose_logging': False}), 'utf8')
        env = dict(os.environ, HOME=str(work), USERPROFILE=str(work),
                   APPDATA=str(work / 'app'), LOCALAPPDATA=str(work / 'local'))
        subprocess.run([str(server.resolve()), 'PackOptimizerConfigPath=' + config.as_posix()],
                       cwd=work, env=env, check=True, timeout=900, stdin=subprocess.DEVNULL,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        candidate = work / RESULT.name
        assemble(SOURCE, baked, candidate)
        candidate.replace(RESULT)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', type=Path, default=SERVER)
    parser.add_argument('--verify', action='store_true', help='Check existing output without BDS')
    args = parser.parse_args()
    if args.verify:
        verify(SOURCE, RESULT)
    else:
        build(args.server)
