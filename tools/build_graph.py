"""contrib-{light,dark}.svg — the contribution calendar, in the profile's own palette.

The profile used to point at ghchart.rshah.org. Two problems with that: it is a
third-party image host sitting in the load path of my front page, and it has no dark
variant, so on GitHub's dark theme the whole year rendered as a slab of near-white
cells. This draws the same calendar from GitHub's own GraphQL API in the site's indigo
ramp, with a light and a dark cut, and publishes both to the `output` branch.

Run in CI with GITHUB_TOKEN, or locally — it falls back to `gh auth token`.

    py tools/build_graph.py dist
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from datetime import date

import fonts

USER = os.environ.get("PROFILE_USER", "Rohit-ATS")
MONO = "JetBrains Mono"

CELL, GAP, RADIUS = 11, 3, 2
PITCH = CELL + GAP
PAD_X, TOP, GUTTER = 22, 40, 30        # card padding, month-label band, weekday gutter
FOOT = 34                              # room under the grid for the summary line

THEMES = {
    "light": dict(
        bg="#FAFAF9", line="#E7E5E4", muted="#78716C",
        # Empty, then four steps of the site's indigo. The empty cell has to be a real
        # step above the card, or a quiet year reads as a rendering failure.
        ramp=["#EBE9E7", "#D8D9FD", "#AEAFFA", "#7E7FF7", "#5B5BF6"],
    ),
    "dark": dict(
        bg="#131316", line="#27272A", muted="#8E8E97",
        ramp=["#232327", "#2E2F63", "#4546B4", "#6C6DEE", "#9D9EFF"],
    ),
}

QUERY = """
{ user(login: "%s") {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
  } }
""" % USER

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def token() -> str:
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    return subprocess.run(["gh", "auth", "token"], capture_output=True,
                          text=True, check=True).stdout.strip()


def fetch() -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY}).encode(),
        headers={"Authorization": f"bearer {token()}",
                 "Content-Type": "application/json",
                 "User-Agent": "rohit-profile-graph"})
    with urllib.request.urlopen(req, timeout=45) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(f"GraphQL errors: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def levels(counts: list[int]) -> dict[int, int]:
    """Map a contribution count to one of four filled steps.

    Quartiles of the non-zero days, not fixed thresholds: a fixed scale makes a light
    year look empty and a heavy year look uniformly saturated. Computing the breaks
    from the data means the ramp always uses its whole range."""
    nz = sorted(c for c in counts if c > 0)
    if not nz:
        return {}
    cuts = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)]
    out = {}
    for c in set(nz):
        out[c] = 1 + sum(c >= cut for cut in cuts)
    return out


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def mono(x, y, s, size, fill, *, anchor="start", weight=400) -> str:
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="\'{MONO}\',ui-monospace,monospace"'
            f' font-size="{size}" font-weight="{weight}" fill="{fill}"{a}>{esc(s)}</text>')


def build(theme: str, cal: dict) -> str:
    c = THEMES[theme]
    weeks = cal["weeks"]
    total = cal["totalContributions"]

    counts = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    lut = levels(counts)

    grid_w = len(weeks) * PITCH - GAP
    W = PAD_X * 2 + GUTTER + grid_w
    H = TOP + 7 * PITCH - GAP + FOOT
    gx, gy = PAD_X + GUTTER, TOP

    summary = f"{total:,} contributions in the last year"
    face_css, _ = fonts.embed_faces(
        fonts.charset(summary, "".join(MONTHS), "MonWedFri", "Less More"), faces=("mono",))

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
         f'viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="{esc(USER)} contribution calendar: {esc(summary)}">',
         f'<title>{esc(summary)}</title>',
         f'<desc>Typography: {fonts.LICENSE}</desc>',
         face_css,
         f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="13.5" '
         f'fill="{c["bg"]}" stroke="{c["line"]}"/>']

    # Month labels sit over the first week whose month differs from the week before it,
    # which is how GitHub places them: aligned to the column the month starts in rather
    # than spaced evenly across the year.
    seen = None
    for i, wk in enumerate(weeks):
        m = date.fromisoformat(wk["contributionDays"][0]["date"]).month
        if m != seen:
            if seen is not None or i == 0:
                o.append(mono(gx + i * PITCH, TOP - 12, MONTHS[m - 1], 10, c["muted"]))
            seen = m

    for lbl, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        o.append(mono(gx - 8, gy + row * PITCH + CELL - 2, lbl, 10, c["muted"],
                      anchor="end"))

    for i, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            n = d["contributionCount"]
            x = gx + i * PITCH
            y = gy + d["weekday"] * PITCH
            o.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" '
                     f'rx="{RADIUS}" fill="{c["ramp"][lut.get(n, 0)]}"/>')

    base = gy + 7 * PITCH - GAP + 21
    o.append(mono(PAD_X, base, summary, 11, c["muted"]))

    # Legend, flush right against the grid's right edge. It is laid out from that edge
    # backwards through the real text widths — placing the swatches first and letting
    # "More" trail off them pushes the word past the card.
    right = PAD_X + GUTTER + grid_w
    more_w = fonts.width("More", MONO, 400, 10)
    lx = right - more_w - 8 - (5 * PITCH - GAP)
    o.append(mono(lx - 8, base, "Less", 10, c["muted"], anchor="end"))
    for i, col in enumerate(c["ramp"]):
        o.append(f'<rect x="{lx + i * PITCH:.1f}" y="{base - 9}" width="{CELL}" '
                 f'height="{CELL}" rx="{RADIUS}" fill="{col}"/>')
    o.append(mono(right, base, "More", 10, c["muted"], anchor="end"))

    o.append('</svg>')
    return "".join(o)


def main(out: str) -> None:
    os.makedirs(out, exist_ok=True)
    cal = fetch()
    for theme in ("light", "dark"):
        path = os.path.join(out, f"contrib-{theme}.svg")
        svg = build(theme, cal)
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"  wrote contrib-{theme}.svg  ({len(svg) / 1024:.1f} KB)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dist")
