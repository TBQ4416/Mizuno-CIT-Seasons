"""Test the travel workshop inside an instrumented copy of the shipped world."""
from handcraftart import HINTS as craft
from wayfinderart import HINTS as route
from voyageart import HINTS as voyage
from momenttest import recorded, test


def check(lines, keys, extras):
    assert set(keys+extras) == craft.keys() | route.keys() | voyage.keys()
    events = recorded(lines)
    for k in keys+extras:
        methods = {m for m, _ in events[k]}
        assert {"spawnParticle","playSound"} <= methods, (k, events[k])
        if k in route:
            assert "setActionBar" in methods, k

    def count(key,name,n):
        assert events[key].count(["spawnParticle","mzc:"+name]) == n, (key, name, events[key])

    def texts(key):
        return " ".join(s for m,s in events[key] if m=="setActionBar")

    for k in ("crafting_table_0","crafting_table_0a"):
        count(k,"craft_chip",6)
        count(k,"craft_glint",3)
    for k in ("crafting_table_1","crafting_table_1a"):
        count(k,"craft_chip",10)
    for k in ("crafting_table_5","crafting_table_5a"):
        count(k,"craft_tool",3)
        assert "含两端" in texts(k)
    for k in ("crafting_table_6","crafting_table_6a","crafting_table_7","crafting_table_7a","brick_0","nether_brick_0"):
        count(k,"craft_picture",1)
    count("iron_ingot_0","craft_gear",2)
    count("gold_ingot_0","craft_coin",5)
    count("painting_decor_16a","route_fish",1)
    count("painting_decor_16","route_splash",2)
    count("cartography_table_0","route_hub",1)
    count("book_13","route_chart",17)  # Seven stars, then hold the finished chart.
    for k,words in {
        "cartography_table_0":["红针指北"], "cartography_table_0a":["出生点"],
        "leather_1":["已记下","水平距离","已清除"], "book_7":["区块"], "book_8":["下界"],
        "book_9":["秒表开始"], "book_11":["月相"], "book_12":["时刻"], "book_13":["北斗七星"],
        "chest_10":["蓝宝石在","第 1 次交换","第 2 次交换","宝石在哪"],
        "book_1a":[str(n)+"/4" for n in range(1,5)], "cancelGame":["已退出猜宝石"],
        "paper_4":["旅行签"], "paper_3":["来信"], "book_0":["晚灯"], "book_0a":["归帆"]
    }.items():
        assert all(word in texts(k) for word in words), (k, texts(k))
    assert "你猜了" in texts("chest_10") or "猜中了" in texts("chest_10"), texts("chest_10")
    count("chest_10","voyage_gem",2)
    count("book_1a","voyage_boat",4)
    count("book_2","voyage_die",1)
    count("book_2a","voyage_die",2)
    count("paper_0","voyage_plane",1)
    count("paper_1","voyage_bird",5)
    count("paper_5","post_letter",6)
    count("enchanted_book_2","voyage_star",27)
    count("enchanted_book_0","voyage_star",30)
    assert not events["quiet"], events["quiet"][:3]
    return {key:len(events[key]) for key in keys+extras}


if __name__=="__main__":
    test("travel","traveltest.js",("handcraft","wayfinder","voyage"),39,check)
