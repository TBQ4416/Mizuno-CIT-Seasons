"""Exercise the 35 kitchen interactions in a disposable copy of the small gallery."""
from momenttest import recorded, test
from orchardart import HINTS as produce
from stoveart import HINTS as stove
from kitchenart import HINTS as kitchen


def check(lines, keys, extras):
    assert set(keys+extras)==produce.keys() | stove.keys() | kitchen.keys()
    events=recorded(lines)
    for key in keys+extras:
        log=events[key]
        assert any(kind=="playSound" for kind,_ in log), (key, log)
        assert any(kind=="spawnParticle" for kind,_ in log), (key, log)
        if key in produce:
            assert any(s.startswith("mzc:orchard_") for _,s in log), key
        if key.startswith("bowl_"):
            assert log.count(["spawnParticle","mzc:kitchen_note"])==(6 if key=="bowl_5c" else 1), log
    for key,particle,count in [
        ("raw_beef_1","stove_chop",4), ("sugar_2","stove_spice",6), ("cauldron_3","tea_steam",9),
        ("cauldron_2","kitchen_egg",3), ("cauldron_2","gift_ribbons",1),
        ("barrel_2","kitchen_water",28), ("honey_bottle_1","kitchen_bee",2),
        ("milk_bucket_7","tea_steam",22), ("milk_bucket_4","tea_steam",4),
        ("cauldron_5","kitchen_foam",16), ("cauldron_6","kitchen_foam",16),
    ]:
        assert events[key].count(["spawnParticle","mzc:"+particle])==count, (key, events[key])
    for key,msg in [("cauldron_2","三次全接住"), ("milk_bucket_4","茶歇"), ("bowl_5c","回放 3 音"),
                    ("heavy_weighted_pressure_plate_0","厨房计时到"),
                    ("heavy_weighted_pressure_plate_0","计时 30 秒"),
                    ("heavy_weighted_pressure_plate_0","厨房计时已取消")]:
        assert any(msg in v for _,v in events[key]), (key, events[key])
    assert not events["quiet"], events["quiet"][:4]
    assert sum("厨房计时到" in msg for vs in events.values() for _,msg in vs)==1
    return {k:len(events[k]) for k in keys+extras}


if __name__=="__main__":
    test("kitchen","kitchentest.js",("orchard","stove","kitchen"),35,check)
