"""assets/hero-{light,dark}.svg — the one piece of artwork on the profile.

Cut from the same design system as rohitmaruri.is-a.dev: a quiet stone canvas, a single
indigo accent, Inter for voice and JetBrains Mono for data. Nothing else. The previous
profile had five generated panels competing for the same attention; this has one, and it
only says who I am and what I work on.

Both faces are SIL Open Font License 1.1 and are embedded as woff2 subsets, because
GitHub renders README SVGs inside an <img>: an isolated document with no stylesheet and
no webfont link. Text is positioned from the real advance widths, so nothing is stretched
with textLength to hit a guessed box.

    py tools/build_hero.py            # writes into assets/
"""
from __future__ import annotations

import os
import sys

import fonts

SANS, MONO = "Inter", "JetBrains Mono"

W, H = 1200, 340
CX = W / 2

# The site's own tokens. Dark is derived from them rather than invented: the same hues,
# lifted far enough to hold their contrast ratios against a near-black ground.
THEMES = {
    "light": dict(
        bg="#FAFAF9", line="#E7E5E4",
        text="#18181B", body="#3F3F46", muted="#78716C",
        accent="#5B5BF6", accent2="#4A47E0",
    ),
    "dark": dict(
        bg="#131316", line="#27272A",
        text="#FAFAF9", body="#D4D4D8", muted="#8E8E97",
        accent="#8B8CFA", accent2="#6D6EF2",
    ),
}

EYEBROW = "FREMONT, CA  —  OPEN TO SWE / ML INTERNSHIPS"
NAME = "Rohit Maruri"
TAGLINE = "I build AI systems and the infra under them."
META = "B.S. Computer Science  ·  San Francisco Bay University  ·  4.0 GPA"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, *, size, weight=400, mono=False, fill="#000",
         track=0.0, anchor="start") -> str:
    fam = (f"'{MONO}',ui-monospace,monospace" if mono
           else f"'{SANS}',-apple-system,system-ui,sans-serif")
    bits = [f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}"',
            f'font-size="{size}" font-weight="{weight}" fill="{fill}"']
    if track:
        bits.append(f'letter-spacing="{track}em"')
    if anchor != "start":
        bits.append(f'text-anchor="{anchor}"')
    return " ".join(bits) + f">{esc(s)}</text>"


def wide(s, *, size, weight=400, mono=False, track=0.0) -> float:
    return fonts.width(s, MONO if mono else SANS, weight, size, track)


def build(theme: str) -> str:
    c = THEMES[theme]

    face_css, cost = fonts.embed_faces(
        fonts.charset(EYEBROW, NAME, TAGLINE, META), faces=("sans", "mono"))
    print(f"  {theme}: {cost / 1024:.1f} KB of embedded type")

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="{esc(NAME)} — {esc(TAGLINE)}">',
         f'<title>{esc(NAME)} — {esc(TAGLINE)}</title>',
         f'<desc>Typography: {fonts.LICENSE}</desc>',
         face_css,
         '<defs>'
         f'<clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
         f'<linearGradient id="strip" x1="0" y1="0" x2="1" y2="0">'
         f'<stop offset="0" stop-color="{c["accent2"]}"/>'
         f'<stop offset="1" stop-color="{c["accent"]}"/></linearGradient>'
         '</defs>']

    # Ground: flat, like the site. The only chrome is a hairline border and a 3px band
    # of accent along the top edge — one place for colour to live, so the type below it
    # never has to compete for the eye.
    o.append(f'<g clip-path="url(#card)">')
    o.append(f'<rect width="{W}" height="{H}" fill="{c["bg"]}"/>')
    o.append(f'<rect width="{W}" height="3" fill="url(#strip)"/>')
    o.append('</g>')
    o.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="15.5" '
             f'fill="none" stroke="{c["line"]}"/>')

    # Eyebrow: a live status dot, then the line. Dot and text are centred as one unit,
    # so the optical centre lands on the row rather than on the text alone.
    ew = wide(EYEBROW, size=12, mono=True, track=0.14)
    gap, r = 12.0, 3.5
    x0 = CX - (ew + gap + r * 2) / 2
    o.append(f'<circle cx="{x0 + r:.1f}" cy="80" r="{r}" fill="{c["accent"]}">'
             f'<animate attributeName="opacity" values="1;0.35;1" dur="2.4s" '
             f'repeatCount="indefinite"/></circle>')
    o.append(text(x0 + r * 2 + gap, 84, EYEBROW, size=12, weight=500, mono=True,
                  fill=c["muted"], track=0.14))

    # The name is the focal point and is sized like one. Negative tracking at this size
    # is what keeps a two-word name reading as one object.
    o.append(text(CX, 172, NAME, size=74, weight=700, fill=c["text"],
                  track=-0.03, anchor="middle"))

    o.append(f'<rect x="{CX - 26:.1f}" y="196" width="52" height="3" rx="1.5" '
             f'fill="{c["accent"]}"/>')

    o.append(text(CX, 248, TAGLINE, size=23, weight=400, fill=c["body"],
                  anchor="middle"))
    o.append(text(CX, 292, META, size=12, weight=400, mono=True, fill=c["muted"],
                  track=0.04, anchor="middle"))

    o.append('</svg>')
    return "".join(o)


def main(out: str) -> None:
    os.makedirs(out, exist_ok=True)
    for theme in ("light", "dark"):
        path = os.path.join(out, f"hero-{theme}.svg")
        svg = build(theme)
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"  wrote {path}  ({len(svg) / 1024:.1f} KB)")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    default = os.path.join(os.path.dirname(here), "assets")
    main(sys.argv[1] if len(sys.argv) > 1 else default)
