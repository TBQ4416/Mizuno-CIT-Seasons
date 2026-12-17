"""Bind the playable kitchen instruments, preserving glass shells and rotations."""
import argparse
from common import BP, read, save

ACTION = "mzc:beat"
INSTRUMENTS = {
    "sugar_1": "木琴", "sugar_1a": "风铃", "sugar_1b": "吉他", "sugar_3": "架子鼓",
    "sugar_5": "长笛", "sugar_5a": "竖琴", "bucket_0": "钢片琴", "milk_bucket_2": "钟琴",
}
HINTS = {k: name + " · 空手敲左中右录音 · 潜行点保存或回放" for k,name in INSTRUMENTS.items()}


def strip(doc):
    doc["minecraft:block"]["components"].pop(ACTION,None)
    return doc


def generate(check=False):
    for k in HINTS:
        path=BP/"blocks"/(k+".json")
        doc=read(path)
        block=doc["minecraft:block"]
        components=block["components"]
        assert block["description"]["states"]["mzc:turn"]==[0,1,2,3],k
        if k.startswith("sugar_5"):
            assert "mzc:glass" in components and "mzc:glazed" in block["description"]["states"],k
        if check:
            assert components[ACTION]=={},k
        else:
            components[ACTION]={}
            save(path,doc)
    print(f"Beat: {len(HINTS)} instruments, no new assets or block states")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
