"""Build assets/io-label-maker.ico (16 to 256 px) from Adam's circle mark.

Run from the project root:  .venv\Scripts\python tools\make_icon.py
Treatment (DECISIONS 9.2): the full-colour circle mark (dark artwork, yellow and grey arcs) on a
transparent background: the Label Maker's own variant beside the Slicer (filled ring) and Print
Check (yellow outline), per TK_INTERFACE_RULES 13.
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "io-circle-mark-600.png")
OUT = os.path.join(ROOT, "assets", "io-label-maker.ico")
SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]

mark = Image.open(SRC).convert("RGBA")
bbox = mark.getbbox()                    # trim to the artwork, then square it with a 2 % margin
art = mark.crop(bbox)
side = int(max(art.size) * 1.04)
square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
square.paste(art, ((side - art.width) // 2, (side - art.height) // 2), art)
base = square.resize((256, 256), Image.LANCZOS)
base.save(OUT, format="ICO", sizes=[(s, s) for s in SIZES])
check = Image.open(OUT)
print(OUT, sorted(check.info.get("sizes", [])), os.path.getsize(OUT), "bytes", file=sys.stdout)
