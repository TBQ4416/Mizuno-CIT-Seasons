"""Add independent construction aids to the five small boxes."""
import argparse
from common import BP, read, save

ACTION = "mzc:keepsake"
HINTS = {
    "chest_1": "空手起量 · 走到对角潜行算铺地和边框",
    "chest_2": "空手看圆形图纸 · 再点放大 · 潜行缩小",
    "chest_2a": "空手清点背包 · 潜行查装饰件数",
    "chest_3": "个人计数器 · 点左减右加 · 潜行归零",
    "chest_4": "空手翻看建筑配色 · 潜行上一组",
}


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION, None)
    return doc


def generate(check=False):
    for k in HINTS:
        path = BP/"blocks"/(k+".json")
        doc = read(path)
        block = doc["minecraft:block"]
        assert block["description"]["states"] == {"mzc:turn": [0,1,2,3]}, k
        components = block["components"]
        assert not any(c.startswith("mzc:") and c != ACTION for c in components), k
        if check:
            assert components[ACTION] == {}, k
        else:
            components[ACTION] = {}
            save(path, doc)
    print(f"Pocket tools: {len(HINTS)} boxes, no new assets or block states")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
