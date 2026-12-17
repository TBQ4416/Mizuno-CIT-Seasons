"""Seven faceted four-point stars for the tea-room alchemy effects."""
from common import Image, RP, io, read, save
import argparse


# From the CIT book, redstone, pink dye, oak leaves, oxidised copper,
# gold and amethyst ramps. Keep a tiny pearl centre over the shaded rim.
STONES=(
    "405868 63899a 8fb6bf cde0dd",  # aquamarine
    "792e24 a83a32 e35e4f f2b486",  # garnet
    "873e4a b95c60 e18d8d fdc0c0",  # rose quartz
    "495227 778633 a6b955 e4dc99",  # peridot
    "305b52 418e79 6bb093 b5d2b5",  # jade
    "875428 b67a30 d9b348 f3da89",  # amber
    "4b3675 6a568d 8f76c1 c8b6df",  # amethyst
)
STAR=(
    "....1....",
    "....2....",
    "...132...",
    "..23321..",
    "123343210",
    "..12321..",
    "...120...",
    "....1....",
    "....0....",
)


def atlas():
    tex=Image.new("RGBA",(64,32))
    for i,ramp in enumerate(STONES):
        colours=[(*bytes.fromhex(rgb),255) for rgb in (*ramp.split(),"fff3df")]
        for y,row in enumerate(STAR):
            for x,pixel in enumerate(row):
                if pixel!=".":
                    tex.putpixel((3+16*(i%4)+x,3+16*(i//4)+y),colours[int(pixel)])
    return tex


def generate(check=False):
    tex=atlas()
    spec=read(RP/"particles/alchemy_star.json")["particle_effect"]
    uv=spec["components"]["minecraft:particle_appearance_billboard"]["uv"]
    assert spec["description"]["identifier"]=="mzc:alchemy_star"
    assert uv["uv_size"]==[9,9] and (uv["texture_width"],uv["texture_height"])==tex.size
    assert spec["description"]["basic_render_parameters"]["texture"]=="textures/particle/mzc_alchemy"
    path=RP/"textures/particle/mzc_alchemy.png"
    if check:
        with Image.open(path) as packed:
            assert packed.size==tex.size and packed.convert("RGBA").tobytes()==tex.tobytes()
    else:
        data=io.BytesIO()
        tex.save(data,"PNG")
        save(path,data.getvalue())
    print("Alchemy: seven four-point stars, one particle type")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    generate(parser.parse_args().check)
