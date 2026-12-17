"""Verify all three pages of the snow market in the packaged gallery."""
from winterart import HINTS as winter
from sodaart import HINTS as soda
from lanternart import HINTS as lantern
from momenttest import test, recorded


def check(lines, keys, extras):
    assert set(keys+extras)==winter.keys()|soda.keys()|lantern.keys()
    events=recorded(lines)
    for k in keys+extras:
        methods={m for m,s in events[k]}
        assert {"playSound","setActionBar","spawnParticle"} <= methods,(k,events[k])

    def text(k):
        return " ".join(msg for m,msg in events[k] if m=="setActionBar")

    def count(k,name,n):
        assert events[k].count(["spawnParticle","mzc:"+name])==n,(k,name,events[k][:8])

    for suffix in ("","_head"):
        count("snow_block_1"+suffix,"winter_ball",1)
        count("snow_block_1a"+suffix,"winter_ball",2)
    count("spruce_sapling_1","winter_globe",1)
    for k,words in {"sugar_6":["爱心","猫爪","小蕨叶"], "water_bottle_2":["接住了","已退出接冰块"],
                    "gunpowder_0":["1/3","2/3","压轴花火"], "painting_decor_90":["圣诞袜"],
                    "painting_decor_20":["落日缆车"], "painting_decor_20a":["月夜列车"],
                    "totem_of_undying_0":["生命值"]}.items():
        assert all(word in text(k) for word in words),(k,text(k))
    count("gunpowder_0","lantern_spark",4*5+3*14+24)
    for k in ("painting_decor_20","painting_decor_20a"):
        count(k,"lantern_reel",1)
    count("redstone_0","lantern_actor",2)
    assert not events["quiet"],events["quiet"][:4]
    assert len(events["wand"])==1 and "22.5" in text("wand"),events["wand"]
    assert sum(m=="setActionBar" for m,_ in events["totem_of_undying_0"])==1
    return {k:len(events[k]) for k in keys+extras}


if __name__=="__main__":
    test("fair","fairtest.js",("winter","soda","lantern"),44,check)
