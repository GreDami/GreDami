#!/usr/bin/env python3
"""
Builds hero.mp4 — the hero picture, taking off.

One still (_build/src/runway.png) and no 3D: the ground under the horizon is
treated as what it is, a plane seen in perspective, and moved towards the
camera faster and faster while the sky and the ranges stay where they are.
The picture's own ground is used for as long as it holds up — the threshold
stripes go by as drawn — and past that the runway is carried on from the
picture's colours along each line parallel to it, faceted, with a centre line
added because without one there is nothing to read the speed from.

Then the nose comes up, the wheels leave and the ground drops away, the frame
climbs into a sky drawn above the picture to where the sun is, the sun fills
the frame, and the frame dissolves back into the still. The first frame is the
picture exactly and the last is all but, so the clip loops with no cut and the
page can show hero.webp until the video is ready without a jump.

    python _build/make_takeoff.py        needs numpy, Pillow and ffmpeg
"""
import math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

import pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = sys.argv[1] if len(sys.argv) > 2 else str(ROOT / "_build" / "src" / "runway.png")
OUT = sys.argv[2] if len(sys.argv) > 2 else str(ROOT / "hero.mp4")
MODE = sys.argv[3] if len(sys.argv) > 3 else "video"      # video | stills <t>…
FPS, HOLD, ROLL = 30, 0.5, 5.5
NTOT, POW = 30.0, 2.5            # travel in near-depths by the end of the roll, and how late the speed comes
T_PITCH, T_PITCH_END = 5.2, 8.9  # the nose comes up; by the end the sun is in the middle
T_LIFT = 5.9                     # the wheels leave
T_BLOOM, T_BLOOM_END = 8.2, 9.4  # the sun fills the frame
T_BACK, DUR = 9.6, 10.6          # and the frame dissolves into the first one, so it loops
E, SUN_Y = 1600, 700             # sky drawn above the picture, and how far up the sun is
CX, YH = 720.0, 542.0            # vanishing point of the runway

src = np.asarray(Image.open(SRC).convert("RGB"), dtype=np.float32)
H, W, _ = src.shape
Y0 = int(YH) + 1
ys = np.arange(Y0, H, dtype=np.float32)
dy = ys - YH                                   # rows below the horizon
DN = float(H - 1 - YH)                         # the bottom row: depth 1 "near-depth"
xs = np.arange(W, dtype=np.float32) - CX
R = len(ys)

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def sample_rows(tex, rowpos, xpos, wrap=False):
    """tex [h,w,3]; rowpos [r] fractional row; xpos [r,W] fractional column."""
    h, w, _ = tex.shape
    r0 = np.floor(rowpos).astype(np.int64); fr = (rowpos - r0).astype(np.float32)[:, None, None]
    if wrap:
        a, b = r0 % h, (r0 + 1) % h
    else:
        a, b = np.clip(r0, 0, h - 1), np.clip(r0 + 1, 0, h - 1)
    rows = tex[a] * (1 - fr) + tex[b] * fr                      # [r,w,3]
    xpos = np.clip(xpos, 0, w - 1.001)
    x0 = np.floor(xpos).astype(np.int64); fx = (xpos - x0)[..., None]
    left = np.take_along_axis(rows, x0[..., None], axis=1)
    right = np.take_along_axis(rows, (x0 + 1)[..., None], axis=1)
    return left * (1 - fx) + right * fx

# ── the picture's own ground, seen from n near-depths further on ──
def image_layer(n, rows=slice(None)):
    d = dy[rows]
    dyp = 1.0 / (1.0 / d + n / DN)
    return sample_rows(src, YH + dyp, CX + xs[None, :] * (dyp / d)[:, None])

# ── the ground carried on: the picture's lateral colours, faceted ──
P = 19.2                                         # the tile's length, near-depths
LEVELS = [(2900.0, 100.0, 135.0), (11600.0, 25.0, 34.0), (46400.0, 6.25, 0.0)]   # half-width, rows per near-depth, valid from dy
TW = 2048
rng = np.random.default_rng(7)
CELLX, NZ = 230.0, 40
CELLZ = P / NZ
NXC = int(46400 * 2 / CELLX) + 4
jx = rng.uniform(-0.38, 0.38, (NZ, NXC + 1)); jz = rng.uniform(-0.38, 0.38, (NZ, NXC + 1))
gain = rng.uniform(-1, 1, (NZ, NXC, 2)); flip = rng.random((NZ, NXC)) < 0.5

def vertex(i, j):
    k = j % NZ
    return ((i - NXC / 2 + jx[k, i]) * CELLX, (j + jz[k, i]) * CELLZ)

def profile(half):
    """Median colour of the picture's ground along each line parallel to the runway."""
    X = (np.arange(TW, dtype=np.float32) + 0.5) / TW * 2 * half - half
    ds = np.linspace(14, 165, 48, dtype=np.float32)
    x = CX + X[:, None] * ds[None, :] / DN
    ok = (x >= 0) & (x <= W - 1.001)
    xc = np.clip(x, 0, W - 1.001); x0 = np.floor(xc).astype(int); fx = (xc - x0)[..., None]
    yy = YH + ds; y0 = np.floor(yy).astype(int); fy = (yy - y0)[None, :, None]
    a = src[y0][:, x0.T].transpose(2, 0, 1, 3) if False else None
    top = src[y0[None, :], x0] * (1 - fx) + src[y0[None, :], x0 + 1] * fx
    bot = src[y0[None, :] + 1, x0] * (1 - fx) + src[y0[None, :] + 1, x0 + 1] * fx
    col = top * (1 - fy) + bot * fy
    col[~ok] = np.nan
    med = np.nanmedian(col, axis=1)
    good = np.where(~np.isnan(med[:, 0]))[0]
    for c in range(3):
        med[:, c] = np.interp(np.arange(TW), good, med[good, c])
    return med

def build(half, zres):
    hgt = int(round(P * zres)); sx = TW / (2 * half); sz = zres
    im = Image.new("L", (TW, hgt), 128); d = ImageDraw.Draw(im)
    i0 = max(0, int((-half) / CELLX + NXC / 2) - 2); i1 = min(NXC, int(half / CELLX + NXC / 2) + 3)
    for j in range(-1, NZ + 1):
        for i in range(i0, i1):
            a, b, c, e = vertex(i, j), vertex(i + 1, j), vertex(i + 1, j + 1), vertex(i, j + 1)
            tris = ((a, b, c), (a, c, e)) if flip[j % NZ, i] else ((a, b, e), (b, c, e))
            for t, tri in enumerate(tris):
                g = int(round(128 + 76 * gain[j % NZ, i, t]))
                d.polygon([((px + half) * sx, pz * sz) for px, pz in tri], fill=g)
    g = (np.asarray(im, dtype=np.float32) - 128) / 76 * 0.115 + 1.0
    tex = profile(half)[None, :, :] * g[:, :, None]
    mips = [tex]
    while mips[-1].shape[0] > 2:
        m = mips[-1]; m = m[: m.shape[0] // 2 * 2]
        mips.append((m[0::2] + m[1::2]) * 0.5)
    return mips

print("building the ground…", flush=True)
TEX = [build(h, z) for h, z, _ in LEVELS]
stripe = src[int(YH) + 380: int(YH) + 520, 560:900].reshape(-1, 3)
DASH = np.percentile(stripe, 92, axis=0).astype(np.float32) * 0.94
DASH_W, DASH_P, DASH_L, DASH_Z0 = 27.0, P / 6, P / 12, 4.5

def level_sample(k, zw, xb, foot):
    half, zres, _ = LEVELS[k]; mips = TEX[k]
    lam = np.clip(np.log2(np.maximum(foot * zres, 1.0)), 0, len(mips) - 1.001)
    out = np.zeros((len(zw), W, 3), np.float32)
    xpos_base = (xb + half) * (TW / (2 * half)) - 0.5
    for m in range(len(mips)):
        w = np.clip(1 - np.abs(lam - m), 0, 1)
        sel = w > 0
        if not sel.any():
            continue
        rp = (zw[sel] % P) * zres / (2 ** m) - 0.5
        out[sel] += sample_rows(mips[m], rp, xpos_base[sel], wrap=True) * w[sel, None, None]
    return out

def proc_layer(n, blur, dyv, alt=1.0):
    """The carried-on ground for screen rows `dyv` below the horizon, from
    `alt` times the starting height."""
    de = dyv / alt
    zw = DN / de + n                                # world depth of each row
    xb = xs[None, :] * (DN / de)[:, None]           # lateral position, in bottom-row pixels
    foot = np.sqrt((DN / (de * dyv)) ** 2 + blur ** 2)   # what one pixel covers along the runway
    wa = sstep(150, 205, de); wc = 1 - sstep(38, 52, de); wb = 1 - wa - wc
    out = np.zeros((len(dyv), W, 3), np.float32)
    for k, wk in enumerate((wa, wb, wc)):
        sel = wk > 0
        if sel.any():
            out[sel] += level_sample(k, zw[sel], xb[sel], foot[sel]) * wk[sel, None, None]
    # the centre line, box-filtered over the same footprint
    def G(z):
        z = np.maximum(z - DASH_Z0, 0)
        return np.floor(z / DASH_P) * DASH_L + np.minimum(z % DASH_P, DASH_L)
    cz = (G(zw + foot / 2) - G(zw - foot / 2)) / foot
    cxv = np.clip((DASH_W / 2 - np.abs(xb)) / (DN / de)[:, None] + 0.5, 0, 1)
    c = (cxv * cz[:, None])[..., None]
    return out * (1 - c) + DASH * c

VEND = NTOT * POW / ROLL
def travel(t):
    if t >= HOLD + ROLL:
        return NTOT + VEND * (t - HOLD - ROLL), VEND
    tau = max((t - HOLD) / ROLL, 0.0)
    return NTOT * tau ** POW, NTOT * POW * tau ** (POW - 1) / ROLL

# The sun comes to rest low in the frame: on a phone the copy fills the upper
# two thirds of the band, and a sun in the middle would set behind a button.
P_END = 0.70 * H + SUN_Y
def pitch(t):
    u = min(max((t - T_PITCH) / (T_PITCH_END - T_PITCH), 0.0), 1.0)
    return P_END * (6 * u ** 5 - 15 * u ** 4 + 10 * u ** 3)

def altitude(t):
    return 1.0 + 16.0 * max((t - T_LIFT) / 2.2, 0.0) ** 2

# ── the sky above the picture, and the sun in it ──
SUNC = np.array([255, 247, 230], np.float32)
OV = 110                                              # the drawn sky reaches this far down into the picture
HS = E + OV
def build_sky():
    top = src[:10].reshape(-1, 3).mean(axis=0)
    light = np.array([172, 206, 236], np.float32)     # the picture's own pale sky
    warm = np.array([255, 246, 228], np.float32)
    def colour(x, y):                                 # y is scene y, negative above the picture
        r = math.hypot(x - CX, y + SUN_Y)
        g = min(1.0 * math.exp(-(r / 250.0) ** 2) + 0.5 * math.exp(-(r / 520.0) ** 2), 1.0)
        deep = top * (1 - 0.06 * min(max(-y, 0.0) / E, 1.0))
        # blue to pale blue first and only then to the sun's white: straight
        # from blue to warm goes through grey
        if g < 0.5:
            return deep + (light - deep) * (g / 0.5)
        return light + (warm - light) * ((g - 0.5) / 0.5)
    S = 2; cell = 290.0
    im = Image.new("RGB", (W * S, HS * S)); d = ImageDraw.Draw(im)
    r2 = np.random.default_rng(11)
    nx, ny = int(W / cell) + 4, int(HS / cell) + 4
    px = (np.arange(nx + 1)[None, :] - 1.5 + r2.uniform(-0.36, 0.36, (ny + 1, nx + 1))) * cell
    py = -E - cell + (np.arange(ny + 1)[:, None] + r2.uniform(-0.36, 0.36, (ny + 1, nx + 1))) * cell
    for j in range(ny):
        for i in range(nx):
            q = [(px[j, i], py[j, i]), (px[j, i + 1], py[j, i + 1]), (px[j + 1, i + 1], py[j + 1, i + 1]), (px[j + 1, i], py[j + 1, i])]
            for tri in (((0, 1, 2), (0, 2, 3)) if r2.random() < 0.5 else ((0, 1, 3), (1, 2, 3))):
                pts = [q[k] for k in tri]
                c = colour(sum(p[0] for p in pts) / 3, sum(p[1] for p in pts) / 3) * (1 + r2.uniform(-0.035, 0.035))
                d.polygon([(x * S, (y + E) * S) for x, y in pts], fill=tuple(int(min(max(v, 0), 255)) for v in c))
    sky = np.asarray(im.resize((W, HS), Image.LANCZOS), dtype=np.float32)
    yy, xx = np.mgrid[0:HS, 0:W].astype(np.float32)
    r = np.hypot(xx - CX, yy - (E - SUN_Y))
    halo = (0.55 * np.exp(-(r / 150.0) ** 2))[..., None]
    sky = sky * (1 - halo) + SUNC * halo
    disc = np.clip(66.0 - r + 0.5, 0, 1)[..., None]   # the sun itself, a clean disc — gold,
    return sky * (1 - disc) + np.array([255, 226, 150], np.float32) * disc   # or it is lost in its own light

print("building the sky…", flush=True)
_sky = build_sky()
EXT_A = np.zeros((E + H, W, 3), np.float32)           # the picture as it is, sky above it
EXT_A[E:] = src; EXT_A[:E] = _sky[:E]
EXT = EXT_A.copy()                                    # and with its top rows eased into the drawn sky,
_w = sstep(0, OV, np.arange(OV, dtype=np.float32))[:, None, None]    # so the picture's edge is not a line
EXT[E:E + OV] = _sky[E:] * (1 - _w) + src[:OV] * _w
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)

def roll_frame(n, blur):
    """The first part: the picture's own ground giving way to the carried-on one."""
    out = src.copy()
    k = int(min(max(math.ceil(blur * DN / 3.0), 1), 12))
    dyp = 1.0 / (1.0 / dy + n / DN)
    thr = 34 + (150 - 34) * float(sstep(0, 1.5, n))
    w = sstep(thr, thr + 30 + 30 * float(sstep(0, 1.5, n)), dyp)
    w = 1 - (1 - w) * float(sstep(0, 0.12, n))
    ground = np.zeros((R, W, 3), np.float32)
    live = w > 0
    if live.any():
        acc = 0
        for i in range(k):
            acc = acc + image_layer(n + blur * ((i + 0.5) / k - 0.5), live)
        ground[live] = acc / k * w[live, None, None]
    if (w < 1).any():
        ground += proc_layer(n, blur, dy) * (1 - w)[:, None, None]
    far = sstep(8, 24, dy)[:, None, None]
    out[Y0:] = src[Y0:] * (1 - far) + ground * far
    return out

def frame(t):
    n, v = travel(t)
    if n <= 0:
        return src.copy(), 0.0
    blur = v * 0.5 / FPS
    p = pitch(t)
    if p <= 0:
        out = roll_frame(n, blur)
    else:
        rp = np.arange(H, dtype=np.float32) + E - p              # the scene slides down as the nose comes up
        r0 = np.floor(rp).astype(int); f = (rp - r0)[:, None, None]; r1 = np.minimum(r0 + 1, E + H - 1)
        out = EXT[r0] * (1 - f) + EXT[r1] * f
        q = float(sstep(0, 70, p))                               # the eased top comes in with the first of the pitch
        if q < 1:
            out = out * q + (EXT_A[r0] * (1 - f) + EXT_A[r1] * f) * (1 - q)
        yh = YH + p
        y0 = int(math.floor(yh)) + 1
        if y0 < H:
            dyv = np.arange(y0, H, dtype=np.float32) - yh
            far = sstep(8, 24, dyv)[:, None, None]
            out[y0:] = out[y0:] * (1 - far) + proc_layer(n, blur, dyv, altitude(t)) * far
        kb = float(sstep(T_BLOOM, T_BLOOM_END, t)) * 0.90
        if kb > 0:
            r = np.hypot(_xx - CX, _yy - (p - SUN_Y))
            wgt = np.maximum(kb * np.exp(-(r / (250 + 2600 * kb * kb)) ** 2), kb * kb * 0.72)[..., None]
            out = out + (SUNC - out) * wgt
        back = float(sstep(T_BACK, DUR, t))
        if back > 0:
            out = out * (1 - back) + src * back
    return out, v

def shake(arr, t, v):
    a = v / VEND * (1 - float(sstep(T_LIFT, T_LIFT + 0.7, t)))       # the rumble stops when the wheels leave
    oy = 2.4 * a * (math.sin(t * 61.0) * 0.6 + math.sin(t * 87.3 + 1.3) * 0.4)
    ox = 0.9 * a * (math.sin(t * 53.0 + 0.7) * 0.6 + math.sin(t * 95.1) * 0.4)
    s = 1 / (1 + 0.012 * a)                          # just enough zoom to hide the edges; none at rest
    im = Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8))
    if a <= 0:
        return im
    return im.transform((W, H), Image.AFFINE,
                        (s, 0, W / 2 * (1 - s) + ox, 0, s, H / 2 * (1 - s) + oy), Image.BICUBIC)

if MODE == "stills":
    for t in [float(x) for x in sys.argv[4:]]:
        f, v = frame(t); shake(f, t, v).save(OUT % int(round(t * 100)))
        print("still", t, "n=%.2f v=%.2f" % travel(t), flush=True)
else:
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           # a background under a shade: 1280 wide and a megabyte, not a film
                           "-vf", "scale=1280:960:flags=lanczos", "-c:v", "libx264", "-preset", "veryslow",
                           "-crf", "24", "-profile:v", "high", "-pix_fmt", "yuv420p", "-an",
                           "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    N = int(DUR * FPS)
    for i in range(N):
        t = i / FPS; f, v = frame(t)
        ff.stdin.write(shake(f, t, v).tobytes())
        if i % 30 == 0: print("frame", i, "/", N, flush=True)
    ff.stdin.close(); ff.wait(); print("done", OUT)
