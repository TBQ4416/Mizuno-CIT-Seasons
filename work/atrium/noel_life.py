"""Generate the guide's local cast. The decoration add-on is left untouched."""
from collections import Counter
from common import D, js, save

# 0–17 shops, 18–21 stage, 22–57 streets, 58–69 dance floor.
ROLES = [
    ("迎宾员", "渔港北面有场圣诞舞会。点播放牌，沿雪花小径走进舞池吧。"),
    ("点灯人", "等天暗下来，再去桥上看看树顶的星星。"),
    ("花匠", "白色的花放在窗边，夜里也像在下雪。"),
    ("育苗师", "冬青的果子红了，正好拿来扎花环。"),
    ("船长", "今晚提早靠岸，水手们都赶去跳舞了。"),
    ("鱼贩", "桶里的小家伙闲不住，空手逗逗它吧。"),
    ("面包师", "刚烤好一盘姜饼，有一块竟然自己跳起舞来。"),
    ("咖啡师", "今天的热可可里，多放了一颗棉花糖。"),
    ("铁匠", "听见叮当声了吗？我在给驯鹿打新铃铛。"),
    ("木匠", "想试试木工？出生点有两块牌子，选块喜欢的地吧。"),
    ("馆员", "那本摊开的书，每翻一页就换一个季节。"),
    ("观星人", "从玻璃穹顶望出去，今晚的月牙真好看。"),
    ("掌柜", "壁炉已经生好了火，烘烘手再出发吧。"),
    ("客房管家", "圣诞袜里藏着什么？我答应过要保密的。"),
    ("玩具匠", "有只小兔子需要人抱一抱。"),
    ("裁缝", "红线还剩一点，正好给雪人缝一条围巾。"),
    ("陶艺师", "小陶瓶也可以插花，试试两种颜色配在一起。"),
    ("玻璃匠", "顺着西边的路走，会看见一整座玻璃水晶球。"),
]

def entity(kind, count, width, height):
    # The script only needs nearby residents. They never become saved mobs or
    # spawn naturally, and the player can still walk past them on a narrow path.
    components = {
        "minecraft:type_family": {"family": ["seasons_local"]},
        "minecraft:transient": {},
        "minecraft:physics": {"has_gravity": False, "has_collision": False},
        "minecraft:collision_box": {"width": width, "height": height},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:variant": {"value": 0},
    }
    groups, events = {}, {}
    for name, n in [("variant", count), ("mark_variant", 5 if kind == "resident" else 0)]:
        if not n:
            continue
        keys = [f"seasons:{name}_{i}" for i in range(n)]
        for i, key in enumerate(keys):
            groups[key] = {"minecraft:"+name: {"value": i}}
            if name == "variant" and (18 <= i <= 21 or i >= 58):
                # Dance partners should never intercept the play sign.
                groups[key]["minecraft:collision_box"] = {"width": 0, "height": 0}
            # Skin is assigned once. Dance and walking modes change over time.
            actions = [{"add": {"component_groups": [key]}}]
            if name == "mark_variant":
                actions.insert(0, {"remove": {"component_groups": keys}})
            events[key] = {"sequence": actions}
    description = dict(identifier="seasons:"+kind, is_spawnable=False,
                       is_summonable=True, is_experimental=False)
    return {"format_version": "1.21.100", "minecraft:entity": dict(
        description=description, components=components, component_groups=groups, events=events)}


def check_positions(people, animals, dancers, walks):
    import scene
    from noel_stage import reset
    from math import floor
    moving = {(x,y,z) for x,y,z,_ in reset()}
    lanes = set()
    for path in walks:
        for a,b in zip(path,path[1:]):
            x,y,z = map(floor,a)
            dx,dz = b[0]-a[0], b[2]-a[2]
            assert bool(dx) != bool(dz) and a[1] == b[1]
            distance = int(abs(dx)+abs(dz))
            u,w = int(dx/distance),int(dz/distance)
            for j in range(distance+1):
                for side in (-1,0,1):
                    lanes.add((x+j*u+w*side,y,z+j*w-u*side))
    for p in people+animals+dancers:
        x,y,z = map(floor,p[:3])
        assert (x,y,z) not in lanes
        lanes.add((x,y,z))
        if p in dancers:
            for dx in range(-1,2):
                for dz in range(-1,2):
                    assert all((x+dx,y+h,z+dz) not in moving for h in range(-1,4))
    for x,y,z in lanes:
        assert scene.peek(x,y-scene.Y-1,z), (x,y,z,"floor")
        assert not any(scene.peek(x,y-scene.Y+h,z) for h in range(3)), (x,y,z,"clearance")


def install(folder, rp):
    from noel_cast import CAST, write_cast
    from noel_pets import write_pets
    from noel_spots import PEOPLE, ANIMALS, DANCERS, WALK
    assert len(PEOPLE) == len(ROLES) == len(WALK) == 18 and len(DANCERS) == 4
    assert len(CAST) == 70
    assert all(len(path) >= 2 for path in WALK)
    check_positions(PEOPLE, ANIMALS, DANCERS, WALK)
    write_cast(rp)
    write_pets(rp)
    sizes = dict(cat=(.57,.86), rabbit=(.49,.76), fox=(.72,.44), wolf=(.57,.86))
    for kind, (w,h) in {"resident":(.46,1.78), **sizes}.items():
        save(folder/f'entities/{kind}.json', entity(kind, len(CAST) if kind=='resident' else 3, w,h))
    spots = [("resident", i, *p[:4]) for i,p in enumerate(PEOPLE)]
    pets = Counter()
    for x,y,z,yaw,k in ANIMALS:
        assert k in sizes
        spots.append((k, pets[k]%3, x,y,z,yaw))
        pets[k]+=1
    roles = dict(LOCALS=spots, ROLES=ROLES, WALK=WALK, DANCERS=[p[:4] for p in DANCERS])
    save(folder/"scripts/dance.js", (D/"noel_dance.js").read_text("utf8"))
    save(folder/"scripts/streets.js", 'import {formation,danceMode} from "./dance.js";\n'
         'export {formation,danceMode};\nexport const BALLROOM=formation(0);\n'
         + "".join(f"export const {k}={js(v)};\n" for k,v in roles.items()))
    save(folder/"scripts/life.js", (D/"noel_life.js").read_text("utf8"))
    print('Town cast',len(PEOPLE),'shops,',len(WALK)*2,'walkers,',len(DANCERS),'stage, 12 ballroom, pets',dict(pets))
