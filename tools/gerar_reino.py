"""Gera a arte do cenário padrão do Elementals: o reino medieval invadido pela Ferrugem.

Dois cenários, com arte original feita em código (sem pacote de terceiros), no mesmo
estilo dos heróis (pixel art de fantasia, sombreado de cima à esquerda, contorno escuro
quente e cores um pouco apagadas):

    python3 tools/gerar_reino.py              # gera os dois
    python3 tools/gerar_reino.py vila         # só a fase 1

    vila/          Fase 1, Vila de Pedravale: fim de tarde, rua de pedra, casas de enxaimel,
                   mercado, poço, estátua e o templo dos elementos ao fundo.
    campo_ferro/   Fase 2, Cemitério de Ferro: campo de batalha antigo à noite, espadas
                   fincadas, armaduras enferrujadas, túmulos, árvores mortas e fogueiras.

Cada pasta tem: bg_1..4.png (céu + 3 camadas), chao.png (rua, emenda nos 4 lados),
chao_fundo.png (o chão atrás da rua), borda.png (meio-fio entre os dois), props/*.png,
barril.png e caixa.png (quebráveis). As sementes são fixas.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from pixel import (Mask, bayer, clumps, col, fbm, mix, noise, outline, over, pad, pal, ramp, save, shade,
                   specks, trim)
from gerar_cenarios import clouds, hash_str, ridge

ROOT = os.path.join(os.path.dirname(__file__), "..", "assets", "scenery", "biomas")
BG_W, BG_H = 960, 360
LINE = "1c1216"          # contorno dos objetos (marrom quase preto, como nos heróis)
LINE_NIGHT = "0e0c16"

# --- Paletas (escuro -> claro) -------------------------------------------------
WOOD = pal("2e1c14", "4a2e1e", "6a4228", "8a5a36", "a8774a", "c49a68")
WOOD_GREY = pal("26201e", "3a302c", "524440", "6c5c54", "8a786c")
PLASTER = pal("6e6052", "948470", "b6a68a", "d2c4a4", "e8dcc0")
TIMBER = pal("24160f", "3a2418", "523422")
ROOF_RED = pal("3a1616", "5c2420", "7e3428", "a04a34", "bc6a48", "d08a60")
ROOF_SLATE = pal("1e2232", "2e3448", "424a64", "5a6682", "7884a0")
STONE = pal("2c2c36", "44465a", "5e6276", "7c8294", "9ca2b2", "bcc2cc")
STONE_WARM = pal("3a322e", "564a42", "726254", "8e7c68", "aa9880", "c6b69a")
GRASS = pal("1e3424", "2c4a2c", "3e6432", "567e3a", "72983e", "92b04c")
LEAF = pal("16281e", "203e26", "2e562e", "447034", "5e8c3a", "80a848")
IRON = pal("1c1c24", "2e3040", "464a5e", "686e84", "9298aa", "c4c8d2")
RUST = pal("2a1812", "44281c", "603a26", "7c5030", "96683c", "ae8450")
CLOTH_RED = pal("3e1418", "6a2026", "922e30", "b8463c", "d46a4e")
CLOTH_BLUE = pal("161e3a", "22345e", "325088", "4a70aa", "6e92c4")
CLOTH_GREEN = pal("142a1e", "1e4430", "2c6040", "40805a", "62a074")
CLOTH_CREAM = pal("6a5a44", "8e7c60", "b4a080", "d4c4a0", "ece0c2")
GOLD = pal("4a3010", "7a5418", "a87a22", "d4a636", "f0d070")
GLOW = pal("6a3a12", "b0661c", "e89a30", "ffc456", "ffe8a0")
HAY = pal("4e3a16", "7a5a22", "a07c30", "c4a044", "dcc070")
BONE = pal("4a4236", "746a58", "a09684", "c8bea8", "e4dcc8")
FLOWERS = [col("e05a5a"), col("f0c040"), col("e8e0f0"), col("b070e0"), col("60a0f0")]

# Cores dos 8 elementos (bandeiras e cristais do templo).
ELEMENTS = {
    "fogo": CLOTH_RED, "agua": CLOTH_BLUE, "folha": CLOTH_GREEN,
    "vento": pal("3a4a4a", "5a7270", "7e9a96", "a4c0b8", "cce0d6"),
    "terra": pal("3a2414", "5e3a1e", "84562a", "a87a3e", "c89c58"),
    "metal": pal("262834", "3e4252", "5e6476", "868ea0", "b4bac8"),
    "cristal": pal("2a1a44", "44306e", "6a4a9e", "9472c8", "c0a2e8"),
    "gelo": pal("1e3a52", "2e5a7a", "4a86a8", "7ab4d0", "b4e0f0"),
}


def rng_for(name):
    return np.random.default_rng(hash_str(name))


def finish(rgba, line=LINE):
    return outline(pad(rgba, 1), col(line))


def surface(mask, palette, rng, base=0.6, side=0.18, vert=0.0, grain=0.18, grain_size=(3, 3), ox=0, oy=0):
    """Superfície plana iluminada da esquerda: degradê leve + ruído, em faixas pontilhadas."""
    h, w = mask.shape
    xs = np.linspace(1, -1, w)[None, :]
    ys = np.linspace(1, -1, h)[:, None]
    t = base + side * xs + vert * ys
    if grain:
        t = t + (noise(w, h, max(2, w // grain_size[0]), max(2, h // grain_size[1]), rng) - 0.5) * grain * 2
    out = ramp(np.clip(t, 0, 1), palette, ox, oy).copy()
    out[~mask] = 0
    return out


def paint(dst, mask, color):
    dst[mask] = color
    return dst


def rect_mask(w, h, x0, y0, x1, y1):
    m = np.zeros((h, w), bool)
    m[max(0, int(y0)):max(0, int(y1)), max(0, int(x0)):max(0, int(x1))] = True
    return m


# =============================================================================
# Peças de madeira e pedra
# =============================================================================

def barrel(w, h, wood=WOOD, hoop=IRON, rng=None, lid=True):
    def prof(t):
        return (w / 2 - 1) * (0.84 + 0.16 * math.sin(math.pi * t))
    from pixel import lathe
    mask = lathe(w, h, prof)
    out = shade(mask, wood, cyl=True, ambient=0.22)
    # aduelas
    for x in range(3, w - 2, 5):
        col_mask = np.zeros_like(mask)
        col_mask[:, x] = True
        out[col_mask & mask] = wood[1]
    for yy in (2, h // 2 - 1, h - 5):
        band = rect_mask(w, h, 0, yy, w, yy + 2) & mask
        g = ramp(np.tile(np.linspace(0.95, 0.15, w), (h, 1)), hoop)
        out[band] = g[band]
    if lid:
        top = Mask(w, h).ellipse(2, 0, w - 3, 4).get() & mask
        out[top] = wood[4]
        out[Mask(w, h).ellipse(4, 1, w - 5, 3).get() & mask] = wood[3]
    return finish(out)


def crate(w, h, wood=WOOD, rng=None, cross=True):
    out = np.zeros((h, w, 4), np.uint8)
    face = rect_mask(w, h, 0, 0, w, h)
    out[:] = surface(face, wood, rng, base=0.55, side=0.14, grain=0.12, grain_size=(w, 2))
    ph = h / 3
    for i in range(1, 3):
        out[int(i * ph)] = wood[1]
    frame = rect_mask(w, h, 0, 0, 3, h) | rect_mask(w, h, w - 3, 0, w, h) | rect_mask(w, h, 0, 0, w, 3) | rect_mask(w, h, 0, h - 3, w, h)
    out[frame] = surface(frame, wood, rng, base=0.75, side=0.12, grain=0.05)[frame]
    if cross:
        b = Mask(w, h).line([(3, h - 4), (w - 4, 3)], 3).get()
        out[b] = surface(b, wood, rng, base=0.72, side=0.1, grain=0.05)[b]
    # pregos
    for x, y in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
        out[y, x] = IRON[4]
    return finish(out)


def crate_stack(rng):
    a = crate(30, 26, rng=rng)
    b = crate(26, 22, rng=rng, cross=False)
    c = crate(22, 20, rng=rng)
    w = a.shape[1] + b.shape[1] - 4
    h = a.shape[0] + c.shape[0] - 1
    out = np.zeros((h, w, 4), np.uint8)
    over(out, a, 0, h - a.shape[0])
    over(out, b, a.shape[1] - 4, h - b.shape[0])
    over(out, c, 4, 0)
    return out


def barrel_group(rng):
    a = barrel(22, 30, rng=rng)
    b = barrel(22, 30, rng=rng)
    c = barrel(20, 27, rng=rng)
    w = 46
    h = 30 + 24
    out = np.zeros((h, w, 4), np.uint8)
    over(out, a, 0, h - a.shape[0])
    over(out, b, 22, h - b.shape[0])
    over(out, c, 12, 0)
    return out


def sacks(rng, palette=CLOTH_CREAM):
    out = np.zeros((30, 40, 4), np.uint8)
    for (x, y, w, h) in ((0, 10, 22, 20), (16, 12, 22, 18), (8, 0, 20, 18)):
        m = Mask(w, h)
        m.ellipse(0, h * 0.25, w - 1, h - 1)
        m.poly([(w * 0.3, h * 0.35), (w * 0.4, 0), (w * 0.6, 0), (w * 0.7, h * 0.35)])
        mask = m.get()
        s = shade(mask, palette, ambient=0.3, soft=1.0)
        tie = rect_mask(w, h, w * 0.36, h * 0.12, w * 0.64, h * 0.2) & mask
        s[tie] = WOOD[2]
        over(out, s, x, y)
    return finish(trim(out))


def hay_bale(rng):
    w, h = 40, 26
    m = Mask(w, h).rect(0, 4, w - 1, h - 1).ellipse(0, 0, w - 1, 9).get()
    out = surface(m, HAY, rng, base=0.6, side=0.2, vert=0.1, grain=0.22, grain_size=(1, 3))
    # palhas
    for _ in range(70):
        x, y = rng.integers(1, w - 1), rng.integers(2, h - 3)
        if m[y, x]:
            out[y:y + 2, x] = HAY[int(rng.integers(0, 2)) if rng.random() < 0.5 else 4]
    for x in (11, 28):
        band = rect_mask(w, h, x, 3, x + 2, h) & m
        out[band] = WOOD[1]
    top = Mask(w, h).ellipse(1, 0, w - 2, 7).get() & m
    out[top] = surface(top, HAY, rng, base=0.85, side=0.1, grain=0.15)[top]
    return finish(out)


def fence(rng, w=56, h=26, wood=WOOD):
    out = np.zeros((h, w, 4), np.uint8)
    posts = list(range(1, w - 4, 11))
    for x in posts:
        m = Mask(w, h).poly([(x, 4), (x + 2, 0), (x + 4, 4), (x + 4, h - 1), (x, h - 1)]).get()
        out[m] = surface(m, wood, rng, base=0.6, side=0.25, grain=0.1)[m]
    for y in (7, 16):
        rail = Mask(w, h).rect(0, y + rng.integers(-1, 2), w - 1, y + 3).get()
        r = surface(rail, wood, rng, base=0.5, side=0.15, vert=0.15, grain=0.15, grain_size=(8, 2))
        out[rail] = r[rail]
    return finish(out)


def cart(rng):
    w, h = 64, 40
    out = np.zeros((h, w, 4), np.uint8)
    body = Mask(w, h).poly([(2, 8), (w - 10, 8), (w - 8, 26), (4, 26)]).get()
    out[body] = surface(body, WOOD, rng, base=0.55, side=0.2, grain=0.12, grain_size=(w, 3))[body]
    for y in (13, 19):
        out[rect_mask(w, h, 3, y, w - 9, y + 1) & body] = WOOD[1]
    out[rect_mask(w, h, 2, 8, w - 9, 10) & body] = WOOD[4]
    # carga: feno
    load = Mask(w, h).ellipse(4, 0, w - 12, 14).get() & ~body
    out[load] = surface(load, HAY, rng, base=0.65, side=0.2, grain=0.25, grain_size=(1, 3))[load]
    # varal
    shaft = Mask(w, h).line([(w - 10, 22), (w - 1, 26)], 2).get()
    out[shaft] = WOOD[3]
    # roda
    wheel = Mask(w, h).circle(22, 29, 10).get()
    hub = Mask(w, h).circle(22, 29, 7).get()
    ring = wheel & ~hub
    out[ring] = shade(wheel, WOOD, ambient=0.25)[ring]
    for a in range(0, 360, 45):
        sp = Mask(w, h).line([(22, 29), (22 + math.cos(math.radians(a)) * 7, 29 + math.sin(math.radians(a)) * 7)], 1).get()
        out[sp] = WOOD[2]
    out[Mask(w, h).circle(22, 29, 2).get()] = IRON[3]
    return finish(out)


def well(rng):
    w, h = 50, 62
    out = np.zeros((h, w, 4), np.uint8)
    # base de pedra (cilindro)
    base = Mask(w, h).rect(3, 36, w - 4, h - 1).ellipse(3, 31, w - 4, 41).get()
    out[base] = shade(base, STONE, cyl=True, ambient=0.25)[base]
    stones(out, base, rng, STONE, 6, 5, y0=36)
    rim = Mask(w, h).ellipse(3, 31, w - 4, 41).get()
    out[rim] = STONE[4]
    out[Mask(w, h).ellipse(8, 33, w - 9, 39).get()] = STONE[0]
    # postes e telhadinho
    for x in (6, w - 9):
        p = rect_mask(w, h, x, 10, x + 3, 36)
        out[p] = surface(p, WOOD, rng, base=0.55, side=0.3, grain=0.05)[p]
    beam = rect_mask(w, h, 6, 18, w - 6, 20)
    out[beam] = WOOD[2]
    rope = rect_mask(w, h, w // 2, 20, w // 2 + 1, 30)
    out[rope] = HAY[2]
    bucket = Mask(w, h).poly([(w // 2 - 4, 28), (w // 2 + 4, 28), (w // 2 + 3, 34), (w // 2 - 3, 34)]).get()
    out[bucket] = WOOD[3]
    roof = Mask(w, h).poly([(0, 14), (w // 2, 0), (w - 1, 14), (w - 3, 16), (2, 16)]).get()
    out[roof] = tiles(roof, ROOF_RED, rng, 4, 3)[roof]
    return finish(out)


def stones(out, mask, rng, palette, sw, sh, y0=0):
    """Pedras assentadas (fileiras com junta desencontrada) dentro da máscara."""
    h, w = mask.shape
    for r, y in enumerate(range(y0, h, sh)):
        off = (r % 2) * sw // 2
        for x in range(-off, w, sw):
            cell = rect_mask(w, h, x + 1, y + 1, x + sw - 1, y + sh - 1) & mask
            if cell.any():
                tone = 0.45 + rng.random() * 0.35
                light = rect_mask(w, h, x + 1, y + 1, x + sw - 1, y + 2) & cell
                out[cell] = ramp(np.full((h, w), tone), palette)[cell]
                out[light] = ramp(np.full((h, w), min(1, tone + 0.25)), palette)[light]
            out[rect_mask(w, h, x, y, x + 1, y + sh) & mask] = palette[0]
        out[rect_mask(w, h, 0, y, w, y + 1) & mask] = palette[0]


def tiles(mask, palette, rng, tw, th, ox=0):
    """Telhas em fileiras: cada telha com o alto claro e a base escura."""
    h, w = mask.shape
    out = np.zeros((h, w, 4), np.uint8)
    ys = np.arange(h)[:, None] * np.ones((1, w))
    xs = np.ones((h, 1)) * np.arange(w)[None, :]
    row = (ys // th).astype(int)
    xo = xs + (row % 2) * (tw // 2) + ox
    inside_y = (ys % th) / th
    t = 0.75 - inside_y * 0.5
    t = t + (np.linspace(0.12, -0.12, w)[None, :])
    t = t + (noise(w, h, max(2, w // 6), max(2, h // 6), rng) - 0.5) * 0.25
    edge = (xo % tw) < 1
    t = np.where(edge, 0.1, t)
    out[:] = ramp(np.clip(t, 0, 1), palette)
    out[~mask] = 0
    return out


def lamp_post(rng):
    w, h = 18, 64
    out = np.zeros((h, w, 4), np.uint8)
    pole = rect_mask(w, h, 7, 14, 10, h - 3)
    out[pole] = surface(pole, IRON, rng, base=0.45, side=0.4, grain=0.0)[pole]
    base = rect_mask(w, h, 5, h - 4, 13, h)
    out[base] = IRON[2]
    cage = Mask(w, h).poly([(4, 4), (13, 4), (12, 14), (5, 14)]).get()
    out[cage] = GLOW[3]
    out[Mask(w, h).ellipse(6, 6, 11, 12).get()] = GLOW[4]
    for x in (4, 8, 12):
        out[rect_mask(w, h, x, 4, x + 1, 14) & cage] = IRON[1]
    cap = Mask(w, h).poly([(3, 4), (8, 0), (9, 0), (14, 4)]).get()
    out[cap] = IRON[3]
    return finish(out)


def banner_pole(rng, palette, w=20, h=70):
    out = np.zeros((h, w, 4), np.uint8)
    pole = rect_mask(w, h, 2, 2, 4, h)
    out[pole] = WOOD[2]
    out[rect_mask(w, h, 1, 0, 5, 2)] = GOLD[3]
    bar = rect_mask(w, h, 2, 6, w - 1, 8)
    out[bar] = WOOD[3]
    flag = Mask(w, h).poly([(5, 8), (w - 2, 8), (w - 2, 38), (12, 33), (5, 38)]).get()
    xs = np.linspace(0, 1, w)[None, :]
    t = 0.6 + 0.25 * np.sin(xs * 9 + np.linspace(0, 1, h)[:, None] * 2) - np.linspace(0, 0.2, h)[:, None]
    out[flag] = ramp(np.clip(t, 0, 1) * np.ones((h, w)), palette)[flag]
    # emblema: losango dourado
    em = Mask(w, h).poly([(12, 14), (15, 19), (12, 24), (9, 19)]).get()
    out[em] = GOLD[3]
    return finish(out)


def market_stall(rng, cloth=CLOTH_RED, goods="frutas"):
    w, h = 74, 62
    out = np.zeros((h, w, 4), np.uint8)
    # postes
    for x in (3, w - 7):
        p = rect_mask(w, h, x, 12, x + 3, h)
        out[p] = surface(p, WOOD, rng, base=0.55, side=0.3, grain=0.05)[p]
    # balcão
    counter = rect_mask(w, h, 1, 38, w - 1, h)
    out[counter] = surface(counter, WOOD, rng, base=0.5, side=0.18, grain=0.15, grain_size=(w, 3))[counter]
    for y in (45, 52):
        out[rect_mask(w, h, 1, y, w - 1, y + 1)] = WOOD[1]
    out[rect_mask(w, h, 1, 38, w - 1, 40)] = WOOD[4]
    # mercadoria
    if goods == "frutas":
        for i in range(14):
            x = 6 + (i % 7) * 9 + rng.integers(-1, 2)
            y = 31 + (i // 7) * 4
            c = [CLOTH_RED, GOLD, CLOTH_GREEN][i % 3]
            m = Mask(w, h).circle(x, y, 3).get()
            out[m] = shade(m, c, ambient=0.35, soft=0.3)[m]
    else:
        for i in range(6):
            x = 5 + i * 11
            m = Mask(w, h).poly([(x, 37), (x + 8, 37), (x + 7, 27), (x + 1, 27)]).get()
            out[m] = shade(m, [WOOD_GREY, STONE, ROOF_RED][i % 3], cyl=True, ambient=0.3)[m]
    # toldo listrado
    awn = Mask(w, h).poly([(0, 14), (6, 2), (w - 7, 2), (w - 1, 14)]).get()
    stripe = ((np.arange(w)[None, :] // 8) % 2 == 0) * np.ones((h, 1), bool)
    a1 = surface(awn, cloth, rng, base=0.62, side=0.15, vert=0.15, grain=0.05)
    a2 = surface(awn, CLOTH_CREAM, rng, base=0.7, side=0.15, vert=0.15, grain=0.05)
    out[awn & stripe] = a1[awn & stripe]
    out[awn & ~stripe] = a2[awn & ~stripe]
    # franja recortada
    for x in range(0, w, 8):
        sc = Mask(w, h).poly([(x, 14), (x + 8, 14), (x + 4, 19)]).get()
        out[sc] = (cloth if (x // 8) % 2 == 0 else CLOTH_CREAM)[1]
    return finish(out)


def flower_box(rng):
    w, h = 34, 22
    out = np.zeros((h, w, 4), np.uint8)
    box = rect_mask(w, h, 0, 11, w, h)
    out[box] = surface(box, WOOD, rng, base=0.5, side=0.2, grain=0.1)[box]
    out[rect_mask(w, h, 0, 11, w, 13)] = WOOD[4]
    leaf = clumps(w, 14, rng, r=3.0, density=0.18)
    lm = np.zeros((h, w), bool)
    lm[:13] = leaf[:13] > 0.2
    lm[:3, :3] = lm[:3, -3:] = False
    out[lm & ~box] = shade(lm, LEAF, bump=np.pad(leaf, ((0, h - 14), (0, 0)))[:h], bump_amt=0.5, ambient=0.3, soft=0.3)[lm & ~box]
    for _ in range(9):
        x, y = rng.integers(2, w - 2), rng.integers(1, 10)
        if lm[y, x]:
            c = FLOWERS[int(rng.integers(0, len(FLOWERS)))]
            out[y:y + 2, x:x + 2] = c
    return finish(out)


def bench(rng):
    w, h = 44, 20
    out = np.zeros((h, w, 4), np.uint8)
    seat = rect_mask(w, h, 0, 6, w, 10)
    out[seat] = surface(seat, WOOD, rng, base=0.6, side=0.2, vert=0.2, grain=0.1, grain_size=(w, 2))[seat]
    back = rect_mask(w, h, 2, 0, w - 2, 3)
    out[back] = WOOD[3]
    for x in (3, w - 6):
        leg = rect_mask(w, h, x, 3, x + 3, h)
        out[leg & ~seat] = WOOD[1]
    return finish(out)


def signpost(rng):
    w, h = 34, 52
    out = np.zeros((h, w, 4), np.uint8)
    pole = rect_mask(w, h, 15, 4, 19, h)
    out[pole] = surface(pole, WOOD, rng, base=0.5, side=0.3, grain=0.05)[pole]
    for y, d in ((8, 1), (20, -1)):
        if d > 0:
            arrow = Mask(w, h).poly([(4, y), (w - 6, y), (w - 1, y + 4), (w - 6, y + 8), (4, y + 8)]).get()
        else:
            arrow = Mask(w, h).poly([(5, y + 4), (10, y), (w - 3, y), (w - 3, y + 8), (10, y + 8)]).get()
        out[arrow] = surface(arrow, WOOD, rng, base=0.7, side=0.15, grain=0.12, grain_size=(w, 2))[arrow]
        out[rect_mask(w, h, 9, y + 3, w - 9, y + 4) & arrow] = WOOD[1]
        out[rect_mask(w, h, 9, y + 5, w - 12, y + 6) & arrow] = WOOD[1]
    return finish(out)


def pumpkins(rng):
    w, h = 36, 18
    out = np.zeros((h, w, 4), np.uint8)
    pump = pal("4a1e0c", "7a3410", "a85218", "d07a26", "e8a040")
    for (x, y, r) in ((8, 10, 8), (24, 11, 7), (16, 6, 6)):
        m = Mask(w, h).ellipse(x - r, y - r * 0.8, x + r, y + r * 0.8).get()
        s = shade(m, pump, ambient=0.3, soft=0.6)
        for dx in (-r // 2, 0, r // 2):
            s[rect_mask(w, h, x + dx, 0, x + dx + 1, h) & m] = pump[1]
        out[m] = s[m]
        out[rect_mask(w, h, x, y - r + 1, x + 2, y - r + 4)] = LEAF[3]
    return finish(trim(out))


def tuft(w, h, palette, rng, blades=7, flowers=None, line=LINE):
    m = Mask(w, h)
    for i in range(blades):
        x = rng.uniform(1, w - 2)
        lean = rng.uniform(-w * 0.3, w * 0.3)
        tip = (x + lean, rng.uniform(0, h * 0.4))
        m.poly([(x - 1.5, h - 1), (x + 1.5, h - 1), tip])
    mask = m.get()
    t = np.linspace(1, 0.2, h)[:, None] * np.ones((1, w))
    rgba = ramp(t, palette).copy()
    rgba[~mask] = 0
    if flowers is not None:
        for _ in range(int(rng.integers(2, 4))):
            ys, xs = np.where(mask[: h // 2])
            if len(xs):
                k = rng.integers(len(xs))
                y, x = ys[k], xs[k]
                rgba[max(0, y - 1):y + 1, max(0, x - 1):x + 1] = flowers[int(rng.integers(0, len(flowers)))]
    return finish(rgba, line)


def pebbles(w, h, palette, rng, count=4, line=LINE):
    out = np.zeros((h, w, 4), np.uint8)
    for _ in range(count):
        pw = int(rng.integers(3, max(4, w // 2)))
        ph = int(rng.integers(2, max(3, h - 1)))
        m = Mask(pw, ph).ellipse(0, 0, pw - 1, ph - 1).get()
        s = shade(m, palette, ambient=0.25, soft=0.3)
        over(out, s, int(rng.integers(0, max(1, w - pw))), h - ph)
    return finish(out, line)


def bush(w, h, palette, rng, flowers=None, line=LINE):
    m = Mask(w, h)
    for _ in range(6):
        r = rng.uniform(0.22, 0.32) * w
        m.circle(rng.uniform(r, w - r), rng.uniform(h * 0.35, h - r * 0.8), r)
    m.ellipse(1, h * 0.5, w - 2, h - 1)
    mask = m.get()
    leaf = clumps(w, h, rng, r=3.2, density=0.12)
    out = shade(mask, palette, bump=leaf, bump_amt=0.5, ambient=0.22, radius=8, soft=0.4)
    if flowers:
        for _ in range(int(w * h / 90)):
            y, x = rng.integers(0, h), rng.integers(0, w)
            if mask[y, x] and y < h * 0.8:
                out[y, x] = flowers[int(rng.integers(0, len(flowers)))]
    return finish(out, line)


def oak(w, h, rng, leaf=LEAF, bark=WOOD, line=LINE):
    m = Mask(w, h)
    cx = w / 2
    trunk_top = h * 0.5
    m.poly([(cx - 6, h - 1), (cx + 6, h - 1), (cx + 3, trunk_top), (cx - 3, trunk_top)])
    m.poly([(cx - 9, h - 1), (cx - 4, h - 1), (cx - 3, h - 8)])
    m.poly([(cx + 4, h - 1), (cx + 10, h - 1), (cx + 3, h - 8)])
    m.line([(cx, h * 0.62), (cx - w * 0.25, h * 0.42)], 3)
    m.line([(cx, h * 0.6), (cx + w * 0.22, h * 0.38)], 3)
    trunk = m.get()
    out = shade(trunk, bark, cyl=True, ambient=0.2)
    c = Mask(w, h)
    for _ in range(9):
        r = rng.uniform(0.17, 0.26) * w
        c.circle(rng.uniform(cx - w * 0.3, cx + w * 0.3), rng.uniform(r, h * 0.52), r)
    c.ellipse(w * 0.06, h * 0.12, w * 0.94, h * 0.6)
    crown = c.get()
    lf = clumps(w, h, rng, r=4.5, density=0.1)
    cr = shade(crown, leaf, bump=lf, bump_amt=0.55, ambient=0.18, radius=18, soft=0.5)
    out[crown] = cr[crown]
    return finish(out, line)


# =============================================================================
# Prédios (fileira funda)
# =============================================================================

def window(out, x, y, w, h, lit=True, shutters=WOOD):
    H, W = out.shape[:2]
    frame = rect_mask(W, H, x - 1, y - 1, x + w + 1, y + h + 1)
    out[frame] = TIMBER[1]
    glass = rect_mask(W, H, x, y, x + w, y + h)
    if lit:
        g = ramp(np.tile(np.linspace(0.95, 0.55, h + 2)[:, None], (1, W))[:H] if False else np.full((H, W), 0.7), GLOW)
        out[glass] = g[glass]
        out[rect_mask(W, H, x, y, x + w, y + h // 2)] = GLOW[4] if w > 4 else GLOW[3]
    else:
        out[glass] = pal("141820")[0]
    out[rect_mask(W, H, x + w // 2, y, x + w // 2 + 1, y + h)] = TIMBER[1]
    out[rect_mask(W, H, x, y + h // 2, x + w, y + h // 2 + 1)] = TIMBER[1]
    if shutters is not None:
        for sx in (x - 4, x + w + 1):
            s = rect_mask(W, H, sx, y - 1, sx + 3, y + h + 1)
            out[s] = shutters[3]
            out[rect_mask(W, H, sx, y + 2, sx + 3, y + 3)] = shutters[1]
            out[rect_mask(W, H, sx, y + h - 3, sx + 3, y + h - 2)] = shutters[1]
    sill = rect_mask(W, H, x - 2, y + h + 1, x + w + 2, y + h + 3)
    out[sill] = WOOD[4]


def house(rng, w=92, floors=2, roof=ROOF_RED, plaster=PLASTER, gable=False, sign=None):
    floor_h = 26
    body_h = floors * floor_h + 6
    roof_h = 34 if not gable else 46
    h = body_h + roof_h + 8
    out = np.zeros((h, w, 4), np.uint8)
    top = h - body_h
    body = rect_mask(w, h, 4, top, w - 4, h)
    out[body] = surface(body, plaster, rng, base=0.62, side=0.12, grain=0.12)[body]
    # base de pedra
    found = rect_mask(w, h, 4, h - 8, w - 4, h)
    out[found] = STONE_WARM[2]
    stones(out, found, rng, STONE_WARM, 9, 4, y0=h - 8)
    # enxaimel: vigas horizontais, verticais e diagonais
    beams = np.zeros((h, w), bool)
    for y in range(top, h - 8, floor_h):
        beams |= rect_mask(w, h, 4, y, w - 4, y + 3)
    beams |= rect_mask(w, h, 4, h - 11, w - 4, h - 8)
    cols = list(np.linspace(4, w - 7, 5).astype(int))
    for x in cols:
        beams |= rect_mask(w, h, x, top, x + 3, h - 8)
    for i in range(len(cols) - 1):
        for fy in range(floors):
            y0 = top + fy * floor_h + 3
            y1 = min(h - 11, y0 + floor_h - 3)
            if (i + fy) % 2 == 0:
                beams |= Mask(w, h).line([(cols[i] + 2, y1), (cols[i + 1] + 1, y0)], 2).get()
            else:
                beams |= Mask(w, h).line([(cols[i] + 2, y0), (cols[i + 1] + 1, y1)], 2).get()
    bt = surface(beams, TIMBER, rng, base=0.5, side=0.3, grain=0.2)
    out[beams] = bt[beams]
    # janelas (entre as colunas, longe das diagonais: por cima delas)
    for i in range(len(cols) - 1):
        cx = (cols[i] + cols[i + 1]) // 2
        for fy in range(floors):
            y = top + fy * floor_h + 8
            if fy == floors - 1 and i == 1:
                continue
            window(out, cx - 4, y, 8, 11, lit=rng.random() < 0.65)
    # porta no térreo
    dx = cols[1] + 1 if not gable else w // 2 - 7
    door = Mask(w, h).rect(dx + 2, h - 26, dx + 14, h - 8).ellipse(dx + 2, h - 31, dx + 14, h - 20).get()
    out[door] = surface(door, WOOD, rng, base=0.45, side=0.25, grain=0.15, grain_size=(2, 20))[door]
    out[rect_mask(w, h, dx + 8, h - 28, dx + 9, h - 8) & door] = WOOD[1]
    out[h - 16, dx + 11] = GOLD[4]
    # telhado
    if gable:
        roof_m = Mask(w, h).poly([(0, top + 2), (w // 2, top - roof_h), (w - 1, top + 2)]).get()
        out[roof_m] = tiles(roof_m, roof, rng, 6, 4)[roof_m]
        tri = Mask(w, h).poly([(10, top), (w // 2, top - roof_h + 12), (w - 10, top)]).get()
        out[tri] = surface(tri, plaster, rng, base=0.55, side=0.12, grain=0.1)[tri]
        out[rect_mask(w, h, w // 2 - 1, top - roof_h + 12, w // 2 + 2, top) & tri] = TIMBER[1]
        window(out, w // 2 - 4, top - 18, 8, 9, lit=True, shutters=None)
        bargeboard = Mask(w, h).line([(0, top + 2), (w // 2, top - roof_h), (w - 1, top + 2)], 3).get()
        out[bargeboard] = WOOD[2]
    else:
        roof_m = Mask(w, h).poly([(0, top + 3), (12, top - roof_h), (w - 13, top - roof_h), (w - 1, top + 3)]).get()
        out[roof_m] = tiles(roof_m, roof, rng, 7, 5)[roof_m]
        ridge_m = rect_mask(w, h, 12, top - roof_h, w - 12, top - roof_h + 2)
        out[ridge_m] = roof[1]
        # água-furtada
        dw = Mask(w, h).poly([(w // 2 - 10, top - 8), (w // 2, top - 22), (w // 2 + 10, top - 8)]).get()
        out[dw] = roof[4]
        dwb = rect_mask(w, h, w // 2 - 7, top - 12, w // 2 + 7, top - 2)
        out[dwb] = plaster[3]
        window(out, w // 2 - 3, top - 11, 6, 7, lit=True, shutters=None)
    # chaminé
    cx = int(w * (0.72 if not gable else 0.25))
    ch_y0 = top - roof_h - 2 if not gable else top - roof_h + 12
    ch = rect_mask(w, h, cx, max(0, ch_y0 - 6), cx + 8, top - roof_h + 14)
    out[ch & (out[..., 3] == 0) | ch] = 0
    out[ch] = surface(ch, STONE_WARM, rng, base=0.55, side=0.3, grain=0.1)[ch]
    stones(out, ch, rng, STONE_WARM, 4, 3, y0=max(0, ch_y0 - 6))
    out[rect_mask(w, h, cx - 1, max(0, ch_y0 - 7), cx + 9, max(0, ch_y0 - 5))] = STONE_WARM[4]
    if sign is not None:
        # placa pendurada (estalagem/ferreiro)
        sx = w - 16
        out[rect_mask(w, h, sx - 2, top + 6, w - 1, top + 8)] = IRON[2]
        board = rect_mask(w, h, sx, top + 9, sx + 12, top + 19)
        out[board] = surface(board, WOOD, rng, base=0.65, grain=0.1)[board]
        icon = Mask(w, h).circle(sx + 6, top + 14, 3).get()
        out[icon] = sign[3]
    return finish(out)


def stone_tower(rng, w=46, h=150):
    out = np.zeros((h, w, 4), np.uint8)
    body = rect_mask(w, h, 4, 34, w - 4, h)
    out[body] = shade(body, STONE, cyl=True, ambient=0.25)[body]
    shaded = out.copy()
    stones(out, body, rng, STONE, 10, 6, y0=34)
    # mantém a luz cilíndrica por cima das pedras
    lum = np.linspace(0.15, -0.25, w)[None, :]
    t = 0.5 + lum + (rng.random((h, w)) - 0.5) * 0.1
    tone = ramp(np.clip(t, 0, 1) * np.ones((h, w)), STONE)
    mortar = (out[..., :3] == STONE[0][:3]).all(-1)
    out[body & ~mortar] = tone[body & ~mortar]
    out[body & mortar] = STONE[0]
    for y in (60, 100):
        window(out, w // 2 - 3, y, 6, 12, lit=rng.random() < 0.7, shutters=None)
    # ameias
    battl = rect_mask(w, h, 1, 26, w - 1, 36)
    for x in range(1, w - 1, 9):
        battl |= rect_mask(w, h, x, 20, x + 5, 27)
    out[battl] = surface(battl, STONE, rng, base=0.6, side=0.3, grain=0.1)[battl]
    # telhado cônico
    roof = Mask(w, h).poly([(0, 21), (w // 2, 0), (w - 1, 21)]).get()
    out[roof] = tiles(roof, ROOF_SLATE, rng, 5, 4)[roof]
    out[rect_mask(w, h, w // 2, 0, w // 2 + 1, 4)] = GOLD[3]
    return finish(out)


def statue(rng, element="fogo"):
    """Estátua de um guardião sobre pedestal, com cristal do elemento."""
    w, h = 40, 92
    out = np.zeros((h, w, 4), np.uint8)
    ped = Mask(w, h).rect(4, h - 26, w - 5, h - 1).rect(1, h - 8, w - 2, h - 1).rect(2, h - 28, w - 3, h - 24).get()
    out[ped] = surface(ped, STONE_WARM, rng, base=0.6, side=0.25, grain=0.12)[ped]
    out[rect_mask(w, h, 2, h - 28, w - 3, h - 26)] = STONE_WARM[5]
    out[rect_mask(w, h, 1, h - 8, w - 2, h - 7)] = STONE_WARM[4]
    # figura: guardião de armadura com capa, as duas mãos no punho da espada fincada
    st = pal("3a3a40", "56585e", "74767c", "92949a", "b2b4b8", "cecfd2")
    g = h - 28                     # topo do pedestal
    cx = w // 2
    parts = [
        Mask(w, h).poly([(cx - 12, g), (cx + 12, g), (cx + 9, g - 44), (cx - 9, g - 44)]).get(),        # capa
        Mask(w, h).rect(cx - 7, g - 18, cx - 2, g).rect(cx + 2, g - 18, cx + 7, g).get(),               # pernas
        Mask(w, h).poly([(cx - 8, g - 16), (cx + 8, g - 16), (cx + 7, g - 38), (cx - 7, g - 38)]).get(),   # peito
        Mask(w, h).ellipse(cx - 12, g - 42, cx - 3, g - 33).ellipse(cx + 3, g - 42, cx + 12, g - 33).get(),  # ombreiras
        Mask(w, h).ellipse(cx - 5, g - 51, cx + 5, g - 39).get(),                                         # elmo
        Mask(w, h).rect(cx - 1, g - 26, cx + 1, g).get(),                                                  # lâmina
        Mask(w, h).rect(cx - 6, g - 27, cx + 6, g - 25).ellipse(cx - 3, g - 32, cx + 3, g - 26).get(),   # guarda e mãos
    ]
    for i, pm in enumerate(parts):
        sh = shade(pm, st, ambient=0.25, radius=3, soft=0.5, cyl=(i in (1, 5)))
        edge = pm & ~__import__("scipy").ndimage.binary_erosion(pm)
        out[pm] = sh[pm]
        if i > 0:
            out[edge & (np.arange(h)[:, None] > 0)] = st[1]
    out[rect_mask(w, h, cx - 3, g - 46, cx + 3, g - 45)] = st[0]          # viseira
    specks(out, parts[0] & (np.arange(h)[:, None] > g - 20), LEAF[3], 0.08, rng)
    # cristal flutuando acima (cor do elemento)
    cr = Mask(w, h).poly([(w // 2, 0), (w // 2 + 4, 6), (w // 2, 13), (w // 2 - 4, 6)]).get()
    pal_e = ELEMENTS[element]
    out[cr] = shade(cr, pal_e, ambient=0.5, soft=0.2)[cr]
    out[2:5, w // 2 - 1:w // 2 + 1] = pal_e[4]
    # placa no pedestal
    out[rect_mask(w, h, 10, h - 20, w - 11, h - 13)] = STONE_WARM[1]
    out[rect_mask(w, h, 12, h - 17, w - 13, h - 16)] = GOLD[3]
    return finish(out)


def temple(rng, w=150, h=130):
    """Templo dos elementos: frontão, colunas e as 8 cores no friso."""
    out = np.zeros((h, w, 4), np.uint8)
    marble = pal("5a5662", "7a7682", "9a96a0", "bab6bc", "d6d2d4", "ece8e6")
    steps = rect_mask(w, h, 0, h - 12, w, h)
    out[steps] = surface(steps, marble, rng, base=0.55, side=0.2, grain=0.08)[steps]
    for y in (h - 8, h - 4):
        out[rect_mask(w, h, 0, y, w, y + 1)] = marble[1]
    base = rect_mask(w, h, 6, h - 16, w - 6, h - 12)
    out[base] = marble[4]
    # interior escuro
    inner = rect_mask(w, h, 10, 46, w - 10, h - 16)
    out[inner] = surface(inner, pal("140e18", "221a26", "302434"), rng, base=0.4, side=0.3, grain=0.1)[inner]
    # brilho do altar
    altar = Mask(w, h).ellipse(w // 2 - 18, h - 48, w // 2 + 18, h - 16).get()
    out[altar & inner] = mix(out[altar & inner], GLOW[3], 0.35)
    # colunas
    n = 6
    for i in range(n):
        x = int(10 + i * (w - 30) / (n - 1))
        c = rect_mask(w, h, x, 46, x + 10, h - 16)
        out[c] = shade(c, marble, cyl=True, ambient=0.3)[c]
        for fx in (x + 3, x + 6):
            out[rect_mask(w, h, fx, 50, fx + 1, h - 20) & c] = marble[2]
        out[rect_mask(w, h, x - 2, 44, x + 12, 48)] = marble[4]
        out[rect_mask(w, h, x - 2, h - 20, x + 12, h - 16)] = marble[3]
    # entablamento e friso colorido
    ent = rect_mask(w, h, 2, 34, w - 2, 46)
    out[ent] = surface(ent, marble, rng, base=0.7, side=0.2, grain=0.05)[ent]
    for i, (name, p) in enumerate(ELEMENTS.items()):
        x = 10 + i * (w - 20) // 8
        gem = Mask(w, h).poly([(x + 6, 36), (x + 10, 40), (x + 6, 44), (x + 2, 40)]).get()
        out[gem] = shade(gem, p, ambient=0.5, soft=0.2)[gem]
    # frontão
    ped = Mask(w, h).poly([(0, 35), (w // 2, 4), (w - 1, 35)]).get()
    out[ped] = surface(ped, marble, rng, base=0.72, side=0.2, grain=0.05)[ped]
    tri = Mask(w, h).poly([(14, 31), (w // 2, 11), (w - 14, 31)]).get()
    out[tri] = marble[2]
    sun = Mask(w, h).circle(w // 2, 24, 5).get()
    out[sun] = GOLD[3]
    out[Mask(w, h).circle(w // 2, 24, 2).get()] = GOLD[4]
    out[Mask(w, h).line([(0, 35), (w // 2, 4), (w - 1, 35)], 2).get()] = marble[5]
    return finish(out)


def brazier(rng, w=22, h=40, lit=True):
    out = np.zeros((h, w, 4), np.uint8)
    leg = Mask(w, h).line([(4, h - 1), (w // 2, h - 16)], 2).line([(w - 5, h - 1), (w // 2, h - 16)], 2).line([(w // 2, h - 1), (w // 2, h - 16)], 2).get()
    out[leg] = IRON[2]
    bowl = Mask(w, h).poly([(1, h - 26), (w - 2, h - 26), (w - 6, h - 16), (5, h - 16)]).get()
    out[bowl] = surface(bowl, IRON, rng, base=0.5, side=0.35, grain=0.05)[bowl]
    out[rect_mask(w, h, 1, h - 27, w - 1, h - 25)] = IRON[4]
    if lit:
        fl = Mask(w, h)
        fl.poly([(3, h - 27), (w // 2 - 2, 2), (w // 2 + 1, h - 34), (w - 4, h - 27)])
        fl.poly([(5, h - 27), (6, h - 36), (w // 2, h - 30)])
        fl.poly([(w - 6, h - 27), (w - 6, h - 38), (w // 2, h - 30)])
        fm = fl.get()
        t = np.tile(np.linspace(0.2, 1.0, h)[:, None], (1, w))
        out[fm] = ramp(t, GLOW)[fm]
    return finish(out)


# =============================================================================
# Campo de batalha (fase 2)
# =============================================================================

def sword_in_ground(rng, h=34, rusty=True, tilt=0.0):
    w = 18
    out = np.zeros((h, w, 4), np.uint8)
    cx = w // 2
    blade = Mask(w, h).poly([(cx - 2 + tilt * 0.3, 13), (cx + 1 + tilt * 0.3, 13), (cx + 1 + tilt, h - 1), (cx - 1 + tilt, h - 1)]).get()
    out[blade] = shade(blade, IRON, ambient=0.3, radius=1, soft=0.2)[blade]
    if rusty:
        specks(out, blade, RUST[3], 0.2, rng)
        specks(out, blade, RUST[2], 0.12, rng)
    guard = rect_mask(w, h, cx - 6, 10, cx + 6, 13)
    out[guard] = IRON[3]
    out[rect_mask(w, h, cx - 6, 10, cx + 6, 11)] = IRON[4]
    grip = rect_mask(w, h, cx - 1, 3, cx + 1, 10)
    out[grip] = WOOD[2]
    out[Mask(w, h).circle(cx, 2, 2).get()] = GOLD[2]
    return finish(trim(out), LINE_NIGHT)


def spear_cluster(rng):
    w, h = 36, 52
    out = np.zeros((h, w, 4), np.uint8)
    for i in range(4):
        x0 = 6 + i * 8 + rng.integers(-2, 3)
        lean = rng.uniform(-7, 7)
        sh = Mask(w, h).line([(x0, h - 1), (x0 + lean, 8)], 2).get()
        out[sh] = WOOD_GREY[3]
        tip = Mask(w, h).poly([(x0 + lean - 2, 9), (x0 + lean, 1), (x0 + lean + 2, 9)]).get()
        out[tip] = RUST[3] if i % 2 else IRON[3]
        if i == 1:
            rag = Mask(w, h).poly([(x0 + lean * 0.8, 12), (x0 + lean * 0.8 + 10, 14), (x0 + lean * 0.8 + 7, 22), (x0 + lean * 0.7, 20)]).get()
            out[rag] = CLOTH_RED[1]
    return finish(out, LINE_NIGHT)


def shield_round(rng, palette=CLOTH_BLUE, r=12):
    w = h = 2 * r + 4
    out = np.zeros((h, w, 4), np.uint8)
    m = Mask(w, h).ellipse(1, 1, w - 2, h - 2).get()
    out[m] = shade(m, WOOD, ambient=0.3, soft=0.8)[m]
    inner = Mask(w, h).ellipse(4, 4, w - 5, h - 5).get()
    face = shade(inner, palette, ambient=0.3, soft=0.8)
    half = inner & (np.arange(w)[None, :] < w // 2)
    out[half] = face[half]
    rim = m & ~Mask(w, h).ellipse(3, 3, w - 4, h - 4).get()
    out[rim] = RUST[2]
    boss = Mask(w, h).circle(w // 2, h // 2, 3).get()
    out[boss] = IRON[4]
    specks(out, m, RUST[3], 0.06, rng)
    return finish(out, LINE_NIGHT)


def shield_kite(rng, palette=CLOTH_RED):
    w, h = 22, 30
    out = np.zeros((h, w, 4), np.uint8)
    m = Mask(w, h).poly([(1, 1), (w - 2, 1), (w - 2, 12), (w // 2, h - 1), (1, 12)]).get()
    out[m] = shade(m, palette, ambient=0.3, radius=5, soft=0.6)[m]
    rim = m & ~Mask(w, h).poly([(3, 3), (w - 4, 3), (w - 4, 12), (w // 2, h - 4), (3, 12)]).get()
    out[rim] = IRON[3]
    out[rect_mask(w, h, w // 2 - 1, 4, w // 2 + 1, h - 6) & m] = GOLD[2]
    out[rect_mask(w, h, 5, 10, w - 5, 12) & m] = GOLD[2]
    specks(out, m, RUST[2], 0.07, rng)
    return finish(out, LINE_NIGHT)


def leaning_shield(rng):
    s = shield_kite(rng, CLOTH_RED if rng.random() < 0.5 else CLOTH_BLUE)
    sw = sword_in_ground(rng, 36, tilt=3)
    w = s.shape[1] + 10
    h = max(s.shape[0], sw.shape[0]) + 2
    out = np.zeros((h, w, 4), np.uint8)
    over(out, sw, w - sw.shape[1], h - sw.shape[0])
    over(out, s, 0, h - s.shape[0])
    return out


def helmet(rng, w=20, h=16):
    out = np.zeros((h, w, 4), np.uint8)
    m = Mask(w, h).ellipse(1, 1, w - 2, h + 6).get()
    m[h - 1:] = False
    metal = IRON
    out[m] = shade(m, metal, ambient=0.25, soft=0.8)[m]
    visor = rect_mask(w, h, 4, h // 2, w - 4, h // 2 + 2) & m
    out[visor] = pal("08080c")[0]
    out[rect_mask(w, h, w // 2 - 1, 1, w // 2 + 1, h - 1) & m] = metal[4]
    specks(out, m, RUST[3], 0.12, rng)
    return finish(out, LINE_NIGHT)


def armor_pile(rng):
    w, h = 54, 32
    out = np.zeros((h, w, 4), np.uint8)
    pile = Mask(w, h).ellipse(0, 14, w - 1, h + 10).get()
    pile[h - 1:] = False
    out[pile] = shade(pile, RUST, ambient=0.25, soft=1.0, bump=clumps(w, h, rng, r=3.5, density=0.2), bump_amt=0.6)[pile]
    specks(out, pile, IRON[3], 0.05, rng)
    over(out, helmet(rng), 6, 6)
    over(out, shield_round(rng, CLOTH_GREEN, r=9), 26, 4)
    sw = sword_in_ground(rng, 26, tilt=-4)
    over(out, sw, 40, 0)
    return out


def tombstone(rng, kind="round"):
    w, h = 24, 32
    out = np.zeros((h, w, 4), np.uint8)
    stn = pal("1e2028", "30323e", "464a58", "60667a", "7e8498", "9ca2b4")
    m = Mask(w, h)
    if kind == "round":
        m.rect(2, 10, w - 3, h - 1).ellipse(2, 1, w - 3, 20)
    elif kind == "cross":
        m.rect(w // 2 - 3, 2, w // 2 + 2, h - 1).rect(3, 9, w - 4, 14)
    else:
        m.poly([(3, h - 1), (4, 6), (9, 2), (w - 5, 4), (w - 3, h - 1)])
    mask = m.get()
    out[mask] = surface(mask, stn, rng, base=0.55, side=0.25, vert=0.1, grain=0.2)[mask]
    if kind == "round":
        out[rect_mask(w, h, 7, 12, w - 8, 13) & mask] = stn[1]
        out[rect_mask(w, h, 8, 16, w - 9, 17) & mask] = stn[1]
        out[rect_mask(w, h, w // 2 - 1, 5, w // 2 + 1, 10) & mask] = stn[1]
    specks(out, mask & (np.arange(h)[:, None] > h * 0.6), GRASS[2], 0.12, rng)
    crack = Mask(w, h).line([(w * 0.6, 3), (w * 0.5, 10), (w * 0.62, 16)], 1).get() & mask
    out[crack] = stn[0]
    return finish(out, LINE_NIGHT)


def stakes(rng):
    w, h = 60, 34
    out = np.zeros((h, w, 4), np.uint8)
    beam = Mask(w, h).line([(0, h - 6), (w - 1, h - 10)], 4).get()
    out[beam] = WOOD_GREY[2]
    for i in range(5):
        x = 4 + i * 12
        lean = -8 if i % 2 else 8
        s = Mask(w, h).poly([(x - 2, h - 2), (x + 2, h - 2), (x + lean + 1, 2), (x + lean, 1)]).get()
        out[s] = surface(s, WOOD_GREY, rng, base=0.6, side=0.25, grain=0.1)[s]
    return finish(out, LINE_NIGHT)


def broken_wheel(rng):
    r = 13
    w, h = 2 * r + 4, r + 10
    out = np.zeros((h, w, 4), np.uint8)
    full = Mask(w, 2 * r + 4).circle(w // 2, r + 2, r).get()[:h]
    hub = Mask(w, 2 * r + 4).circle(w // 2, r + 2, r - 3).get()[:h]
    ring = full & ~hub
    out[ring] = WOOD_GREY[3]
    for a in (200, 250, 300, 340):
        sp = Mask(w, 2 * r + 4).line([(w // 2, r + 2), (w // 2 + math.cos(math.radians(a)) * r, r + 2 + math.sin(math.radians(a)) * r)], 2).get()[:h]
        out[sp] = WOOD_GREY[2]
    out[rect_mask(w, h, 0, h - 3, w, h)] = 0
    ground = rect_mask(w, h, 0, r + 2, w, h)
    out[ground] = 0
    return finish(trim(out), LINE_NIGHT)


def torn_banner(rng):
    w, h = 26, 70
    out = np.zeros((h, w, 4), np.uint8)
    pole = Mask(w, h).line([(4, h - 1), (7, 2)], 3).get()
    out[pole] = WOOD_GREY[3]
    flag = Mask(w, h).poly([(7, 6), (w - 2, 9), (w - 5, 22), (w - 1, 30), (16, 27), (10, 36), (7, 26)]).get()
    t = np.tile(np.linspace(0.8, 0.3, h)[:, None], (1, w))
    out[flag] = ramp(t, CLOTH_RED)[flag]
    holes = Mask(w, h).circle(15, 16, 2).get()
    out[holes & flag] = 0
    return finish(out, LINE_NIGHT)


def skull(rng, w=14, h=12):
    m = Mask(w, h)
    m.ellipse(1, 0, w - 2, h - 3)
    m.rect(4, h - 5, w - 5, h - 1)
    mask = m.get()
    out = shade(mask, BONE, ambient=0.35, soft=0.6)
    for ex in (w * 0.33, w * 0.66):
        out[Mask(w, h).ellipse(ex - 2, h * 0.35, ex + 1, h * 0.6).get() & mask] = BONE[0]
    out[rect_mask(w, h, w // 2 - 1, h - 4, w // 2, h - 1) & mask] = BONE[1]
    return finish(out, LINE_NIGHT)


def bones(rng, w=26, h=10):
    out = np.zeros((h, w, 4), np.uint8)
    for _ in range(2):
        m = Mask(w, h)
        y = rng.uniform(h * 0.4, h - 3)
        x0, x1 = rng.uniform(2, w * 0.3), rng.uniform(w * 0.7, w - 3)
        y2 = min(max(2, y + rng.uniform(-h * 0.3, h * 0.3)), h - 3)
        m.line([(x0, y), (x1, y2)], 2)
        for (px, py) in ((x0, y), (x1, y2)):
            m.circle(px - 1, py - 1, 1.6)
            m.circle(px + 1, py + 1, 1.6)
        over(out, shade(m.get(), BONE, ambient=0.4, soft=0.3))
    return finish(out, LINE_NIGHT)


def dead_tree(rng, w=90, h=140, palette=WOOD_GREY):
    m = Mask(w, h)
    tw = max(4, w // 14)
    bx = w / 2

    def branch(x, y, ang, length, width, depth):
        if depth == 0 or length < 3:
            return
        x2 = x + math.cos(ang) * length
        y2 = y - math.sin(ang) * length
        m.line([(x, y), (x2, y2)], max(1, int(width)))
        for s in (-1, 1):
            if rng.random() < 0.85:
                branch(x2, y2, ang + s * rng.uniform(0.35, 0.8), length * rng.uniform(0.55, 0.75), width * 0.62, depth - 1)

    m.poly([(bx - tw * 1.6, h - 1), (bx + tw * 1.6, h - 1), (bx + tw * 0.6, h * 0.62), (bx - tw * 0.6, h * 0.62)])
    branch(bx, h * 0.63, math.pi / 2 + rng.uniform(-0.2, 0.2), h * 0.24, tw * 1.3, 6)
    branch(bx, h * 0.75, math.pi / 2 + 0.9, h * 0.16, tw, 4)
    branch(bx, h * 0.7, math.pi / 2 - 0.9, h * 0.18, tw, 4)
    mask = m.get()
    out = shade(mask, palette, ambient=0.25, radius=3, soft=0.5)
    return finish(out, LINE_NIGHT)


def crypt(rng, w=96, h=96):
    stn = pal("1a1c24", "2a2c38", "3e4250", "565c6e", "727a8e", "8e96a8")
    out = np.zeros((h, w, 4), np.uint8)
    body = rect_mask(w, h, 8, 36, w - 8, h)
    out[body] = surface(body, stn, rng, base=0.5, side=0.2, grain=0.15)[body]
    stones(out, body, rng, stn, 12, 7, y0=36)
    door = Mask(w, h).rect(w // 2 - 12, h - 36, w // 2 + 12, h - 1).ellipse(w // 2 - 12, h - 48, w // 2 + 12, h - 24).get()
    out[door] = pal("0a0a10")[0]
    gate = door.copy()
    for x in range(w // 2 - 10, w // 2 + 12, 5):
        out[rect_mask(w, h, x, h - 46, x + 1, h) & gate] = RUST[2]
    for y in (h - 30, h - 14):
        out[rect_mask(w, h, w // 2 - 12, y, w // 2 + 12, y + 1) & gate] = RUST[2]
    # colunas
    for x in (10, w - 20):
        c = rect_mask(w, h, x, 30, x + 10, h)
        out[c] = shade(c, stn, cyl=True, ambient=0.3)[c]
    ped = Mask(w, h).poly([(2, 34), (w // 2, 10), (w - 3, 34)]).get()
    out[ped] = surface(ped, stn, rng, base=0.6, side=0.25, grain=0.1)[ped]
    out[rect_mask(w, h, 2, 30, w - 2, 36)] = stn[4]
    crossm = rect_mask(w, h, w // 2 - 1, 0, w // 2 + 2, 14) | rect_mask(w, h, w // 2 - 5, 3, w // 2 + 6, 6)
    out[crossm] = stn[4]
    # hera
    ivy = clumps(w, h, rng, r=3.0, density=0.05) > 0.3
    ivy &= (np.arange(w)[None, :] < 26) & (np.arange(h)[:, None] > 40)
    out[ivy & (out[..., 3] > 0)] = GRASS[1]
    return finish(out, LINE_NIGHT)


def ruined_arch(rng, w=110, h=120):
    stn = pal("1a1c24", "2a2c38", "3e4250", "565c6e", "727a8e", "8e96a8")
    out = np.zeros((h, w, 4), np.uint8)
    m = Mask(w, h)
    m.rect(4, 30, 26, h - 1)
    m.rect(w - 27, 54, w - 5, h - 1)
    m.ellipse(4, 6, w - 5, 80)
    inner = Mask(w, h).ellipse(26, 26, w - 27, 100).rect(26, 60, w - 27, h - 1).get()
    mask = m.get() & ~inner
    # quebra no alto à direita
    brk = Mask(w, h).poly([(w * 0.55, 0), (w, 0), (w, 58), (w - 26, 54), (w * 0.72, 30), (w * 0.62, 14)]).get()
    mask &= ~brk
    out[mask] = surface(mask, stn, rng, base=0.5, side=0.25, grain=0.12)[mask]
    stones(out, mask, rng, stn, 11, 8)
    # pedras caídas
    for x in (w - 30, w - 16):
        r = Mask(w, h).ellipse(x, h - 10, x + 14, h - 1).get()
        out[r] = shade(r, stn, ambient=0.3)[r]
    ivy = (clumps(w, h, rng, r=3.0, density=0.05) > 0.3) & mask & (np.arange(h)[:, None] < 50)
    out[ivy] = GRASS[1]
    return finish(out, LINE_NIGHT)


def catapult(rng):
    w, h = 96, 70
    out = np.zeros((h, w, 4), np.uint8)
    frame = Mask(w, h)
    frame.line([(6, h - 12), (w - 8, h - 12)], 5)
    frame.line([(30, h - 12), (44, 20)], 4)
    frame.line([(60, h - 12), (46, 20)], 4)
    frame.line([(40, 24), (52, 24)], 4)
    arm = Mask(w, h).line([(46, h - 20), (86, 6)], 4).get()
    fm = frame.get()
    out[fm] = surface(fm, WOOD_GREY, rng, base=0.55, side=0.25, grain=0.15)[fm]
    out[arm] = WOOD_GREY[2]
    bucket = Mask(w, h).ellipse(80, 0, 94, 10).get()
    out[bucket] = WOOD_GREY[1]
    for x in (18, w - 22):
        wh = Mask(w, h).circle(x, h - 11, 10).get()
        hub = Mask(w, h).circle(x, h - 11, 7).get()
        out[wh & ~hub] = WOOD_GREY[3]
        out[Mask(w, h).circle(x, h - 11, 2).get()] = RUST[3]
        for a in (0, 60, 120):
            sp = Mask(w, h).line([(x + math.cos(math.radians(a)) * 7, h - 11 + math.sin(math.radians(a)) * 7),
                                  (x - math.cos(math.radians(a)) * 7, h - 11 - math.sin(math.radians(a)) * 7)], 1).get()
            out[sp] = WOOD_GREY[2]
    # quebrada: roda da direita torta e a ponta do braço partida
    return finish(out, LINE_NIGHT)


def giant_armor(rng):
    """Armadura gigante enferrujada, ajoelhada, apoiada na espada (marco da fase 2)."""
    w, h = 70, 110
    out = np.zeros((h, w, 4), np.uint8)
    f = Mask(w, h)
    f.poly([(14, h - 1), (34, h - 1), (36, h - 30), (18, h - 34)])        # perna dobrada
    f.poly([(36, h - 1), (54, h - 1), (52, h - 22), (40, h - 28)])        # joelho no chão
    f.poly([(16, h - 34), (52, h - 30), (50, h - 70), (20, h - 72)])      # tronco
    f.ellipse(12, h - 80, 58, h - 62)                                     # ombros
    f.ellipse(26, h - 96, 44, h - 74)                                     # elmo
    f.poly([(48, h - 70), (60, h - 50), (56, h - 46), (44, h - 64)])      # braço
    fm = f.get()
    out[fm] = shade(fm, IRON, ambient=0.22, radius=8, soft=0.7, bump=clumps(w, h, rng, r=2.5, density=0.08), bump_amt=0.25)[fm]
    rust = (fbm(w, h, 6, 8, rng) > 0.52) & fm
    out[rust] = shade(fm, RUST, ambient=0.22, radius=8, soft=0.7)[rust]
    plates = (np.arange(h)[:, None] % 9 == 0) * np.ones((1, w), bool) & fm
    out[plates] = IRON[1]
    visor = rect_mask(w, h, 29, h - 87, 42, h - 84) & fm
    out[visor] = pal("080608")[0]
    out[Mask(w, h).circle(33, h - 86, 1).get()] = pal("ff6a2a")[0]
    out[Mask(w, h).circle(38, h - 86, 1).get()] = pal("ff6a2a")[0]
    # espadona fincada à frente
    blade = rect_mask(w, h, 60, h - 60, 64, h)
    out[blade] = shade(blade, IRON, ambient=0.3, radius=1, soft=0.2)[blade]
    specks(out, blade, RUST[3], 0.3, rng)
    out[rect_mask(w, h, 54, h - 62, 70, h - 59)] = RUST[3]
    out[rect_mask(w, h, 61, h - 72, 63, h - 62)] = WOOD_GREY[2]
    return finish(out, LINE_NIGHT)


def watch_tower_ruin(rng):
    w, h = 60, 140
    out = np.zeros((h, w, 4), np.uint8)
    legs = Mask(w, h)
    legs.line([(6, h - 1), (16, 40)], 4)
    legs.line([(w - 7, h - 1), (w - 17, 40)], 4)
    legs.line([(10, h - 40), (w - 11, h - 70)], 3)
    legs.line([(12, h - 70), (w - 13, h - 40)], 3)
    lm = legs.get()
    out[lm] = surface(lm, WOOD_GREY, rng, base=0.5, side=0.3, grain=0.1)[lm]
    deck = rect_mask(w, h, 8, 30, w - 8, 44)
    out[deck] = surface(deck, WOOD_GREY, rng, base=0.55, side=0.25, grain=0.15, grain_size=(2, 14))[deck]
    for x in range(10, w - 8, 5):
        out[rect_mask(w, h, x, 30, x + 1, 44)] = WOOD_GREY[1]
    roof = Mask(w, h).poly([(4, 30), (22, 4), (w - 10, 12), (w - 4, 30)]).get()
    out[roof] = tiles(roof, pal("1a1418", "2a2024", "3c3036", "524448", "6a5a5c"), rng, 5, 4)[roof]
    hole = Mask(w, h).poly([(30, 12), (42, 14), (36, 24)]).get()
    out[hole] = 0
    return finish(out, LINE_NIGHT)


# =============================================================================
# Chão
# =============================================================================

def cobble(w, h, rng, palette, mortar, moss=None, grid=(9, 6), wet=None):
    """Paralelepípedos irregulares (Voronoi com o vizinho mais perto) que emendam."""
    gx, gy = grid
    cw, chh = w / gx, h / gy
    pts = []
    for j in range(gy):
        for i in range(gx):
            ox = 0.5 if j % 2 else 0.0
            pts.append(((i + ox + rng.uniform(0.3, 0.7) - 0.5 + 0.5) * cw, (j + rng.uniform(0.35, 0.65)) * chh))
    pts = np.array(pts)
    tiles_ = np.concatenate([pts + [dx * w, dy * h] for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    ids = np.tile(np.arange(len(pts)), 9)
    yy, xx = np.mgrid[0:h, 0:w]
    # métrica achatada: pedras mais largas que altas
    f1 = np.full((h, w), 1e9)
    f2 = np.full((h, w), 1e9)
    near = np.zeros((h, w), int)
    for (px, py), k in zip(tiles_, ids):
        d = np.hypot((xx - px) * 0.8, (yy - py) * 1.1)
        closer = d < f1
        f2 = np.where(closer, f1, np.minimum(f2, d))
        near = np.where(closer, k, near)
        f1 = np.minimum(f1, d)
    edge = f2 - f1
    tone = rng.uniform(0.42, 0.66, len(pts))[near]
    # relevo: alto no meio da pedra; luz de cima à esquerda (gradiente da borda)
    height = np.clip(edge / 5.0, 0, 1) ** 0.6
    gyy, gxx = np.gradient(height)
    lit = np.clip((-gxx * 0.6 - gyy * 0.8) * 6, -1, 1)
    t = tone * 0.75 + height * 0.14 + lit * 0.16 + (noise(w, h, 32, 16, rng) - 0.5) * 0.12
    out = ramp(np.clip(t, 0, 1), palette).copy()
    joint = edge < 1.2
    out[joint] = ramp(np.clip(noise(w, h, 16, 8, rng), 0, 1), mortar)[joint]
    if moss is not None:
        mm = joint & (fbm(w, h, 4, 2, rng) > 0.55)
        out[mm] = moss[int(rng.integers(0, len(moss)))] if False else ramp(noise(w, h, 32, 16, rng), moss)[mm]
    if wet is not None:
        puddle = fbm(w, h, 4, 2, rng, octaves=3) > 0.68
        out[puddle & ~joint] = mix(out[puddle & ~joint], wet, 0.45)
    return out


def earth(w, h, rng, palette, specks_pal=None, grass=None, grass_amount=0.58):
    t = fbm(w, h, 8, 4, rng) * 0.7 + 0.15
    out = ramp(np.clip(t, 0, 1), palette).copy()
    # pedrinhas e marcas
    if specks_pal is not None:
        for _ in range(int(w * h / 160)):
            x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
            c = specks_pal[int(rng.integers(0, len(specks_pal)))]
            out[y, x] = c
            out[y, (x + 1) % w] = c
    if grass is not None:
        g = fbm(w, h, 6, 3, rng) > grass_amount
        gt = noise(w, h, 64, 32, rng)
        out[g] = ramp(gt, grass)[g]
        for _ in range(int(w * h / 50)):
            x, y = int(rng.integers(0, w)), int(rng.integers(1, h))
            if g[y, x]:
                out[y - 1, x] = grass[-1]
    return out


def grass_floor(w, h, rng, palette, flowers=None, dirt=None, dirt_amount=0.64):
    t = fbm(w, h, 8, 4, rng) * 0.6 + 0.2
    out = ramp(np.clip(t, 0, 1), palette).copy()
    # tufos: tracinhos verticais claros e sombra embaixo
    for _ in range(int(w * h / 18)):
        x, y = int(rng.integers(0, w)), int(rng.integers(2, h))
        out[y, x] = palette[-1] if rng.random() < 0.5 else palette[-2]
        out[(y + 1) % h, x] = palette[1]
    if dirt is not None:
        d = fbm(w, h, 5, 3, rng) > dirt_amount
        out[d] = ramp(noise(w, h, 64, 32, rng) * 0.6 + 0.2, dirt)[d]
    if flowers is not None:
        for _ in range(int(w * h / 400)):
            x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
            out[y, x] = flowers[int(rng.integers(0, len(flowers)))]
    return out


def curb(w, h, rng, palette):
    """Meio-fio: uma fileira de pedras grandes (vista de cima, emenda na horizontal)."""
    out = np.zeros((h, w, 4), np.uint8)
    x = 0
    while x < w:
        sw = int(rng.integers(14, 22))
        tone = rng.uniform(0.45, 0.75)
        cell = rect_mask(w, h, x + 1, 0, min(w, x + sw), h)
        t = np.full((h, w), tone) + np.linspace(0.25, -0.25, h)[:, None]
        out[cell] = ramp(np.clip(t, 0, 1), palette)[cell]
        out[rect_mask(w, h, x, 0, x + 1, h)] = palette[0]
        x += sw
    out[rect_mask(w, h, 0, h - 1, w, h)] = palette[0]
    out[..., 3] = 255
    return out


# =============================================================================
# Fundos
# =============================================================================

def sky(stops, span=(150, 312)):
    palette = pal(*stops)
    t = np.clip((np.arange(BG_H) - span[0]) / (span[1] - span[0]), 0, 1)[:, None] * np.ones((1, BG_W))
    return ramp(t, palette).copy()


def mountains(rng, base, amp, palette, snow=None, haze=0.0, seedterms=None):
    terms = seedterms or [(2, 1.0), (3, 0.6), (5, 0.35), (9, 0.18), (17, 0.08)]
    x = np.arange(BG_W) / BG_W
    hgt = np.zeros(BG_W)
    for k, a in terms:
        hgt += a * np.sin(2 * math.pi * (k * x + rng.random()))
    hgt = (hgt - hgt.min()) / (hgt.max() - hgt.min())
    heights = base - hgt * amp
    img = ridge(BG_W, BG_H, heights, palette, rng=rng, haze=haze)
    if snow is not None:
        yy = np.arange(BG_H)[:, None]
        cap = (yy >= heights[None, :]) & (yy < heights[None, :] + 4 + 6 * noise(BG_W, BG_H, 60, 6, rng)) & (heights[None, :] < base - amp * 0.55)
        img[cap] = ramp(noise(BG_W, BG_H, 120, 20, rng), snow)[cap]
    return img, heights


def silhouette_row(img, rng, items, base_y, color_pal, count, spacing_jitter=0.6):
    """Cola silhuetas (castelo, casas) numa faixa, com cor chapada do fundo."""
    w = img.shape[1]
    for i in range(count):
        it = items[i % len(items)]
        sil = it.copy()
        a = sil[..., 3] > 0
        lum = sil[..., :3].mean(-1) / 255.0
        sil[a] = ramp(np.clip(lum * 0.8 + 0.1, 0, 1), color_pal)[a]
        x = int((i + rng.uniform(0, spacing_jitter)) * w / count)
        for dx in (0, -w, w):
            over(img, sil, x + dx, base_y - sil.shape[0])
    return img


def castle(rng, w=150, h=110):
    out = np.zeros((h, w, 4), np.uint8)
    wall = rect_mask(w, h, 10, 60, w - 10, h)
    out[wall] = surface(wall, STONE, rng, base=0.5, side=0.25, grain=0.1)[wall]
    for x in range(10, w - 10, 8):
        out[rect_mask(w, h, x, 55, x + 5, 61)] = STONE[3]
    towers = [(4, 36, 22), (w // 2 - 15, 10, 30), (w - 26, 30, 22), (40, 46, 16), (w - 56, 44, 16)]
    for x, y, tw in towers:
        t = rect_mask(w, h, x, y, x + tw, h)
        out[t] = shade(t, STONE, cyl=True, ambient=0.3)[t]
        roof = Mask(w, h).poly([(x - 3, y), (x + tw // 2, y - tw), (x + tw + 3, y)]).get()
        out[roof] = tiles(roof, ROOF_SLATE, rng, 4, 3)[roof]
        out[rect_mask(w, h, x + tw // 2 - 1, y + 10, x + tw // 2 + 2, y + 16)] = GLOW[3]
        flag = Mask(w, h).poly([(x + tw // 2, y - tw - 8), (x + tw // 2 + 8, y - tw - 5), (x + tw // 2, y - tw - 3)]).get()
        out[flag] = CLOTH_RED[3]
        out[rect_mask(w, h, x + tw // 2, y - tw - 8, x + tw // 2 + 1, y - tw)] = WOOD[1]
    gate = Mask(w, h).rect(w // 2 - 8, h - 22, w // 2 + 8, h).ellipse(w // 2 - 8, h - 30, w // 2 + 8, h - 14).get()
    out[gate] = WOOD[1]
    return outline(out, col("2a2a3a"))


def windmill(rng, w=50, h=80):
    out = np.zeros((h, w, 4), np.uint8)
    body = Mask(w, h).poly([(15, h - 1), (w - 16, h - 1), (w - 20, 34), (19, 34)]).get()
    out[body] = surface(body, PLASTER, rng, base=0.6, side=0.25, grain=0.1)[body]
    roof = Mask(w, h).poly([(16, 35), (w // 2, 20), (w - 17, 35)]).get()
    out[roof] = ROOF_RED[3]
    for a in (20, 110, 200, 290):
        r = math.radians(a)
        blade = Mask(w, h).line([(w // 2, 30), (w // 2 + math.cos(r) * 24, 30 + math.sin(r) * 24)], 3).get()
        out[blade] = WOOD[4]
    return outline(out, col("2a2a3a"))


def tiny_house(rng, w=26, h=22, roof=ROOF_RED):
    out = np.zeros((h, w, 4), np.uint8)
    body = rect_mask(w, h, 2, 10, w - 2, h)
    out[body] = PLASTER[3]
    out[rect_mask(w, h, w // 2, 10, w - 2, h)] = PLASTER[2]
    rf = Mask(w, h).poly([(0, 11), (w // 2, 0), (w - 1, 11)]).get()
    out[rf] = roof[3]
    out[Mask(w, h).poly([(w // 2, 0), (w - 1, 11), (w // 2, 11)]).get()] = roof[2]
    out[rect_mask(w, h, 6, 14, 9, 17)] = GLOW[3]
    return out


def tree_line(rng, base_y, palette, count, r_range, line):
    from gerar_cenarios import layer_trees
    return layer_trees(BG_W, BG_H, base_y, palette, line, rng, count, r_range)


# =============================================================================
# Montagem dos dois cenários
# =============================================================================

def save_props(out, props):
    for name, img in props.items():
        save(img, os.path.join(out, "props", name + ".png"))


def vila(out, rng):
    # --- céu de fim de tarde ---
    s = sky(["2e3e6a", "3e5682", "5a72a0", "8a92b0", "c69e9a", "e8b088", "f4c890"], span=(150, 300))
    clouds(s, rng, "f6d8b0", "c08a80", 10, (180, 260), size=(60, 130))
    clouds(s, rng, "ffe4c0", "d09a88", 6, (240, 285), size=(40, 80))
    save(s, os.path.join(out, "bg_1.png"))
    # --- montanhas com neve e o castelo ---
    m, hts = mountains(rng, 330, 120, pal("3a3e62", "4a5078", "5c6690", "7280a6", "8c9aba"),
                       snow=pal("b8c0d8", "d8dcea", "f0f0f4"))
    cx = int(np.argmin(hts[200:700])) + 200
    c = castle(rng)
    a = c[..., 3] > 0
    lum = c[..., :3].mean(-1) / 255.0
    c[a] = ramp(np.clip(lum * 0.9 + 0.15, 0, 1), pal("3e4468", "525a80", "6a769c", "8a96b8"))[a]
    c[(c[..., :3] == GLOW[3][:3]).all(-1) & a] = GLOW[3]
    over(m, c, cx - c.shape[1] // 2, int(hts[cx]) - c.shape[0] + 30)
    save(m, os.path.join(out, "bg_2.png"))
    # --- colinas verdes com moinho, casinhas e bosques ---
    hill_pal = pal("2a4440", "36564a", "466a50", "5a7e56", "74945c")
    hills = np.zeros((BG_H, BG_W, 4), np.uint8)
    x = np.arange(BG_W) / BG_W
    hgt = 300 - (22 * np.sin(2 * math.pi * (2 * x + 0.1)) + 12 * np.sin(2 * math.pi * (5 * x + 0.4)) + 30)
    hills = ridge(BG_W, BG_H, hgt, hill_pal, rng=rng)
    trees = tree_line(rng, 306, pal("1e3430", "2a4838", "385c40", "4a7046"), 26, (6, 11), "182a26")
    over(hills, trees)
    for i in range(14):
        xx = int(rng.uniform(0, BG_W))
        th = tiny_house(rng, roof=ROOF_RED if i % 3 else ROOF_SLATE)
        lum = th[..., 3] > 0
        th[lum] = mix(th[lum], col("6a8aa0"), 0.3)
        over(hills, th, xx, int(hgt[xx % BG_W]) - th.shape[0] + 8)
    wm = windmill(rng)
    a = wm[..., 3] > 0
    wm[a] = mix(wm[a], col("7890a8"), 0.25)
    over(hills, wm, 150, int(hgt[175]) - wm.shape[0] + 10)
    over(hills, wm, 690, int(hgt[715]) - wm.shape[0] + 10)
    save(hills, os.path.join(out, "bg_3.png"))
    # --- muralha da vila com telhados e copas atrás ---
    near = np.zeros((BG_H, BG_W, 4), np.uint8)
    trees2 = tree_line(rng, 285, pal("18302a", "244234", "32583c", "44703e", "5a8644"), 18, (14, 22), "142420")
    over(near, trees2)
    for i in range(10):
        xx = int(i * BG_W / 10 + rng.uniform(0, 40))
        hs = house(rng, w=int(rng.integers(60, 80)), floors=1 + int(rng.random() < 0.5),
                   roof=ROOF_RED if i % 3 else ROOF_SLATE, gable=bool(i % 2))
        a = hs[..., 3] > 0
        hs[a] = mix(hs[a], col("4a5a78"), 0.35)
        for dx in (0, -BG_W):
            over(near, hs, xx + dx, 300 - hs.shape[0] + 6)
    wall = rect_mask(BG_W, BG_H, 0, 296, BG_W, BG_H)
    near[wall] = surface(wall, pal("3a3a4c", "4c4e62", "626678", "7a7e90"), rng, base=0.55, side=0.0, grain=0.1)[wall]
    stones(near, wall, rng, pal("2e2e3e", "4c4e62", "626678", "7a7e90"), 16, 8, y0=296)
    for xx in range(0, BG_W, 14):
        cren = rect_mask(BG_W, BG_H, xx, 288, xx + 8, 297)
        near[cren] = pal("626678")[0]
        near[rect_mask(BG_W, BG_H, xx, 288, xx + 8, 289)] = pal("7a7e90")[0]
    for xx in range(60, BG_W, 240):
        tw = rect_mask(BG_W, BG_H, xx, 250, xx + 30, BG_H)
        near[tw] = shade(tw, pal("3a3a4c", "4c4e62", "626678", "7a7e90", "8e92a2"), cyl=True, ambient=0.3)[tw]
        rf = Mask(BG_W, BG_H).poly([(xx - 4, 252), (xx + 15, 222), (xx + 34, 252)]).get()
        near[rf] = tiles(rf, ROOF_SLATE, rng, 5, 4)[rf]
        near[rect_mask(BG_W, BG_H, xx + 13, 262, xx + 17, 272)] = GLOW[3]
    near = outline(near, col("1e1e2a"))
    save(near, os.path.join(out, "bg_4.png"))
    # --- chão ---
    save(cobble(256, 128, rng, STONE_WARM, pal("2a2420", "3a302a", "4a3e34"), moss=pal("2c3e24", "3c5228", "4e6a30"),
                grid=(20, 13)), os.path.join(out, "chao.png"))
    save(grass_floor(256, 128, rng, pal("23382a", "2e4630", "3a5634", "4a6638", "5e783e"), flowers=FLOWERS,
                     dirt=pal("4a3c2e", "584834", "66543c"), dirt_amount=0.74),
         os.path.join(out, "chao_fundo.png"))
    save(curb(256, 10, rng, STONE), os.path.join(out, "borda.png"))
    # --- quebráveis ---
    save(barrel(24, 32, rng=rng), os.path.join(out, "barril.png"))
    save(crate(30, 26, rng=rng), os.path.join(out, "caixa.png"))
    # --- objetos ---
    props = {
        "barril": barrel(24, 32, rng=rng), "barris": barrel_group(rng), "caixas": crate_stack(rng),
        "caixa": crate(28, 24, rng=rng), "sacos": sacks(rng), "feno": hay_bale(rng), "cerca": fence(rng),
        "carroca": cart(rng), "poco": well(rng), "lampiao": lamp_post(rng),
        "estandarte_fogo": banner_pole(rng, ELEMENTS["fogo"]), "estandarte_agua": banner_pole(rng, ELEMENTS["agua"]),
        "estandarte_folha": banner_pole(rng, ELEMENTS["folha"]), "estandarte_cristal": banner_pole(rng, ELEMENTS["cristal"]),
        "barraca_frutas": market_stall(rng, CLOTH_RED, "frutas"), "barraca_potes": market_stall(rng, CLOTH_BLUE, "potes"),
        "floreira": flower_box(rng), "banco": bench(rng), "placa": signpost(rng), "aboboras": pumpkins(rng),
        "moita": bush(40, 28, LEAF, rng), "moita_flor": bush(36, 26, LEAF, rng, flowers=FLOWERS),
        "casa1": house(rng, w=96, floors=2, roof=ROOF_RED),
        "casa2": house(rng, w=84, floors=2, roof=ROOF_SLATE, gable=True),
        "casa3": house(rng, w=100, floors=1, roof=ROOF_RED, gable=True, sign=GOLD),
        "casa4": house(rng, w=78, floors=2, roof=ROOF_RED, plaster=pal("6a5a4a", "8e7a62", "ae9a7c", "c8b694", "ddd0b0"), sign=CLOTH_RED),
        "torre": stone_tower(rng), "carvalho1": oak(84, 120, rng), "carvalho2": oak(70, 104, rng),
        "estatua_fogo": statue(rng, "fogo"), "estatua_agua": statue(rng, "agua"), "estatua_vento": statue(rng, "vento"),
        "templo": temple(rng), "braseiro": brazier(rng),
        "grama1": tuft(18, 12, GRASS, rng), "grama2": tuft(16, 10, GRASS, rng, flowers=FLOWERS),
        "pedrinhas": pebbles(20, 8, STONE_WARM, rng), "flores": tuft(14, 10, LEAF, rng, blades=5, flowers=FLOWERS),
    }
    save_props(out, props)


def campo_ferro(out, rng):
    # --- céu noturno com lua e estrelas ---
    s = sky(["0a0c1c", "12162a", "1c2038", "2a2c4a", "3c3858", "54486a"], span=(150, 305))
    for _ in range(500):
        x, y = int(rng.integers(0, BG_W)), int(rng.integers(0, 280))
        s[y, x] = mix(col("ffffff"), s[y, x], rng.uniform(0.0, 0.6))
    moon = Mask(BG_W, BG_H).circle(300, 268, 12).get()
    glow_m = Mask(BG_W, BG_H).circle(300, 268, 24).get()
    s[glow_m & ~moon] = mix(s[glow_m & ~moon], col("8a88b0"), 0.25)
    s[moon] = shade(moon, pal("9a9cb8", "c2c4da", "e6e6f2"), ambient=0.5, soft=1.0)[moon]
    clouds(s, rng, "4a4668", "2a2840", 9, (220, 290), size=(70, 140))
    save(s, os.path.join(out, "bg_1.png"))
    # --- montanhas escuras e a fortaleza em ruínas ---
    m, hts = mountains(rng, 330, 100, pal("12142a", "1a1e36", "242a46", "303856"))
    c = castle(rng)
    brk = Mask(c.shape[1], c.shape[0]).poly([(60, 0), (110, 0), (100, 50), (80, 40)]).get()
    c[brk] = 0
    a = c[..., 3] > 0
    lum = c[..., :3].mean(-1) / 255.0
    c[a] = ramp(np.clip(lum * 0.7 + 0.1, 0, 1), pal("161a30", "20263e", "2c3450"))[a]
    cx = int(np.argmin(hts[300:800])) + 300
    over(m, c, cx - c.shape[1] // 2, int(hts[cx]) - c.shape[0] + 34)
    save(m, os.path.join(out, "bg_2.png"))
    # --- colinas com árvores mortas e cruzes ---
    hill_pal = pal("14161e", "1c202a", "262a36", "323644")
    x = np.arange(BG_W) / BG_W
    hgt = 300 - (18 * np.sin(2 * math.pi * (3 * x + 0.3)) + 10 * np.sin(2 * math.pi * (7 * x + 0.1)) + 24)
    hills = ridge(BG_W, BG_H, hgt, hill_pal, rng=rng)
    for i in range(18):
        xx = int(rng.uniform(0, BG_W))
        t = dead_tree(rng, 40, 60)
        a = t[..., 3] > 0
        t[a] = mix(t[a], col("1a1e2c"), 0.6)
        over(hills, t, xx - 20, int(hgt[xx]) - 56)
    for i in range(30):
        xx = int(rng.uniform(0, BG_W))
        y = int(hgt[xx]) + int(rng.integers(2, 20))
        hills[y - 6:y, xx:xx + 1] = col("3a3e50")
        hills[y - 5, xx - 1:xx + 2] = col("3a3e50")
    save(hills, os.path.join(out, "bg_3.png"))
    # --- paliçada quebrada, tendas rasgadas e fogueiras ---
    near = np.zeros((BG_H, BG_W, 4), np.uint8)
    trees = tree_line(rng, 292, pal("0e1416", "141c1e", "1c2628", "243032"), 16, (12, 20), "0a0e10")
    over(near, trees)
    x = 0
    while x < BG_W:
        ph = int(rng.integers(26, 44))
        if rng.random() < 0.18:
            x += int(rng.integers(10, 30))
            continue
        stake = Mask(BG_W, BG_H).poly([(x, 312), (x + 7, 312), (x + 7, 312 - ph), (x + 3, 312 - ph - 6), (x, 312 - ph)]).get()
        near[stake] = surface(stake, pal("1a1414", "2a2020", "3a2e2c", "4a3c38"), rng, base=0.45, side=0.35, vert=0.25, grain=0.15)[stake]
        near[rect_mask(BG_W, BG_H, x, 312 - ph - 2, x + 2, 312 - ph + 10) & stake] = col("5a5068")
        x += 7
    for xx in range(80, BG_W, 320):
        tent = Mask(BG_W, BG_H).poly([(xx, 312), (xx + 30, 270), (xx + 62, 312)]).get()
        near[tent] = surface(tent, pal("2a1a1c", "3e2426", "542e2e", "6a3a36"), rng, base=0.5, side=0.25, grain=0.1)[tent]
        near[Mask(BG_W, BG_H).poly([(xx + 24, 312), (xx + 30, 284), (xx + 36, 312)]).get()] = col("0c0a0e")
    for xx in range(240, BG_W, 320):
        fire = brazier(rng)
        over(near, fire, xx, 312 - fire.shape[0])
    ground = rect_mask(BG_W, BG_H, 0, 310, BG_W, BG_H)
    near[ground] = surface(ground, pal("161418", "1e1a1e", "262226"), rng, base=0.5, side=0.0, grain=0.2)[ground]
    near = outline(near, col("08080c"))
    save(near, os.path.join(out, "bg_4.png"))
    # --- chão: terra batida com lama e capim seco ---
    dry = pal("262a24", "30342a", "3a3e30", "464834")
    save(earth(256, 128, rng, pal("1a1a20", "222228", "2a2a30", "343238", "3e3a3e"),
               specks_pal=[col("4a4850"), col("5a3a2c"), col("121216")], grass=dry, grass_amount=0.66), os.path.join(out, "chao.png"))
    save(grass_floor(256, 128, rng, dry, dirt=pal("1a1a20", "222228", "2a2a30"), dirt_amount=0.6), os.path.join(out, "chao_fundo.png"))
    # --- quebráveis ---
    save(barrel(24, 32, wood=WOOD_GREY, hoop=RUST, rng=rng), os.path.join(out, "barril.png"))
    save(crate(30, 26, wood=WOOD_GREY, rng=rng), os.path.join(out, "caixa.png"))
    props = {
        "espada1": sword_in_ground(rng, 34), "espada2": sword_in_ground(rng, 30, tilt=4),
        "espada3": sword_in_ground(rng, 38, tilt=-5), "lancas": spear_cluster(rng),
        "escudo_redondo": shield_round(rng), "escudo_espada": leaning_shield(rng), "elmo": helmet(rng),
        "armaduras": armor_pile(rng), "tumulo1": tombstone(rng, "round"), "tumulo2": tombstone(rng, "cross"),
        "tumulo3": tombstone(rng, "broken"), "estacas": stakes(rng), "roda": broken_wheel(rng),
        "bandeira_rasgada": torn_banner(rng), "braseiro": brazier(rng), "cranio": skull(rng),
        "barris": barrel_group(rng), "capim": tuft(18, 12, pal("2a2a1c", "3a3a24", "4c4a2c", "605a34", "746a3c"), rng, line=LINE_NIGHT),
        "arvore_morta1": dead_tree(rng, 90, 140), "arvore_morta2": dead_tree(rng, 76, 120),
        "cripta": crypt(rng), "arco_ruina": ruined_arch(rng), "catapulta": catapult(rng),
        "armadura_gigante": giant_armor(rng), "torre_vigia": watch_tower_ruin(rng),
        "ossos": bones(rng), "pedrinhas": pebbles(20, 8, pal("1e1c22", "2e2c34", "403e48", "54525c"), rng, line=LINE_NIGHT),
        "elmo_peq": helmet(rng, 14, 11),
    }
    # o barril_group usa madeira clara: escurece para a noite
    b = props["barris"]
    a = b[..., 3] > 0
    b[a] = mix(b[a], col("2a2a3a"), 0.35)
    save_props(out, props)


SCENES = {"vila": vila, "campo_ferro": campo_ferro}


def main():
    wanted = sys.argv[1:] or list(SCENES)
    for name in wanted:
        out = os.path.join(ROOT, name)
        os.makedirs(os.path.join(out, "props"), exist_ok=True)
        for f in os.listdir(os.path.join(out, "props")):
            if f.endswith(".png"):
                os.remove(os.path.join(out, "props", f))
        SCENES[name](out, rng_for(name))
        print(name, "ok:", len([f for f in os.listdir(os.path.join(out, "props")) if f.endswith(".png")]), "objetos")


if __name__ == "__main__":
    main()
