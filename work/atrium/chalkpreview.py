"""Offline front views from the block textures, overlay atlas and actual game logic."""
from pathlib import Path
import json
import subprocess
from PIL import Image
from common import ROOT, RP

source = Path(__file__).with_name("chalkcheck.mjs")
frames = json.loads(subprocess.check_output(["node", "--experimental-vm-modules", str(source), "--preview"]))
texture = Image.open(RP/"textures/entity/mzc_chalk.png").convert("RGBA")
nearest = Image.Resampling.NEAREST


def board(grid, suffix, texture=texture):
    game = len(grid) == 9
    n = 3 if game else 6
    x = 58 if game else 2
    pic = Image.open(RP/f"textures/blocks/mzc/cit_painting_0{suffix}.png").convert("RGBA")
    pic = pic.resize((224,224),nearest)
    tile = texture.crop((x,14,x+49,63)).resize((196,196),nearest)
    width = 168//n
    for index, value in enumerate(grid):
        if value:
            u = (56 if game else 2) + 12*(value-1)
            sprite = texture.crop((u,2,u+8,10)).resize((width-3,width-3),nearest)
            tile.alpha_composite(sprite,(15+(index%n)*width,15+index//n*width))
    pic.alpha_composite(tile,(14,14))
    return pic


def frame(state):
    scene = Image.new("RGB",(976,256),"#e5d6b9")
    for i,(grid,suffix) in enumerate(zip(state,["","a","b","c"])):
        x = 16+240*i
        scene.paste("#c0a682",(x+3,20,x+227,244))
        scene.paste(board(grid,suffix),(x,16))
    return scene


if __name__=="__main__":
    pics = [frame(s) for s in frames]
    # Show the complete works first in clients that do not play animated GIFs.
    pics[-1].save(ROOT/"docs/chalk-preview.gif",save_all=True,append_images=pics[:-1],
                  duration=[2100]+[350]*(len(pics)-1),loop=0,disposal=2)
