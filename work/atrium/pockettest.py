"""GameTest on a disposable copy of the three-page pocket fair."""
from momenttest import recorded, test
from pupart import HINTS as pups
from peekart import HINTS as barrels
from bubblesart import HINTS as bottles
from keepsakeart import HINTS as tools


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
                assert ["spawnParticle","mzc:route_bead"] in sequence
    assert not events["quiet"],events["quiet"][:3]
    return {k:len(events[k]) for k in keys+extras}


if __name__=="__main__":
    test("pocket","pockettest.js",("pup","peek","bubbles","keepsake"),33,verify)
