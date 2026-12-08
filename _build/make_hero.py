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
  hero-phone.mp4  1920 wide, CRF 23 — a phone shows the middle of the frame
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

# ffmpeg takes the first frame out, cwebp (Homebrew's webp) encodes it
OUT = ROOT / "hero.webp"
with tempfile.TemporaryDirectory() as tmp:
    png = pathlib.Path(tmp) / "first.png"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / "hero.mp4"),
                    "-frames:v", "1", str(png)], check=True)
    subprocess.run(["cwebp", "-quiet", "-q", "82", "-m", "6", str(png), "-o", str(OUT)],
                   check=True)
print("%s  %.0f KB" % (OUT.name, OUT.stat().st_size / 1024))
