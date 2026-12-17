"""Attach the private checklist and the retractable CIT awnings without permutations."""
import argparse
import re
from street import project_interaction, remove_interaction
from common import BP, RP, read, save

AWNINGS=sorted(p.stem for p in (BP/"blocks").glob("*_carpet_0*.json")
               if re.fullmatch("[a-z_]+_carpet_0a?",p.stem))
HINTS={**dict.fromkeys(AWNINGS,"空手收起或展开遮阳篷"),
       "painting_decor_10":"空手查看个人便笺 · 潜行空手编辑"}


def strip(doc):
    return remove_interaction(doc,"mzc:home")


def generate(check=False):
    assert len(AWNINGS)==31,AWNINGS
    props=read(BP/"entities/wall_art.json")["minecraft:entity"]["description"]["properties"]
    assert props["mzc:fold"]==dict(type="int",range=[0,8],default=0,client_sync=True)
    anim=read(RP/"animations/wall_art.animation.json")
    assert "mzc:fold" in str(anim)
    for key in HINTS:
        path=BP/"blocks"/(key+".json")
        doc=read(path)
        b=doc["minecraft:block"]
        b["components"]["mzc:home"]={}
        project_interaction(b)
        if check:
            assert read(path)==doc,key
        else:
            save(path,doc)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
