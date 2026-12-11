#!/usr/bin/env python3
"""
Draws the company mark and the whole icon set.

The mark is one letter that is two: a lowercase d and a lowercase g sharing a
bowl. The d — bowl and stem — is one colour and stands on the baseline like
any d. Below the baseline the stem carries on in a second colour, drops
straight and hooks: with the bowl above it, that is the g. The straight drop
and the change of colour on the baseline are what keep it from being read as
a 9.

It replaces the bird that used to be cut out of the hero picture
(make_mark.py, in the history): that drawing was not the studio's own to use
as a logo. The hero plates still show it; they are an illustration and are
made by make_art.py and make_band.py as before.

On the page it is shown as a block, pushed out of the paper: side faces down
and to the right, light from the top left. Nothing here is rendered in 3D —
the block is the flat shape stacked along one direction, drawn at four times
the size and brought down, so the script needs Pillow and nothing else.

Files, because the places an icon lands do not agree on what they want:

    mark.webp             the block in bright purple and lilac, alpha kept —
                          the nav's mark, on the white bar
    mark-light.webp       the same in white and lilac, for the purple footer
    favicon.ico           16/32/48, a purple tile with the mark flat and
                          heavier, drawn on the pixel grid (TAB, tab_png):
                          under 40 pixels the side faces are noise
    icon.svg              the same tab icon as a vector, which build.py
                          links first so a browser that takes SVG never
                          scales a bitmap
    favicon.png           192, the tile with the block on it, corners rounded
    apple-touch-icon.png  180, the same tile square and opaque — iOS rounds
                          the corners itself
    icon-maskable.webp    512, the same, inside Android's 80% safe circle
    mark.svg              the flat shape in one colour, which build.py hands
                          to Safari as the pinned-tab icon

    python3 _build/make_logo.py
"""
import math
import pathlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SS = 4                                   # drawn this many times too large

# The shape, in its own units. Origin is the centre of the bowl, y runs down.
# stroke, outer radius of the bowl, height of the stem above the centre, how
# far below the centre the hook's own centre sits, how far round it goes.
REGULAR = dict(t=24, r=50, asc=116, drop=80, sweep=150)
# For a tab strip: heavier and shorter, so a sixteen-pixel tile still holds a
# stroke more than a pixel wide.
SMALL = dict(t=31, r=50, asc=100, drop=70, sweep=150)

# face top, face bottom, side by the face, side at the back, lit edge
PURPLE = ("#4A27A6", "#2E1470", "#1F0D52", "#12062F", "#8A6BF0")
INK = ("#403C4E", "#1D1A26", "#0F0D16", "#000000", "#7C7890")
WHITE = ("#FFFFFF", "#E4E1EE", "#B4AFC6", "#7C7692", "#FFFFFF")
LILAC = ("#C4B4FF", "#9A82F0", "#6B52CC", "#3E2A92", "#EDE7FF")
# The nav's pair, on the white bar. Purple and ink read as one dark blot at
# nav size (user, 2026-12-09: « слишком темное »), so the d is a brighter
# purple and the tail lilac, as in the footer.
NAV_D = ("#7A55F0", "#5530D0", "#3A1A9C", "#24106A", "#B9A6FF")
NAV_G = ("#C9BAFF", "#9F86F4", "#6C52CF", "#45309A", "#F0EBFF")
# The icons' tile, top and bottom: the nav's bright purple. The deep purple it
# replaced (2026-12-09) all but vanished in a dark browser's tab strip.
TILE = ("#7A55F0", "#4A27C0")
# on the brighter tile the tail goes paler, or lilac on purple is lost
PALE = ("#E6DEFF", "#CFC2FF", "#9C86F0", "#6E58C8", "#FFFFFF")


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, k):
    a, b = rgb(a), rgb(b)
    return tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3))


def bottom(g):
    return g["drop"] + g["r"]


def mattes(g, s, size, origin):
    """The d and the g's tail as two masks, `s` pixels to the unit."""
    t, r, asc, drop, sweep = g["t"], g["r"], g["asc"], g["drop"], g["sweep"]
    ox, oy = origin
    px = lambda x: ox + x * s
    py = lambda y: oy + y * s
    inner = r - t

    d = Image.new("L", size, 0)
    dd = ImageDraw.Draw(d)
    dd.ellipse([px(-r), py(-r), px(r), py(r)], fill=255)
    dd.ellipse([px(-inner), py(-inner), px(inner), py(inner)], fill=0)
    dd.rectangle([px(inner), py(-asc), px(r), py(r)], fill=255)

    tail = Image.new("L", size, 0)
    td = ImageDraw.Draw(tail)
    td.pieslice([px(-r), py(drop - r), px(r), py(drop + r)], 0, sweep, fill=255)
    td.ellipse([px(-inner), py(drop - inner), px(inner), py(drop + inner)], fill=0)
    td.rectangle([px(inner), py(r) + 1, px(r), py(drop)], fill=255)
    return d, tail


def shifted(mask, dx, dy):
    out = Image.new("L", mask.size, 0)
    out.paste(mask, (round(dx), round(dy)))
    return out


def gradient(size, top, low):
    ramp = Image.linear_gradient("L").resize(size)
    return Image.composite(Image.new("RGB", size, rgb(low)),
                           Image.new("RGB", size, rgb(top)), ramp)


def draw(height, g=REGULAR, d_tone=PURPLE, g_tone=INK, depth=20.0, angle=38.0,
         shadow=0.0, flat=False):
    """The mark `height` pixels tall, trimmed to what was drawn.

    depth is how far the block stands out, in the shape's own units; flat
    drops the sides and the lit edge and fills each part with its first tone.
    """
    if flat:
        depth = 0.0
    dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    tall = g["asc"] + bottom(g) + depth * dy
    s = height * SS / tall
    pad = 26 * s if shadow else 2 * SS
    w = int((2 * g["r"] + depth * dx) * s + 2 * pad)
    h = int(tall * s + 2 * pad)
    origin = (pad + g["r"] * s, pad + g["asc"] * s)
    d, tail = mattes(g, s, (w, h), origin)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    if shadow:
        far = ImageChops.lighter(d, tail)
        far = shifted(far, dx * (depth + 10) * s, dy * (depth + 14) * s)
        far = far.filter(ImageFilter.GaussianBlur(6 * s))
        im.paste((18, 6, 47, 255), (0, 0), far.point(lambda v: int(v * shadow)))

    steps = int(depth * s)
    for i in range(steps, 0, -1):         # the sides, back to front
        k = i / steps
        at = (round(dx * depth * k * s), round(dy * depth * k * s))
        im.paste(mix(g_tone[2], g_tone[3], k) + (255,), at, tail)
        im.paste(mix(d_tone[2], d_tone[3], k) + (255,), at, d)

    for mask, tone in ((tail, g_tone), (d, d_tone)):
        if flat:
            im.paste(rgb(tone[0]) + (255,), (0, 0), mask)
            continue
        im.paste(rgb(tone[4]) + (255,), (0, 0), mask)          # the lit edge
        e = 0.8 * s
        face = ImageChops.darker(mask, shifted(mask, e, e))
        im.paste(gradient((w, h), tone[0], tone[1]), (0, 0), face)

    im = im.crop(im.getbbox())
    return im.resize((max(1, round(im.width / SS)), max(1, round(im.height / SS))),
                     Image.LANCZOS)


def tile(size, mark, radius=0.225, opaque=False):
    """A purple tile with `mark` in the middle of it."""
    big = size * SS
    ground = gradient((big, big), *TILE)
    if opaque:
        out = ground
    else:
        corner = Image.new("L", (big, big), 0)
        ImageDraw.Draw(corner).rounded_rectangle(
            [0, 0, big - 1, big - 1], radius=radius * big, fill=255)
        out = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        out.paste(ground, (0, 0), corner)
    out = out.resize((size, size), Image.LANCZOS)
    out.paste(mark, ((size - mark.width) // 2, (size - mark.height) // 2), mark)
    return out


def vector(g=SMALL, margin=0.12):
    """The flat shape as two outlines in one colour, in a square box."""
    t, r, asc, drop = g["t"], g["r"], g["asc"], g["drop"]
    sweep = math.radians(g["sweep"])
    i = r - t
    yi = math.sqrt(r * r - i * i)
    n = lambda v: ("%.2f" % v).rstrip("0").rstrip(".")
    d = (f"M{n(i)} {n(-asc)}H{n(r)}V{n(r)}H{n(i)}V{n(yi)}"
         f"A{r} {r} 0 1 1 {n(i)} {n(-yi)}Z"
         f"M{n(i)} 0A{n(i)} {n(i)} 0 1 0 {n(-i)} 0A{n(i)} {n(i)} 0 1 0 {n(i)} 0Z")
    tail = (f"M{n(i)} {n(r - 1)}H{n(r)}V{n(drop)}"
            f"A{r} {r} 0 0 1 {n(r * math.cos(sweep))} {n(drop + r * math.sin(sweep))}"
            f"L{n(i * math.cos(sweep))} {n(drop + i * math.sin(sweep))}"
            f"A{n(i)} {n(i)} 0 0 0 {n(i)} {n(drop)}Z")
    tall = asc + bottom(g)
    side = tall * (1 + 2 * margin)
    box = "%s %s %s %s" % (n(-side / 2), n((bottom(g) - asc) / 2 - side / 2),
                           n(side), n(side))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" role="img" '
            f'aria-label="GreDami">\n'
            f'  <!-- written by _build/make_logo.py -->\n'
            f'  <path fill="#000" fill-rule="evenodd" d="{d}"/>\n'
            f'  <path fill="#000" d="{tail}"/>\n</svg>\n')


# The tab icon, drawn on the pixel grid rather than shrunk.
# Units are pixels of a 16-pixel tile; 32 and 48 are the same drawing at two
# and three times, so every straight edge — the stem's sides, the stem's top —
# lands on a pixel boundary at all three sizes and only the curves are
# antialiased. Shrinking the block (or the 192 tile) smeared each edge across
# two pixels, which is what read as blurred in the tab strip.
# The cut is SMALL's: stroke 2, bowl radius 3, the stem as tall as the bowl
# is wide above its centre, the hook one bowl-radius and a bit below it.
TAB = dict(cx=8, cy=8, r=3, t=2, top=2, drop=4, sweep=150, radius=3.6)


def tab_shapes(g=TAB):
    """The d and the tail as SVG path data, in TAB's 16-pixel units."""
    cx, cy, r, t = g["cx"], g["cy"], g["r"], g["t"]
    i = r - t
    hy = cy + g["drop"]
    a = math.radians(g["sweep"])
    n = lambda v: ("%.3f" % v).rstrip("0").rstrip(".")
    x0, x1 = cx + i, cx + r
    yi = math.sqrt(r * r - i * i)
    d = (f"M{n(x0)} {n(g['top'])}H{n(x1)}V{n(cy + r)}H{n(x0)}V{n(cy + yi)}"
         f"A{r} {r} 0 1 1 {n(x0)} {n(cy - yi)}Z"
         f"M{n(cx + i)} {n(cy)}A{i} {i} 0 1 0 {n(cx - i)} {n(cy)}"
         f"A{i} {i} 0 1 0 {n(cx + i)} {n(cy)}Z")
    tail = (f"M{n(x0)} {n(cy + r)}H{n(x1)}V{n(hy)}"
            f"A{r} {r} 0 0 1 {n(cx + r * math.cos(a))} {n(hy + r * math.sin(a))}"
            f"L{n(cx + i * math.cos(a))} {n(hy + i * math.sin(a))}"
            f"A{i} {i} 0 0 0 {n(x0)} {n(hy)}Z")
    return d, tail


def tab_svg(g=TAB):
    """The tab icon as a vector: tile, d and tail, sharp at any density."""
    d, tail = tab_shapes(g)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">\n'
            '  <!-- written by _build/make_logo.py -->\n'
            '  <defs><linearGradient id="t" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{TILE[0]}"/>'
            f'<stop offset="1" stop-color="{TILE[1]}"/></linearGradient></defs>\n'
            f'  <rect width="16" height="16" rx="{g["radius"]}" fill="url(#t)"/>\n'
            f'  <path fill="{PALE[0]}" d="{tail}"/>\n'
            f'  <path fill="{WHITE[0]}" fill-rule="evenodd" d="{d}"/>\n</svg>\n')


def tab_png(size, g=TAB):
    """The tab icon `size` pixels square (a multiple of 16), on the grid."""
    k = size / 16 * SS
    big = size * SS
    P = lambda v: round(v * k)
    cx, cy, r, t = g["cx"], g["cy"], g["r"], g["t"]
    i = r - t
    hy = cy + g["drop"]
    box = lambda x, y, rr: [P(x - rr), P(y - rr), P(x + rr) - 1, P(y + rr) - 1]

    d = Image.new("L", (big, big), 0)
    dd = ImageDraw.Draw(d)
    dd.ellipse(box(cx, cy, r), fill=255)
    dd.ellipse(box(cx, cy, i), fill=0)
    dd.rectangle([P(cx + i), P(g["top"]), P(cx + r) - 1, P(cy + r) - 1], fill=255)

    tail = Image.new("L", (big, big), 0)
    td = ImageDraw.Draw(tail)
    td.pieslice(box(cx, hy, r), 0, g["sweep"], fill=255)
    td.ellipse(box(cx, hy, i), fill=0)
    td.rectangle([P(cx + i), P(cy + r), P(cx + r) - 1, P(hy) - 1], fill=255)
    tail = ImageChops.subtract(tail, d)

    corner = Image.new("L", (big, big), 0)
    ImageDraw.Draw(corner).rounded_rectangle(
        [0, 0, big - 1, big - 1], radius=g["radius"] * k, fill=255)
    out = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    out.paste(gradient((big, big), *TILE), (0, 0), corner)
    out.paste(rgb(PALE[0]) + (255,), (0, 0), tail)
    out.paste(rgb(WHITE[0]) + (255,), (0, 0), d)
    # a box filter: each output pixel is the plain average of its SS×SS block,
    # so an edge on the grid stays a hard edge instead of ringing
    return out.resize((size, size), Image.BOX)


written = []


def save(name, im, **kw):
    path = ROOT / name
    im.save(path, **kw)
    written.append((name, im.size, path.stat().st_size))


if __name__ == "__main__":
    # The nav and the footer show it 51 and 54px tall, so 330 covers a 3x
    # screen with room over. Shallower sides in the nav: deep, they darken it.
    save("mark.webp", draw(330, d_tone=NAV_D, g_tone=NAV_G, depth=14.0),
         format="WEBP", quality=92, method=6, exact=True)
    # the footer stands on the accent colour, where purple and ink would sink
    save("mark-light.webp", draw(330, d_tone=WHITE, g_tone=LILAC),
         format="WEBP", quality=92, method=6, exact=True)

    # A tab strip: each frame drawn for its own size, not shrunk from the next.
    frames = {n: tab_png(n) for n in (48, 32, 16)}
    ico = ROOT / "favicon.ico"
    frames[48].save(ico, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)],
                    append_images=[frames[32], frames[16]])
    written.append(("favicon.ico", (48, 48), ico.stat().st_size))

    on_tile = dict(d_tone=WHITE, g_tone=PALE, depth=11.0)
    save("favicon.png", tile(192, draw(138, **on_tile)),
         format="PNG", optimize=True)
    save("apple-touch-icon.png",
         tile(180, draw(124, **on_tile), opaque=True).convert("RGB"),
         format="PNG", optimize=True)
    save("icon-maskable.webp",
         tile(512, draw(290, **on_tile), opaque=True).convert("RGB"),
         format="WEBP", quality=90, method=6)

    icon = ROOT / "icon.svg"
    icon.write_text(tab_svg(), encoding="utf-8")
    written.append(("icon.svg", (16, 16), icon.stat().st_size))

    svg = ROOT / "mark.svg"
    svg.write_text(vector(), encoding="utf-8")
    written.append(("mark.svg", (0, 0), svg.stat().st_size))

    for name, size, nbytes in written:
        print("%-22s %4dx%-4d %6.1f KB" % (name, size[0], size[1], nbytes / 1024))
