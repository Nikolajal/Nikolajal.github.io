#!/usr/bin/env python3
"""Seeded generator for the "tracks" art: an ink -> green -> clay wash, a hairline mesh and a few
luminous curves.  It draws the site's page background (images/bg-tracks-dark.svg and
images/bg-tracks-light.svg); build_art.sh holds the parameters of the shipped files.

    gen_band.py --seed 7 --palette image|signature --mode dark|light [--w 1584 --h 396] --out band.svg

The composition (where the bright curves run) is hand-placed in CURVES; the seed only drives
the hairline mesh and a few pixels of jitter on the knots, so the same seed always gives the
same file.
"""
import argparse
import math
import random

# ----------------------------------------------------------------------------- colour helpers


def h2r(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def r2h(c):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in c)


def mix(a, b, t):
    return r2h(tuple(x + (y - x) * t for x, y in zip(h2r(a), h2r(b))))


INK, PAPER = "#2A2929", "#F7F4F2"
GREEN, CORAL, SKY = "#0BDA51", "#FF6B6B", "#AFDBF5"

# role -> colour.  wash_* are the two tints the ink fades into; base is the dark canvas.
PALETTES = {
    "dark": {
        "image": dict(  # sampled from the reference picture
            emerald="#1ED35C", lime="#8DD457", amber="#E3B22E", coral="#EE6E5A",
            wash_green="#2F5232", wash_clay="#6E4C40", base="#1D1F1B", wash_olive="#42563A"),
        "signature": dict(  # the Coolors palette only (Green, Coral, Sky)
            emerald=GREEN, lime=mix(GREEN, SKY, .5), amber=SKY, coral=CORAL,
            wash_green=mix(INK, GREEN, .20), wash_clay=mix(INK, CORAL, .30), base="#1E1D1D",
            wash_olive=mix(mix(INK, GREEN, .20), mix(INK, CORAL, .30), .45)),
    },
    "light": {  # deepened tones so the lines hold up on paper (#F7F4F2)
        "image": dict(
            emerald="#0BA049", lime="#5C9A2A", amber="#C28800", coral="#E5533F",
            wash_green="#D5E8D8", wash_clay="#F0D9D2", base=PAPER, wash_olive="#E4E6CF"),
        "signature": dict(
            emerald="#0BA049", lime="#2A9A82", amber="#3B8CC2", coral="#EE5253",
            wash_green="#D5ECDD", wash_clay="#F5D6D6", base=PAPER, wash_olive="#E3E8DA"),
    },
}

# ----------------------------------------------------------------------------- composition
# Canvas 1584 x 396.  Knots run past the edges so every curve enters and leaves the frame.
# (name, role, core width, left-fade (x_from, x_to, alpha_at_x_from), knots)
CURVES = [
    ("A", "emerald", 1.7, None,
     [(205, -30), (300, -6), (420, 16), (540, 66), (650, 152), (740, 222), (850, 292),
      (960, 344), (1060, 378), (1170, 410), (1230, 430)]),
    ("B", "lime", 1.6, (0, 420, .22),
     [(-30, 118), (60, 150), (150, 152), (240, 126), (330, 93), (410, 80), (500, 92), (600, 128),
      (700, 170), (790, 206), (870, 215), (950, 205), (1040, 175), (1130, 150), (1230, 144),
      (1340, 150), (1460, 162), (1584, 172), (1640, 176)]),
    ("C", "amber", 1.6, (330, 620, .35),
     [(360, 430), (430, 380), (520, 330), (620, 282), (720, 238), (790, 205), (870, 168),
      (960, 120), (1050, 78), (1130, 50), (1220, 30), (1320, 20), (1440, 14), (1584, 12),
      (1650, 12)]),
    ("D1", "coral", 1.6, None,
     [(440, -30), (480, -4), (540, 22), (610, 38), (680, 32), (740, 12), (800, -12)]),
    ("D2", "coral", 1.6, None,
     [(980, -30), (1060, 12), (1130, 46), (1230, 82), (1340, 112), (1450, 142), (1530, 155),
      (1584, 157), (1650, 156)]),
    ("E", "emerald", 1.7, (560, 760, .45),
     [(560, 430), (640, 402), (740, 382), (850, 360), (950, 343), (1050, 318), (1130, 280),
      (1190, 235), (1250, 205), (1320, 188), (1390, 187), (1470, 196), (1560, 220), (1640, 240)]),
]

# how much of the mesh follows each curve, and which colour it takes (share of ghosts)
GHOST_WEIGHTS = {"A": 1.2, "B": 1.3, "C": 1.1, "D1": .25, "D2": .7, "E": 1.1}


# ----------------------------------------------------------------------------- path helpers
def cr_path(pts, prec=0, tension=1.0):
    """Catmull-Rom through pts, as 'M..c..' with relative cubic segments."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    f = (lambda v: f"{v:.{prec}f}".rstrip("0").rstrip(".") if prec else f"{round(v)}")
    cur = (round(pts[0][0], prec), round(pts[0][1], prec))
    d = f"M{f(cur[0])},{f(cur[1])}"
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6 * tension, p1[1] + (p2[1] - p0[1]) / 6 * tension)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6 * tension, p2[1] - (p3[1] - p1[1]) / 6 * tension)
        end = (round(p2[0], prec), round(p2[1], prec))
        rel = lambda q: f"{f(q[0] - cur[0])},{f(q[1] - cur[1])}"
        d += f"c{rel(c1)} {rel(c2)} {rel(end)}"
        cur = end
    return d


def thin(knots, keep=3):
    """Every `keep`-th knot, always including the last: a smoothed copy for the mesh."""
    out = knots[::keep]
    if out[-1] != knots[-1]:
        out.append(knots[-1])
    return out


def build(seed, palette, mode, W, H, curve_gain=1.0, mesh_gain=1.0, wash_gain=1.0, base=None):
    rng = random.Random(seed)
    pal = dict(PALETTES[mode][palette])
    if base:
        pal["base"] = base
    dark = mode == "dark"
    sx = W / 1584.0
    sy = H / 396.0

    # ---- jitter the knots a little (same seed -> same file)
    curves = []
    for name, role, width, fade, knots in CURVES:
        k = [(x + rng.uniform(-5, 5), y + rng.uniform(-5, 5)) for x, y in knots]
        k.sort(key=lambda q: q[0])
        k = [(x * sx, y * sy) for x, y in k]
        if fade:
            fade = (fade[0] * sx, fade[1] * sx, fade[2])
        curves.append((name, role, width, fade, k))

    defs, body = [], []

    # ---- background wash: base, green glow (top centre), clay glow (right edge); linear fall-off
    def glow(gid, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * sx, cy * sy, rx * sx, ry * sy
        defs.append(
            f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{cx:.0f}" cy="{cy:.0f}" r="{rx:.0f}" '
            f'gradientTransform="translate({cx:.0f} {cy:.0f}) scale(1 {ry / rx:.3f}) translate({-cx:.0f} {-cy:.0f})">'
            f'<stop offset="0" stop-color="{col}" stop-opacity="{wash_gain}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
    glow("wg", 930, 60, 800, 700, pal["wash_green"])
    glow("wo", 1300, 60, 560, 520, pal["wash_olive"])
    glow("wc", 1584, 300, 620, 430, pal["wash_clay"])
    body.append(f'<rect width="{W}" height="{H}" fill="{pal["base"]}"/>')
    body.append(f'<rect width="{W}" height="{H}" fill="url(#wg)"/>')
    body.append(f'<rect width="{W}" height="{H}" fill="url(#wo)"/>')
    body.append(f'<rect width="{W}" height="{H}" fill="url(#wc)"/>')

    # ---- hairline mesh (ghost copies of the bright curves + a few long chords), faded on the left
    defs.append(
        f'<linearGradient id="mf" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="0">'
        f'<stop offset="0" stop-color="#000"/><stop offset=".13" stop-color="#000"/>'
        f'<stop offset=".44" stop-color="#fff"/><stop offset="1" stop-color="#fff"/></linearGradient>')
    defs.append(f'<mask id="mm"><rect width="{W}" height="{H}" fill="url(#mf)"/></mask>')

    role_w = {"emerald": .24, "lime": .18, "amber": .36, "coral": .22}
    roles = list(role_w)
    groups = {}  # (role, alpha, width) -> [d, ...]

    def put(role, alpha, width, d):
        groups.setdefault((role, alpha, width), []).append(d)

    names = [c[0] for c in curves]
    weights = [GHOST_WEIGHTS[n] for n in names]
    alpha_levels = (0.07, 0.11, 0.17) if dark else (0.10, 0.16, 0.24)
    n_ghost, n_chord = 230, 260
    for _ in range(n_ghost):
        name, role, _w, _f, k = rng.choices(curves, weights)[0]
        base = thin(k, keep=4)
        theta = rng.gauss(0, 0.11)
        px = rng.uniform(450, 1350) * sx
        py = sum(y for _, y in base) / len(base)
        s = rng.uniform(.55, 1.6)
        dx, dy = rng.gauss(0, 90) * sx, rng.gauss(0, 55) * sy
        flip = rng.random() < .22
        ct, st = math.cos(theta), math.sin(theta)
        pts = []
        for x, y in base:
            y = py + s * (y - py)
            if flip:
                y = H - y
            rx, ry = x - px, y - py
            pts.append((px + rx * ct - ry * st + dx, py + rx * st + ry * ct + dy))
        if rng.random() < .6:  # mesh takes its base curve's colour 60% of the time
            r = role
        else:
            r = rng.choices(roles, [role_w[q] for q in roles])[0]
        put(r, rng.choice(alpha_levels), 0.6 if rng.random() < .75 else 0.9, cr_path(pts))
    for _ in range(n_chord):
        x1 = rng.uniform(150, 1750) * sx
        y1 = rng.uniform(-40, 440) * sy
        ang = rng.gauss(-0.02, 0.28)
        ln = rng.uniform(380, 950) * sx
        mid = ln * rng.uniform(.4, .6)
        bow = rng.gauss(0, 26)
        nx, ny = -math.sin(ang), math.cos(ang)
        pts = [(x1, y1),
               (x1 + mid * math.cos(ang) + nx * bow, y1 + mid * math.sin(ang) * sy / sx + ny * bow),
               (x1 + ln * math.cos(ang), y1 + ln * math.sin(ang) * sy / sx)]
        r = rng.choices(roles, [role_w[q] for q in roles])[0]
        put(r, rng.choice(alpha_levels), 0.6, cr_path(pts))

    mesh = [f'<g mask="url(#mm)" opacity="{mesh_gain}" fill="none" stroke-linecap="round">']
    for (role, alpha, width), ds in sorted(groups.items()):
        mesh.append(f'<g stroke="{pal[role]}" stroke-opacity="{alpha}" stroke-width="{width}">'
                    + "".join(f'<path d="{d}"/>' for d in ds) + "</g>")
    mesh.append("</g>")
    body.append("".join(mesh))

    # ---- luminous curves: halo, glow, core, highlight
    defs.append(f'<filter id="g7" filterUnits="userSpaceOnUse" x="-60" y="-60" width="{W + 120}" height="{H + 120}">'
                f'<feGaussianBlur stdDeviation="7"/></filter>')
    defs.append(f'<filter id="g2" filterUnits="userSpaceOnUse" x="-60" y="-60" width="{W + 120}" height="{H + 120}">'
                f'<feGaussianBlur stdDeviation="1.8"/></filter>')
    halo_a, glow_a = (.20, .36) if dark else (.16, .30)
    curve_svg = []
    for name, role, width, fade, k in curves:
        col = pal[role]
        if fade:
            x0, x1, a0 = fade
            defs.append(
                f'<linearGradient id="f{name}" gradientUnits="userSpaceOnUse" x1="{x0:.0f}" y1="0" x2="{x1:.0f}" y2="0">'
                f'<stop offset="0" stop-color="{col}" stop-opacity="{a0}"/>'
                f'<stop offset="1" stop-color="{col}"/></linearGradient>')
            stroke = f"url(#f{name})"
        else:
            stroke = col
        d = cr_path(k, prec=1)
        hi = mix(col, "#FFFFFF", .45) if dark else mix(col, "#FFFFFF", .30)
        curve_svg.append(
            f'<path d="{d}" stroke="{stroke}" stroke-width="{width * 3.4:.1f}" opacity="{halo_a}" filter="url(#g7)"/>'
            f'<path d="{d}" stroke="{stroke}" stroke-width="{width * 1.5:.1f}" opacity="{glow_a}" filter="url(#g2)"/>'
            f'<path d="{d}" stroke="{stroke}" stroke-width="{width}"/>'
            f'<path d="{d}" stroke="{hi}" stroke-width=".6" opacity=".38"/>')
    body.append(f'<g opacity="{curve_gain}" fill="none" stroke-linecap="round" stroke-linejoin="round">' + "".join(curve_svg) + "</g>")

    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'preserveAspectRatio="xMidYMid slice"><defs>{"".join(defs)}</defs>{"".join(body)}</svg>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--palette", choices=("image", "signature"), default="image")
    ap.add_argument("--mode", choices=("dark", "light"), default="dark")
    ap.add_argument("--w", type=int, default=1584)
    ap.add_argument("--h", type=int, default=396)
    ap.add_argument("--curve-gain", type=float, default=1.0, help="opacity of the luminous curves (and their glow)")
    ap.add_argument("--mesh-gain", type=float, default=1.0, help="opacity of the hairline mesh")
    ap.add_argument("--wash-gain", type=float, default=1.0, help="peak opacity of the green/clay washes")
    ap.add_argument("--base", default=None, help="override the canvas base colour (page backgrounds use a deeper ink)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    svg = build(a.seed, a.palette, a.mode, a.w, a.h, a.curve_gain, a.mesh_gain, a.wash_gain, a.base)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(f"wrote {a.out}: {len(svg) / 1024:.1f} KB, seed={a.seed} palette={a.palette} mode={a.mode} {a.w}x{a.h}")


if __name__ == "__main__":
    main()
