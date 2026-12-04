#!/usr/bin/env python3
"""Generator for the NR avatar: the site's lettering (a <text> element, Helvetica Extra Bold, 300 px,
letter-spacing -14) on the "tracks" backgrounds, in a dark and a light version so the avatar can follow
the site theme.  Seeded: the same seed gives byte-identical files.

    gen_avatar.py [--concept A|B|C] [--seed 7] [--out-dir DIR] [--rim]

writes profile-dark.svg and profile-light.svg into DIR (default: the repo's images/).
      A = event display (tracks radiating from behind the letters): the shipped one
      B = Cherenkov ring (a ring of hits, made luminous)
      C = quiet (soft washes and a few long thin tracks)
Point --out-dir elsewhere to try B or C without touching images/.
"""
import argparse
import math
import pathlib
import random
import sys

sys.dont_write_bytecode = True  # no __pycache__ next to the sources
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gen_band as gb  # noqa: E402

GREEN, CORAL, SKY, INK = gb.GREEN, gb.CORAL, gb.SKY, gb.INK
LIME = gb.mix(GREEN, SKY, .5)
S, C = 800, 400

THEMES = {
    "dark": dict(
        base="#1E1D1D", roles=dict(emerald=GREEN, lime=LIME, sky=SKY, coral=CORAL),
        wash_g=gb.mix(INK, GREEN, .26), wash_c=gb.mix(INK, CORAL, .38),
        wash_o=gb.mix(gb.mix(INK, GREEN, .2), gb.mix(INK, CORAL, .3), .45),
        letters=GREEN, ko="#1E1D1D", ko_a=.80, vig="#1E1D1D", vig_a=.60,
        halo=.30, glow=.55, hi=.45, mesh_a=(.10, .15, .22), letter_glow=.22,
        ring_bg=("#2c2c2c", "#191919"), rim=GREEN, rim_a=.28),
    "light": dict(
        base="#F2EEEB", roles=dict(emerald="#0BA049", lime="#2A9A82", sky="#3B8CC2", coral="#EE5253"),
        wash_g="#C9E6D3", wash_c="#F4CFCD", wash_o="#DFE5D0",
        letters=INK, ko="#F2EEEB", ko_a=.85, vig=gb.mix("#F2EEEB", INK, .20), vig_a=.55,
        halo=.18, glow=.34, hi=.30, mesh_a=(.14, .20, .28), letter_glow=0,
        ring_bg=("#FBF8F6", "#E7E1DC"), rim="#0BA049", rim_a=.40),
}

# the lettering
TEXT =('<text x="400" y="500" font-family="Helvetica, Arial, sans-serif" font-size="300" font-weight="800" '
        'text-anchor="middle" letter-spacing="-14"{extra}>NR</text>')

DEFS_COMMON = (
    '<filter id="b14" filterUnits="userSpaceOnUse" x="-100" y="-100" width="1000" height="1000">'
    '<feGaussianBlur stdDeviation="14"/></filter>'
    '<filter id="b4" filterUnits="userSpaceOnUse" x="-100" y="-100" width="1000" height="1000">'
    '<feGaussianBlur stdDeviation="4"/></filter>'
    '<filter id="ko" filterUnits="userSpaceOnUse" x="-100" y="-100" width="1000" height="1000">'
    '<feGaussianBlur stdDeviation="8"/><feComponentTransfer><feFuncA type="linear" slope="2.2"/></feComponentTransfer></filter>')


def radial(gid, cx, cy, r, col, a=1.0):
    return (f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{r}">'
            f'<stop offset="0" stop-color="{col}" stop-opacity="{a}"/>'
            f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')


def arc_track(v, theta, radius, length, step=16):
    pts = []
    n = max(3, int(length / step))
    for i in range(n + 1):
        s = length * i / n
        a = theta + s / radius
        pts.append((v[0] + radius * (math.sin(a) - math.sin(theta)),
                    v[1] - radius * (math.cos(a) - math.cos(theta))))
    return pts


def inside_run(pts, rmax=470):
    """Keep the contiguous run of points inside the disc (plus margin): no bytes spent outside the crop."""
    out, started = [], False
    for p in pts:
        ok = (p[0] - C) ** 2 + (p[1] - C) ** 2 < rmax ** 2
        if ok:
            out.append(p)
            started = True
        elif started:
            break
    return out


def path(pts, prec=0):
    return gb.cr_path(pts, prec=prec)


def lum_group(items, t):
    """items: [(d, colour, width)]; one blurred group per layer (cheap), then cores and a faint highlight."""
    halo = "".join(f'<path d="{d}" stroke="{c}" stroke-width="{w * 3.6:.1f}"/>' for d, c, w in items)
    glow = "".join(f'<path d="{d}" stroke="{c}" stroke-width="{w * 1.6:.1f}"/>' for d, c, w in items)
    core = "".join(f'<path d="{d}" stroke="{c}" stroke-width="{w:.1f}"/>' for d, c, w in items)
    hi = "".join(f'<path d="{d}" stroke="{gb.mix(c, "#FFFFFF", t["hi"])}" stroke-width="{max(w * .28, 1):.1f}"/>'
                 for d, c, w in items)
    return ('<g fill="none" stroke-linecap="round" stroke-linejoin="round">'
            f'<g opacity="{t["halo"]}" filter="url(#b14)">{halo}</g>'
            f'<g opacity="{t["glow"]}" filter="url(#b4)">{glow}</g>'
            f'<g>{core}</g><g opacity=".4">{hi}</g></g>')


def washes(t, defs, body, strength=1.0):
    defs += [radial("wg", 150, 700, 560, t["wash_g"], strength), radial("wc", 700, 120, 520, t["wash_c"], strength),
             radial("wo", 640, 520, 380, t["wash_o"], .8 * strength)]
    body += [f'<rect width="{S}" height="{S}" fill="url(#{g})"/>' for g in ("wg", "wc", "wo")]


# ------------------------------------------------------------------ backgrounds
def bg_event(t, rng, defs, body):
    R = t["roles"]
    body.append(f'<rect width="{S}" height="{S}" fill="{t["base"]}"/>')
    washes(t, defs, body)
    v = (C - 6, C + 10)
    mesh = {}
    for _ in range(38):
        role = rng.choices(["emerald", "lime", "sky", "coral"], [.35, .2, .25, .2])[0]
        th = rng.uniform(0, 2 * math.pi)
        rad = rng.choice([-1, 1]) * math.exp(rng.uniform(math.log(170), math.log(1500)))
        pts = inside_run(arc_track(v, th, rad, rng.uniform(260, 640), step=26))
        if len(pts) > 2:
            mesh.setdefault((role, rng.choice(t["mesh_a"])), []).append(path(pts))
    m = ['<g fill="none" stroke-linecap="round" stroke-width="2">']
    for (role, a), ds in sorted(mesh.items()):
        m.append(f'<g stroke="{R[role]}" stroke-opacity="{a}">' + "".join(f'<path d="{d}"/>' for d in ds) + "</g>")
    m.append("</g>")
    body.append("".join(m))
    specs = [(200, 430, 520, "emerald", 5.4), (332, -520, 560, "lime", 5.0), (62, 330, 470, "sky", 5.0),
             (118, -240, 380, "coral", 5.0), (262, 760, 560, "emerald", 5.0), (14, -300, 440, "coral", 4.6),
             (158, -900, 560, "sky", 4.6), (300, 210, 300, "lime", 4.4)]
    items = []
    for ang, rad, ln, role, w in specs:
        th = math.radians(ang + rng.uniform(-3, 3))
        pts = inside_run(arc_track(v, th, rad * rng.uniform(.95, 1.05), ln, step=18))
        items.append((path(pts, 1), R[role], w))
    body.append(lum_group(items, t))


def bg_ring(t, rng, defs, body):
    R = t["roles"]
    a, b = t["ring_bg"]
    defs.append(f'<radialGradient id="bg" cx="38%" cy="40%" r="80%"><stop offset="0" stop-color="{a}"/>'
                f'<stop offset="1" stop-color="{b}"/></radialGradient>')
    defs.append(f'<linearGradient id="rg" gradientUnits="userSpaceOnUse" x1="120" y1="680" x2="680" y2="120">'
                f'<stop offset="0" stop-color="{R["emerald"]}"/><stop offset=".55" stop-color="{R["lime"]}"/>'
                f'<stop offset="1" stop-color="{R["sky"]}"/></linearGradient>')
    body.append(f'<rect width="{S}" height="{S}" fill="url(#bg)"/>')
    washes(t, defs, body, strength=.55)
    tr = [(path(inside_run(arc_track((-40, 610), math.radians(-24), 1500, 980, step=50)), 1), R["sky"], 3.4),
          (path(inside_run(arc_track((840, 190), math.radians(158), -1100, 900, step=50)), 1), R["coral"], 3.4)]
    body.append(f'<g opacity=".75">{lum_group(tr, t)}</g>')
    r0 = 300
    body.append('<g fill="none" stroke-linecap="round">'
                f'<circle cx="400" cy="400" r="{r0}" stroke="url(#rg)" stroke-width="16" opacity=".26" filter="url(#b14)"/>'
                f'<circle cx="400" cy="400" r="{r0}" stroke="url(#rg)" stroke-width="7" opacity=".5" filter="url(#b4)"/>'
                f'<circle cx="400" cy="400" r="{r0}" stroke="url(#rg)" stroke-width="3.2" opacity=".9"/>'
                f'<circle cx="400" cy="400" r="{r0 + 16}" stroke="{R["emerald"]}" stroke-width="1.4" opacity=".24"/>'
                f'<circle cx="400" cy="400" r="{r0 - 34}" stroke="{R["emerald"]}" stroke-width="1.2" opacity=".14"/></g>')
    hits, glow = [], []
    n = 48
    for i in range(n):
        ang = 2 * math.pi * i / n + rng.gauss(0, .03)
        r = r0 + rng.gauss(0, 5.5)
        x, y = C + r * math.cos(ang), C + r * math.sin(ang)
        rad = rng.uniform(3.6, 6.2)
        col = R["emerald"] if rng.random() < .62 else (R["lime"] if rng.random() < .6 else R["sky"])
        hits.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rad:.1f}" fill="{col}" opacity="{rng.uniform(.62, 1):.2f}"/>')
        glow.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rad * 2.1:.1f}" fill="{col}"/>')
    for _ in range(6):
        ang, r = rng.uniform(0, 2 * math.pi), rng.uniform(60, 380)
        hits.append(f'<circle cx="{C + r * math.cos(ang):.0f}" cy="{C + r * math.sin(ang):.0f}" '
                    f'r="{rng.uniform(2.4, 3.6):.1f}" fill="{R["coral"]}" opacity=".7"/>')
    body.append(f'<g opacity=".4" filter="url(#b4)">{"".join(glow)}</g>')
    body.append("".join(hits))


def bg_quiet(t, rng, defs, body):
    R = t["roles"]
    body.append(f'<rect width="{S}" height="{S}" fill="{t["base"]}"/>')
    washes(t, defs, body)
    v1, v2 = (-200, 980), (990, -180)
    specs = [(v1, -52, 900, "emerald", 4.8), (v1, -43, -1200, "lime", 4.4), (v1, -35, 1700, "sky", 4.4),
             (v2, 130, 1000, "coral", 4.6), (v2, 143, -900, "coral", 3.8)]
    items = []
    for v, ang, rad, role, w in specs:
        th = math.radians(ang + rng.uniform(-1.5, 1.5))
        items.append((path(inside_run(arc_track(v, th, rad, 1700, step=50)), 1), R[role], w))
    body.append(lum_group(items, t))


BGS = {"A": bg_event, "B": bg_ring, "C": bg_quiet}


def build(bg, mode, seed, rim=False):
    t = THEMES[mode]
    rng = random.Random(seed + ord(bg))
    defs, body = [DEFS_COMMON], []
    BGS[bg](t, rng, defs, body)
    defs.append(f'<radialGradient id="vg" gradientUnits="userSpaceOnUse" cx="400" cy="400" r="420">'
                f'<stop offset=".62" stop-color="{t["vig"]}" stop-opacity="0"/>'
                f'<stop offset="1" stop-color="{t["vig"]}" stop-opacity="{t["vig_a"]}"/></radialGradient>')
    body.append(f'<rect width="{S}" height="{S}" fill="url(#vg)"/>')
    if rim:
        body.append(f'<circle cx="400" cy="400" r="396" fill="none" stroke="{t["rim"]}" stroke-width="5" opacity="{t["rim_a"]}"/>')
    # letters: soft knock-out halo (tracks never touch them), optional glow, then the original text
    body.append(TEXT.format(extra=f' fill="{t["ko"]}" stroke="{t["ko"]}" stroke-width="40" stroke-linejoin="round" '
                                  f'opacity="{t["ko_a"]}" filter="url(#ko)"'))
    if t["letter_glow"]:
        body.append(TEXT.format(extra=f' fill="{t["letters"]}" opacity="{t["letter_glow"]}" filter="url(#b14)"'))
    body.append(TEXT.format(extra=f' fill="{t["letters"]}"'))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}">'
            f'<defs>{"".join(defs)}</defs>{"".join(body)}</svg>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--concept", choices=sorted(BGS), default="A")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out-dir", default=str(pathlib.Path(__file__).resolve().parents[2] / "images"))
    ap.add_argument("--rim", action="store_true", help="add a thin ring at the edge of the disc")
    a = ap.parse_args()
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        s = build(a.concept, mode, a.seed, a.rim)
        (out / f"profile-{mode}.svg").write_text(s, encoding="utf-8")
        print(f"profile-{mode}.svg  {len(s) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
