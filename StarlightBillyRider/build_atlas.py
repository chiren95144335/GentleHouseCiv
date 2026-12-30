# -*- coding: utf-8 -*-
"""Pack the used Starlight Billy textures into one 2048 sRGB atlas.

Only opaque base-colour maps are included. The two optional hair highlight
layers are intentionally omitted so the low-poly unit needs one material and
no alpha-blended hair shells.
"""
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE / "source" / "textures"
OUT = HERE / "source" / "atlas"
GRID = 4
CELL = 512
PAD = 6
ATLAS = GRID * CELL
INNER = CELL - PAD * 2
ORDER = [
    "tex_face",
    "tex_hair",
    "tex_body2",
    "tex_body1",
    "tex_arm",
    "tex_moto",
    "tex_gun",
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    atlas = Image.new("RGB", (ATLAS, ATLAS), (0, 0, 0))
    for index, name in enumerate(ORDER):
        col = index % GRID
        row = index // GRID
        img = Image.open(SRC / (name + ".png")).convert("RGB")
        img = img.resize((INNER, INNER), Image.LANCZOS)
        atlas.paste(img, (col * CELL + PAD, row * CELL + PAD))
    atlas.save(OUT / "GH_StarBillyRider_BaseColor.png")
    print("atlas written:", OUT / "GH_StarBillyRider_BaseColor.png")


if __name__ == "__main__":
    main()
