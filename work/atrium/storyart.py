"""Bind eight tabletop novels without changing models, rotations or block states."""
import argparse
from common import BP, read, save

ACTION = "mzc:story"
TITLES = {
    "book_3": "猫邮局", "book_3a": "第十三站",
    "book_4": "借雨铺", "book_4a": "钟楼谜案",
    "book_5": "深夜面馆", "book_5a": "空白地图",
    "book_6": "云鲸", "book_6a": "雪山回声",
}
HINTS = {key:f"空手读《{title}》· 点书左右选路 · 潜行重读" for key,title in TITLES.items()}


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION,None)
    return doc


def generate(check=False):
    script=(BP/"scripts/story.js").read_text("utf8")
    for key,title in TITLES.items():
        path=BP/"blocks"/(key+".json")
        doc=read(path)
        block=doc["minecraft:block"]
        assert block["description"]["identifier"]=="mzc:"+key
        assert block["description"]["states"]=={"mzc:turn":[0,1,2,3]}
        assert key+":{" in script and 'title:"'+title+'"' in script,key
        if check:
            assert block["components"][ACTION]=={},key
        else:
            block["components"][ACTION]={}
            save(path,doc)
    print("Storybooks: 8 independent titles, 32 endings, no added block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
