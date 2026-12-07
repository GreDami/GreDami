#!/usr/bin/env python3
"""
Builds hero.webp — the picture the hero band stands on.

The picture is a runway drawn in flat facets, running straight to the horizon
between two ranges (_build/src/runway.png, 1448 x 1086). The stylesheet does
all the framing: wide, it shows the picture a third wider than the band and
anchored to the left, so the vanishing point sits right of the copy; narrow,
it centres it under the copy (site.css, "the picture").

Nothing is cropped here. The source is small for a full-width band on a dense
screen, where it is stretched to several times its size, so it is enlarged
once, well, and its edges brought back — a facet is a flat colour and an edge,
and the edge is all a browser's own stretch loses.

    python3 _build/make_hero.py
"""
import pathlib

from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_build" / "src" / "runway.png"
OUT = ROOT / "hero.webp"
SCALE = 2

im = Image.open(SRC).convert("RGB")
im = im.resize((im.width * SCALE, im.height * SCALE), Image.LANCZOS)
im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=45, threshold=2))
im.save(OUT, "WEBP", quality=74, method=6)
print("%s  %dx%d  %.0f KB" % (OUT.name, im.width, im.height, OUT.stat().st_size / 1024))
