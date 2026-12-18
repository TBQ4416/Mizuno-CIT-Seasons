"""Convert only the town's uniform, flat overworld in disposable build copies."""
import json
import struct

import leveldb
import nbtlib as nb

from common import js, sha

ICE_PLAINS = 12


def snow_preset(n):
    # Bedrock uses this for future chunks, not for existing streets.
    layers = json.loads(str(n["FlatWorldLayers"]))
    assert n["Generator"] == 2 and layers["biome_id"] in (1, ICE_PLAINS)
    layers["biome_id"] = ICE_PLAINS
    n["FlatWorldLayers"] = nb.String(js(layers) + "\n")


def _palette(biome):
    # BDS 1.26.70's flat generator saves eight single-biome subchunks
    # (Y -64..63) then reuses the top palette for the remaining 16.
    return struct.pack("<Bi", 1, biome) * 8 + b"\xff" * 16


WINTER = _palette(ICE_PLAINS)
PLAINS = _palette(1)


def check_biomes(db):
    regions = {key[:8] for key in db.keys() if len(key) == 9 and key[8] == 43}
    chunks = {key[:8] for key in db.keys() if len(key) == 10 and key[8] == 47}
    assert chunks and chunks <= regions, "Overworld chunk missing its biome data"
    for region in regions:
        assert db[region + b"+"][512:] == WINTER, struct.unpack("<ii", region)
    return len(regions)


def winterize(folder):
    """Keep all heights, block states, entities and non-terrain entries intact."""
    db = leveldb.LevelDB(str(folder / "db"))
    try:
        before = {}
        changes = {}
        for key, raw in db.items():
            if len(key) == 9 and key[8] == 43:
                if raw[512:] not in (PLAINS, WINTER):
                    raise ValueError("Unexpected biome palette in " + key.hex())
                raw = raw[:512] + WINTER
                changes[key] = raw
            before[key] = sha(raw)
        db.putBatch(changes)
    finally:
        db.close()
    db = leveldb.LevelDB(str(folder / "db"))
    try:
        assert {k: sha(v) for k, v in db.items()} == before
        print("Snowy plains:", check_biomes(db), "chunks verified,", len(before), "DB entries", flush=True)
    finally:
        db.close()
