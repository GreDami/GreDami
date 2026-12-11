#!/usr/bin/env python3
"""
GreDami static site generator.

All copy lives in _build/site.json. Edit that file, then run:

    python3 _build/build.py

Sources in _build/ : site.json (all copy), site.css, site.js, contact.js,
fonts.css (written by fetch_fonts.py). The mark and the icon set are not built
here: make_logo.py draws them and writes them to the root, make_hero.py writes
the hero film (hero.mp4, hero-phone.mp4) and its still (hero.webp) beside them
from the master the user delivers, and this only points at all of them. Writes: index.html, services.html,
websites.html, apps.html, saas.html, methodology.html, about.html, start.html,
privacy.html, legal.html, the same ten under {fr,ru,es}/, plus 404.html,
sitemap.xml, robots.txt, site.webmanifest, assets/site.<hash>.css and _headers
(the response headers, Content-Security-Policy included).

The stylesheet is one file the whole site shares, named by a hash of its own
contents so it can be cached hard and still change the moment it is edited.
It used to be inlined into all forty pages, which meant the same 80 KB
travelled again on every navigation and none of it was ever reused.

    python3 _build/build.py --standalone

builds the old way instead — CSS, icons and the hero photograph inlined, so a
page renders when opened straight from disk with no server. Type is the one
thing that cannot follow: Safari will not load a font over file://, so a
standalone page falls back to the system face.
"""
import json
import pathlib
import re
import html
import sys
import hashlib
import datetime

import base64

STANDALONE = "--standalone" in sys.argv
TODAY = datetime.date.today().isoformat()
GA_ID = "G-HCXQ2KD3SZ"

ROOT = pathlib.Path(__file__).resolve().parent.parent
T = json.loads((ROOT / "_build" / "site.json").read_text(encoding="utf-8"))


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def data_uri(rel, mime):
    b64 = base64.b64encode((ROOT / rel).read_bytes()).decode("ascii")
    return "url(\"data:%s;base64,%s\")" % (mime, b64)


SITE_JS = read("_build/site.js")
CONTACT_JS = read("_build/contact.js")
NF_JS = read("_build/nf.js")
FONT_CSS = read("_build/fonts.css")

# The pictures the stylesheet reaches for. Deployed they are ordinary files the
# browser caches once and reuses across all forty pages; standalone they are
# folded into the page as data, which is the only way a file:// page can see
# them at all.
def css_head(prefix):
    """The custom properties every image in the stylesheet is named by.
    `prefix` is how the CSS reaches the site root from wherever it is served."""
    if STANDALONE:
        return (":root{\n"
                "  --ic-gobag: " + data_uri("gobag-icon.webp", "image/webp") + ";\n"
                "  --ic-fw: " + data_uri("FW.webp", "image/webp") + ";\n"
                "  --ic-cabi: " + data_uri("cabistock-icon.webp", "image/webp") + ";\n"
                "  --ic-mark: " + data_uri("mark.webp", "image/webp") + ";\n"
                "  --ic-mark-light: " + data_uri("mark-light.webp", "image/webp") + ";\n"
                "  --img-hero: " + data_uri("hero.webp", "image/webp") + ";\n}\n\n")
    return (":root{\n"
            '  --ic-gobag: url("%(p)sgobag-icon.webp");\n'
            '  --ic-fw: url("%(p)sFW.webp");\n'
            '  --ic-cabi: url("%(p)scabistock-icon.webp");\n'
            '  --ic-mark: url("%(p)smark.webp");\n'
            '  --ic-mark-light: url("%(p)smark-light.webp");\n'
            '  --img-hero: url("%(p)shero.webp");\n}\n\n' % {"p": prefix})


# The hero film (_build/make_hero.py): hero.mp4 for a computer, hero-phone.mp4
# for a narrow screen, and hero-tall.mp4 for an upright one — a phone held
# upright shows only a third of the width of the frame, so that cut is the
# strip it shows (same height in pixels, 768 wide) and nothing round it.
# data-tall-max is the widest band, as width over height, the strip still
# covers. The video carries no src of its own: site.js picks one and hands it
# over only where motion is welcome, so a visitor who asked for less motion,
# or to save data, never downloads it and keeps the still (hero.webp, its first
# frame). Standalone has no video at all — it would be megabytes of base64.
TALL_W, TALL_H = 768, 1012


def hero_video(lang):
    if STANDALONE:
        return ""
    return ('<video class="hero-film" muted loop playsinline preload="none" aria-hidden="true" '
            'tabindex="-1" disablepictureinpicture data-src="%s" data-src-phone="%s" '
            'data-src-tall="%s" data-tall-max="%.3f"></video>'
            % (asset(lang, ver("hero.mp4")), asset(lang, ver("hero-phone.mp4")),
               asset(lang, ver("hero-tall.mp4")), TALL_W / TALL_H))


def stylesheet(prefix):
    return FONT_CSS.replace("../fonts/", prefix + "fonts/") + "\n" + css_head(prefix) + SITE_CSS


SITE_CSS = read("_build/site.css")
# Served from assets/, so the stylesheet climbs one level to reach the root.
CSS = stylesheet("../")
# The name carries a hash of the contents: the file can then be cached for as
# long as a cache likes, because editing it renames it.
CSS_HREF = "assets/site.%s.css" % hashlib.sha256(CSS.encode("utf-8")).hexdigest()[:10]


# Safari's pinned tab wants a vector, and it wants one it can flatten to a
# single colour. make_logo.py writes exactly that beside the raster icons: the
# mark's flat shape, in the heavier cut the tab strip gets, already squared
# off with air around it.
def favicon_svg():
    return read("mark.svg")


FAVICON_SVG = favicon_svg()
# Deployed it is a file, fetched once and cached; standalone it has to travel
# inside the page. Inlined it cost about eight kilobytes of every page, twice
# over, for a drawing that never changes between them.
FAVICON_URI = "data:image/svg+xml;base64," + base64.b64encode(
    FAVICON_SVG.encode("utf-8")).decode("ascii")


FAVICON_V = "favicon.svg" if STANDALONE else "favicon.svg?v=" + hashlib.sha256(
    FAVICON_SVG.encode("utf-8")).hexdigest()[:8]


def favicon(lang):
    return FAVICON_URI if STANDALONE else asset(lang, FAVICON_V)

LANGS = ["en", "fr", "ru", "es"]
# the pages that are not the home page, by file name
CONTACT = "start.html"
SERVICES = "services.html"
METHOD = "methodology.html"
ABOUT = "about.html"
PRIVACY = "privacy.html"
LEGAL = "legal.html"
# The website audit: sold on its own, to people who already have a site, so it
# gets a page of its own and a band on the home and services pages pointing at
# it rather than a place in the menu.
AUDIT = "audit.html"
# The work is not one shelf but three, because websites, apps and SaaS are
# three different things to commission: each kind gets its own page, reached
# from the card on the home page that offers to build that kind of thing.
CAT_PAGE = {"sites": "websites.html", "apps": "apps.html", "saas": "saas.html"}
CATS = ["sites", "apps", "saas"]
SITE = "https://gredami.com"
EMAIL = "contact@gredami.com"

# The contact form posts here instead of writing to a database from the
# browser. The Worker holds the mail key and does the spam checks; its
# source is _build/worker.js, deployed by hand in the Cloudflare dashboard.
FORM_ENDPOINT = "https://gredami-lead.gredami.workers.dev/"
# Public by design — it is read off the page by Turnstile itself. The
# secret half never leaves the Worker.
TURNSTILE_KEY = "0x4AAAAAAErH7m3RCSdPGelk"
LOCALE = {"en": "en_US", "fr": "fr_FR", "ru": "ru_RU", "es": "es_ES"}


def base(lang):
    """URL prefix for a language. English is the site root."""
    return "/" if lang == "en" else "/" + lang + "/"


def e(s):
    return html.escape(str(s), quote=True)


def clean(page):
    """The file name as the site addresses it: services.html is served, and
    linked, as /services. GitHub Pages answers the extensionless form, and one
    address per page keeps the pair from competing as duplicates."""
    return page[:-5] if page.endswith(".html") else page


def url(lang, page):
    """Absolute URL — for canonical, hreflang and the sitemap only."""
    return SITE + base(lang).rstrip("/") + ("/" + clean(page) if page else "/")


# 404.html is returned in answer to /nonsense, /fr/nonsense and /a/b/c/nonsense
# alike, so a relative link inside it would resolve against whatever address was
# missed. While this is on, every link and asset path it writes starts at the
# site root instead.
ABS = False


def up(lang):
    """How far to climb to reach the site root from a page in this language."""
    if ABS:
        return "/"
    return "" if lang == "en" else "../"


def href(from_lang, to_lang, page="index.html"):
    """Relative link between two pages. Works on file://, in subdirectories
    and when deployed, which a leading-slash path does not."""
    dir_part = up(from_lang) + ("" if to_lang == "en" else to_lang + "/")
    if page == "index.html":
        # Link to the directory, not the literal file, so the address bar
        # doesn't pick up a visible /index.html when the link is followed.
        return dir_part or "./"
    return dir_part + clean(page)


def asset(lang, path):
    return up(lang) + path.lstrip("/")


def ver(rel):
    """`rel` with a cache key made out of the file's own bytes.

    The stylesheet gets this treatment by being renamed; an icon cannot be,
    because half of them are fetched by a name the browser already knows —
    /favicon.ico and /apple-touch-icon.png are probed whether or not anything
    links to them. So the name stays and the query moves instead. Without it a
    redrawn icon keeps the URL its old bytes are cached under, and a browser
    that has the old one has no reason ever to ask again: favicons are held in
    a store of their own that an ordinary reload does not touch.

    Standalone gets the bare name: a file:// URL carrying a query string does
    not resolve, and there is no cache to defeat when the page is the disk.
    """
    if STANDALONE:
        return rel
    return rel + "?v=" + hashlib.sha256(
        (ROOT / rel).read_bytes()).hexdigest()[:8]


def alternates(page):
    rows = []
    for l in LANGS:
        rows.append('  <link rel="alternate" hreflang="' + l + '" href="' + url(l, page) + '" />')
    rows.append('  <link rel="alternate" hreflang="x-default" href="' + url("en", page) + '" />')
    return "\n".join(rows)


def lang_links(lang, page, indent):
    rows = []
    for l in LANGS:
        cur = ' aria-current="true"' if l == lang else ""
        rows.append(
            indent + '<a href="' + href(lang, l, page or "index.html") + '" hreflang="' + l
            + '" lang="' + l + '"' + cur + ">" + e(T[l]["lang.name"]) + "</a>"
        )
    return "\n".join(rows)


# GitHub Pages answers /services.html and /services — and /index.html and / —
# with the same page, so a visitor following an old link or a stale search
# result lands on the file-name form. Nothing on the site links to it and
# canonical points at the clean URL; this sends the address bar there too,
# before the analytics tag fires, so the pageview is recorded against the clean
# URL. Skipped off http(s): on file:// the file name is the address.
#
# An English page is also the x-default: where a visitor lands when nothing
# says which language they read. It sends a newcomer on to the same page in the
# first language of their system's list that the site speaks, and to the clean
# address of it, in one step. A French, Russian or Spanish address is never
# redirected — whoever wrote the link chose it — and neither is Googlebot,
# which reads in English and so still reaches every version. A language picked
# from the switcher outranks the system's (site.js keeps it), and a visitor
# arriving from another page of the site has already been placed, so is left
# where they are.
#
# Either way the page is left before it is drawn or counted: it is hidden, its
# analytics id is taken off so site.js loads nothing, and the referrer it
# arrived with is handed on for the next page to report as its own.
ARRIVE_JS = """  <script>
    (function () {
      if (location.protocol.indexOf('http') !== 0) return;
      var p = location.pathname, ref = document.referrer, to = null;%(lang)s
      if (!to) {
        if (p.slice(-11) === '/index.html') to = p.slice(0, -10);
        else if (p.slice(-5) === '.html') to = p.slice(0, -5);
      }
      if (!to) return;
      var root = document.documentElement;
      root.style.visibility = 'hidden';
      setTimeout(function () { root.style.visibility = ''; }, 3000);
      root.removeAttribute('data-ga');
      if (ref) { try { sessionStorage.setItem('%(ref)s', ref); } catch (e) {} }
      var m = document.createElement('meta');
      m.name = 'referrer'; m.content = 'no-referrer';
      document.head.appendChild(m);
      location.replace(to + location.search + location.hash);
    })();
  </script>"""

LANG_JS = """
      var go = %(go)s, want = null;
      if (!ref || ref.split('/')[2] !== location.host) {
        try { want = localStorage.getItem('%(key)s'); } catch (e) {}
        if (want !== 'en' && !go.hasOwnProperty(want)) {
          want = null;
          var prefs = navigator.languages && navigator.languages.length
            ? navigator.languages : [navigator.language];
          for (var i = 0; i < prefs.length && !want; i++) {
            var l = String(prefs[i]).toLowerCase().split(/[-_]/)[0];
            if (l === 'en' || go.hasOwnProperty(l)) want = l;
          }
        }
        if (want && want !== 'en') to = go[want];
      }"""

# the key the old one-page site kept a chosen language under, so a choice made
# there still holds
LANG_KEY = "gredami-lang"
REF_KEY = "gd-ref"


def arrive(lang, page, canonical):
    """Only a page with language alternates has anywhere to send a reader, so
    404.html — English, but answering every language's misses — only tidies."""
    lang_js = ""
    if lang == "en" and canonical:
        go = {l: href(lang, l, page or "index.html") for l in LANGS if l != lang}
        lang_js = LANG_JS % {"go": json.dumps(go), "key": LANG_KEY}
    return ARRIVE_JS % {"lang": lang_js, "ref": REF_KEY}


# ── head ────────────────────────────────────────────────────────────────
def style(lang):
    """The stylesheet, as the page reaches it. One shared file when deployed;
    the whole thing inline when built standalone."""
    if STANDALONE:
        return "  <style>\n" + stylesheet(up(lang)) + "\n  </style>"
    return '  <link rel="stylesheet" href="%s">' % asset(lang, CSS_HREF)


def font_preload(lang):
    """The one face the page is certain to need before it can set a headline.
    Preloading the rest would be guessing: the browser picks the subsets it
    needs from the unicode-ranges and fetches nothing else."""
    if STANDALONE:
        return ""
    face = "inter-cyrillic.woff2" if lang == "ru" else "inter-latin.woff2"
    return ('\n  <link rel="preload" href="' + asset(lang, "fonts/" + face)
            + '" as="font" type="font/woff2" crossorigin>')


def head(lang, page, title, desc, extra="", noindex=False, canonical=True):
    # Analytics is not loaded here — site.js fetches it, and only once someone
    # has said yes to the notice. The id rides on <html> so the script can find
    # it without being rewritten per build.
    robots = "noindex, follow" if noindex else "index, follow"
    where = ""
    if canonical:
        where = ('  <link rel="canonical" href="' + url(lang, page) + '" />\n'
                 + alternates(page) + "\n")
    return f"""<!DOCTYPE html>
<html lang="{lang}" data-ga="{GA_ID}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{e(title)}</title>
{arrive(lang, page, canonical)}

  <link rel="icon" href="{asset(lang, ver("favicon.ico"))}" sizes="32x32">
  <link rel="icon" type="image/svg+xml" href="{asset(lang, ver("icon.svg"))}">
  <link rel="mask-icon" href="{favicon(lang)}" color="#36187C">
  <link rel="apple-touch-icon" href="{asset(lang, ver("apple-touch-icon.png"))}">
  <link rel="manifest" href="{asset(lang, "site.webmanifest")}">
  <meta name="theme-color" content="#FAFAFB">

  <meta name="description" content="{e(desc)}" />
  <meta name="author" content="GreDami" />
  <meta name="robots" content="{robots}" />
{where}
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{url(lang, page)}" />
  <meta property="og:site_name" content="GreDami" />
  <meta property="og:title" content="{e(title)}" />
  <meta property="og:description" content="{e(desc)}" />
  <meta property="og:image" content="{SITE}/og-image.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:locale" content="{LOCALE[lang]}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{e(title)}" />
  <meta name="twitter:description" content="{e(desc)}" />
  <meta name="twitter:image" content="{SITE}/og-image.png" />
{extra}{font_preload(lang)}
{style(lang)}
  <script>document.documentElement.classList.add('js');</script>
</head>

<body>
"""


# ── nav + drawer ────────────────────────────────────────────────────────
def nav(lang, page, t, lang_page=None):
    """`lang_page` is the page the language switcher should offer in the other
    languages, when that is not this page — 404.html is written once, in
    English, and has no translated counterpart to send anyone to."""
    home = href(lang, lang, "index.html")
    anchor = (lambda a: "#" + a) if page == "" else (lambda a: home + "#" + a)
    # Home leads the menu: an in-page jump on the home page, a link back to it
    # from anywhere else. Work and the methodology keep pages of their own, but
    # they are reached from the cards on the home page (and the methodology from
    # the footer), not from the menu.
    items = [
        ("#hero" if page == "" else home, "nav.home", False),
        (anchor("build"), "nav.build", False),
        (href(lang, lang, SERVICES), "nav.services", page == SERVICES),
        (href(lang, lang, ABOUT), "nav.about", page == ABOUT),
    ]

    def links(indent):
        return "\n".join(
            indent + '<li><a href="' + h + '"' + (' aria-current="page"' if cur else "")
            + ">" + e(t[k]) + "</a></li>" for h, k, cur in items)

    navlinks = links("        ")
    drawerlinks = links("      ")

    return f"""  <a class="skip" href="#main">{e(t["a11y.skip"])}</a>

  <nav id="nav">
    <div class="nav-in">
      <a href="{home}" class="nav-logo"><span class="nav-mark" aria-hidden="true"></span><span>Gre<em>Dami</em></span></a>

      <ul class="nav-links">
{navlinks}
      </ul>

      <div class="nav-tools">
        <a href="{href(lang, lang, CONTACT)}" class="nav-cta">{e(t["cta.getStarted"])} <svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M2 7h10M8 3l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></a>

        <div class="lang" id="lang">
          <button class="lang-btn" id="langBtn" aria-haspopup="true" aria-expanded="false" aria-label="{e(t["a11y.lang"])}">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 8l6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/></svg>
            <span>{e(t["lang.code"])}</span>
          </button>
          <div class="lang-menu" id="langMenu">
{lang_links(lang, page if lang_page is None else lang_page, "            ")}
          </div>
        </div>

        <button class="icon-btn burger" id="burger" aria-expanded="false" aria-controls="drawer" aria-label="{e(t["a11y.menu"])}">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>
        </button>
      </div>
    </div>
  </nav>
  <div class="nav-spacer"></div>

  <div class="drawer" id="drawer" role="dialog" aria-modal="true" aria-label="{e(t["a11y.menu"])}">
    <div class="drawer-top">
      <span class="nav-logo"><span class="nav-mark" aria-hidden="true"></span><span>Gre<em>Dami</em></span></span>
      <button class="icon-btn" id="drawerClose" aria-label="{e(t["a11y.close"])}">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>
      </button>
    </div>
    <ul class="drawer-links">
{drawerlinks}
    </ul>
    <a href="{href(lang, lang, CONTACT)}" class="drawer-cta">{e(t["cta.getStarted"])}</a>
    <div class="drawer-langs">
{lang_links(lang, page if lang_page is None else lang_page, "      ")}
    </div>
  </div>
"""


# ── footer ──────────────────────────────────────────────────────────────


MD_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
MD_BOLD = re.compile(r"\*\*([^*]+)\*\*")
MD_TODO = re.compile(r"\{\{([^}]+)\}\}")


def inline(lang, s):
    """The little markup the legal copy is allowed: a link, a bold run, and a
    marker for a fact the studio still has to supply. Escaped first, so the
    copy itself can never introduce markup — only these three forms can."""
    out = e(s)

    def link(m):
        text, target = m.group(1), m.group(2)
        if target == "PRIVACY":
            target = href(lang, lang, PRIVACY)
        elif target == "LEGAL":
            target = href(lang, lang, LEGAL)
        ext = ' target="_blank" rel="noopener"' if target.startswith("http") else ""
        return '<a href="' + target + '"' + ext + ">" + text + "</a>"

    out = MD_TODO.sub(lambda m: '<span class="todo">' + m.group(1) + "</span>", out)
    out = MD_BOLD.sub(lambda m: "<b>" + m.group(1) + "</b>", out)
    return MD_LINK.sub(link, out)


def prose(lang, sections):
    """A run of headed sections. A body line beginning with a dash is a bullet,
    and consecutive bullets gather into one list."""
    out, bullets = [], []

    def flush():
        if bullets:
            out.append("          <ul>")
            out.extend("            <li>" + b + "</li>" for b in bullets)
            out.append("          </ul>")
            del bullets[:]

    for sec in sections:
        flush()
        out.append("          <h2>" + e(sec["h"]) + "</h2>")
        for line in sec["body"]:
            if line.startswith("- "):
                bullets.append(inline(lang, line[2:]))
            else:
                flush()
                out.append("          <p>" + inline(lang, line) + "</p>")
    flush()
    return "\n".join(out)


def consent(lang, t):
    """Rendered on every page and hidden until script decides. Building it
    server-side and hiding it, rather than building it in script, is what keeps
    it from flashing past a visitor who answered the question months ago. One
    line and two buttons: the title only names the region for a screen reader,
    because a sentence this short does not need a heading over it."""
    body = inline(lang, t["consent.body"])
    return f"""  <div class="consent" id="consent" role="region"
       aria-label="{e(t["consent.title"])}" hidden>
    <p class="consent-body">{body}</p>
    <div class="consent-actions">
      <button type="button" class="consent-accept" id="consentAccept">{e(t["consent.accept"])}</button>
      <button type="button" class="consent-decline" id="consentDecline">{e(t["consent.decline"])}</button>
    </div>
  </div>

"""


def footer(lang, t, extra_js=""):
    home = href(lang, lang, "index.html")
    svc = href(lang, lang, SERVICES)
    return f"""  <footer>
    <div class="footer-in">
      <div>
        <span class="footer-logo"><span class="nav-mark" aria-hidden="true"></span><span>Gre<em>Dami</em></span></span>
        <p class="footer-tagline">{e(t["footer.tagline"])}</p>
      </div>

      <div class="footer-col footer-prods">
        <p class="footer-col-lbl">{e(t["footer.productsLabel"])}</p>
        <a href="{gobag_url(lang)}"><span class="pic pic-gobag footer-prod-ic" aria-hidden="true"></span><span>GoBag+</span></a>
        <a href="{CABI_SITE}" hreflang="fr"><span class="pic pic-cabi footer-prod-ic" aria-hidden="true"></span><span>CabiStock</span></a>
      </div>

      <div class="footer-col">
        <p class="footer-col-lbl">{e(t["footer.servicesLabel"])}</p>
        <a href="{svc}">{e(t["sp.3.name"])}</a>
        <a href="{svc}">{e(t["sp.2.name"])}</a>
        <a href="{svc}">{e(t["sp.4.name"])}</a>
        <a href="{svc}">{e(t["sp.1.name"])}</a>
        <a href="{svc}">{e(t["sp.5.name"])}</a>
        <a href="{href(lang, lang, AUDIT)}">{e(t["au.label"])}</a>
      </div>

      <div class="footer-col">
        <p class="footer-col-lbl">{e(t["footer.companyLabel"])}</p>
        <a href="{href(lang, lang, ABOUT)}">{e(t["nav.about"])}</a>
        <a href="{href(lang, lang, METHOD)}">{e(t["nav.process"])}</a>
        <a href="{href(lang, lang, "start.html")}">{e(t["cta.start"])}</a>
      </div>
    </div>

    <div class="footer-bottom">
      <span>{e(t["footer.copy"])}</span>
      <div class="footer-legal">
        <a href="{href(lang, lang, PRIVACY)}">{e(t["footer.privacy"])}</a>
        <a href="{href(lang, lang, LEGAL)}">{e(t["footer.legal"])}</a>
        <button type="button" data-consent-reopen>{e(t["consent.reopen"])}</button>
      </div>
      <span class="footer-tag">{e(t["footer.tag"])}</span>
    </div>
  </footer>

  <button id="back-top" aria-label="{e(t["a11y.backTop"])}">
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M8 12.5V4M3.5 8.5 8 4l4.5 4.5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
  </button>

{consent(lang, t)}  <script>\n{SITE_JS}\n  </script>{extra_js}
</body>
</html>
"""


# ── the nought in 404 ──
# The mark is a halo and a halo is a nought, so the middle digit is the ring
# itself, with a dashed orbit outside it still going round — the page has not
# stopped looking for the address, it just has not got one. Drawn here rather
# than reused from the painted mark, because it has to take the accent from the
# stylesheet and turn.
HALO_SVG = """<svg class="nf-halo" viewBox="0 0 100 100" fill="none" aria-hidden="true">
              <defs>
                <linearGradient id="nf-sweep" x1="14" y1="8" x2="86" y2="92" gradientUnits="userSpaceOnUse">
                  <stop offset="0" stop-color="var(--accent-deep, #36187C)"/>
                  <stop offset="1" stop-color="var(--accent2-lit, #36187C)"/>
                </linearGradient>
              </defs>
              <circle cx="50" cy="50" r="31" stroke="url(#nf-sweep)" stroke-width="11"/>
              <g class="nf-halo-orbit">
                <circle cx="50" cy="50" r="45" stroke="var(--accent-line, rgba(54,24,124,0.22))" stroke-width="1.4" stroke-dasharray="3 9" stroke-linecap="round"/>
                <circle cx="50" cy="5" r="3.4" fill="var(--accent2, #36187C)" stroke="none"/>
              </g>
            </svg>"""


ARROW = '<svg width="15" height="15" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M2 7h10M8 3l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
ARROW_SM = '<svg width="12" height="12" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M2 7h10M8 3l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
EXT = '<svg width="12" height="12" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M3 11 11 3M5 3h6v6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
LOKALSHOT_SVG = """<svg class="proj-icon" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="LokalShot">
                    <defs><linearGradient id="ls" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#6366f1"/><stop offset="100%" stop-color="#8b5cf6"/></linearGradient></defs>
                    <rect width="64" height="64" fill="url(#ls)"/>
                    <rect x="18" y="10" width="12" height="44" rx="6" fill="white"/>
                    <rect x="18" y="42" width="32" height="12" rx="6" fill="white"/>
                  </svg>"""


SLUG = {"gobag-icon": "gobag", "FW": "fw", "cabistock-icon": "cabi"}


def icon(stem, alt, cls="work-icon", size=78, lang="en"):
    """Product mark drawn from an embedded data URI, so nothing is fetched."""
    classes = (cls + " " if cls else "") + "pic pic-" + SLUG[stem]
    label = f' role="img" aria-label="{e(alt)}"' if alt else ' aria-hidden="true"'
    return f'<span class="{classes.strip()}"{label}></span>' 


# ── the shelf, in three kinds ───────────────────────────────────────────
# Websites, apps and SaaS are three different things to commission, so they are
# three different things on the page: a site is shown inside a browser frame,
# because a site is a thing you look at; an app or a platform gets a fact
# sheet, because those are things you check the specifications of. Each kind
# numbers its own entries from one.

# ── our own products, wherever the studio points at them ──
# GoBag+ has a site in every language this one is written in, so a reader is
# sent to their own. CabiStock is sold to French practices and its site is in
# French only: every link to it says so in the reader's language (the note is
# empty in French, where it would say nothing) and carries hreflang="fr".
GOBAG_SITE = "https://gobag.gredami.com/"
CABI_SITE = "https://cabistock.com/"
CABI_APP_STORE = "https://apps.apple.com/app/id6816231288"


def gobag_url(lang):
    return GOBAG_SITE + ("" if lang == "en" else lang + "/")


def resolve(u, lang):
    """A product address is either fixed or depends on the reader's language."""
    return u(lang) if callable(u) else u


def fr_only(u):
    return u.startswith(CABI_SITE)


def hreflang(u):
    return ' hreflang="fr"' if fr_only(u) else ""


def fr_note(t, u):
    """The small 'in French' tag after a link to a French-only site."""
    note = t["note.inFrench"]
    if not (note and fr_only(u)):
        return ""
    return ' <span class="lang-note">' + e(note) + "</span>"


SITES_DATA = [
    # slug, address-bar markup (the bold run is the name), url, mark, chips
    ("gobag", "<b>gobag</b>.gredami.com", gobag_url,
     "gobag-icon", ["chip.responsive", "SEO", "chip.ownDomain"]),
    ("finwall", "<b>finwall</b>.gredami.com", "https://finwall.gredami.com/",
     "FW", ["chip.responsive", "SEO", "chip.staticHost"]),
    # last, and alone on its row: the grid lays an odd last site out wide
    ("cabistock", "<b>cabistock</b>.com", CABI_SITE,
     "cabistock-icon", ["chip.responsive", "SEO", "chip.webApp", "chip.inFrench"]),
]

# slug, name, platform chips, links, mark, the site on this page that is its own
# A link is (copy key, or the text itself when it is an address, url).
APPS_DATA = [
    ("gobag", "GoBag+", ["iOS", "macOS", "Web"],
     [("link.appStore", "https://apps.apple.com/app/id6760232332"),
      ("gobag.gredami.com", gobag_url)], "gobag-icon", "gobag"),
    ("cabistock-app", "CabiStock", ["iOS", "iPadOS", "Web"],
     [("link.appStore", CABI_APP_STORE),
      ("cabistock.com", CABI_SITE)], "cabistock-icon", "cabistock"),
    ("finwall", "FinWall", ["iOS", "Web"],
     [("link.appStore", "https://apps.apple.com/app/id6767314346")], "FW", "finwall"),
]

SAAS_DATA = [
    ("cabistock", "CabiStock", ["Web", "iOS", "iPadOS"],
     [("cabistock.com", CABI_SITE),
      ("link.appStore", CABI_APP_STORE)], "cabistock-icon", "cabistock"),
    ("lokalshot", "LokalShot", ["Web", "chip.cloudSync"],
     [("link.tool", "https://lokalshot.com")], None, None),
]


def chip_text(t, c):
    """Most chips are platform names, which do not translate. The few that are
    words rather than names arrive as a copy key instead."""
    return e(t[c]) if c in t else e(c)


def chips_html(t, chips):
    # a chip whose copy is empty in this language is left out ("in French",
    # on the French pages)
    return "".join('<span class="chip">' + chip_text(t, c) + "</span>"
                   for c in chips if t.get(c, c))


def site_card(lang, t, slug, urlbar, site_url, mark, chips):
    """A website, shown the way you meet one: a window with the real address in
    the bar and a drawing of the page behind it. Drawn, not screenshotted — it
    is a diagram of the layout and never pretends to be a photograph of one."""
    k = "site." + slug + "."
    site_url = resolve(site_url, lang)
    return f"""              <article class="site" id="site-{slug}">
                <div class="site-frame">
                  <div class="chrome">
                    <div class="chrome-bar">
                      <div class="chrome-dots" aria-hidden="true"><i></i><i></i><i></i></div>
                      <span class="chrome-url">{urlbar}</span>
                    </div>
                    <div class="mini" aria-hidden="true">
                      <div class="mini-nav">
                        {icon(mark, None, cls="mini-mark", lang=lang)}
                        <span class="mini-links"><i></i><i></i><i></i></span>
                      </div>
                      <div class="mini-hero">
                        <span class="mini-h">{e(t[k + "mini"])}</span>
                        <div class="mini-lines"><span></span><span></span></div>
                        <span class="mini-btn"></span>
                      </div>
                    </div>
                  </div>
                </div>

                <div class="site-body">
                  <div class="site-top">
                    <h3 class="site-name">{e(t[k + "name"])}</h3>
                    <span class="badge">{e(t["badge.live"])}</span>
                  </div>
                  <p class="site-desc">{e(t[k + "desc"])}</p>
                  <div class="site-job">
                    <b>{e(t["site.jobLabel"])}</b>
                    {e(t[k + "job"])}
                  </div>
                  <div class="site-foot">
                    <div class="site-chips">{chips_html(t, chips)}</div>
                    <a class="work-link" href="{site_url}"{hreflang(site_url)} target="_blank" rel="noopener"><span>{e(t["link.visit"])}</span> {EXT}</a>
                  </div>
                </div>
              </article>"""


def proj_card(lang, t, n, slug, name, chips, links, mark, site_slug):
    """One product, told in full: a header strip carrying its number, category
    and status, then the story on the left and the facts on the right."""
    k = "proj." + slug + "."
    ic = LOKALSHOT_SVG if mark is None else icon(mark, name, cls="proj-icon", lang=lang)
    points = "\n".join(
        '                      <li>' + e(t[k + p]) + "</li>" for p in ["p1", "p2", "p3"])
    link_html = "\n".join(
        '                      <a class="work-link" href="' + h + '"' + hreflang(h)
        + ' target="_blank" rel="noopener">'
        + "<span>" + e(t.get(key, key)) + "</span>" + fr_note(t, h) + " " + EXT + "</a>"
        for key, h in ((k_, resolve(u, lang)) for k_, u in links))
    # a product whose website is also ours says so, and takes you to it on the
    # websites page — the two kinds no longer share one page to scroll within
    if site_slug:
        link_html += ("\n                      <a class=\"proj-xref\" href=\""
                      + href(lang, lang, CAT_PAGE["sites"]) + "#site-" + site_slug
                      + "\">" + ARROW_SM + " <span>"
                      + e(t["proj.xref.site"]) + "</span></a>")
    return f"""              <article class="proj" id="{slug}">
                <div class="proj-bar">
                  <span class="proj-n">{n:02d}</span>
                  <span class="proj-cat">{e(t[k + "cat"])}</span>
                  <span class="badge">{e(t["badge.released"])}</span>
                </div>

                <div class="proj-body">
                  <div class="proj-main">
                    <div class="proj-id">
                      {ic}
                      <div>
                        <h3 class="proj-name">{name}</h3>
                        <p class="proj-tagline">{e(t["work." + slug + ".tagline"])}</p>
                      </div>
                    </div>
                    <p class="proj-desc">{e(t["work." + slug + ".desc"])}</p>
                    <ul class="proj-points">
{points}
                    </ul>
                  </div>

                  <aside class="proj-aside">
                    <div class="proj-fact">
                      <p class="proj-fact-lbl">{e(t["work.outcomeLabel"])}</p>
                      <p class="proj-fact-val">{e(t["work." + slug + ".outcome"])}</p>
                    </div>
                    <div class="proj-fact">
                      <p class="proj-fact-lbl">{e(t["proj.roleLabel"])}</p>
                      <p class="proj-fact-val">{e(t["proj.role"])}</p>
                    </div>
                    <div class="proj-fact">
                      <p class="proj-fact-lbl">{e(t["proj.platformsLabel"])}</p>
                      <div class="proj-chips">{chips_html(t, chips)}</div>
                    </div>
                    <div class="work-links">
{link_html}
                    </div>
                  </aside>
                </div>
              </article>"""


# key -> the "what we build" card that offers this kind of work, so the shelf
# and the offer to build another one are always worded the same way
BUILD_OF = {"sites": "web", "apps": "app", "saas": "saas"}
CAT_WRAP = {"sites": "site-grid", "apps": "proj-list", "saas": "proj-list"}


def cat_cards(lang, t, key):
    """The shelf for one kind, numbered from one — each page counts its own."""
    if key == "sites":
        return "\n\n".join(site_card(lang, t, *c) for c in SITES_DATA)
    data = APPS_DATA if key == "apps" else SAAS_DATA
    return "\n\n".join(
        proj_card(lang, t, i + 1, *c) for i, c in enumerate(data))


def cat_more(lang, t, key):
    """The two shelves this page is not. Someone weighing a site against an app
    is choosing between the three kinds, so the crossing is offered here rather
    than sending them back to the home page to find it."""
    links = "\n".join(
        '            <a class="build-link" href="' + href(lang, lang, CAT_PAGE[k])
        + '">\n              <span>' + e(t["build." + BUILD_OF[k] + ".cta"])
        + "</span> " + ARROW_SM + "\n            </a>"
        for k in CATS if k != key)
    return f"""        <div class="group-head" style="margin-top:clamp(56px,7vw,92px);">
          <div class="group-kind">
            <h2 class="group-title">{e(t["cat.more"])}</h2>
          </div>
          <div class="sp-actions" style="margin-top:0;gap:28px;">
{links}
          </div>
        </div>"""


def steps_html(t):
    steps = ""
    for n in ["1", "2", "3", "4", "5"]:
        steps += f"""          <article class="step">
            <p class="step-n">0{n}</p>
            <h3>{e(t["proc." + n + ".title"])}</h3>
            <p>{e(t["proc." + n + ".desc"])}</p>
          </article>

"""
    return steps


def final_cta(lang, t, sec_href, sec_key):
    """Closing call to action — the same block on the home page and on the
    pages that carry the work and the methodology. It is a full-bleed band
    rather than a card: the section paints the violet ground edge to edge and
    only the copy inside is held to a readable measure."""
    return f"""    <section id="contact">
      <div class="shell">
        <div class="final-cta">
          <h2 class="final-title">{e(t["contact.title"])}</h2>
          <p class="final-sub">{e(t["contact.sub"])}</p>
          <p class="final-body">{e(t["contact.body"])}</p>
          <div class="final-actions">
            <a href="{href(lang, lang, CONTACT)}" class="btn btn-primary">
              <span>{e(t["cta.consult"])}</span> {ARROW}
            </a>
            <a href="{sec_href}" class="btn btn-ghost">{e(t[sec_key])}</a>
          </div>
          <p class="final-note">{e(t["contact.note"])}</p>
        </div>
      </div>
    </section>

"""


def sub_page(lang, page, keys, inner, sec_page, sec_key):
    """A section that used to live on the home page, given a page of its own:
    lead-in, the section itself, then the same closing call to action."""
    t = T[lang]
    label, title, desc, meta_title, meta_desc = keys
    body = f"""
  <main id="main">

    <section>
      <div class="shell">
        <div class="page-head">
          <span class="eyebrow" style="display:block;margin-bottom:16px;">{e(t[label])}</span>
          <h1 class="page-title">{e(t[title])}</h1>
          <p class="page-sub">{e(t[desc])}</p>
        </div>

{inner}
      </div>
    </section>

{final_cta(lang, t, href(lang, lang, sec_page), sec_key)}  </main>

"""
    return (head(lang, page, t[meta_title], t[meta_desc])
            + nav(lang, page, t) + body + footer(lang, t))


def services_page(lang):
    """The services page: the six lines of work as a card wall, then the five
    stages of a project laid out vertically, then the usual closing CTA."""
    t = T[lang]
    nums = ["1", "2", "3", "4", "5", "6"]

    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "OfferCatalog",
        "name": t["sp.title"],
        "url": url(lang, SERVICES),
        "description": t["sp.desc"],
        "provider": {"@type": "ProfessionalService", "name": "GreDami",
                     "url": url(lang, ""), "email": EMAIL},
        "itemListElement": [
            {"@type": "Offer", "position": int(n),
             "itemOffered": {"@type": "Service",
                             "name": t["sp." + n + ".name"],
                             "category": t["sp." + n + ".cat"],
                             "description": t["sp." + n + ".desc"]}}
            for n in nums],
    }, ensure_ascii=False, indent=2)

    svc_cards = ""
    for n in nums:
        k = "sp." + n + "."
        items = "\n".join(
            "              <li>" + e(i) + "</li>" for i in t[k + "items"])
        svc_cards += f"""          <article class="line">
            <p class="line-cat">{e(t[k + "cat"])}</p>
            <h3>{e(t[k + "name"])}</h3>
            <p class="line-desc">{e(t[k + "desc"])}</p>
            <ul class="line-list">
{items}
            </ul>
            <a class="line-link" href="{href(lang, lang, CONTACT)}">
              <span>{e(t["sp.learn"])}</span> {ARROW_SM}
            </a>
          </article>

"""

    stages = ""
    for n in ["1", "2", "3", "4", "5"]:
        stages += f"""          <article class="stage">
            <p class="stage-n">0{n}</p>
            <div>
              <h3>{e(t["proc." + n + ".title"])}</h3>
              <p>{e(t["proc." + n + ".desc"])}</p>
            </div>
          </article>

"""

    body = f"""
  <main id="main">

    <section>
      <div class="shell">
        <div class="page-head">
          <h1 class="eyebrow" style="margin-bottom:16px;">{e(t["sp.h1"])}</h1>
          <p class="page-title">{e(t["sp.title"])}</p>
          <p class="sp-sub">{e(t["sp.sub"])}</p>
          <p class="page-sub">{e(t["sp.desc"])}</p>
          <div class="sp-actions">
            <a href="{href(lang, lang, CONTACT)}" class="btn btn-primary">
              <span>{e(t["cta.start"])}</span> {ARROW}
            </a>
            <a href="{href(lang, lang, METHOD)}" class="btn btn-ghost">{e(t["cta.methodology"])}</a>
          </div>
        </div>

        <div class="line-grid">
{svc_cards.rstrip()}
        </div>

{audit_band(lang, t)}
      </div>
    </section>

    <section id="blueprint">
      <div class="shell">
        <div class="sec-head">
          <span class="eyebrow">{e(t["sp.blue.label"])}</span>
          <h2 class="sec-title">{e(t["sp.blue.title"])}</h2>
          <p class="sec-desc">{e(t["sp.blue.desc"])}</p>
        </div>

        <div class="stages">
{stages.rstrip()}
        </div>

        <div class="stages-note">
          <a class="build-link" href="{href(lang, lang, METHOD)}">
            <span>{e(t["sp.blue.cta"])}</span> {ARROW_SM}
          </a>
        </div>
      </div>
    </section>

{final_cta(lang, t, href(lang, lang, METHOD), "cta.methodology")}  </main>

"""
    extra = '\n  <script type="application/ld+json">\n' + ld + "\n  </script>\n"
    return (head(lang, SERVICES, t["sp.meta.title"], t["sp.meta.desc"], extra)
            + nav(lang, SERVICES, t) + body + footer(lang, t))


SVC_ICONS = [
    '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2.6 14.9 9l6.5.6-4.9 4.3 1.5 6.4L12 16.9 6 20.3l1.5-6.4L2.6 9.6 9.1 9z"/></svg>',
    '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18.5h2"/></svg>',
    '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9.2"/><path d="M2.8 12h18.4M12 2.8a14.5 14.5 0 0 1 0 18.4M12 2.8a14.5 14.5 0 0 0 0 18.4"/></svg>',
    '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 17.5 9 11l4 4 7.5-7.5"/><path d="M15 7.5h5.5V13"/></svg>',
]

# the studio's home, marked under the about copy
PIN = ('<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
       'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
       'stroke-linejoin="round" aria-hidden="true">'
       '<path d="M12 21.2s7-5.9 7-11.2a7 7 0 1 0-14 0c0 5.3 7 11.2 7 11.2z"/>'
       '<circle cx="12" cy="10" r="2.6"/></svg>')

# key, the chips under it — technical names, so they stay in English everywhere
SVC_DATA = [
    ("design", ["UI systems", "App icons", "Screenshots", "Accessibility"]),
    ("ios",    ["SwiftUI", "iCloud", "StoreKit", "App Store"]),
    ("web",    ["Product sites", "Web apps", "Auth &amp; billing", "Analytics"]),
    ("growth", ["ASO", "SEO", "Localization", "Analytics"]),
]

# ── home page ───────────────────────────────────────────────────────────


def kicker(text):
    """The home H1: what we make, a middle dot, the audit. The audit keeps its
    words together, and on a phone it takes its own line without the dot."""
    a, b = text.split(" · ")
    return (f'{e(a)}<span class="kick-sep"> · </span>'
            f'<span class="kick-b">{e(b)}</span>')


def home(lang):
    t = T[lang]

    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "ProfessionalService",
        "name": "GreDami",
        "url": url(lang, ""),
        "logo": SITE + "/favicon.png",
        "image": SITE + "/og-image.png",
        "description": t["footer.tagline"],
        "email": EMAIL,
        "address": {"@type": "PostalAddress",
                    "addressRegion": "Île-de-France", "addressCountry": "FR"},
        "knowsAbout": ["iOS Development", "SwiftUI", "Web Development", "SaaS",
                       "Product Design", "App Store Optimization", "Localization"],
        "availableLanguage": LANGS,
    }, ensure_ascii=False, indent=2)

    build_cards = ""
    for i, cat in enumerate(CATS):
        k = BUILD_OF[cat]
        build_cards += f"""          <article class="build">
            <p class="build-n">0{i + 1}</p>
            <h3>{e(t["build." + k + ".name"])}</h3>
            <p>{e(t["build." + k + ".desc"])}</p>
          </article>

"""

    svc_cards = ""
    for i, (k, chips) in enumerate(SVC_DATA):
        chip_html = "".join('<span class="chip">' + c + "</span>" for c in chips)
        svc_cards += f"""          <article class="svc">
            <div class="svc-icon">
              {SVC_ICONS[i]}
            </div>
            <h3>{e(t["svc." + k + ".name"])}</h3>
            <p>{e(t["svc." + k + ".desc"])}</p>
            <div class="svc-chips">{chip_html}</div>
          </article>

"""

    body = f"""
  <main id="main">

    <section id="hero">
      <div class="hero-art" role="img" aria-label="{e(t["hero.art.alt"])}"><div class="hero-frame">{hero_video(lang)}</div></div>
      <div class="shell">
        <div class="hero-inner">
        <div class="hero-headline">
          <h1 class="hero-kicker"><span class="kick-rule" aria-hidden="true"></span><span>{kicker(t["home.h1"])}</span><span class="kick-rule" aria-hidden="true"></span></h1>
          <p class="hero-title">{t["hero.title"]}</p>
        </div>

        <div class="hero-body">
          <p class="hero-sub">{e(t["hero.sub"])}</p>
          <div class="hero-cta">
            <a href="{href(lang, lang, CONTACT)}" class="btn btn-primary">
              <span>{e(t["cta.explore"])}</span> {ARROW}
            </a>
            <a href="{href(lang, lang, METHOD)}" class="btn btn-ghost">{e(t["cta.methodology"])}</a>
          </div>
        </div>
        </div>

        <div class="hero-proof">
          <span>{e(t["hero.proof1"])}</span>
          <span>{e(t["hero.proof2"])}</span>
        </div>
      </div>
    </section>

    <section id="build">
      <div class="shell">
        <div class="sec-head">
          <span class="eyebrow">{e(t["build.label"])}</span>
          <h2 class="sec-title">{e(t["build.title"])}</h2>
          <p class="sec-desc">{e(t["build.desc"])}</p>
        </div>
        <div class="build-grid">
{build_cards.rstrip()}
        </div>

{audit_band(lang, t)}
      </div>
    </section>

    <div class="shell"><div class="rule"></div></div>

    <section id="services">
      <div class="shell">
        <div class="sec-head">
          <span class="eyebrow">{e(t["svc.label"])}</span>
          <h2 class="sec-title">{e(t["svc.title"])}</h2>
          <p class="sec-desc">{e(t["svc.desc"])}</p>
        </div>
        <div class="svc-grid">
{svc_cards.rstrip()}
        </div>
        <div class="stages-note">
          <a class="build-link" href="{href(lang, lang, SERVICES)}">
            <span>{e(t["cta.allServices"])}</span> {ARROW_SM}
          </a>
        </div>
      </div>
    </section>

{final_cta(lang, t, href(lang, lang, METHOD), "cta.methodology")}  </main>

"""
    extra = '\n  <script type="application/ld+json">\n' + ld + "\n  </script>\n"
    return (head(lang, "", t["meta.title"], t["home.meta.desc"], extra)
            + nav(lang, "", t) + body + footer(lang, t))


def cat_ld(lang, key, page, t):
    """Structured data for one shelf: a site is a WebSite, an app or a platform
    is a SoftwareApplication, and each page lists only its own kind."""
    items = []
    if key == "sites":
        for c in SITES_DATA:
            u = resolve(c[2], lang)
            items.append({"@type": "WebSite",
                          "name": t["site." + c[0] + ".name"],
                          "url": u,
                          "description": t["site." + c[0] + ".desc"],
                          **({"inLanguage": "fr"} if fr_only(u) else {})})
    else:
        for c in (APPS_DATA if key == "apps" else SAAS_DATA):
            items.append({"@type": "SoftwareApplication",
                          "name": c[1],
                          "applicationCategory": t["proj." + c[0] + ".cat"],
                          "operatingSystem": ", ".join(
                              chip_text(t, ch) for ch in c[2]),
                          "description": t["work." + c[0] + ".desc"],
                          "url": resolve(c[3][0][1], lang),
                          **({"inLanguage": "fr"} if any(
                              fr_only(resolve(u, lang)) for _, u in c[3]) else {})})
    author = {"@type": "Organization", "name": "GreDami", "url": url(lang, "")}
    listed = [{"@type": "ListItem", "position": n + 1,
               "item": dict(it, author=author)} for n, it in enumerate(items)]
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": t["cat." + key + ".title"],
        "url": url(lang, page),
        "description": t["proj.g." + key + ".desc"],
        "mainEntity": {"@type": "ItemList", "itemListElement": listed},
    }, ensure_ascii=False, indent=2)


def cat_page(lang, key):
    """One kind of work, on a page of its own: the lead with the tally on it,
    the shelf, then the crossing to the other two kinds and the closing call."""
    t = T[lang]
    page = CAT_PAGE[key]
    k = "cat." + key + "."
    n = len(SITES_DATA if key == "sites" else
            APPS_DATA if key == "apps" else SAAS_DATA)
    count = t["proj.g." + key + ".count"].replace("{n}", str(n))

    body = f"""
  <main id="main">

    <section>
      <div class="shell">
        <div class="page-head">
          <div class="group-kind" style="margin-bottom:16px;">
            <h1 class="eyebrow">{e(t[k + "h1"])}</h1>
            <span class="group-count">{e(count)}</span>
          </div>
          <p class="page-title">{e(t[k + "title"])}</p>
          <p class="sp-sub">{e(t[k + "sub"])}</p>
          <p class="page-sub">{e(t["proj.g." + key + ".desc"])}</p>

          <div class="sp-actions">
            <a href="{href(lang, lang, CONTACT)}" class="btn btn-primary">
              <span>{e(t["cta.start"])}</span> {ARROW}
            </a>
            <a href="{href(lang, lang, SERVICES)}" class="btn btn-ghost">{e(t["cta.allServices"])}</a>
          </div>
        </div>

        <div class="groups">
          <div class="group" id="{key}">
            <div class="{CAT_WRAP[key]}">
{cat_cards(lang, t, key)}
            </div>
          </div>
        </div>

{cat_more(lang, t, key)}
      </div>
    </section>

{final_cta(lang, t, href(lang, lang, METHOD), "cta.methodology")}  </main>

"""
    extra = ('\n  <script type="application/ld+json">\n'
             + cat_ld(lang, key, page, t) + "\n  </script>\n")
    return (head(lang, page, t[k + "meta.title"], t[k + "meta.desc"], extra)
            + nav(lang, page, t) + body + footer(lang, t))


def method_page(lang):
    t = T[lang]
    # the run sits on a tinted band that carries the ink-to-warm gradient the
    # cards themselves start and finish, so the five steps read as one arc
    inner = ('        <div class="steps-band">\n'
             '          <div class="steps">\n'
             + steps_html(t).rstrip() + "\n          </div>\n"
             "        </div>")
    return sub_page(lang, METHOD,
                    ("proc.label", "proc.title", "proc.desc",
                     "proc.meta.title", "proc.meta.desc"),
                    inner, SERVICES, "cta.allServices")


# ── website audit ───────────────────────────────────────────────────────
# Sold to people who already have a site, which is everyone the three "what we
# build" cards are not talking to. The band is the door from the home and
# services pages; the page behind it says what is checked, shows one finding
# the way the report sets it, then the prices, who makes the fixes (the
# client's own team as a rule, us on a separate quote when they have no one),
# the questions and the terms of sale.
def order_href(lang):
    """The contact form with the audit already chosen (contact.js reads it)."""
    return href(lang, lang, CONTACT) + "?service=audit"


def audit_band(lang, t):
    return f"""        <aside class="au-band" aria-labelledby="au-band-{lang}">
          <div class="au-band-copy">
            <h2 class="au-band-title" id="au-band-{lang}">{e(t["aub.title"])}</h2>
            <p>{e(t["aub.body"])}<span class="au-band-line">{e(t["aub.body2"])}</span></p>
          </div>
          <div class="au-band-act">
            <a href="{href(lang, lang, AUDIT)}" class="btn btn-primary"><span>{e(t["aub.cta"])}</span> {ARROW}</a>
          </div>
        </aside>"""


def ticks(items, indent):
    return "\n".join(indent + "<li>" + e(i) + "</li>" for i in items)


def audit_page(lang):
    t = T[lang]
    order = order_href(lang)

    ld_service = {
        "@context": "https://schema.org",
        "@type": "Service",
        "name": t["au.label"],
        "serviceType": t["au.label"],
        "url": url(lang, AUDIT),
        "description": t["au.meta.desc"],
        "audience": {"@type": "BusinessAudience"},
        "availableLanguage": LANGS,
        "areaServed": "Worldwide",
        "provider": {"@type": "ProfessionalService", "name": "GreDami",
                     "url": url(lang, ""), "email": EMAIL},
        "offers": [
            {"@type": "Offer", "name": t["au.p." + k + ".name"],
             "price": re.sub(r"\D", "", t["au.p." + k + ".price"]),
             "priceCurrency": "USD" if "$" in t["au.p." + k + ".price"] else "EUR",
             "url": url(lang, AUDIT) + "#prices"}
            for k in ["ess", "full", "opt"]],
    }
    ld_faq = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": f["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                       for f in t["au.faq"]],
    }

    facts = "\n".join('            <li>' + e(f) + "</li>" for f in t["au.facts"])

    checks = ""
    for n in ["1", "2", "3", "4", "5", "6"]:
        k = "au.chk." + n + "."
        checks += f"""          <article class="line">
            <p class="line-cat">{e(t[k + "cat"])}</p>
            <h3>{e(t[k + "name"])}</h3>
            <p class="line-desc">{e(t[k + "desc"])}</p>
            <ul class="line-list">
{ticks(t[k + "items"], "              ")}
            </ul>
          </article>

"""

    steps = ""
    for n in ["1", "2", "3"]:
        steps += f"""          <article class="stage">
            <p class="stage-n">0{n}</p>
            <div>
              <h3>{e(t["au.how." + n + ".title"])}</h3>
              <p>{e(t["au.how." + n + ".desc"])}</p>
            </div>
          </article>

"""

    rows = "\n".join(
        f"""              <div class="finding-row">
                <dt>{e(t["au.ex." + k + ".l"])}</dt>
                <dd>{e(t["au.ex." + k])}</dd>
              </div>""" for k in ["what", "proof", "why", "fix", "who"])

    def plan(k, featured=False):
        p = "au.p." + k + "."
        badge = (f'\n              <span class="plan-badge">{e(t[p + "badge"])}</span>'
                 if featured else "")
        cls = "plan plan-featured" if featured else "plan"
        btn = "btn btn-primary" if featured else "btn btn-ghost"
        return f"""          <article class="{cls}">
            <div class="plan-top">
              <h3 class="plan-name">{e(t[p + "name"])}</h3>{badge}
            </div>
            <p class="plan-for">{e(t[p + "for"])}</p>
            <p class="plan-price">{e(t[p + "price"])}</p>
            <ul class="line-list plan-list">
{ticks(t[p + "items"], "              ")}
            </ul>
            <a href="{order}" class="{btn}"><span>{e(t["au.p.choose"])}</span> {ARROW}</a>
          </article>"""

    # the anonymised sample report, one PDF per language, kept out of search
    # (_headers) so people land on this page, where the prices are
    sample = "/files/audit-sample-" + lang + ".pdf"
    assert (ROOT / sample.lstrip("/")).exists(), sample

    def faq_answer(f):
        link = (f' <a href="{sample}" target="_blank" rel="noopener">{e(f["link"])}</a>'
                if "link" in f else "")
        return e(f["a"]) + link

    faq = "\n".join(
        f"""          <details class="faq-item">
            <summary>{e(f["q"])}</summary>
            <p>{faq_answer(f)}</p>
          </details>""" for f in t["au.faq"])

    # the terms of sale, short and in the open: a quote can point to #conditions
    terms = "\n".join(
        f"""            <div class="au-terms-row">
              <dt>{e(r["h"])}</dt>
              <dd>{e(r["p"])}</dd>
            </div>""" for r in t["au.terms"])

    body = f"""
  <main id="main">

    <section class="au-hero">
      <div class="shell">
        <div class="page-head">
          <span class="eyebrow" style="display:block;margin-bottom:16px;">{e(t["au.label"])}</span>
          <h1 class="page-title">{e(t["au.title"])}</h1>
          <p class="sp-sub">{e(t["au.sub"])}</p>
          <p class="page-sub">{e(t["au.desc"])}</p>
          <div class="sp-actions">
            <a href="{order}" class="btn btn-primary">
              <span>{e(t["au.cta"])}</span> {ARROW}
            </a>
            <a href="#prices" class="btn btn-ghost">{e(t["au.cta2"])}</a>
          </div>
          <ul class="au-facts">
{facts}
          </ul>
        </div>

        <div class="sec-head" id="checks">
          <span class="eyebrow">{e(t["au.chk.label"])}</span>
          <h2 class="sec-title">{e(t["au.chk.title"])}</h2>
          <p class="sec-desc">{e(t["au.chk.desc"])}</p>
        </div>
        <div class="line-grid">
{checks.rstrip()}
        </div>
      </div>
    </section>

    <section id="blueprint">
      <div class="shell">
        <div class="au-how">
          <div>
            <div class="sec-head">
              <span class="eyebrow">{e(t["au.how.label"])}</span>
              <h2 class="sec-title">{e(t["au.how.title"])}</h2>
              <p class="sec-desc">{e(t["au.how.desc"])}</p>
            </div>
            <div class="stages">
{steps.rstrip()}
            </div>
          </div>

          <figure class="finding">
            <figcaption class="finding-cap">{e(t["au.ex.label"])}</figcaption>
            <div class="finding-card">
              <div class="finding-head">
                <span class="finding-sev">{e(t["au.ex.sev"])}</span>
                <span class="finding-area">{e(t["au.ex.area"])}</span>
              </div>
              <p class="finding-title">{e(t["au.ex.title"])}</p>
              <dl class="finding-rows">
{rows}
              </dl>
            </div>
            <a class="finding-sample" href="{sample}" target="_blank" rel="noopener">{e(t["au.ex.sample"])} {ARROW}<span>{e(t["au.ex.sample.note"])}</span></a>
          </figure>
        </div>
      </div>
    </section>

    <section id="prices">
      <div class="shell">
        <div class="sec-head au-center">
          <span class="eyebrow">{e(t["au.price.label"])}</span>
          <h2 class="sec-title">{e(t["au.price.title"])}</h2>
          <p class="sec-desc">{"<br>".join(e(x) for x in t["au.price.desc"].split(chr(10)))}</p>
        </div>
        <div class="plans">
{plan("ess")}
{plan("full", featured=True)}
        </div>
        <div class="plan-opt">
          <p class="plan-opt-name">{e(t["au.p.opt.name"])} <b>{e(t["au.p.opt.price"])}</b></p>
          <p class="plan-opt-desc">{e(t["au.p.opt.desc"])}</p>
        </div>
        <div class="plan-opt">
          <p class="plan-opt-name">{e(t["au.p.fix.name"])} <b>{e(t["au.p.fix.price"])}</b></p>
          <p class="plan-opt-desc">{e(t["au.p.fix.desc"])}</p>
        </div>
        <p class="plan-vat">{e(t["au.price.vat"])}</p>

        <div class="au-rule">
          <div>
            <span class="eyebrow" style="display:block;margin-bottom:14px;">{e(t["au.rule.label"])}</span>
            <h2 class="sec-title">{e(t["au.rule.title"])}</h2>
            <p class="au-rule-body">{e(t["au.rule.body"])}</p>
          </div>
          <ul class="line-list au-rule-list">
{ticks(t["au.rule.items"], "            ")}
          </ul>
        </div>

        <div class="faq">
          <h2 class="sec-title">{e(t["au.faq.title"])}</h2>
          <div class="faq-list">
{faq}
          </div>
        </div>

        <div class="au-terms" id="conditions">
          <h2 class="sec-title">{e(t["au.terms.title"])}</h2>
          <dl class="au-terms-list">
{terms}
          </dl>
        </div>
      </div>
    </section>

    <section id="contact">
      <div class="shell">
        <div class="final-cta">
          <h2 class="final-title">{e(t["au.final.title"])}</h2>
          <p class="final-sub">{e(t["au.final.sub"])}</p>
          <p class="final-body">{e(t["au.final.body"])}</p>
          <div class="final-actions">
            <a href="{order}" class="btn btn-primary">
              <span>{e(t["au.cta"])}</span> {ARROW}
            </a>
            <a href="#prices" class="btn btn-ghost">{e(t["au.cta2"])}</a>
          </div>
          <p class="final-note">{e(t["contact.note"])}</p>
        </div>
      </div>
    </section>

  </main>

"""
    extra = ''.join('\n  <script type="application/ld+json">\n'
                    + json.dumps(d, ensure_ascii=False, indent=2) + "\n  </script>\n"
                    for d in (ld_service, ld_faq))
    return (head(lang, AUDIT, t["au.meta.title"], t["au.meta.desc"], extra)
            + nav(lang, AUDIT, t) + body + footer(lang, t))


# ── about page ──────────────────────────────────────────────────────────
# The three habits are the three words that used to sit under the about copy
# as bare tags; on a page of their own each one gets the sentence that says
# what it costs us to keep.
ABOUT_ICONS = [
    # minimal — a box with one line taken out of it
    '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="4.5"/><path d="M8.5 12h7"/></svg>',
    # practical — a tool
    '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.6 6.3a1 1 0 0 0 0 1.4l1.7 1.7a1 1 0 0 0 1.4 0l3.8-3.8a6 6 0 0 1-7.9 7.9l-6.9 6.9a2.1 2.1 0 0 1-3-3l6.9-6.9a6 6 0 0 1 7.9-7.9l-3.8 3.8z"/></svg>',
    # focused — a mark with one thing in the middle of it
    '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="8.8"/><circle cx="12" cy="12" r="4.4"/><circle cx="12" cy="12" r="0.9"/></svg>',
]


def about_page(lang):
    """Who the studio is, on a page of its own: the studio copy that used to
    close the home page, the city it works from, then the three habits behind
    the work and the usual closing call."""
    t = T[lang]

    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "AboutPage",
        "name": t["about.meta.title"],
        "url": url(lang, ABOUT),
        "description": t["about.meta.desc"],
        "mainEntity": {
            "@type": "ProfessionalService",
            "name": "GreDami",
            "url": url(lang, ""),
            "logo": SITE + "/favicon.png",
            "description": t["about.desc"],
            "email": EMAIL,
            "address": {"@type": "PostalAddress",
                        "addressRegion": "Île-de-France", "addressCountry": "FR"},
            "availableLanguage": LANGS,
        },
    }, ensure_ascii=False, indent=2)

    cards = ""
    for i in ["1", "2", "3"]:
        cards += f"""          <article class="next-card">
            <span class="next-n">{ABOUT_ICONS[int(i) - 1]}</span>
            <p class="next-t">{e(t["about.tag" + i])}</p>
            <p class="next-d">{e(t["about.tag" + i + ".desc"])}</p>
          </article>

"""

    body = f"""
  <main id="main">

    <section>
      <div class="shell">
        <div class="page-head">
          <span class="eyebrow" style="display:block;margin-bottom:16px;">{e(t["about.label"])}</span>
          <h1 class="page-title">{t["about.title"]}</h1>
          <p class="page-sub">{e(t["about.desc"])}</p>
          <p class="about-loc">{PIN} <span>{e(t["about.location"])}</span></p>
        </div>

        <div class="next">
          <div class="next-head">
            <span class="eyebrow" style="display:block;margin-bottom:14px;">{e(t["about.values.label"])}</span>
            <h2 class="sec-title">{e(t["about.values.title"])}</h2>
          </div>
          <div class="next-grid">
{cards.rstrip()}
          </div>
        </div>
      </div>
    </section>

{final_cta(lang, t, href(lang, lang, METHOD), "cta.methodology")}  </main>

"""
    extra = '\n  <script type="application/ld+json">\n' + ld + "\n  </script>\n"
    return (head(lang, ABOUT, t["about.meta.title"], t["about.meta.desc"], extra)
            + nav(lang, ABOUT, t) + body + footer(lang, t))


# ── legal pages ─────────────────────────────────────────────────────────
def legal_page(lang, kind):
    """The privacy notice and the legal notice: the same page twice, differing
    only in which run of copy it sets. Neither carries the closing call to
    action — someone reading the retention period is not being sold to."""
    t = T[lang]
    page = PRIVACY if kind == "priv" else LEGAL
    k = kind + "."

    body = f"""
  <main id="main">
    <section>
      <div class="shell" style="padding-bottom:clamp(64px,9vw,110px);">
        <div class="page-head">
          <span class="eyebrow" style="display:block;margin-bottom:16px;">{e(t[k + "label"])}</span>
          <h1 class="page-title">{e(t[k + "title"])}</h1>
          <p class="page-sub">{e(t[k + "sub"])}</p>
        </div>

        <div class="prose">
{prose(lang, t[k + "sections"])}
          <p class="prose-updated">{e(t[k + "updated"])}</p>
        </div>
      </div>
    </section>
  </main>

"""
    # The legal notice is noindex, and not in the sitemap: it carries the
    # publisher's postal address and telephone number, which the law wants one
    # click from every page — the footer — not in the results of a search for
    # the name.
    return (head(lang, page, t[k + "meta.title"], t[k + "meta.desc"], noindex=(kind == "legal"))
            + nav(lang, page, t) + body + footer(lang, t))


def not_found():
    """GitHub Pages hands this back for any address it cannot match, at any
    depth and in any language. It is built in English with every link written
    from the site root, because the address it is answering is unknown — and it
    is marked noindex, since it is not a page anyone should arrive at twice.

    What the page cannot know at build time it works out in the browser: the
    address that failed is read out of the bar, the part of it this site has no
    page for is marked, and the nearest real page — in the language the address
    was already in — is offered. The index that comparison runs against is
    written into the page, because forty names is a smaller thing to send than
    any request that would go and look them up."""
    global ABS
    ABS = True
    lang = "en"
    t = T[lang]

    # The names a page is looked for under but is not filed as, so a link typed
    # from memory lands on the right suggestion. Latin and language-neutral:
    # the four sites share one set of file names, and it is a file name any
    # address is a guess at.
    aliases = {
        "index.html": ["home", "index", "main", "accueil", "inicio", "glavnaya"],
        SERVICES: ["service", "pricing", "prices", "offer", "whatwedo",
                   "servicios", "precios", "tarifs", "prestations", "uslugi"],
        CAT_PAGE["sites"]: ["work", "portfolio", "projects", "sites", "websites",
                            "casestudies", "showcase", "proyectos", "realisations"],
        CAT_PAGE["apps"]: ["apps", "application", "applications", "macos",
                           "mobile", "appstore", "aplicaciones", "prilozheniya"],
        CAT_PAGE["saas"]: ["platform", "platforms", "webapp", "plataforma",
                           "plateforme"],
        METHOD: ["process", "method", "methode", "howwework", "approach",
                 "metodologia", "protsess"],
        AUDIT: ["audit", "audits", "siteaudit", "websiteaudit", "review",
                "check", "seoaudit", "securityaudit", "auditoria", "auditweb"],
        ABOUT: ["about", "team", "studio", "whoweare", "company", "aboutus",
                "apropos", "sobrenosotros", "equipo", "equipe", "onas", "kompaniya"],
        CONTACT: ["contact", "contacts", "kontakt", "kontakty", "contacto",
                  "contactez", "getintouch", "hire", "quote", "brief", "enquiry",
                  "devis", "presupuesto"],
        PRIVACY: ["privacy", "privacypolicy", "cookies", "gdpr", "rgpd",
                  "confidentialite", "privacidad", "konfidentsialnost"],
        LEGAL: ["legal", "terms", "legalnotice", "imprint", "impressum",
                "mentionslegales", "avisolegal", "tos", "conditions"],
    }

    # Every page in every language, as the site addresses them, for the guess
    # the script makes. The label is in that page's own language: an address
    # under /ru/ is answered with a Russian page under its Russian name.
    index = []
    for l in LANGS:
        tl = T[l]
        for page, key in [("index.html", "nav.home"), (SERVICES, "nav.services"),
                          (CAT_PAGE["sites"], "cat.sites.label"),
                          (CAT_PAGE["apps"], "cat.apps.label"),
                          (CAT_PAGE["saas"], "cat.saas.label"),
                          (METHOD, "nav.process"), (AUDIT, "au.label"),
                          (ABOUT, "nav.about"),
                          (CONTACT, "cta.start"), (PRIVACY, "footer.privacy"),
                          (LEGAL, "footer.legal")]:
            index.append({"p": href(lang, l, page), "l": tl[key], "g": l,
                          "k": aliases[page]})

    nf_js = (NF_JS
             .replace("__PAGES__", json.dumps(index, ensure_ascii=False))
             .replace("__LANGS__", json.dumps(LANGS)))

    cards = [(href(lang, lang, "index.html"), t["nf.home"], t["nf.home.d"]),
             (href(lang, lang, SERVICES), t["nf.services"], t["nf.services.d"]),
             (href(lang, lang, CAT_PAGE["sites"]), t["nf.work"], t["nf.work.d"]),
             (href(lang, lang, CONTACT), t["nf.contact"], t["nf.contact.d"])]
    rows = "\n".join(
        '          <a class="line nf-card" href="' + h + '">\n'
        '            <h2>' + e(name) + '</h2>\n'
        '            <p>' + e(desc) + '</p>\n'
        '            <span class="nf-card-go">' + e(h) + " " + ARROW_SM + "</span>\n"
        '          </a>' for h, name, desc in cards)

    body = f"""
  <main id="main">
    <section>
      <div class="shell">
        <div class="nf">
          <span class="eyebrow">{e(t["nf.eyebrow"])}</span>

          <p class="nf-code" aria-hidden="true">
            <span>4</span>
            {HALO_SVG}
            <span>4</span>
          </p>

          <div class="page-head" style="margin-bottom:0;">
            <h1 class="page-title">{e(t["nf.title"])}</h1>
            <p class="page-sub">{e(t["nf.sub"])}</p>
          </div>

          <div class="nf-addr" id="nf-addr" hidden>
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <div class="nf-addr-in">
              <p class="nf-addr-lbl">{e(t["nf.asked"])}</p>
              <p class="nf-url" id="nf-url"></p>
              <p class="nf-guess" id="nf-guess" hidden>
                <span>{e(t["nf.guess"])}</span>
                <a id="nf-guess-link" href="{href(lang, lang, "index.html")}"><span id="nf-guess-label"></span> {ARROW_SM}</a>
              </p>
            </div>
          </div>

          <p class="nf-pick">{e(t["nf.pick"])}</p>
          <div class="line-grid nf-grid">
{rows}
          </div>
        </div>
      </div>
    </section>
  </main>

"""
    # Not "" — that is the home page, and the menu would offer in-page jumps
    # to sections this page does not have. Any other name sends them home.
    out = (head(lang, "", t["nf.meta.title"], t["nf.meta.desc"],
                noindex=True, canonical=False)
           + nav(lang, "404.html", t, lang_page="index.html")
           + body
           + footer(lang, t, extra_js='\n  <script>\n' + nf_js + '\n  </script>'))
    ABS = False
    return out


# ── contact page ────────────────────────────────────────────────────────
def contact(lang):
    t = T[lang]
    home_url = href(lang, lang, "index.html")

    # The label is translated; the value is not. Sending the label meant the
    # same service arrived under four different names depending on which
    # version of the site the enquiry came from, and could not be grouped.
    options = "\n".join(
        '            <option value="' + k + '">' + e(t["c.o." + k]) + "</option>"
        for k in ["audit", "web", "app", "saas", "design", "growth", "unsure"])

    mic_langs = "\n".join(
        '              <button type="button" class="mic-lang-btn" data-lang="' + l + '">'
        + e(T[l]["lang.code"]) + "</button>" for l in LANGS)

    # the three steps read as the answer to "and then what?", so they sit in a
    # band of their own under the form rather than in the aside beside it
    next_cards = ""
    for n in ["1", "2", "3"]:
        next_cards += f"""          <article class="next-card">
            <span class="next-n">{n}</span>
            <p class="next-t">{e(t["c.tl." + n + "t"])}</p>
            <p class="next-d">{e(t["c.tl." + n + "d"])}</p>
          </article>

"""

    body = f"""
  <main id="main">
    <div class="shell" style="padding-top:clamp(40px,6vw,72px);padding-bottom:clamp(64px,9vw,110px);">

      <div id="formView">
        <div class="page-head">
          <span class="eyebrow" style="display:block;margin-bottom:16px;">{e(t["c.eyebrow"])}</span>
          <h1 class="page-title">{e(t["c.title"])}</h1>
          <p class="page-sub">{e(t["c.sub"])}</p>
        </div>

        <div class="contact-layout">
          <div class="form-card">
            <form id="inquiryForm"
                  data-endpoint="{FORM_ENDPOINT}"
                  data-page-lang="{lang}"
                  data-sending="{e(t["c.sending"])}"
                  data-send="{e(t["c.submit"])}"
                  data-listening="{e(t["c.listening"])}"
                  data-mic-denied="{e(t["c.micDenied"])}"
                  data-mic-error="{e(t["c.micError"])}"
                  data-lang-en="{e(T["en"]["lang.name"])}"
                  data-lang-ru="{e(T["ru"]["lang.name"])}"
                  data-lang-fr="{e(T["fr"]["lang.name"])}"
                  data-lang-es="{e(T["es"]["lang.name"])}">

              <!-- Not display:none — some bots skip what is not rendered, and
                   fill everything else. Off-screen with the tab order and the
                   autofill both told to leave it alone. -->
              <div class="hp" aria-hidden="true">
                <label for="website">Website</label>
                <input type="text" id="website" name="website" tabindex="-1" autocomplete="off">
              </div>

              <div class="row-2">
                <div>
                  <label class="field-label" for="name">{e(t["c.f.name"])} <span class="req">{e(t["c.f.required"])}</span></label>
                  <input type="text" id="name" name="name" placeholder="{e(t["c.f.namePh"])}" autocomplete="name" required>
                </div>
                <div>
                  <label class="field-label" for="email">{e(t["c.f.email"])} <span class="req">{e(t["c.f.required"])}</span></label>
                  <input type="email" id="email" name="email" placeholder="{e(t["c.f.emailPh"])}" autocomplete="email" required>
                </div>
              </div>

              <div class="row-2">
                <div>
                  <label class="field-label" for="company">{e(t["c.f.company"])}</label>
                  <input type="text" id="company" name="company" placeholder="{e(t["c.f.companyPh"])}" autocomplete="organization">
                </div>
                <div>
                  <label class="field-label" for="phone">{e(t["c.f.phone"])}</label>
                  <input type="tel" id="phone" name="phone" placeholder="{e(t["c.f.phonePh"])}" autocomplete="tel">
                </div>
              </div>

              <div>
                <label class="field-label" for="service">{e(t["c.f.service"])} <span class="req">{e(t["c.f.required"])}</span></label>
                <select id="service" name="service" required>
                  <option value="" disabled selected>{e(t["c.f.servicePh"])}</option>
{options}
                </select>
              </div>

              <div>
                <label class="field-label" for="details">{e(t["c.f.details"])} <span class="req">{e(t["c.f.required"])}</span></label>
                <div class="textarea-wrap">
                  <textarea id="details" name="details" placeholder="{e(t["c.f.detailsPh"])}" required></textarea>
                  <button type="button" class="mic-btn" id="micBtn" title="{e(t["c.mic"])}" aria-label="{e(t["c.mic"])}">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
                  </button>
                </div>
                <p class="mic-note" id="micNote"></p>
                <div class="mic-lang-row" id="micLangRow">
                  <span class="mic-lang-label">{e(t["c.micLang"])}</span>
{mic_langs}
                </div>
              </div>

              <p class="error-msg" id="errorMsg" role="alert">{e(t["c.error"])} <a href="mailto:{EMAIL}">{EMAIL}</a></p>

              <div class="cf-turnstile" data-sitekey="{TURNSTILE_KEY}" data-language="{lang}"></div>

              <div>
                <button type="submit" class="submit-btn" id="submitBtn">
                  <span id="submitBtnText">{e(t["c.submit"])}</span> {ARROW}
                </button>
                <p class="privacy-note">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4.5" y="10.5" width="15" height="10" rx="2.2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/></svg>
                  {e(t["c.privacy"])}
                </p>
              </div>
            </form>
          </div>

          <aside class="contact-aside">
            <div class="aside-card">
              <p class="aside-title">{e(t["c.aside.title"])}</p>
              <div class="aside-item">
                <p class="aside-lbl">{e(t["c.aside.emailLbl"])}</p>
                <p class="aside-note">{e(t["c.aside.emailNote"])}</p>
                <a class="aside-link" href="mailto:{EMAIL}">{EMAIL}</a>
              </div>
            </div>
          </aside>
        </div>

        <div class="next">
          <div class="next-head">
            <h2 class="sec-title">{e(t["c.tl.title"])}</h2>
          </div>
          <div class="next-grid">
{next_cards.rstrip()}
          </div>
        </div>
      </div>

      <div class="success-box" id="successBox" role="status" tabindex="-1">
        <div class="success-icon">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>
        </div>
        <span class="eyebrow" style="display:block;margin-bottom:16px;">{e(t["c.sentEyebrow"])}</span>
        <h2 class="page-title">{e(t["c.sentTitle"])}</h2>
        <p class="page-sub" style="margin-bottom:28px;">{e(t["c.sentDesc"])}</p>
        <a href="{home_url}" class="btn btn-ghost">{e(t["c.backHome"])}</a>
      </div>

    </div>
  </main>

  <script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>
  <script>\n{CONTACT_JS}\n  </script>

"""
    return (head(lang, CONTACT, t["c.meta.title"], t["c.meta.desc"])
            + nav(lang, CONTACT, t) + body + footer(lang, t))


# ── write ───────────────────────────────────────────────────────────────
PRIORITY = {"": "1.0", CONTACT: "0.9", PRIVACY: "0.3"}


# Response headers, read by Cloudflare Workers static assets from _headers at
# the site root (the file itself is not served). The Content-Security-Policy
# lets a page run only this site's files and its own inline scripts, each
# allowed by the hash of its exact text. Those scripts carry per-page and
# per-language strings, so the hashes are taken from the pages just written;
# a hand-kept list would go stale the first time a sentence in site.json moved.
# Each outside source, and who needs it:
#   *.googletagmanager.com, *.google-analytics.com, *.analytics.google.com
#                                Google Analytics, loaded once consent is given
#                                (site.js): its script, beacons and pixel
#   challenges.cloudflare.com    Turnstile on the contact page: script and frame
#   gredami-lead.gredami...      the contact form's endpoint (FORM_ENDPOINT)
#   'unsafe-inline' styles       the pages carry style="" attributes
#   data:                        images drawn from data: URIs
# The stylesheet's name is a hash of its contents, so it is cached for a year.
GA_HOSTS = ("https://*.googletagmanager.com https://*.google-analytics.com "
            "https://*.analytics.google.com")
TURNSTILE = "https://challenges.cloudflare.com"


def inline_script_hashes():
    """sha256 of every inline script in the built pages, JSON-LD aside (it is
    data, never run, and CSP does not ask for it)."""
    found = set()
    for page in ROOT.rglob("*.html"):
        if page.relative_to(ROOT).parts[0] in ("_build", ".git", "node_modules"):
            continue
        for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>",
                                      page.read_text(encoding="utf-8"), re.S):
            if "src=" in attrs or "application/ld+json" in attrs:
                continue
            digest = hashlib.sha256(body.encode("utf-8")).digest()
            found.add("'sha256-%s'" % base64.b64encode(digest).decode("ascii"))
    return sorted(found)


def headers_file():
    csp = "; ".join([
        "default-src 'self'",
        "script-src 'self' %s %s %s" % (" ".join(inline_script_hashes()),
                                        "https://*.googletagmanager.com", TURNSTILE),
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: " + GA_HOSTS,
        "font-src 'self'",
        # the hero film is played from a blob: see site.js
        "media-src 'self' blob:",
        "connect-src 'self' %s %s" % (FORM_ENDPOINT.rstrip("/"), GA_HOSTS),
        "frame-src " + TURNSTILE,
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'self'",
        "frame-ancestors 'none'",
        "upgrade-insecure-requests",
    ])
    # Cloudflare ignores a header line past 2000 characters.
    assert len(csp) < 1900, "Content-Security-Policy too long for _headers (%d)" % len(csp)
    return ("# Written by _build/build.py; edit headers_file() there, not this file.\n"
            "/*\n"
            "  Content-Security-Policy: %s\n"
            "  X-Frame-Options: DENY\n"
            "  Referrer-Policy: strict-origin-when-cross-origin\n"
            "  Permissions-Policy: camera=(), microphone=(self), geolocation=(), payment=()\n"
            "\n"
            "/assets/*\n"
            "  Cache-Control: public, max-age=31536000, immutable\n"
            "\n"
            "/files/*\n"
            "  X-Robots-Tag: noindex\n" % csp)



# ── llms.txt ────────────────────────────────────────────────────────────
# A plain summary for AI assistants (llmstxt.org): who the studio is, what it
# does, and where each page is, built from the same copy as the pages so the
# two cannot drift apart. In English, with the other three languages listed
# at the end, as gobag.gredami.com and cabistock.com do.
LLMS_PAGES = [("", "meta.title", "home.meta.desc"),
              (SERVICES, "sp.meta.title", "sp.meta.desc"),
              (AUDIT, "au.meta.title", "au.meta.desc"),
              (CAT_PAGE["sites"], "cat.sites.meta.title", "cat.sites.meta.desc"),
              (CAT_PAGE["apps"], "cat.apps.meta.title", "cat.apps.meta.desc"),
              (CAT_PAGE["saas"], "cat.saas.meta.title", "cat.saas.meta.desc"),
              (METHOD, "proc.meta.title", "proc.meta.desc"),
              (ABOUT, "about.meta.title", "about.meta.desc"),
              (CONTACT, "c.meta.title", "c.meta.desc")]
LLMS_PRODUCTS = [
    ("GoBag+", "proj.gobag.cat", GOBAG_SITE, "https://apps.apple.com/app/id6760232332"),
    ("CabiStock", "proj.cabistock.cat", CABI_SITE, CABI_APP_STORE),
    ("FinWall", "proj.finwall.cat", "https://finwall.gredami.com/",
     "https://apps.apple.com/app/id6767314346"),
    ("LokalShot", "proj.lokalshot.cat", "https://lokalshot.com/", None),
]


def llms_txt():
    t = T["en"]
    plain = lambda s: re.sub(r"<[^>]+>", "", s).strip()
    out = ["# GreDami", "",
           "> " + t["home.meta.desc"] + ".", "",
           "GreDami is the trading name of Grégory Dementev, entrepreneur individuel "
           "(a French sole proprietorship), based in the Paris region, France. "
           "The site is in English, French, Russian and Spanish. Contact: " + EMAIL
           + " or the form at " + url("en", CONTACT) + ".", "",
           "## Pages", ""]
    for page, title, desc in LLMS_PAGES:
        out.append("- [%s](%s): %s" % (plain(t[title]).split(" — ")[0].split(" | ")[0],
                                       url("en", page), plain(t[desc])))
    out += ["", "## Services", ""]
    for n in "123456":
        out.append("- **%s.** %s." % (t["sp.%s.name" % n], t["sp.%s.desc" % n]))
    out += ["- **%s.** %s. %s %s, %s %s, %s %s." % (
        t["au.label"], plain(t["au.meta.desc"]).split(". From")[0],
        t["au.p.ess.name"], t["au.p.ess.price"], t["au.p.full.name"], t["au.p.full.price"],
        t["au.p.opt.name"], t["au.p.opt.price"])]
    out += ["", "## Products built and run by GreDami", ""]
    for name, cat, site, store in LLMS_PRODUCTS:
        line = "- [%s](%s): %s." % (name, site, t[cat])
        if store:
            line += " App Store: " + store
        out.append(line)
    out += ["", "## Other languages", ""]
    for lang in LANGS[1:]:
        out.append("- [%s](%s)" % (T[lang]["lang.name"], url(lang, "")))
    return "\n".join(out) + "\n"


def main():
    written = []

    if not STANDALONE:
        # One stylesheet, named by its own contents. Earlier builds left their
        # own name behind; they are cleared so the directory holds exactly the
        # file the pages ask for.
        assets = ROOT / "assets"
        assets.mkdir(exist_ok=True)
        for stale in assets.glob("site.*.css"):
            if stale.name != pathlib.Path(CSS_HREF).name:
                stale.unlink()
        (ROOT / CSS_HREF).write_text(CSS, encoding="utf-8")
        written.append(CSS_HREF)

    for lang in LANGS:
        d = ROOT if lang == "en" else ROOT / lang
        d.mkdir(parents=True, exist_ok=True)
        pages = [("index.html", home(lang)), (SERVICES, services_page(lang))]
        pages += [(CAT_PAGE[k], cat_page(lang, k)) for k in CATS]
        pages += [(METHOD, method_page(lang)), (AUDIT, audit_page(lang)),
                  (ABOUT, about_page(lang)),
                  (CONTACT, contact(lang)),
                  (PRIVACY, legal_page(lang, "priv")),
                  (LEGAL, legal_page(lang, "legal"))]
        for name, page in pages:
            (d / name).write_text(page, encoding="utf-8")
            written.append(str((d / name).relative_to(ROOT)))

    (ROOT / "404.html").write_text(not_found(), encoding="utf-8")
    written.append("404.html")

    # Every page but the legal notice, which is noindex (see legal_page).
    rows = []
    for page in (["", SERVICES] + [CAT_PAGE[k] for k in CATS]
                 + [METHOD, AUDIT, ABOUT, CONTACT, PRIVACY]):
        for lang in LANGS:
            # x-default names the version to serve a visitor whose language the
            # site does not speak. The pages have carried it since they were
            # first built; the sitemap said only four alternates and no default.
            alts = "".join(
                '\n    <xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (l, url(l, page))
                for l in LANGS)
            alts += ('\n    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>'
                     % url("en", page))
            rows.append(
                "  <url>\n    <loc>%s</loc>%s\n    <lastmod>%s</lastmod>\n"
                "    <changefreq>monthly</changefreq>\n    <priority>%s</priority>\n  </url>"
                % (url(lang, page), alts, TODAY, PRIORITY.get(page, "0.8")))

    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(rows) + "\n</urlset>\n", encoding="utf-8")
    written.append("sitemap.xml")

    (ROOT / "llms.txt").write_text(llms_txt(), encoding="utf-8")
    written.append("llms.txt")

    (ROOT / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")
    written.append("favicon.svg")

    (ROOT / "site.webmanifest").write_text(json.dumps({
        "name": "GreDami",
        "short_name": "GreDami",
        "description": T["en"]["footer.tagline"],
        "start_url": "/",
        "scope": "/",
        "display": "browser",
        "background_color": "#FAFAFB",
        "theme_color": "#FAFAFB",
        "icons": [
            {"src": "/" + ver("favicon.png"), "type": "image/png",
             "sizes": "192x192", "purpose": "any"},
            {"src": "/" + ver("apple-touch-icon.png"), "type": "image/png",
             "sizes": "180x180", "purpose": "any"},
            {"src": "/" + ver("icon-maskable.webp"), "type": "image/webp",
             "sizes": "512x512", "purpose": "maskable"},
        ],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    written.append("site.webmanifest")

    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE, encoding="utf-8")
    written.append("robots.txt")

    # Last, so the hashes are those of the pages written above. A standalone
    # build is opened from disk, where no headers apply.
    if not STANDALONE:
        (ROOT / "_headers").write_text(headers_file(), encoding="utf-8")
        written.append("_headers")

    for f in written:
        print("  wrote", f)
    print("\n%d files, %d languages%s"
          % (len(written), len(LANGS), "  (standalone)" if STANDALONE else ""))


if __name__ == "__main__":
    main()
