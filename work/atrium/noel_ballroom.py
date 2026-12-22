"""Apply the ballroom to the stock town, using vanilla states from that same save."""
from collections import defaultdict
import io
import struct

import leveldb
import nbtlib as nb
import numpy as np

import scene
from inspectdb import xyzkey, sub
from noel_migrate import _layer
from noel_theatre import OLD_PLAYBACK_TEXT, PLAYBACK_SIGNS, PLAYBACK_TEXT


def arrange():
    from noel_theatre import ballroom
    o = scene.origin()
    original = scene.V.copy()
    scene.B.cache_clear()
    scene.code.cache_clear()
    ballroom()
    # Prebuilt navigation data may still describe the four-minute programme.
    for x,y,z in PLAYBACK_SIGNS:
        label, = (row for row in scene.labels if tuple(row[:3]) == (x,y-scene.Y,z))
        assert label[3] in (OLD_PLAYBACK_TEXT, PLAYBACK_TEXT), label
        label[3] = PLAYBACK_TEXT
    diff = defaultdict(list)
    for a, b, c in np.argwhere(scene.V != original):
        x, y, z = int(a-o), int(c+61), int(b-o)
        assert -22 <= x <= 22 and 65 <= y <= 90 and -187 < z < -151, (x,y,z)
        before, after = int(original[a,b,c]), int(scene.V[a,b,c])
        for key in (before, after):
            name = scene.pal[key][0]
            assert name.startswith('minecraft:') and not name.endswith('_sign'), (x,y,z,name)
        diff[xyzkey(x//16,z//16,y//16)].append(((x%16,z%16,y%16), before, after))
    assert diff
    # Retain exact NBT types and default states by copying a matching palette
    # entry from the unmodified build. Do not infer stair/leaf/lantern defaults.
    refs = {}
    for key in {new for patches in diff.values() for _,_,new in patches}:
        indices = np.flatnonzero(original == key)
        assert len(indices), scene.pal[key]
        a,b,c = np.unravel_index(indices[0], original.shape)
        x,y,z = int(a-o),int(c+61),int(b-o)
        refs[key] = (xyzkey(x//16,z//16,y//16), (x%16,z%16,y%16))
    print('Ballroom:', sum(map(len,diff.values())), 'cells,', len(refs), 'materials', flush=True)
    return diff, refs


def _primary(raw):
    assert raw[:2] == bytes([9,1])
    (indices, table), = sub(raw)
    bits = raw[3] >> 1
    stream = io.BytesIO(raw)
    stream.seek(4 + (4*(4095//(32//bits)+2) if bits else 0))
    palette = [nb.File.parse(stream, byteorder='little') for row in table]
    assert stream.tell() == len(raw)
    return indices.copy(), palette


def _playback_signs(db):
    """Update the two waxed signs, preserving adjacent block entities byte for byte."""
    updates = {}
    for pos in PLAYBACK_SIGNS:
        x,_,z = pos
        key = struct.pack('<iiB',x//16,z//16,49)
        raw = db[key]
        stream = io.BytesIO(raw)
        found = False
        while stream.tell() < len(raw):
            start = stream.tell()
            entry = nb.File.parse(stream, byteorder='little')
            if tuple(entry[k] for k in 'xyz') != pos:
                continue
            assert not found and entry['id'] == 'Sign' and entry['IsWaxed'], pos
            found = True
            front = entry['FrontText']
            assert front['Text'] in (OLD_PLAYBACK_TEXT, PLAYBACK_TEXT), pos
            if front['Text'] == PLAYBACK_TEXT:
                continue
            front['Text'] = nb.String(PLAYBACK_TEXT)
            out = io.BytesIO()
            entry.write(out, byteorder='little')
            updates[key] = raw[:start]+out.getvalue()+raw[stream.tell():]
        assert found, pos
    return updates


def apply(world, layout):
    diff, refs = layout
    db = leveldb.LevelDB(str(world/'db'))
    try:
        assert not any(k.startswith((b'~local_player',b'player_',b'ServerPlayer')) for k in db.keys())
        templates, edits = {}, _playback_signs(db)
        for key,(section,pos) in refs.items():
            voxels, entries = _primary(db[section])
            row = entries[voxels[pos]]
            expect = scene.pal[key][0]
            assert row['name'] == {'minecraft:chain':'minecraft:iron_chain'}.get(expect,expect), (key,expect,row)
            templates[key] = row
        for section, changes in diff.items():
            raw = db[section]
            data, palette = _primary(raw)
            for pos,old,new in changes:
                expect = scene.pal[old][0]
                assert palette[data[pos]]['name'] == {'minecraft:chain':'minecraft:iron_chain'}.get(expect,expect)
                if templates[new] not in palette:
                    palette.append(templates[new])
                data[pos] = palette.index(templates[new])
            edits[section] = raw[:3]+_layer(data,palette)
            assert np.array_equal(data, next(sub(edits[section]))[0])
        db.putBatch(edits)
        assert all(db[key] == value for key,value in edits.items())
        assert not _playback_signs(db)
    finally:
        db.close()
