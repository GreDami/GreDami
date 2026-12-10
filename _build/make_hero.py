#!/usr/bin/env python3
"""
Builds the hero film and its still from the master the user delivers.

    python3 _build/make_hero.py ~/Desktop/Hero.mp4

The master (4096 x 2160, H.264 at ~16 Mbit/s, about 90 MB for 47 s) cannot be
served as it is: Cloudflare takes no file over 25 MiB, and the host answers a
Range request with the whole file, so the page has to download the film whole
before it can play it (site.js). So it is scaled and re-encoded, once, at a
quality that cannot be told from the master at the size it is shown (SSIM
0.992 against the master scaled to the same width):

  hero.mp4        2560 wide, CRF 23 — the band on a computer, retina included
  hero-phone.mp4  1920 wide, CRF 23 — a tablet, or a phone on its side
  hero-tall.mp4   768 x 1012, CRF 25 — a phone held upright shows only a
                  third of the frame's width, so this is that strip and
                  nothing round it: the same pixels on screen as
                  hero-phone.mp4, a third of the weight. Cut at 58% across,
                  where the narrow layout's --film-x keeps the band (site.css)
  hero.webp       the first frame, 2560 wide — what shows until the film plays,
                  and all that shows for anyone who asked for less motion

No sound is kept (the film plays muted). The master is not in the repository.
"""
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
if len(sys.argv) != 2:
    sys.exit(__doc__)
MASTER = pathlib.Path(sys.argv[1]).expanduser()


def encode(width, out):
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(MASTER),
        "-vf", "scale=%d:-2:flags=lanczos" % width,
        "-c:v", "libx264", "-preset", "slow", "-crf", "23",
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-an", "-movflags", "+faststart", str(out)], check=True)
    print("%s  %.1f MB" % (out.name, out.stat().st_size / 1048576))


encode(2560, ROOT / "hero.mp4")
encode(1920, ROOT / "hero-phone.mp4")


def encode_tall(out, width=768, height=1012, film_x=0.58):
    """The upright strip, cut from the master at hero-phone.mp4's scale. Its
    size is TALL_W x TALL_H in build.py; change both together."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height", "-of", "csv=p=0", str(MASTER)],
        check=True, capture_output=True, text=True).stdout.strip().split(",")
    mw, mh = int(probe[0]), int(probe[1])
    cw = round(width * mw / 1920 / 2) * 2
    x = int((mw - cw) * film_x) // 2 * 2
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(MASTER),
        "-vf", "crop=%d:%d:%d:0,scale=%d:%d:flags=lanczos" % (cw, mh, x, width, height),
        "-c:v", "libx264", "-preset", "slow", "-crf", "25",
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-an", "-movflags", "+faststart", str(out)], check=True)
    print("%s  %.1f MB" % (out.name, out.stat().st_size / 1048576))


encode_tall(ROOT / "hero-tall.mp4")

# ffmpeg takes the first frame out, cwebp (Homebrew's webp) encodes it
OUT = ROOT / "hero.webp"
with tempfile.TemporaryDirectory() as tmp:
    png = pathlib.Path(tmp) / "first.png"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / "hero.mp4"),
                    "-frames:v", "1", str(png)], check=True)
    subprocess.run(["cwebp", "-quiet", "-q", "82", "-m", "6", str(png), "-o", str(OUT)],
                   check=True)
print("%s  %.0f KB" % (OUT.name, OUT.stat().st_size / 1024))
