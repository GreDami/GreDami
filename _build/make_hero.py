#!/usr/bin/env python3
"""
Builds hero.webp — the still the hero band stands on.

The hero is a film, hero.mp4 at the site root (1080 x 1920, upright): a plum
rolls out of a wooden bowl. The film is served exactly as it was delivered —
it is never re-encoded here or anywhere else, so it keeps its quality.

hero.webp is its first frame, at full size. It is what shows while the film is
on its way, and all that shows for a visitor who asked for less motion or to
save data, so when the film starts nothing moves but the plum. The stylesheet
does the framing (site.css, "the picture").

    python3 _build/make_hero.py
"""
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILM = ROOT / "hero.mp4"
OUT = ROOT / "hero.webp"

# ffmpeg takes the frame out, cwebp (Homebrew's webp) encodes it
with tempfile.TemporaryDirectory() as tmp:
    png = pathlib.Path(tmp) / "first.png"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(FILM), "-frames:v", "1", str(png)],
                   check=True)
    subprocess.run(["cwebp", "-quiet", "-q", "82", "-m", "6", str(png), "-o", str(OUT)],
                   check=True)
print("%s  %.0f KB" % (OUT.name, OUT.stat().st_size / 1024))
