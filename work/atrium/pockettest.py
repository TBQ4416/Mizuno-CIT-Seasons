"""GameTest on a disposable copy of the three-page pocket fair."""
from itertools import combinations
from math import ceil, floor

from common import Image, RP, read
from momenttest import recorded, test
from pupart import HINTS as pups
from peekart import HINTS as barrels
from bubblesart import HINTS as bottles
from keepsakeart import HINTS as tools


def check_skins():
    """Catch transparent UVs and coincident outer faces that a server cannot see."""
    faces=0
    for group,path in (("peek","mzc_peek"),("pup","mzc/pup")):
        with Image.open(RP/f"textures/entity/{path}.png") as atlas:
            alpha=atlas.convert("RGBA").getchannel("A")
        for model in read(RP/f"models/entity/{group}.geo.json")["minecraft:geometry"]:
            meta=model["description"]
            assert alpha.size==(meta["texture_width"],meta["texture_height"])
            boxes=[]
            for bone in model["bones"]:
                for i,cube in enumerate(bone.get("cubes",[])):
                    tag=(meta["identifier"],bone["name"],i)
                    start=cube["origin"]
                    end=[x+s for x,s in zip(start,cube["size"])]
                    boxes.append((start,end,tag))
                    assert len(cube["uv"])==6,tag
                    for face in cube["uv"].values():
                        u,v=face["uv"]
                        w,h=face["uv_size"]
                        box=(floor(min(u,u+w)),floor(min(v,v+h)),ceil(max(u,u+w)),ceil(max(v,v+h)))
                        assert w and h and alpha.crop(box).getextrema()==(255,255),(tag,box)
                        faces+=1
            # These rigs use axis-aligned boxes in their rest pose. Touching
            # edges and opposite-facing internal seams are intentional.
            for a,b in combinations(boxes,2):
                for axis in range(3):
                    if any(abs(a[side][axis]-b[side][axis])<.001 for side in (0,1)):
                        assert any(min(a[1][j],b[1][j])-max(a[0][j],b[0][j])<=.001
                                   for j in range(3) if j!=axis),(a[2],b[2],axis)
    print(f"Pocket fair: {faces} opaque faces, no coincident outer faces in rest pose")


def verify(lines, keys, extras):
    events=recorded(lines)
    assert len(extras)==18
    assert set(keys+extras)==set(pups)|set(barrels)|set(bottles)|set(tools)
    for k in keys+extras:
        sequence=events[k]
        actions=[v for method,v in sequence if method=="setActionBar"]
        assert len(actions)>=2 and any(m=="playSound" for m,_ in sequence), (k,sequence[:5])
        if k in pups:
            assert "回窝了" in actions[-1], (k,actions)
        elif k in barrels:
            assert any("抓到" in v or "全中" in v for v in actions), (k,actions)
            assert ("全中" if k=="barrel_0" else "退出") in actions[-1], (k,actions)
        elif k in bottles:
            for part in ("float","burst"):
                assert ["spawnParticle","mzc:bubbles_"+part] in sequence, (k,part)
            assert ("三轮连中" if k=="glass_bottle_0" else "早了一点") in actions[-1], (k,actions)
        else:
            term=dict(chest_1="铺满",chest_2="圆环",chest_2a="背包",chest_3="个人计数",chest_4="海盐小屋")[k]
            assert any(term in a for a in actions), (k,actions)
            if k in ("chest_2","chest_4"):
                assert ["spawnParticle","mzc:keepsake"] in sequence, (k,sequence)
    assert not events["quiet"],events["quiet"][:3]
    return {k:len(events[k]) for k in keys+extras}


if __name__=="__main__":
    check_skins()
    test("pocket","pockettest.js",("pup","peek","bubbles","keepsake"),33,verify)
