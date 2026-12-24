"""Efeitos desenhados junto com o herói: rastros de golpe, fogo, vento, folhas, pedra,
cristal e água (arte original do projeto, CC0)."""
import math
import random

from herois_core import Material, add, glow_ramp, lerp, lerp2, mul, polar, ramp
from herois_rig import Z_BACK_FX, Z_FX

E = {
    "fogo": Material("fx_fogo", glow_ramp("fffbe0", "ffc248", "d23a12"), True),
    "fogo2": Material("fx_fogo2", glow_ramp("ffe08a", "ff8a2a", "a82010"), True),
    "vento": Material("fx_vento", glow_ramp("ffffff", "c8fff0", "4ab894"), True),
    "folha": Material("fx_folha", glow_ramp("f6ffc8", "a8f05a", "2e8a2a"), True),
    "terra": Material("fx_terra", glow_ramp("fff0c0", "ffc070", "b8662a"), True),
    "metal": Material("fx_metal", glow_ramp("ffffff", "d8ecff", "6a8ac8"), True),
    "cristal": Material("fx_cristal", glow_ramp("ffffff", "eab8ff", "8a4ac8"), True),
    "agua": Material("fx_agua", glow_ramp("ffffff", "9ae0ff", "2a6ad0"), True),
    "agua2": Material("fx_agua2", glow_ramp("d8f6ff", "5ab0f0", "1a4aa8"), True),
}
ROCK = Material("fx_rocha", ramp("8a6a4a"))
ROCK2 = Material("fx_rocha2", ramp("a88058"))
CRYS = Material("fx_crys_solid", glow_ramp("ffffff", "d8a0ff", "6a2aa8"), True)


def smear(cv, H, prev_pts, cur_pts, element, z=None):
    """Rastro do golpe: meia-lua da área varrida pela arma entre o quadro anterior e este,
    fina na ponta mais antiga e cheia perto da arma, com o fio de fora mais claro.
    prev_pts/cur_pts: listas de (ponta, base) amostradas no tempo (da mais antiga à atual)."""
    pts = prev_pts + cur_pts
    if len(pts) < 2:
        return
    travel = sum(math.dist(pts[i][0], pts[i + 1][0]) for i in range(len(pts) - 1))
    if travel < 6.0:
        return
    m = E.get(element, E["metal"])
    n = len(pts) - 1
    outer = [p[0] for p in pts]
    inner = [lerp2(p[0], p[1], 0.15 + 0.5 * (i / n) ** 0.7) for i, p in enumerate(pts)]
    mid = [lerp2(p, q, 0.45) for p, q in zip(outer, inner)]
    z = Z_FX - 5 if z is None else z
    cv.poly(outer + inner[::-1], m, z, "smear", shade=3, edge=False)
    cv.poly(outer + mid[::-1], m, z + 0.3, "smear_c", shade=5, edge=False)
    for i in range(n):
        k = i / n
        cv.capsule(outer[i], outer[i + 1], 0.4 + 0.4 * k, 0.4 + 0.4 * k, m, z + 0.5, "smear_e", flat=True,
                   bias=2)


def blob(cv, c, r, m, z, part="fx"):
    """Bolha de energia: miolo claro, borda escura (usa a normal como calor)."""
    cv.circle(c, r, m, z, part)


def flame(cv, c, r, m, z, t, seed=0, part="fx"):
    """Labareda: bolha com língua para cima que tremula."""
    rnd = random.Random(seed)
    lean = rnd.uniform(-0.4, 0.4)
    tip = add(c, (lean * r + math.sin(t * 9 + seed) * r * 0.25, -r * (1.6 + rnd.random() * 0.6)))
    cv.capsule(c, tip, r, r * 0.25, m, z, part)


def sparks(cv, center, n, spread, t, color, seed=0, rise=1.0, alpha=230):
    rnd = random.Random(seed)
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.2, 1.0) * spread
        life = (t + rnd.random()) % 1.0
        p = add(center, (math.cos(a) * d * (0.5 + life), math.sin(a) * d * 0.5 - rise * life * spread * 0.8))
        if life < 0.85:
            cv.overlay.append((p[0], p[1], (*color, int(alpha * (1 - life)))))


def slash_arc(cv, center, r, a0, a1, width, m, z, part="arc", ys=1.0):
    """Meia-lua de corte (vento, metal): arco grosso no meio e fino nas pontas."""
    n = 10
    pts_o, pts_i = [], []
    for i in range(n + 1):
        k = i / n
        a = math.radians(lerp(a0, a1, k))
        w = width * math.sin(math.pi * k)
        pts_o.append(add(center, (math.cos(a) * (r + w * 0.5), math.sin(a) * (r + w * 0.5) * ys)))
        pts_i.append(add(center, (math.cos(a) * (r - w * 0.5), math.sin(a) * (r - w * 0.5) * ys)))
    cv.poly(pts_o + pts_i[::-1], m, z, part, shade=3, edge=False)
    for i in range(n):
        cv.capsule(pts_o[i], pts_o[i + 1], 0.5, 0.5, m, z + 0.2, part + "e", flat=True, bias=2)


def leaf(cv, c, ang, size, m, z, part="leaf"):
    d = polar(ang, size)
    p = polar(ang + 90, size * 0.45)
    cv.poly([add(c, mul(d, -1)), add(c, p), add(c, d), add(c, mul(p, -1))], m, z, part, shade=4, edge=False)


def spike(cv, base, h, w, m, z, lean=0.0, part="spike", shade=4):
    tip = add(base, (lean * h, -h))
    cv.poly([add(base, (-w, 0)), add(lerp2(base, tip, 0.5), (-w * 0.6, 0)), tip,
             add(lerp2(base, tip, 0.45), (w * 0.7, 0)), add(base, (w, 0))], m, z, part, shade=shade)
    cv.capsule(lerp2(base, tip, 0.15), lerp2(base, tip, 0.85), 0.5, 0.5, m, z + 0.1, part + "h", flat=True, bias=2)


def rock_pillar(cv, base, h, w, z, t=0.0):
    """Pilar de pedra: blocos empilhados que sobem do chão, com poeira nos pés."""
    if h <= 0.5:
        return
    y = 0.0
    i = 0
    while y < h:
        bh = min(6.0, h - y)
        ww = w * (1.0 - 0.12 * (y / max(h, 1)))
        c = add(base, ((i % 2) * 0.8 - 0.4, -y - bh * 0.5))
        cv.ellipse(c, ww, bh * 0.62 + 0.6, 0.0, ROCK if i % 2 else ROCK2, z + i * 0.01, "pillar")
        y += bh * 0.85
        i += 1
    cv.poly([add(base, (-w * 0.9, -h + 1)), add(base, (0, -h - 3.5)), add(base, (w * 0.9, -h + 1))], ROCK2,
            z + 0.5, "pillar", shade=4)
    for k in range(4):
        cv.circle(add(base, ((k - 1.5) * w * 0.8, -1.0)), 2.0 + (k % 2), ROCK, z + 0.8, "debris")


def wave(cv, base_x, length, height, t, z, m=None, m2=None, curl=1.0):
    """Onda de água que corre para a frente: corpo, crista enrolada e espuma."""
    m = m or E["agua2"]
    m2 = m2 or E["agua"]
    n = 12
    pts_top = []
    for i in range(n + 1):
        k = i / n
        x = base_x + length * k
        hh = height * math.sin(math.pi * min(1.0, k * 1.15)) ** 0.8 if k < 0.87 else height * (1 - k) * 6
        y = -hh + math.sin(t * 8 + k * 6) * 0.8
        pts_top.append((x, y))
    cv.poly([(base_x, 1)] + pts_top + [(base_x + length, 1)], m, z, "wave", shade=3, edge=False)
    # crista
    crest = pts_top[int(n * 0.72)]
    cv.capsule(add(crest, (-length * 0.15, 0)), add(crest, (length * 0.08, height * 0.25 * curl)), height * 0.18,
               height * 0.1, m2, z + 0.5, "crest")
    for i in range(0, n, 2):
        cv.capsule(pts_top[i], pts_top[i + 1], 0.8, 0.8, m2, z + 0.6, "foam", flat=True, bias=2)


def tornado(cv, base, h, w, t, z, m=None):
    """Redemoinho: anéis de vento achatados girando, estreito embaixo e largo em cima."""
    m = m or E["vento"]
    if h < 2:
        return
    rows = 8
    for i in range(rows):
        k = i / (rows - 1)
        y = -h * (0.06 + 0.92 * k)
        r = w * (0.25 + 0.8 * k)
        sway = math.sin(t * 7 + k * 3) * w * 0.2 * k
        a0 = (t * 900 + i * 95) % 360
        width = 3.0 + 2.2 * k
        slash_arc(cv, add(base, (sway, y)), r, a0, a0 + 250, width, m, z + i * 0.05, "ring%d" % i, ys=0.38)
