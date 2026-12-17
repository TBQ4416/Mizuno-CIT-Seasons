"""Check the packaged small gallery, including two-block painting triggers."""
from momenttest import test, recorded


def verify(lines, keys, extras):
    events=recorded(lines)
    for i,k in enumerate(keys):
        calls=events[("rolled_" if i==6 else "")+k]
        assert any(m=="playSound" for m,_ in calls),(k,calls[:3])
        texts=[v for m,v in calls if m=="setActionBar"]
        if i!=6:
            assert texts,k
        if i==10:
            assert len(texts)==3 and all(t in s for t,s in zip(("营业中","营业中","已打烊"),texts)),texts
        if i in (9,10,12,13,14):
            assert any(m=="spawnParticle" and v.startswith("mzc:shop_") for m,v in calls),k
        if i==11:
            assert len(texts)==2 and "收起" in texts[0] and "展开" in texts[1],texts
        if i==12:
            assert "主世界" in texts[0],texts
    for i in (11,2,7,10):
        assert any(m=="setActionBar" for m,v in events["rolled_"+keys[i]] if "壁挂" not in v),keys[i]
    assert any("营业中" in v for m,v in events["rolled_oak_sign_bakery"] if m=="setActionBar")
    return {k:len(events[k]) for k in events}


if __name__=="__main__":
    test("home","hometest.js",("canvas","drawer","home","shop"),15,verify)
