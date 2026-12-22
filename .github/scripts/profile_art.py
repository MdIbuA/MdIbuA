"""Render the profile README artwork: a hero, project cards and a year sheet.

They are drawn from public GitHub data in one of the colour themes below, each
written in light and dark versions, which the README swaps with <picture> to
follow the viewer's GitHub theme. Animation is
pure CSS inside the SVG, and the finished frame is the resting state, so
reduced-motion viewers and any renderer without animation see the full picture.

The site's own fonts are subset to the glyphs each SVG uses and embedded, so
the artwork renders in Fraunces/Geist without loading anything (GitHub serves
README images through a proxy that blocks external requests). Without
fontTools the SVGs fall back to system fonts.

Usage:
  GITHUB_TOKEN=... python profile_art.py <login> <out_dir>
  python profile_art.py <login> <out_dir> --sample     # preview without a token
"""

import base64
import datetime as dt
import functools
import io
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

# Profile copy, kept in step with the portfolio hero (index.html).
NAME = "Mohamed Ibrahim Abdullah"
ROLE = "Software & AI engineer"
TAGLINE = "I build AI systems that hold up when things go wrong."
STATUS = "OPEN TO INTERNSHIPS 2026–27 · FULL-TIME JUNE 2027"

# Featured work. The README links each card to its repository, so keep the two
# in step. `headline` is the one thing to remember: (big text, what it means).
PROJECTS = [
    {"slug": "tripwire", "repo": "strands-tripwire", "title": "Tripwire", "kind": "AI SAFETY",
     "headline": ("50% → 0%", "attack success, every benign task still completed"),
     "text": "Prompt-injection guardrail for AI agents.",
     "tags": ["STRANDS", "AMAZON BEDROCK"]},
    {"slug": "stereo", "repo": "stereo-road-anomaly", "title": "Stereo Road Anomaly", "kind": "COMPUTER VISION",
     "headline": ("2 views → 3D", "metric pothole detection from a stereo pair"),
     "text": "Disparity, point cloud and a from-scratch RANSAC road plane.",
     "tags": ["OPENCV", "SGBM", "RANSAC"]},
    {"slug": "kisan", "repo": "murf-livekit-starter", "title": "Kisan Mitra", "kind": "VOICE AI",
     "headline": ("Tamil + English", "real-time voice assistant for farmers"),
     "text": "Live mandi prices, weather and a crop-doctor agent.",
     "tags": ["LIVEKIT", "DEEPGRAM", "MURF", "GEMINI"]},
    {"slug": "cryptopulse", "repo": "CryptoPulse", "title": "CryptoPulse", "kind": "FULL STACK + ML",
     "headline": ("LSTM + GBM", "crypto price forecasting, end to end"),
     "text": "Full-stack platform from my Infosys Springboard internship.",
     "tags": ["LSTM", "GRADIENT BOOSTING"]},
]

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "fonts")

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100,
                 orderBy: {field: STARGAZERS, direction: DESC}) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

# Colour themes, each with a light and a dark version. `accent` is for small text
# and has to stay readable on `bg`; `grad` paints the large type; `glow` is the
# light drifting behind the card; `heat` is the calendar's five levels; `ramp`
# colours the languages. Set THEME to switch, or PROFILE_THEME to preview one.
THEME = "ember"
PALETTES = {
    # Sunset heat, grown from the portfolio's vermilion.
    "ember": {
        "light": {
            "bg": "#fff7f0", "surface": "#ffffff", "good": "#086b41", "ink": "#1f0f14", "muted": "#5e454c",
            "faint": "#7a5f66", "line": "#1f0f141a", "line_strong": "#1f0f1440", "accent": "#b52a14",
            "grad": ["#f0440e", "#e0186c", "#8b2be2"], "glow": ["#ffb37a", "#ff9cc4", "#d9b8ff"],
            "heat": ["#1f0f1412", "#ffc48a", "#ff8a3d", "#f0386b", "#a3199b"],
            "ramp": ["#f0440e", "#e0186c", "#8b2be2", "#f5a300", "#0b9a8d", "#c9b3b8"],
        },
        "dark": {
            "bg": "#0e070d", "surface": "#1d0f1a", "good": "#5ff0a8", "ink": "#fff3ec", "muted": "#d3bcc4",
            "faint": "#ab929c", "line": "#fff3ec1a", "line_strong": "#fff3ec40", "accent": "#ff8a4c",
            "grad": ["#ffb443", "#ff4f5e", "#d94bff"], "glow": ["#ff5a1f", "#e3126f", "#6a1bd1"],
            "heat": ["#fff3ec14", "#7a2436", "#d13a45", "#ff7a3c", "#ffd15c"],
            "ramp": ["#ff7a3c", "#ff3d81", "#b45cff", "#ffd15c", "#3fe0c5", "#7d6a75"],
        },
    },
    # Northern lights: green into blue.
    "aurora": {
        "light": {
            "bg": "#f1fbf9", "surface": "#ffffff", "good": "#08775a", "ink": "#06202a", "muted": "#3c5661",
            "faint": "#56707b", "line": "#06202a1a", "line_strong": "#06202a40", "accent": "#0a6f86",
            "grad": ["#00a37a", "#0088c7", "#4a49e0"], "glow": ["#8ff0cf", "#93d9ff", "#c3c2ff"],
            "heat": ["#06202a12", "#a3ead2", "#35c9a5", "#0a94c4", "#3b3fd1"],
            "ramp": ["#00a37a", "#0088c7", "#4a49e0", "#e0a100", "#d8437f", "#b3c4ca"],
        },
        "dark": {
            "bg": "#040b14", "surface": "#0b1826", "good": "#a8ff78", "ink": "#ecfbff", "muted": "#b3c9d4",
            "faint": "#89a1ae", "line": "#ecfbff1a", "line_strong": "#ecfbff40", "accent": "#4ff0c8",
            "grad": ["#8dffa8", "#2be4e8", "#5b8cff"], "glow": ["#00c98d", "#0a7bff", "#5a2bff"],
            "heat": ["#ecfbff14", "#0f4a56", "#0f8f8a", "#2be0b0", "#c4ff7a"],
            "ramp": ["#2be4b0", "#2ba8ff", "#8a7bff", "#ffd15c", "#ff6fa5", "#5d7482"],
        },
    },
    # One loud colour, no gradients: acid lime and black.
    "volt": {
        "light": {
            "bg": "#d4ff3f", "surface": "#eaffa0", "good": "#0b4d1c", "ink": "#0c1200", "muted": "#2d3a0a",
            "faint": "#3d4c10", "line": "#0c120026", "line_strong": "#0c120066", "accent": "#0c1200",
            "grad": ["#0c1200"] * 3, "glow": [],
            "heat": ["#0c12001a", "#0c120052", "#0c120085", "#0c1200b8", "#0c1200"],
            "ramp": ["#0c1200", "#4c6b00", "#ff4b1f", "#ffffff", "#7b5cff", "#93b32b"],
        },
        "dark": {
            "bg": "#0a0c05", "surface": "#171b0c", "good": "#d4ff3f", "ink": "#f7ffe0", "muted": "#c0c9a6",
            "faint": "#99a37f", "line": "#f7ffe01a", "line_strong": "#f7ffe040", "accent": "#d4ff3f",
            "grad": ["#d4ff3f"] * 3, "glow": [],
            "heat": ["#f7ffe014", "#445214", "#7c961f", "#a9cf2b", "#d4ff3f"],
            "ramp": ["#d4ff3f", "#f7ffe0", "#ff6b3d", "#a48bff", "#7c961f", "#4a5137"],
        },
    },
    # The portfolio's own tokens (assets/css/main.css): warm paper, ink, vermilion.
    "paper": {
        "light": {
            "bg": "#f4efe4", "surface": "#fbf8f1", "good": "#2f6b4f", "ink": "#1b1813", "muted": "#5a5347",
            "faint": "#6f675a", "line": "#1b181321", "line_strong": "#1b181352", "accent": "#b4380f",
            "grad": ["#b4380f"] * 3, "glow": [],
            "heat": ["#1b181321", "#b4380f52", "#b4380f8c", "#b4380fc7", "#b4380f"],
            "ramp": ["#b4380f", "#1b1813", "#2f6b4f", "#8a6d3b", "#6f675a", "#c9bda6"],
        },
        "dark": {
            "bg": "#15130f", "surface": "#211e18", "good": "#7fcfa4", "ink": "#f1ebdf", "muted": "#b9b0a0",
            "faint": "#a39a8a", "line": "#f1ebdf1f", "line_strong": "#f1ebdf4d", "accent": "#ff8f62",
            "grad": ["#ff8f62"] * 3, "glow": [],
            "heat": ["#f1ebdf1f", "#ff8f6252", "#ff8f628c", "#ff8f62c7", "#ff8f62"],
            "ramp": ["#ff8f62", "#f1ebdf", "#7fcfa4", "#d9b26f", "#a39a8a", "#5a5347"],
        },
    },
}
THEMES = PALETTES[os.environ.get("PROFILE_THEME", THEME)]

# CSS family -> (font file, pinned variation axes). Pinning makes each face a
# small static font, which subsets far smaller than the variable original.
FACES = {
    "Display": ("fraunces.woff2", {"opsz": 144, "wght": 480}),
    "DisplayItalic": ("fraunces-italic.woff2", {"opsz": 72, "wght": 380}),
    "Sans": ("geist-latin.woff2", {"wght": 400}),
    "Mono": ("geist-mono-latin.woff2", {"wght": 500}),
}
FALLBACK = {
    "Display": "Georgia, 'Times New Roman', serif",
    "DisplayItalic": "Georgia, 'Times New Roman', serif",
    "Sans": "'Segoe UI', Helvetica, Arial, sans-serif",
    "Mono": "ui-monospace, Menlo, Consolas, monospace",
}

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


# ---------------------------------------------------------------- data

def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-art"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        payload = json.load(res)
    if payload.get("errors"):
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


PR_QUERY = """
query($q: String!) { search(query: $q, type: ISSUE, first: 1) { issueCount } }
"""


def merged_upstream_prs(login, token):
    """Merged pull requests to repositories the user doesn't own, or None if the search fails."""
    body = json.dumps({"query": PR_QUERY,
                       "variables": {"q": f"author:{login} is:pr is:merged -user:{login}"}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-art"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            payload = json.load(res)
        return payload["data"]["search"]["issueCount"]
    except Exception as e:  # noqa: BLE001 - the figure is optional
        print(f"Merged PR search failed, showing the streak instead: {e}", file=sys.stderr)
        return None


def sample():
    """Deterministic made-up data, only for previewing the layout locally."""
    end = dt.date.today()
    start = end - dt.timedelta(days=end.weekday() + 1 + 52 * 7)
    days, seed = [], 7
    for i in range((end - start).days + 1):
        seed = (seed * 1103515245 + 12345) % 2**31
        d = start + dt.timedelta(days=i)
        busy = 1 + (i // 60) % 3
        days.append({"date": d.isoformat(), "contributionCount": 0 if seed % 5 == 0 else seed % (4 * busy + 1)})
    weeks = [{"contributionDays": days[i:i + 7]} for i in range(0, len(days), 7)]
    langs = [("Python", 900), ("TypeScript", 420), ("JavaScript", 300), ("Jupyter Notebook", 260),
             ("HTML", 120), ("CSS", 60), ("Dart", 40)]
    return {
        "createdAt": "2022-08-01T00:00:00Z",
        "mergedUpstream": 3,
        "followers": {"totalCount": 42},
        "repositories": {"totalCount": 24, "nodes": [
            {"stargazerCount": 3, "languages": {"edges": [{"size": s, "node": {"name": n}} for n, s in langs]}}]},
        "contributionsCollection": {"contributionCalendar": {
            "totalContributions": sum(d["contributionCount"] for d in days), "weeks": weeks}},
    }


def summarise(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
            for w in cal["weeks"] for d in w["contributionDays"]]
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]

    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    # The current streak may legitimately skip today if nothing has landed yet.
    current = 0
    for i, (_, c) in enumerate(reversed(days)):
        if c:
            current += 1
        elif i:
            break

    # Last 12 calendar months, oldest first, ending with the current month.
    today = days[-1][0]
    months = []
    for k in range(11, -1, -1):
        y, m = divmod(today.year * 12 + today.month - 1 - k, 12)
        months.append(((y, m + 1), 0))
    totals = dict(months)
    for d, c in days:
        if (d.year, d.month) in totals:
            totals[(d.year, d.month)] += c
    months = [(key, totals[key]) for key, _ in months]

    sizes = {}
    repos = user["repositories"]["nodes"]
    for r in repos:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    ranked = sorted(sizes.items(), key=lambda kv: -kv[1])
    total_size = sum(sizes.values()) or 1
    langs = [(n, s / total_size) for n, s in ranked[:5]]
    if len(ranked) > 5:
        langs.append(("Other", sum(s for _, s in ranked[5:]) / total_size))

    return {
        "total": cal["totalContributions"],
        "active": sum(1 for _, c in days if c),
        "longest": longest,
        "current": current,
        "weekly": weekly,
        "months": months,
        "langs": langs,
        "repos": user["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": user["followers"]["totalCount"],
        "since": user["createdAt"][:4],
        "upstream": user.get("mergedUpstream"),
        "days": days,
        "last_day": today,
    }


# ---------------------------------------------------------------- fonts

def embedded_fonts(text_by_face):
    """@font-face rules with each face subset to the glyphs it draws, or "" without fontTools."""
    try:
        from fontTools import subset
        from fontTools.ttLib import TTFont
        from fontTools.varLib import instancer
    except ImportError:
        print("fontTools not installed: using system fonts", file=sys.stderr)
        return ""
    rules = []
    for face, text in text_by_face.items():
        if not text:
            continue
        file, axes = FACES[face]
        font = instancer.instantiateVariableFont(TTFont(os.path.join(FONT_DIR, file)), axes)
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga", "lnum", "tnum"]
        opts.name_IDs = []
        sub = subset.Subsetter(opts)
        sub.populate(text=text + " ")
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        data = base64.b64encode(buf.getvalue()).decode()
        rules.append(f"@font-face{{font-family:'{face}';src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "".join(rules)


@functools.lru_cache(maxsize=None)
def advances(face):
    """Glyph advance widths in ems, by character, or None without fontTools."""
    try:
        from fontTools.ttLib import TTFont
        from fontTools.varLib import instancer
    except ImportError:
        return None
    file, axes = FACES[face]
    font = instancer.instantiateVariableFont(TTFont(os.path.join(FONT_DIR, file)), axes)
    upm, hmtx = font["head"].unitsPerEm, font["hmtx"]
    return {chr(code): hmtx[glyph][0] / upm for code, glyph in font.getBestCmap().items()}


def measure(text, face, size, spacing=0):
    """Width of a line of text, ignoring kerning."""
    table = advances(face) or {}
    return sum(table.get(ch, 0.55) * size + spacing for ch in text)


class Canvas:
    """Collects SVG elements and the text each font face has to cover."""

    def __init__(self):
        self.parts = []
        self.text = {face: "" for face in FACES}

    def add(self, s):
        self.parts.append(s)

    def t(self, x, y, s, face, size, fill, anchor="start", extra="", cls=""):
        self.text[face] += s
        c = f' class="{cls}"' if cls else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="\'{face}\', {FALLBACK[face]}" '
                 f'font-size="{size}" fill="{fill}" text-anchor="{anchor}"{c} {extra}>{escape(s)}</text>')


def document(w, h, title, desc, canvas, theme, css):
    fonts = embedded_fonts(canvas.text)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(desc)}</desc>',
        f"<style>{fonts}{css}"
        "@media (prefers-reduced-motion: reduce){*{animation:none!important}}</style>",
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{theme["bg"]}" '
        f'stroke="{theme["line_strong"]}"/>',
        *canvas.parts,
        "</svg>",
    ])


def fmt(n):
    return f"{n:,}"


# ---------------------------------------------------------------- hero

# What the hero's chips name: the threads running through the featured projects.
FOCUS = ["AGENT GUARDRAILS", "COMPUTER VISION", "VOICE AI", "CLOUD"]

HERO_CSS = (
    ".bar{transform-box:fill-box;transform-origin:50% 100%;animation:grow .7s cubic-bezier(.2,.7,.2,1) both}"
    ".fig{animation:rise .8s cubic-bezier(.2,.7,.2,1) both}"
    ".rule{animation:draw 1.2s cubic-bezier(.2,.7,.2,1) both}"
    ".spin{animation:spin 40s linear infinite}"
    ".pulse{transform-box:fill-box;transform-origin:50% 50%;animation:pulse 2.4s ease-out infinite}"
    ".sweep{stroke-dasharray:1;animation:sweep .9s 1s cubic-bezier(.2,.7,.2,1) both}"
    "@keyframes sweep{from{stroke-dashoffset:1}}"
    ".drift{animation:drift 14s ease-in-out infinite alternate}"
    "@keyframes drift{from{transform:translate(0,0)}to{transform:translate(-70px,24px)}}"
    "@keyframes grow{from{transform:scaleY(0)}}"
    "@keyframes rise{from{opacity:0;transform:translateY(12px)}}"
    "@keyframes draw{from{stroke-dashoffset:1100}}"
    "@keyframes spin{to{transform:rotate(360deg)}}"
    "@keyframes pulse{from{transform:scale(1);opacity:.55}to{transform:scale(3.2);opacity:0}}"
)


def backdrop(c, th, w, h):
    """The theme's gradient, its glow drifting behind the card, and a dot grid."""
    c1, c2, c3 = th["grad"]
    c.add(f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="40" y1="0" x2="440" y2="90" '
          f'spreadMethod="reflect"><stop offset="0" stop-color="{c1}"/><stop offset=".5" stop-color="{c2}"/>'
          f'<stop offset="1" stop-color="{c3}"/></linearGradient>'
          f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
          f'<circle cx="1" cy="1" r="1" fill="{th["line_strong"]}"/></pattern>'
          f'<clipPath id="card"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13.5"/></clipPath>')
    for i, col in enumerate(th["glow"]):
        c.add(f'<radialGradient id="glow{i}"><stop offset="0" stop-color="{col}" stop-opacity=".62"/>'
              f'<stop offset=".5" stop-color="{col}" stop-opacity=".2"/>'
              f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
    c.add('</defs><g clip-path="url(#card)">')
    # Kept to the edges, clear of the small text.
    spots = [(w * 0.86, h * 0.1, w * 0.4, h * 0.62), (w * 0.52, -h * 0.08, w * 0.36, h * 0.42),
             (w * 1.0, h * 0.72, w * 0.36, h * 0.6)]
    for i, (_, (cx, cy, rx, ry)) in enumerate(zip(th["glow"], spots)):
        c.add(f'<ellipse class="drift" style="animation-delay:{-i * 5}s" cx="{cx:.0f}" cy="{cy:.0f}" '
              f'rx="{rx:.0f}" ry="{ry:.0f}" fill="url(#glow{i})"/>')
    c.add(f'<rect width="{w}" height="{h}" fill="url(#dots)" opacity="0.45"/></g>')


def seal(c, th, cx, cy):
    """A slowly turning seal: monogram in an accent disc, ringed by running text."""
    ring = " FIELD NOTES · AI SYSTEMS THAT HOLD UP ·"
    r = 74
    circumference = 2 * 3.14159 * r
    c.add(f'<defs><path id="ring" d="M{cx - r},{cy} a{r},{r} 0 1,1 {2 * r},0 a{r},{r} 0 1,1 {-2 * r},0"/></defs>')
    c.add(f'<g class="spin" style="transform-origin:{cx}px {cy}px">')
    c.text["Mono"] += ring
    # textLength stretches the phrase to exactly one turn, so the seam never overlaps.
    c.add(f'<text font-family="\'Mono\', {FALLBACK["Mono"]}" font-size="11" fill="{th["muted"]}">'
          f'<textPath href="#ring" textLength="{circumference - 2:.1f}" lengthAdjust="spacing">'
          f'{escape(ring)}</textPath></text></g>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="56" fill="url(#g)"/>')
    c.add(f'<circle cx="{cx}" cy="{cy}" r="49" fill="none" stroke="{th["bg"]}" stroke-opacity="0.6" '
          'stroke-dasharray="2 4"/>')
    c.t(cx, cy + 12, "Ibu", "DisplayItalic", 38, th["bg"], anchor="middle")


def hero(login, s, theme):
    th, c = THEMES[theme], Canvas()
    W, H = 1200, 676
    backdrop(c, th, W, H)
    seal(c, th, 1060, 128)

    c.add('<g class="fig">')
    c.t(56, 70, f"FIELD NOTES  ·  @{login.upper()}  ·  {MONTHS[s['last_day'].month - 1].upper()} "
        f"{s['last_day'].year}", "Mono", 13, th["accent"], extra='letter-spacing="1.8"')
    c.add("</g>")

    # Availability, right after the eyebrow.
    sx = 56 + measure(f"FIELD NOTES  ·  @{login.upper()}  ·  DEC 2026", "Mono", 13, 1.8) + 14
    sw = measure(STATUS, "Mono", 11.5, 1) + 44
    c.add(f'<g class="fig" style="animation-delay:.1s"><rect x="{sx:.1f}" y="51" width="{sw:.1f}" height="28" '
          f'rx="14" fill="{th["surface"]}" stroke="{th["good"]}"/>'
          f'<circle class="pulse" cx="{sx + 18:.1f}" cy="65" r="4" fill="{th["good"]}"/>'
          f'<circle cx="{sx + 18:.1f}" cy="65" r="4" fill="{th["good"]}"/>')
    c.t(sx + 31, 69, STATUS, "Mono", 11.5, th["good"], extra='letter-spacing="1"')
    c.add("</g>")

    # Name, with the family name set in the accent italic.
    first, last = NAME.rsplit(" ", 1)
    c.text["Display"] += first
    c.text["DisplayItalic"] += last
    c.add(f'<g class="fig" style="animation-delay:.1s"><text x="52" y="152" font-size="70" letter-spacing="-1.5" '
          f'fill="{th["ink"]}" font-family="\'Display\', {FALLBACK["Display"]}">{escape(first)} '
          f'<tspan fill="url(#g)" font-family="\'DisplayItalic\', {FALLBACK["DisplayItalic"]}">'
          f'{escape(last)}</tspan></text></g>')
    c.add('<g class="fig" style="animation-delay:.2s">')
    c.t(56, 192, ROLE, "Sans", 20, th["muted"])
    c.add("</g>")

    # Tagline, with its key phrase picked out.
    key = "hold up"
    before, after = TAGLINE.split(key)
    c.text["DisplayItalic"] += TAGLINE
    c.add(f'<g class="fig" style="animation-delay:.3s"><text x="56" y="250" font-size="31" fill="{th["ink"]}" '
          f'font-family="\'DisplayItalic\', {FALLBACK["DisplayItalic"]}">{escape(before)}'
          f'<tspan fill="url(#g)">{escape(key)}</tspan>{escape(after)}</text></g>')

    kx = 56 + measure(before, "DisplayItalic", 31)
    kw = measure(key, "DisplayItalic", 31)
    c.add(f'<path class="sweep" pathLength="1" d="M{kx:.1f},262 q{kw / 4:.1f},-7 {kw / 2:.1f},-2 '
          f't{kw / 2:.1f},-1" fill="none" stroke="url(#g)" stroke-width="3" stroke-linecap="round"/>')

    # Focus chips.
    x = 56
    for i, label in enumerate(FOCUS):
        w = len(label) * 8.1 + 30
        c.add(f'<g class="fig" style="animation-delay:{0.4 + i * 0.08:.2f}s">'
              f'<rect x="{x}" y="276" width="{w:.0f}" height="30" rx="15" fill="{th["surface"]}" '
              f'stroke="{th["accent"] if i == 0 else th["line_strong"]}"/>')
        c.t(x + w / 2, 295.5, label, "Mono", 11.5, th["accent"] if i == 0 else th["ink"], anchor="middle",
            extra='letter-spacing="1.4"')
        c.add("</g>")
        x += w + 10

    # Key figures as a band of four.
    figs = [(fmt(s["total"]), "contributions, 12 mo"), (fmt(s["active"]), "active days"),
            (fmt(s["upstream"]), "merged PRs upstream") if s["upstream"] else
            (f"{s['longest']}d", "longest streak"), (fmt(s["repos"]), "public repos")]
    c.add(f'<line class="rule" x1="56" y1="334" x2="{W - 56}" y2="334" stroke="{th["line_strong"]}" '
          'stroke-dasharray="1100"/>')
    col = (W - 112) / 4
    for i, (num, label) in enumerate(figs):
        x = 56 + i * col
        if i:
            c.add(f'<line x1="{x - 14:.0f}" y1="352" x2="{x - 14:.0f}" y2="412" stroke="{th["line"]}"/>')
        c.add(f'<g class="fig" style="animation-delay:{0.6 + i * 0.12:.2f}s">')
        c.t(x, 392, num, "Display", 50, "url(#g)" if i == 0 else th["ink"],
            extra='font-variant-numeric="tabular-nums lining-nums"')
        c.t(x + 2, 414, label.upper(), "Mono", 11, th["faint"], extra='letter-spacing="1.2"')
        c.add("</g>")

    # The year as a contribution calendar, one column per week. Levels are
    # quartiles of the active days, as on GitHub's own graph, so a sparse year
    # still reads without stretching any numbers. Today pulses.
    days = s["days"]
    active = sorted(c_ for _, c_ in days if c_)
    cuts = [active[int(len(active) * q)] for q in (0.25, 0.5, 0.75)] if active else []

    def level(n):
        return 0 if not n else 1 + sum(n > k for k in cuts)

    cell, gap = 16, 4
    pitch = cell + gap
    weeks = (len(days) + days[0][0].isoweekday() % 7 + 6) // 7
    x0 = 56 + (W - 112 - (weeks * pitch - gap)) / 2
    y0 = 494
    c.t(56, 454, "THE LAST 12 MONTHS, DAY BY DAY", "Mono", 11, th["faint"], extra='letter-spacing="1.2"')
    offset = days[0][0].isoweekday() % 7          # rows run Sunday to Saturday, like GitHub
    last_month = None
    for i, (d, n) in enumerate(days):
        col, row = divmod(i + offset, 7)
        x, y = x0 + col * pitch, y0 + row * pitch
        if d.day <= 7 and row == 0 and d.month != last_month:
            last_month = d.month
            c.t(x, y0 - 8, MONTHS[d.month - 1].upper(), "Mono", 10, th["faint"], extra='letter-spacing="1"')
        lv = level(n)
        c.add(f'<rect class="fig" style="animation-delay:{0.8 + col * 0.02:.2f}s" x="{x:.1f}" y="{y}" '
              f'width="{cell}" height="{cell}" rx="3.5" fill="{th["heat"][lv]}">'
              f'<title>{d:%d %b %Y}: {n} contributions</title></rect>')
    tx, ty = x0 + ((len(days) - 1 + offset) // 7) * pitch + cell / 2, y0 + ((len(days) - 1 + offset) % 7) * pitch + cell / 2
    c.add(f'<circle class="pulse" cx="{tx:.1f}" cy="{ty:.1f}" r="5" fill="{th["accent"]}"/>')
    # Legend.
    lx = W - 56 - 5 * 18 - 80
    ly = y0 + 7 * pitch + 14
    c.t(lx - 8, ly + 10, "LESS", "Mono", 10, th["faint"], anchor="end", extra='letter-spacing="1"')
    for k in range(5):
        c.add(f'<rect x="{lx + k * 18}" y="{ly}" width="13" height="13" rx="3" '
              f'fill="{th["heat"][k]}"/>')
    c.t(lx + 5 * 18 + 4, ly + 10, "MORE", "Mono", 10, th["faint"], extra='letter-spacing="1"')
    best = max(days, key=lambda dn: dn[1])
    c.t(56, ly + 10, f"BUSIEST DAY: {best[1]} ON {best[0]:%d %b %Y}".upper(), "Mono", 10, th["accent"],
        extra='letter-spacing="1"')
    top = best[1]

    desc = (f"{ROLE}. {TAGLINE} Focus: {', '.join(f.lower() for f in FOCUS)}. In the last 12 months: "
            f"{fmt(s['total'])} contributions on {fmt(s['active'])} active days, a longest streak of "
            f"{s['longest']} days, {fmt(s['upstream'] or 0)} merged pull requests to other projects, and "
            f"{fmt(s['repos'])} public repositories. The busiest day had {top} contributions.")
    return document(W, H, NAME, desc, c, th, HERO_CSS)


# ---------------------------------------------------------------- year sheet

def year(login, s, theme):
    th, c = THEMES[theme], Canvas()
    W, H = 1200, 400
    backdrop(c, th, W, H)

    # Contributions by month, with the average.
    c.t(56, 64, "Contributions by month", "Display", 28, th["ink"])
    (fy, fm), (ly, lm) = s["months"][0][0], s["months"][-1][0]
    c.t(56, 90, f"{MONTHS[fm - 1]} {fy} – {MONTHS[lm - 1]} {ly}, MONTH TO DATE".upper(), "Mono", 11,
        th["faint"], extra='letter-spacing="1.2"')
    vals = [v for _, v in s["months"]]
    top = max(vals) or 1
    avg = sum(vals) / len(vals)
    x0, x1, base, ph = 56, 720, 330, 190
    step = (x1 - x0) / len(vals)
    c.add(f'<line x1="{x0}" y1="{base + 0.5}" x2="{x1}" y2="{base + 0.5}" stroke="{th["line_strong"]}"/>')
    for i, ((y_, m), v) in enumerate(s["months"]):
        h = ph * v / top
        x = x0 + i * step
        c.add(f'<rect class="bar" style="animation-delay:{0.15 + i * 0.05:.2f}s" x="{x + 8:.1f}" '
              f'y="{base - h:.1f}" width="{step - 16:.1f}" height="{max(h, 1):.1f}" rx="2" '
              f'fill="{"url(#g)" if v == top else th["ink"]}" '
              f'fill-opacity="{1 if v == top else 0.85 if v >= avg else 0.4}">'
              f'<title>{MONTHS[m - 1]} {y_}: {v} contributions</title></rect>')
        c.t(x + step / 2, base - h - 8, fmt(v), "Mono", 11, th["muted"], anchor="middle",
            extra=f'stroke="{th["bg"]}" stroke-width="4" paint-order="stroke"')
        c.t(x + step / 2, base + 22, MONTHS[m - 1].upper(), "Mono", 11, th["faint"], anchor="middle")
    ay = base - ph * avg / top
    c.add(f'<line class="rule" x1="{x0}" y1="{ay:.1f}" x2="{x1}" y2="{ay:.1f}" stroke="{th["accent"]}" '
          'stroke-width="1.5" stroke-dasharray="6 5"/>')
    c.t(x1 + 8, ay + 4, f"avg {avg:.0f}", "Mono", 11, th["accent"])

    # Languages across public, non-fork repositories, by code size.
    lx, lw = 820, 324
    c.add(f'<line x1="784" y1="48" x2="784" y2="352" stroke="{th["line"]}"/>')
    c.t(lx, 64, "Languages", "Display", 28, th["ink"])
    c.t(lx, 90, "SHARE OF CODE IN PUBLIC REPOS", "Mono", 11, th["faint"], extra='letter-spacing="1.2"')
    x = lx
    for i, (name, share) in enumerate(s["langs"]):
        w = lw * share
        c.add(f'<rect class="bar" style="animation-delay:{0.3 + i * 0.08:.2f}s;transform-origin:0 50%" '
              f'x="{x:.1f}" y="112" width="{max(w - 2, 1):.1f}" height="14" fill="{th["ramp"][i]}">'
              f'<title>{escape(name)}: {share:.0%}</title></rect>')
        x += w
    for i, (name, share) in enumerate(s["langs"]):
        y = 164 + i * 30
        c.add(f'<rect x="{lx}" y="{y - 10}" width="10" height="10" rx="2" fill="{th["ramp"][i]}"/>')
        c.t(lx + 20, y, name, "Sans", 15, th["ink"])
        c.t(lx + lw, y, f"{share:.0%}", "Mono", 13, th["muted"], anchor="end")

    c.t(56, 376, f"STARS {fmt(s['stars'])}  ·  FOLLOWERS {fmt(s['followers'])}  ·  CURRENT STREAK "
        f"{s['current']}D  ·  ON GITHUB SINCE {s['since']}", "Mono", 11, th["faint"], extra='letter-spacing="1.2"')
    c.t(W - 56, 376, f"UPDATED {s['last_day']:%d %b %Y}".upper(), "Mono", 11, th["faint"], anchor="end",
        extra='letter-spacing="1.2"')

    busiest = max(s["months"], key=lambda kv: kv[1])
    desc = (f"Contributions per month over the last 12 months, averaging {avg:.0f}; the busiest month was "
            f"{MONTHS[busiest[0][1] - 1]} {busiest[0][0]} with {busiest[1]}. Languages by share of code: "
            + ", ".join(f"{n} {p:.0%}" for n, p in s["langs"]) + ".")
    return document(W, H, f"{login}'s year in numbers", desc, c, th, HERO_CSS)


# ---------------------------------------------------------------- project cards

def card(index, project, theme):
    th, c = THEMES[theme], Canvas()
    W, H = 640, 340
    backdrop(c, th, W, H)
    big, meaning = project["headline"]

    # Accent edge that draws itself, and an oversized index numeral.
    c.add(f'<path class="sweep" style="animation-delay:.2s" pathLength="1" d="M40,1.5 H{W - 40}" '
          f'stroke="url(#g)" stroke-width="5" stroke-linecap="round"/>')
    c.text["DisplayItalic"] += str(index)
    c.add(f'<text x="{W - 40}" y="112" text-anchor="end" font-size="104" fill="url(#g)" '
          f'fill-opacity="0.3" font-family="\'DisplayItalic\', {FALLBACK["DisplayItalic"]}">{index}</text>')

    c.t(40, 56, project["kind"], "Mono", 14, th["accent"], extra='letter-spacing="1.8"')
    c.t(38, 104, project["title"], "Display", 42, th["ink"], extra='letter-spacing="-0.6"')
    c.t(40, 136, project["text"], "Sans", 18, th["muted"])

    c.add('<g class="fig" style="animation-delay:.35s">')
    c.t(38, 208, big, "DisplayItalic", 58, "url(#g)")
    c.add("</g>")
    c.t(40, 238, meaning, "Sans", 18, th["ink"])

    x = 40
    for tag in project["tags"]:
        w = measure(tag, "Mono", 13, 1) + 26
        c.add(f'<rect x="{x:.1f}" y="272" width="{w:.1f}" height="32" rx="16" fill="{th["surface"]}" '
              f'stroke="{th["line_strong"]}"/>')
        c.t(x + 13.5, 292.5, tag, "Mono", 13, th["ink"], extra='letter-spacing="1"')
        x += w + 8
    c.t(W - 40, 297, "→", "Sans", 26, th["accent"], anchor="end")
    desc = f"{project['text']} {big}: {meaning}."
    return document(W, H, project["title"], desc, c, th, HERO_CSS)


# ---------------------------------------------------------------- main

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    login, out = args[0], args[1]
    if "--sample" in sys.argv:
        user = sample()
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is required (or pass --sample)")
        user = fetch(login, token)
        user["mergedUpstream"] = merged_upstream_prs(login, token)
    s = summarise(user)
    os.makedirs(out, exist_ok=True)
    for theme in THEMES:
        art = {"profile-hero": hero(login, s, theme), "profile-year": year(login, s, theme)}
        for i, project in enumerate(PROJECTS, 1):
            art[f"card-{project['slug']}"] = card(i, project, theme)
        for name, svg in art.items():
            path = os.path.join(out, f"{name}-{theme}.svg")
            with open(path, "w", encoding="utf-8") as f:
                f.write(svg)
            print(f"Wrote {path} ({os.path.getsize(path) // 1024} KB)")


if __name__ == "__main__":
    main()
