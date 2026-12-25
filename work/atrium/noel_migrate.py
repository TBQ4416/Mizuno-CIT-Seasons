"""Move the shipping 1.0.2 town's exhibition slots to the Life 2.5 palette.

This is an offline layout conversion for the stock town only. Several former
decorations are reassigned by exhibition slot, so never run it on player saves.
"""
import collections
import io
import re
import struct
from pathlib import Path

import leveldb
import nbtlib as nb
import numpy as np

from common import sha
from inspectdb import get, sub, xyzkey


# Preserve the aquarium, the kitchen, and the garden as their vanilla equivalents.
# Reuse the stone gallery's 16 retired specimens and four paving samples by the
# pond for Life's 12 new connected blocks and eight different stone walls.
TARGETS = {
    'mzc:je_'+base+(f'_{i}' if i else ''): 'minecraft:'+vanilla
    for base, vanilla, count in [
        ('cake', 'cake', 3), ('coarse_dirt', 'coarse_dirt', 1),
        ('gravel', 'gravel', 1), ('kelp_plant', 'kelp', 2),
        ('large_fern', 'large_fern', 2), ('lily_pad', 'waterlily', 3),
        ('seagrass', 'seagrass', 3), ('tall_seagrass', 'seagrass', 2),
        ('tall_grass', 'tall_grass', 2)
    ] for i in range(count)
}
TARGETS.update({
    'mzc:je_grass_block': 'minecraft:grass_block',
    'mzc:je_grass_block_4': 'minecraft:grass_block',
    'mzc:je_grass_block_1': 'mzc:ctm_birch_double_slab',
    'mzc:je_grass_block_2': 'mzc:ctm_brick_double_slab',
    'mzc:je_grass_block_3': 'mzc:ctm_mossy_stone_brick_double_slab',
    'mzc:je_dirt_path': 'mzc:ctm_grass_path',
    'mzc:je_stone': 'mzc:ctm_sandstone',
    'mzc:je_sculk_1': 'mzc:ctm_chiseled_sandstone',
    'mzc:je_sculk': 'mzc:ctm_red_sandstone',
    'mzc:je_deepslate': 'mzc:ctm_chiseled_red_sandstone',
    'mzc:je_mossy_stone_bricks_2': 'mzc:ctm_chiseled_stone_bricks',
    'mzc:je_mossy_stone_bricks_1': 'mzc:ctm_quartz_double_slab',
    'mzc:je_mossy_stone_bricks': 'mzc:je_end_stone_brick_wall',
    'mzc:je_cracked_stone_bricks_2': 'mzc:je_red_nether_brick_wall',
    'mzc:je_cracked_stone_bricks_1': 'mzc:ctm_red_nether_brick_double_slab',
    'mzc:je_cracked_stone_bricks': 'mzc:ctm_nether_brick_double_slab',
    'mzc:je_infested_cracked_stone_bricks': 'mzc:je_nether_brick_wall',
    'mzc:je_infested_cracked_stone_bricks_1': 'mzc:je_brick_wall',
    'mzc:je_infested_cracked_stone_bricks_2': 'mzc:je_stone_brick_wall',
    'mzc:je_infested_mossy_stone_bricks': 'mzc:je_mossy_stone_brick_wall',
    'mzc:je_infested_mossy_stone_bricks_1': 'mzc:je_mossy_cobblestone_wall',
    'mzc:je_infested_mossy_stone_bricks_2': 'mzc:je_cobblestone_wall',
})
FIXED_ENDS = {'mzc:glass_'+c for c in ('lime', 'brown', 'magenta', 'pink', 'light_gray')}
AQUARIUM = frozenset((-11, y, z) for y in (65, 66) for z in range(-87, -74))


def convert(name, states):
    """Return the expected full ID and states at an original model's coordinates."""
    if name in FIXED_ENDS:
        return name, {k: v for k, v in states.items() if k not in ('mzc:cap_a', 'mzc:cap_b')}
    if name not in TARGETS:
        return name, states
    target = TARGETS[name]
    result = {}
    upper = bool(states.get('minecraft:multi_block_part', 0))
    if target.endswith('_wall'):
        # West and east arms meet the adjoining stone samples at X=112 and 116.
        mask = {'mzc:je_end_stone_brick_wall': 8, 'mzc:je_red_nether_brick_wall': 2}
        result = {'mzc:wall_mask': mask.get(target, 0), 'mzc:wall_profile': 0}
        if target == 'mzc:je_mossy_stone_brick_wall':
            result['mzc:wall_moss'] = 0  # model_placement.variant([110,64,18],3)
    elif target == 'mzc:ctm_grass_path':
        # ctm.pathTile(0, [-80,63,-85]) selects the first mottled tile, 47.
        result = {'mzc:path_a': 7, 'mzc:path_b': 5}
    elif target == 'mzc:ctm_quartz_double_slab':
        result = {'mzc:ctm_a': 0, 'mzc:ctm_b': 0, 'mzc:ctm_c': 0}
    elif target.startswith('mzc:ctm_'):
        result = {'mzc:vertical_join': 0}
    elif target == 'minecraft:cake':
        result = {'bite_counter': states.get('mzc:bites', 0)}
    elif target in ('minecraft:large_fern', 'minecraft:tall_grass'):
        result = {'upper_block_bit': upper}
    elif target == 'minecraft:kelp':
        result = {'kelp_age': 25}
    elif target == 'minecraft:seagrass':
        kind = ('double_top' if upper else 'double_bot') if 'tall_seagrass' in name else 'default'
        result = {'sea_grass_type': kind}
    return target, result


def _entry(name, states, version):
    def tag(value):
        if isinstance(value, bool):
            return nb.Byte(value)
        return nb.String(value) if isinstance(value, str) else nb.Int(value)
    return nb.File({'name': nb.String(name), 'states': nb.Compound({k: tag(v) for k, v in states.items()}),
                    'version': nb.Int(version)})


def _layer(voxels, palette):
    """Encode 4096 XZY indices, padding each 32-bit little-endian word independently."""
    bits = next(n for n in (1, 2, 3, 4, 5, 6, 8, 16) if len(palette) <= 1 << n)
    step = 32 // bits
    flat = np.pad(voxels.ravel().astype('<u4'), (0, -4096 % step))
    shifted = flat.reshape(-1, step) << (np.arange(step, dtype='<u4') * bits)
    words = np.bitwise_or.reduce(shifted, axis=1)
    out = io.BytesIO()
    out.write(bytes([bits << 1]))
    out.write(words.astype('<u4').tobytes())
    out.write(struct.pack('<i', len(palette)))
    for entry in palette:
        entry.write(out, byteorder='little')
    return out.getvalue()


def _check_tank(db):
    # The old decorative plants could stand in air. Vanilla plants need source
    # water. Verify the gravel bed and all four tank walls before filling it.
    for z in range(-87, -74):
        assert get(db, -11, 64, z)[0] == 'minecraft:gravel'
        for y in (65, 66):
            assert get(db, -12, y, z)[0] == 'mzc:glass_cyan'
            assert get(db, -10, y, z)[0] == 'minecraft:cyan_terracotta'
    for z in (-88, -74):
        for y in (65, 66):
            assert get(db, -11, y, z)[0] == 'minecraft:stripped_spruce_log'


def verify_tank(db):
    """Verify both block layers after migration or after a server save."""
    _check_tank(db)
    sections, tally = {}, collections.Counter()
    for x, y, z in AQUARIUM:
        key = xyzkey(x // 16, z // 16, y // 16)
        if key not in sections:
            sections[key] = list(sub(db[key]))
        loc = x % 16, z % 16, y % 16
        stack = [p[v[loc]] for v, p in sections[key]]
        base = stack[0]['name']
        plants = ('minecraft:kelp', 'minecraft:seagrass')
        source = stack[1 if base in plants else 0]
        assert source['name'] == 'minecraft:water' and source['states']['liquid_depth'] == 0, (loc, stack)
        tally[base] += 1
    assert tally == {'minecraft:kelp': 2, 'minecraft:seagrass': 7, 'minecraft:water': 17}, tally


def _section(key, raw, tank, tally):
    # The exported base has only a primary layer. Don't silently replace any
    # additional fluid storage from a modified save.
    assert raw[:2] == b'\x09\x01' and raw[2] == key[9]
    (indices, original), = sub(raw)
    counts = np.bincount(indices.ravel(), minlength=len(original))
    # Keep the NBT tag types of unchanged entries. sub() intentionally unpacks
    # tags for value comparisons, which would collapse booleans into integers.
    bits = raw[3] >> 1
    f = io.BytesIO(raw)
    f.seek(4 + ((4095 // (32 // bits) + 1) * 4 + 4 if bits else 0))
    palette = []
    remap = []
    for row, count in zip(original, counts, strict=True):
        entry = nb.File.parse(f, byteorder='little')
        name = row['name']
        if name in TARGETS or name in FIXED_ENDS:
            tally[name] += int(count)
            target, states = convert(name, row['states'])
            entry = _entry(target, states, row['version'])
        if entry not in palette:
            palette.append(entry)
        remap.append(palette.index(entry))
    assert f.tell() == len(raw)
    voxels = np.array(remap, dtype='<u4')[indices]
    layers = [(voxels, palette)]
    if tank:
        version = original[0]['version']
        air = _entry('minecraft:air', {}, version)
        water = _entry('minecraft:water', {'liquid_depth': 0}, version)
        if water not in palette:
            palette.append(water)
        wet = np.zeros_like(voxels)
        for x, y, z in tank:
            i = (x % 16, z % 16, y % 16)
            name = palette[voxels[i]]['name']
            if name == 'minecraft:air':
                voxels[i] = palette.index(water)
            else:
                assert name in ('minecraft:kelp', 'minecraft:seagrass')
                wet[i] = 1
        layers.append((wet, [air, water]))
    result = bytes([9, len(layers), raw[2]]) + b''.join(_layer(v, p) for v, p in layers)
    for (expected, table), (actual, decoded) in zip(layers, sub(result), strict=True):
        assert np.array_equal(expected, actual)
        assert [row.unpack() for row in table] == decoded
    return result


def migrate(world: Path):
    """Reassign only retired exhibit slots in a disposable 1.0.2 export."""
    tanks = collections.defaultdict(list)
    for x, y, z in AQUARIUM:
        tanks[xyzkey(x // 16, z // 16, y // 16)].append((x, y, z))
    if not (world / 'db/CURRENT').is_file():
        raise ValueError('Missing stock town database')
    db = leveldb.LevelDB(str(world / 'db'))
    expected, changes = {}, {}
    tally = collections.Counter()
    names = re.compile(rb'mzc:[a-z0-9_]+')
    try:
        _check_tank(db)
        for k, raw in db.items():
            if k.startswith((b'~local_player', b'player_', b'ServerPlayer')):
                raise ValueError('Refusing to migrate a player save')
            if b'mzc:' in raw:
                ids = {name.decode() for name in names.findall(raw)}
                if len(k) == 10 and k[8] == 47:
                    if ids.intersection(TARGETS) or ids.intersection(FIXED_ENDS):
                        raw = changes[k] = _section(k, raw, tanks.get(k), tally)
                elif ids.intersection(TARGETS):
                    raise ValueError('Unexpected retired ID outside terrain')
            expected[k] = sha(raw)
        retired = sum(tally[k] for k in TARGETS)
        glass = sum(tally[k] for k in FIXED_ENDS)
        if retired != 48 or glass != 710 or not set(tanks) <= changes.keys() or not all(tally.values()):
            raise ValueError('Unexpected layout. Use the unmodified 1.0.2 town.')
        assert set(tally) == TARGETS.keys() | FIXED_ENDS
        db.putBatch(changes)
    finally:
        db.close()
    db = leveldb.LevelDB(str(world / 'db'))
    try:
        assert {k: sha(raw) for k, raw in db.items()} == expected
        verify_tank(db)
        print('Town migration:', retired, 'retired blocks,', glass, 'glass,',
              len(changes), 'subchunks,', len(expected), 'records verified', flush=True)
    finally:
        db.close()
    return tally
