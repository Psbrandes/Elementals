"""Gera a arte do cenário padrão do Elementals: o Templo dos Elementos em ruínas.

Arte original feita em código (sem pacote de terceiros), no estilo dos heróis:

    python3 tools/gerar_templo.py               # gera os dois
    python3 tools/gerar_templo.py ruinas        # só a fase 1

    ruinas/       Fase 1, Templo dos Elementos: ruínas a céu aberto numa manhã dourada,
                  piso de lajes rachadas, colunas quebradas, os altares dos 8 elementos
                  com cristais, estátuas de guardiões, obeliscos e o santuário atrás do chefe.
    catacumbas/   Fase 2, Cemitério de Ferro: as catacumbas embaixo do templo, onde dormem
                  os cavaleiros de ferro. Arcos, nichos com crânios, sarcófagos, velas,
                  armaduras enferrujadas e cristais que brilham no escuro.

Cada pasta tem: bg_1..4.png (fundo + 3 camadas), chao.png (piso, emenda nos 4 lados),
chao_fundo.png (o chão atrás do piso), borda.png (degrau entre os dois), props/*.png,
barril.png e caixa.png (quebráveis: urna e baú). As sementes são fixas.
Usa as peças e paletas de tools/gerar_reino.py.
"""
import math
import os
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(__file__))
from pixel import Mask, clumps, col, fbm, lathe, mix, noise, outline, over, pad, pal, ramp, shade, specks, trim
from gerar_cenarios import clouds, ridge
import pixel
from gerar_reino import (BG_H, BG_W, BONE, ELEMENTS, FLOWERS, GLOW, GOLD, GRASS, IRON, LEAF, LINE, LINE_NIGHT, ROOT,
                         RUST, STONE, WOOD, armor_pile, bones, brazier, bush, finish, giant_armor, helmet, mountains,
                         oak, pebbles, rect_mask, rng_for, shield_kite, shield_round, skull, sky, statue,
                         stones, surface, sword_in_ground, tree_line, tuft)

# --- Visual moderno (o mesmo dos heróis novos) -------------------------------------
# Sem pontilhado: as faixas de cor ficam limpas (o limiar do Bayer vira 0,5 fixo).
pixel.BAYER[:] = 0.5
# Troca de matiz: a sombra puxa para azul-roxo (0,70) e ganha saturação; a luz puxa para
# amarelo quente (0,14) e perde um pouco. Contorno com o tom mais escuro da própria cor.
SHADOW_HUE, LIGHT_HUE = 0.70, 0.14


def _rgb_to_hsv(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = rgb.max(-1)
    mn = rgb.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rm = m & (mx == r)
    gm = m & (mx == g) & ~rm
    bm = m & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6
    h[gm] = (b - r)[gm] / d[gm] + 2
    h[bm] = (r - g)[bm] / d[bm] + 4
    h = h / 6.0
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def _hsv_to_rgb(h, s, v):
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    out = np.zeros(h.shape + (3,))
    for k, (a, b, c) in enumerate([(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]):
        sel = i == k
        out[sel, 0], out[sel, 1], out[sel, 2] = a[sel], b[sel], c[sel]
    return out


def _toward(h, target, w):
    d = ((target - h + 0.5) % 1.0) - 0.5
    return (h + d * w) % 1.0


def modern(img, amount=1.0, outline_fix=True):
    """Troca de matiz nas sombras e luzes e contorno colorido (tom mais escuro da cor vizinha)."""
    out = img.copy()
    a = out[..., 3] > 0
    if outline_fix:
        line_cols = [col(LINE)[:3], col(LINE_NIGHT)[:3], col("2a2428")[:3], col("1e1e2a")[:3], col("08080c")[:3]]
        is_line = np.zeros(a.shape, bool)
        for c in line_cols:
            is_line |= (out[..., :3] == c).all(-1)
        is_line &= a
        inner = a & ~is_line
        if inner.any() and is_line.any():
            _, (iy, ix) = ndi.distance_transform_edt(~inner, return_indices=True)
            near = out[iy, ix, :3].astype(float)
            out[..., :3] = np.where(is_line[..., None], (near * 0.42).astype(np.uint8), out[..., :3])
    rgb = out[..., :3].astype(float) / 255.0
    h, s, v = _rgb_to_hsv(rgb)
    luma = rgb @ np.array([0.3, 0.59, 0.11])
    ws = np.clip((0.5 - luma) / 0.5, 0, 1) * 0.45 * amount
    wh = np.clip((luma - 0.62) / 0.38, 0, 1) * 0.35 * amount
    grey = s < 0.08
    h = np.where(grey & (ws > 0), SHADOW_HUE, np.where(grey & (wh > 0), LIGHT_HUE, h))
    h = _toward(h, SHADOW_HUE, ws)
    h = _toward(h, LIGHT_HUE, wh)
    s = np.clip(np.maximum(s * (1 + 0.35 * ws) - 0.12 * wh, np.where(ws > 0, 0.22 * ws, 0.1 * wh)), 0, 1)
    v = np.clip(v * (1 + 0.06 * wh) * (1 - 0.04 * ws), 0, 1)
    new = (_hsv_to_rgb(h, s, v) * 255).round().astype(np.uint8)
    out[..., :3] = np.where(a[..., None], new, out[..., :3])
    return out


def save(img, path, **kw):
    pixel.save(modern(img, **kw), path)


def save_props(out, props):
    for name, img in props.items():
        save(img, os.path.join(out, "props", name + ".png"))


def haze(img, color, amount):
    """Perspectiva aérea: as camadas do fundo somem na cor da névoa."""
    a = img[..., 3] > 0
    img[a] = mix(img[a], col(color), amount)
    return img

# Pedra do templo: arenito claro e quente (dia) e pedra fria (catacumbas).
SAND = pal("4a3a36", "6a564c", "8c7664", "ac967c", "c8b494", "e0d0b0")
MARBLE = pal("5a5662", "7a7682", "9a96a0", "bab6bc", "d6d2d4", "ece8e6")
CRYPT = pal("16161e", "22222c", "30303c", "40404e", "54546a", "6c6c84")
MOSS = pal("223a24", "2e4c2a", "3e6230", "527a38")
EL_ORDER = ["fogo", "agua", "folha", "vento", "terra", "metal", "cristal", "gelo"]


def halo(out, cx, cy, r, color, amount=0.45):
    """Brilho suave em volta de um ponto (só onde já tem pixel)."""
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - cx, yy - cy) / r
    k = np.clip(1 - d, 0, 1) ** 1.5 * amount
    a = out[..., 3] > 0
    for c in range(3):
        ch = out[..., c].astype(float)
        ch[a] = ch[a] + (color[c] - ch[a]) * k[a]
        out[..., c] = ch.astype(np.uint8)
    return out


def crystal(w, h, palette, rng, count=3, line=LINE):
    """Cachinho de cristais pontudos, com a face esquerda clara."""
    out = np.zeros((h, w, 4), np.uint8)
    for i in range(count):
        cw = int(rng.integers(max(4, w // 5), max(5, w // 3)))
        chh = int(h * (1.0 if i == 0 else rng.uniform(0.45, 0.75)))
        x = (w - cw) // 2 + (0 if i == 0 else int(rng.integers(-w // 3, w // 3)))
        m = Mask(cw, chh).poly([(0, chh - 1), (0, chh * 0.3), (cw / 2, 0), (cw - 1, chh * 0.3), (cw - 1, chh - 1)]).get()
        c = np.zeros((chh, cw, 4), np.uint8)
        left = m & (np.arange(cw)[None, :] < cw / 2)
        c[m] = palette[2]
        c[left] = palette[3]
        c[m & (np.arange(cw)[None, :] == int(cw / 2))] = palette[4]
        c[m & (np.arange(chh)[:, None] > chh * 0.8)] = palette[1]
        tmp = np.zeros_like(out)
        over(tmp, c, max(0, min(w - cw, x)), h - chh)
        if i == 0:
            out = tmp
        else:
            keep = out[..., 3] > 0
            tmp[keep] = out[keep]
            out = tmp
    return finish(out, line)


# =============================================================================
# Ruínas (fase 1)
# =============================================================================

def column(rng, h, w=18, stone=SAND, broken=True, moss=True, capital=True):
    out = np.zeros((h, w + 6, 4), np.uint8)
    W = w + 6
    body = rect_mask(W, h, 3, 6 if capital else 0, 3 + w, h - 5)
    if broken:
        top = 6 + int(rng.integers(0, 6))
        brk = Mask(W, h).poly([(0, 0), (W, 0), (W, top + rng.integers(2, 8)), (W * 0.6, top + rng.integers(-3, 4)),
                               (W * 0.3, top + rng.integers(4, 10)), (0, top)]).get()
        body &= ~brk
    sh = shade(body, stone, cyl=True, ambient=0.28)
    out[body] = sh[body]
    for fx in range(3 + 4, 3 + w - 2, 4):
        flute = rect_mask(W, h, fx, 0, fx + 1, h - 5) & body
        out[flute] = mix(out[flute], stone[0], 0.35)
    base = rect_mask(W, h, 0, h - 6, W, h)
    out[base] = surface(base, stone, rng, base=0.6, side=0.25, grain=0.08)[base]
    out[rect_mask(W, h, 0, h - 6, W, h - 5)] = stone[5]
    if capital and not broken:
        cap = rect_mask(W, h, 0, 0, W, 6)
        out[cap] = surface(cap, stone, rng, base=0.7, side=0.25, grain=0.05)[cap]
        out[rect_mask(W, h, 1, 4, W - 1, 6)] = stone[2]
    # rachaduras e musgo
    a = out[..., 3] > 0
    for _ in range(2):
        x0 = rng.uniform(5, w)
        y0 = rng.uniform(h * 0.2, h * 0.7)
        cr = Mask(W, h).line([(x0, y0), (x0 + rng.uniform(-4, 4), y0 + 6), (x0 + rng.uniform(-3, 3), y0 + 12)], 1).get()
        out[cr & a] = stone[0]
    if moss:
        mm = (fbm(W, h, 3, 6, rng) > 0.55) & a & (np.arange(h)[:, None] > h * 0.55)
        out[mm] = ramp(noise(W, h, 6, 12, rng), MOSS)[mm]
    return finish(trim(out))


def column_drum(rng, stone=SAND):
    """Pedaço de coluna caído de lado (cilindro deitado, com a ponta à mostra)."""
    w, h = 40, 18
    out = np.zeros((h, w, 4), np.uint8)
    body = rect_mask(w, h, 6, 0, w, h)
    t = np.tile(np.abs(np.linspace(1, -1, h))[:, None], (1, w))
    lit = np.clip(0.85 - t * 0.6 - np.linspace(0, 1, h)[:, None] * 0.25, 0, 1)
    out[body] = ramp(lit, stone)[body]
    for fy in range(3, h - 2, 4):
        out[rect_mask(w, h, 6, fy, w, fy + 1)] = stone[2]
    end = Mask(w, h).ellipse(0, 0, 12, h - 1).get()
    out[end] = surface(end, stone, rng, base=0.75, side=0.2, grain=0.1)[end]
    ring = end & ~Mask(w, h).ellipse(2, 2, 10, h - 3).get()
    out[ring] = stone[3]
    return finish(out)


def rubble(rng, w=44, h=20, stone=SAND):
    out = np.zeros((h, w, 4), np.uint8)
    for _ in range(9):
        bw, bh = int(rng.integers(6, 15)), int(rng.integers(4, 9))
        m = Mask(bw, bh).poly([(0, bh - 1), (1, 1), (bw * 0.6, 0), (bw - 1, 2), (bw - 1, bh - 1)]).get()
        b = surface(m, stone, rng, base=rng.uniform(0.45, 0.75), side=0.25, vert=0.2, grain=0.1)
        b = outline(pad(b, 1), stone[0])
        x = int(rng.integers(0, w - bw))
        y = int(h - bh - 1 - rng.integers(0, max(1, h - bh - 2)) * (1 - abs(x + bw / 2 - w / 2) / (w / 2)))
        tmp = out.copy()
        over(tmp, b, x, max(0, y))
        out = tmp
    return finish(trim(out))


def altar(rng, element, stone=SAND, line=LINE):
    """Altar do elemento: pedestal com runa acesa e o cristal flutuando em cima."""
    w, h = 30, 56
    out = np.zeros((h, w, 4), np.uint8)
    p = ELEMENTS[element]
    ped = Mask(w, h).rect(5, 30, w - 6, h - 1).rect(2, 26, w - 3, 31).rect(1, h - 6, w - 2, h - 1).get()
    out[ped] = surface(ped, stone, rng, base=0.6, side=0.25, grain=0.1)[ped]
    out[rect_mask(w, h, 2, 26, w - 3, 28)] = stone[5]
    out[rect_mask(w, h, 1, h - 6, w - 2, h - 5)] = stone[4]
    rune = Mask(w, h).poly([(w // 2, 34), (w // 2 + 5, 41), (w // 2, 48), (w // 2 - 5, 41)]).get()
    inner = Mask(w, h).poly([(w // 2, 37), (w // 2 + 2, 41), (w // 2, 45), (w // 2 - 2, 41)]).get()
    out[rune] = p[1]
    out[rune & ~inner] = p[3]
    out[inner] = p[4]
    cr = Mask(w, h).poly([(w // 2, 1), (w // 2 + 7, 10), (w // 2, 22), (w // 2 - 7, 10)]).get()
    c = np.zeros((h, w, 4), np.uint8)
    c[cr] = p[2]
    c[cr & (np.arange(w)[None, :] < w // 2)] = p[3]
    c[cr & (np.arange(h)[:, None] < 10) & (np.arange(w)[None, :] < w // 2)] = p[4]
    c[cr & (np.arange(h)[:, None] > 16)] = p[1]
    out[cr] = c[cr]
    halo(out, w / 2, 11, 16, p[4], 0.35)
    halo(out, w / 2, 41, 10, p[4], 0.3)
    # faíscas em volta do cristal
    for _ in range(5):
        x, y = int(rng.integers(3, w - 3)), int(rng.integers(2, 24))
        if not cr[y, x]:
            out[y, x] = p[4]
    return finish(out, line)


def obelisk(rng, stone=SAND, element="cristal", h=110):
    w = 26
    out = np.zeros((h, w, 4), np.uint8)
    m = Mask(w, h).poly([(4, h - 1), (6, 16), (w // 2, 2), (w - 7, 16), (w - 5, h - 1)]).get()
    out[m] = surface(m, stone, rng, base=0.6, side=0.35, vert=0.1, grain=0.12)[m]
    p = ELEMENTS[element]
    for i, y in enumerate(range(24, h - 14, 12)):
        g = Mask(w, h).poly([(w // 2, y), (w // 2 + 3, y + 4), (w // 2, y + 8), (w // 2 - 3, y + 4)]).get()
        out[g] = p[3] if i % 2 else p[4]
    halo(out, w / 2, h / 2, h / 2, p[4], 0.2)
    crack = Mask(w, h).line([(w * 0.7, h * 0.3), (w * 0.6, h * 0.45), (w * 0.72, h * 0.6)], 1).get() & m
    out[crack] = stone[0]
    mm = (fbm(w, h, 3, 8, rng) > 0.55) & m & (np.arange(h)[:, None] > h * 0.6)
    out[mm] = ramp(noise(w, h, 6, 16, rng), MOSS)[mm]
    return finish(out)


def colonnade(rng, n=3, stone=SAND, h=120, gap=30, broken_end=True):
    """Fileira de colunas com o lintel por cima (pedaço de pórtico em pé)."""
    cw = 18
    w = n * (cw + 6) + (n - 1) * gap
    out = np.zeros((h, w, 4), np.uint8)
    for i in range(n):
        ch = h - 14 if not (broken_end and i == n - 1) else int(h * 0.62)
        c = column(rng, ch, cw, stone, broken=(broken_end and i == n - 1), capital=True)
        over(out, c, i * (cw + 6 + gap) - 1, h - c.shape[0])
    lw = w if not broken_end else w - (cw + 6 + gap) + 8
    lin = rect_mask(w, h, 0, 0, lw, 14)
    brk = Mask(w, h).poly([(lw - 14, 0), (lw, 0), (lw, 14), (lw - 8, 14), (lw - 18, 6)]).get()
    lin &= ~brk
    out[lin] = surface(lin, stone, rng, base=0.66, side=0.2, vert=0.15, grain=0.08)[lin]
    out[rect_mask(w, h, 0, 10, lw, 11) & lin] = stone[2]
    for x in range(6, lw - 10, 12):
        out[rect_mask(w, h, x, 3, x + 6, 8) & lin] = stone[3]
    vine = (clumps(w, 40, rng, r=2.5, density=0.08) > 0.3)
    vm = np.zeros((h, w), bool)
    vm[:40] = vine
    vm &= (out[..., 3] > 0)
    out[vm] = ramp(noise(w, h, 20, 20, rng), LEAF[1:5])[vm]
    for _ in range(4):
        x = int(rng.integers(4, max(5, lw - 4)))
        L = int(rng.integers(10, 30))
        hang = rect_mask(w, h, x, 12, x + 1, 12 + L)
        out[hang & (out[..., 3] == 0) | hang] = LEAF[3]
    return finish(out)


def fallen_head(rng, stone=MARBLE):
    """Cabeça de estátua gigante caída, meio enterrada."""
    w, h = 50, 34
    out = np.zeros((h, w, 4), np.uint8)
    m = Mask(w, h).ellipse(4, 2, w - 6, h + 18).get()
    m[h - 2:] = False
    out[m] = shade(m, stone, ambient=0.25, soft=1.2)[m]
    # rosto de lado: olho fechado, nariz, coroa
    out[Mask(w, h).line([(14, 15), (22, 16)], 1).get() & m] = stone[1]
    out[Mask(w, h).line([(30, 15), (38, 16)], 1).get() & m] = stone[1]
    out[Mask(w, h).poly([(25, 15), (28, 24), (23, 24)]).get() & m] = stone[2]
    out[Mask(w, h).line([(21, 28), (30, 28)], 1).get() & m] = stone[1]
    crown = Mask(w, h).poly([(8, 8), (12, 0), (16, 6), (20, -1), (24, 5), (28, -1), (32, 6), (36, 0), (40, 8)]).get()
    out[crown & ~m] = GOLD[2]
    out[crown & m] = GOLD[3]
    mm = (fbm(w, h, 3, 3, rng) > 0.55) & m
    out[mm] = ramp(noise(w, h, 10, 8, rng), MOSS)[mm]
    ground = rect_mask(w, h, 0, h - 4, w, h)
    out[ground] = ramp(np.full((h, w), 0.5), GRASS)[ground]
    return finish(out)


def urn(rng, w=20, h=26, stone=pal("3a2420", "5a362a", "7a4c34", "9a6440", "b47e52"), band=GOLD):
    def prof(t):
        if t < 0.12:
            return w * 0.28
        if t < 0.22:
            return w * 0.2
        return (w / 2 - 1) * math.sin(math.pi * min(1, (t - 0.1) / 0.95)) ** 0.7
    m = lathe(w, h, prof)
    out = shade(m, stone, cyl=True, ambient=0.25)
    for y in (int(h * 0.45), int(h * 0.48)):
        out[y][m[y]] = band[3]
    out[int(h * 0.3)][m[int(h * 0.3)]] = band[2]
    return finish(out)


def stele(rng, stone=SAND, element="vento"):
    w, h = 28, 44
    out = np.zeros((h, w, 4), np.uint8)
    m = Mask(w, h).rect(2, 8, w - 3, h - 1).ellipse(2, 0, w - 3, 16).get()
    brk = Mask(w, h).poly([(w * 0.55, 0), (w, 0), (w, 18), (w * 0.75, 10)]).get()
    m &= ~brk
    out[m] = surface(m, stone, rng, base=0.6, side=0.25, grain=0.1)[m]
    p = ELEMENTS[element]
    for i, y in enumerate(range(14, h - 6, 6)):
        for x in range(6, w - 6, 5):
            if rng.random() < 0.75:
                out[y:y + 3, x:x + 2] = stone[1] if (i + x) % 3 else p[3]
    return finish(out)


def stone_lantern(rng, stone=SAND):
    w, h = 20, 38
    out = np.zeros((h, w, 4), np.uint8)
    post = rect_mask(w, h, 7, 18, 13, h - 4)
    out[post] = surface(post, stone, rng, base=0.55, side=0.3, grain=0.08)[post]
    base = rect_mask(w, h, 3, h - 5, w - 3, h)
    out[base] = stone[3]
    box = rect_mask(w, h, 4, 8, w - 4, 18)
    out[box] = surface(box, stone, rng, base=0.6, side=0.3, grain=0.05)[box]
    out[rect_mask(w, h, 7, 10, w - 7, 16)] = GLOW[3]
    out[rect_mask(w, h, 8, 11, w - 8, 14)] = GLOW[4]
    roof = Mask(w, h).poly([(0, 9), (w // 2, 0), (w - 1, 9)]).get()
    out[roof] = surface(roof, stone, rng, base=0.7, side=0.3, grain=0.05)[roof]
    halo(out, w / 2, 13, 12, GLOW[4], 0.3)
    return finish(out)


def ruined_temple(rng, w=170, h=140):
    """Santuário principal: frontão rachado, colunas (uma caída), os 8 cristais no friso
    e a luz dos elementos saindo da porta."""
    out = np.zeros((h, w, 4), np.uint8)
    st = SAND
    steps = rect_mask(w, h, 0, h - 14, w, h)
    out[steps] = surface(steps, st, rng, base=0.55, side=0.2, grain=0.08)[steps]
    for y in (h - 10, h - 5):
        out[rect_mask(w, h, 0, y, w, y + 1)] = st[1]
    inner = rect_mask(w, h, 12, 50, w - 12, h - 14)
    out[inner] = surface(inner, pal("140e18", "221a26", "302434"), rng, base=0.4, side=0.3, grain=0.1)[inner]
    door = Mask(w, h).rect(w // 2 - 9, h - 52, w // 2 + 9, h - 14).ellipse(w // 2 - 9, h - 62, w // 2 + 9, h - 42).get()
    yy = np.arange(h)[:, None] * np.ones((1, w))
    out[door] = ramp(np.clip((yy - (h - 66)) / 52, 0, 1), pal("ffe8a0", "ffc456", "e89a30", "b0661c"))[door]
    halo(out, w / 2, h - 34, 50, GLOW[4], 0.3)
    n = 6
    for i in range(n):
        x = int(12 + i * (w - 36) / (n - 1))
        x += -12 if i == 2 else (12 if i == 3 else 0)
        if i == 4:
            c = column(rng, int((h - 64) * 0.5), 12, st, broken=True)
        else:
            c = column(rng, h - 64, 12, st, broken=False)
        over(out, c, x - 3, h - 14 - c.shape[0] + 2)
    ent = rect_mask(w, h, 2, 38, w - 2, 52)
    out[ent] = surface(ent, st, rng, base=0.7, side=0.2, grain=0.06)[ent]
    for i, name in enumerate(EL_ORDER):
        x = 14 + i * (w - 28) // 8
        p = ELEMENTS[name]
        gem = Mask(w, h).poly([(x + 7, 40), (x + 12, 45), (x + 7, 50), (x + 2, 45)]).get()
        out[gem] = p[3]
        out[gem & (np.arange(w)[None, :] < x + 7)] = p[4]
    ped = Mask(w, h).poly([(0, 39), (w // 2, 4), (w - 1, 39)]).get()
    brk = Mask(w, h).poly([(w * 0.62, 0), (w, 0), (w, 30), (w * 0.82, 26), (w * 0.72, 14)]).get()
    ped &= ~brk
    out[ped] = surface(ped, st, rng, base=0.72, side=0.2, grain=0.05)[ped]
    tri = Mask(w, h).poly([(16, 35), (w // 2, 13), (w - 16, 35)]).get() & ped
    out[tri] = st[2]
    sun = Mask(w, h).circle(w // 2, 26, 6).get()
    out[sun] = GOLD[3]
    out[Mask(w, h).circle(w // 2, 26, 2).get()] = GOLD[4]
    # rachadura e trepadeira
    crack = Mask(w, h).line([(w * 0.55, 10), (w * 0.5, 22), (w * 0.56, 34), (w * 0.52, 50)], 1).get()
    out[crack & (out[..., 3] > 0)] = st[0]
    vm = (clumps(w, h, rng, r=3.0, density=0.05) > 0.3) & (out[..., 3] > 0) & (np.arange(h)[:, None] < 60) & \
         ((np.arange(w)[None, :] < 40) | (np.arange(w)[None, :] > w - 50))
    out[vm] = ramp(noise(w, h, 30, 30, rng), LEAF[1:5])[vm]
    return finish(out)


def great_crystal(rng, element="cristal", w=44, h=96):
    p = ELEMENTS[element]
    c = crystal(w, h - 12, p, rng, count=4)
    out = np.zeros((h, w + 2, 4), np.uint8)
    over(out, c, 0, 0)
    base = rubble(rng, w, 16, SAND)
    over(out, base, (w + 2 - base.shape[1]) // 2, h - 12 - base.shape[0] // 2)
    halo(out, w / 2, h * 0.4, h * 0.6, p[4], 0.25)
    return out


def flagstones(w, h, rng, palette, joint, moss=None, size=(32, 16), cracks=True):
    """Lajes grandes do templo (fileiras desencontradas), com rachaduras e musgo nas juntas."""
    out = np.zeros((h, w, 4), np.uint8)
    sw, sh = size
    t_all = np.zeros((h, w))
    jm = np.zeros((h, w), bool)
    for r, y in enumerate(range(0, h, sh)):
        off = (r % 2) * sw // 2 + int(rng.integers(-3, 4))
        x = -off
        while x < w:
            ww = sw + int(rng.integers(-6, 7))
            tone = rng.uniform(0.42, 0.68)
            ys = slice(y, min(h, y + sh))
            for xx in range(x, x + ww):
                X = xx % w
                t_all[ys, X] = tone
            jm[y, :] = True
            jm[ys, x % w] = True
            x += ww
    yy = (np.arange(h) % sh)[:, None] * np.ones((1, w))
    t = t_all + np.where(yy < 2, 0.15, 0) + np.where(yy > sh - 3, -0.1, 0)
    t = t + (noise(w, h, 32, 16, rng) - 0.5) * 0.14
    out[:] = ramp(np.clip(t, 0, 1), palette)
    out[jm] = ramp(noise(w, h, 16, 8, rng), joint)[jm]
    if cracks:
        for _ in range(int(w * h / 1400)):
            x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
            pts = [(x0, y0)]
            for k in range(4):
                pts.append((pts[-1][0] + rng.uniform(-6, 6), pts[-1][1] + rng.uniform(-3, 3)))
            m = Mask(w, h).line(pts, 1).get()
            out[m] = joint[1]
    if moss is not None:
        mm = jm & (fbm(w, h, 4, 2, rng) > 0.64)
        out[mm] = ramp(noise(w, h, 32, 16, rng), moss)[mm]
    out[..., 3] = 255
    return out


def step_edge(w, h, rng, palette):
    """Degrau de pedra entre o piso e o chão de trás (emenda na horizontal)."""
    out = np.zeros((h, w, 4), np.uint8)
    x = 0
    while x < w:
        sw = int(rng.integers(26, 40))
        tone = rng.uniform(0.5, 0.7)
        cell = rect_mask(w, h, x + 1, 0, min(w, x + sw), h)
        t = np.full((h, w), tone) + np.linspace(0.3, -0.3, h)[:, None]
        out[cell] = ramp(np.clip(t, 0, 1), palette)[cell]
        out[rect_mask(w, h, x, 0, x + 1, h)] = palette[0]
        x += sw
    out[rect_mask(w, h, 0, 0, w, 1)] = palette[5]
    out[rect_mask(w, h, 0, h - 1, w, h)] = palette[0]
    out[..., 3] = 255
    return out


def ruinas(out, rng):
    # --- céu de manhã dourada com névoa ---
    # O HUD fica em cima do céu: a faixa que a câmera vê fica num azul médio, não clara demais.
    s = sky(["3a5a8a", "4a6c9a", "5a7ca6", "6a8aae", "8a9eb8", "b0b4bc", "d8c8a8"], span=(200, 360))
    clouds(s, rng, "c8ccd8", "8a96b0", 9, (200, 265), size=(70, 140))
    clouds(s, rng, "d4d4dc", "98a0b4", 6, (245, 285), size=(40, 90))
    save(s, os.path.join(out, "bg_1.png"))
    # --- montanhas azuladas com o colosso e a pirâmide do templo ---
    m, hts = mountains(rng, 330, 110, pal("4a5a7e", "5a6c90", "6e82a4", "8698b8", "a0b0c8"),
                       snow=pal("c8d2e0", "e0e6ee", "f6f8fa"))
    zig = np.zeros((90, 160, 4), np.uint8)
    for i in range(5):
        lv = rect_mask(160, 90, 10 + i * 14, 90 - (i + 1) * 16, 150 - i * 14, 90 - i * 16)
        zig[lv] = ramp(np.full((90, 160), 0.7 - i * 0.05) + np.linspace(0.12, -0.12, 160)[None, :] * np.ones((90, 1)),
                       pal("5c6a8c", "6e7e9e", "8292b0", "98a8c2"))[lv]
    zig[rect_mask(160, 90, 74, 8, 86, 26)] = pal("ffe0a0")[0]
    over(m, zig, 600, int(hts[680]) - 70)
    save(haze(m, "a8b8cc", 0.35), os.path.join(out, "bg_2.png"))
    # --- colinas com floresta e colunas quebradas ---
    x = np.arange(BG_W) / BG_W
    hgt = 300 - (20 * np.sin(2 * math.pi * (2 * x + 0.2)) + 12 * np.sin(2 * math.pi * (5 * x + 0.6)) + 26)
    hills = ridge(BG_W, BG_H, hgt, pal("2e4a46", "3a5a50", "4a6c56", "5e805c", "789462"), rng=rng)
    trees = tree_line(rng, 306, pal("22383a", "2e4a42", "3c5e48", "4e724e"), 24, (7, 12), "1a2a2a")
    over(hills, trees)
    for i in range(10):
        xx = int(i * BG_W / 10 + rng.uniform(0, 50))
        ch = int(rng.integers(20, 44))
        c = column(rng, ch, 6, pal("6a7888", "7e8c9a", "92a0ac", "a6b2bc", "b8c2ca", "c8d0d6"), broken=True, moss=False)
        a = c[..., 3] > 0
        c[a] = mix(c[a], col("7a90a0"), 0.3)
        over(hills, c, xx, int(hgt[xx % BG_W]) - c.shape[0] + 14)
    save(haze(hills, "a0b4c4", 0.22), os.path.join(out, "bg_3.png"))
    # --- colunata em ruínas na frente das copas ---
    near = np.zeros((BG_H, BG_W, 4), np.uint8)
    trees2 = tree_line(rng, 270, pal("1c342c", "284636", "365c3e", "487444", "5e8a4a"), 16, (15, 24), "142420")
    over(near, trees2)
    xx = 0
    k = 0
    while xx < BG_W - 40:
        n = int(rng.integers(2, 5))
        cl = colonnade(rng, n, SAND, h=int(rng.integers(70, 96)), gap=int(rng.integers(14, 24)), broken_end=k % 2 == 0)
        a = cl[..., 3] > 0
        cl[a] = mix(cl[a], col("8a9ab0"), 0.28)
        over(near, cl, xx, 312 - cl.shape[0])
        xx += cl.shape[1] + int(rng.integers(30, 80))
        k += 1
    wall = rect_mask(BG_W, BG_H, 0, 300, BG_W, BG_H)
    wp = pal("6a6464", "7e7674", "948a84", "a89c92")
    near[wall] = surface(wall, wp, rng, base=0.55, side=0.0, grain=0.12)[wall]
    stones(near, wall, rng, wp, 18, 7, y0=300)
    near = outline(near, col("2a2428"))
    save(haze(near, "98aabc", 0.08), os.path.join(out, "bg_4.png"))
    # --- chão ---
    save(flagstones(256, 128, rng, SAND, pal("2e2622", "3e342c", "4c4036"), moss=MOSS), os.path.join(out, "chao.png"))
    from gerar_reino import grass_floor
    save(grass_floor(256, 128, rng, pal("23382a", "2e4630", "3a5634", "4a6638", "5e783e"), flowers=FLOWERS,
                     dirt=pal("6a564c", "8c7664", "ac967c"), dirt_amount=0.7), os.path.join(out, "chao_fundo.png"))
    save(step_edge(256, 10, rng, SAND), os.path.join(out, "borda.png"))
    # --- quebráveis: urna de barro e baú de pedra ---
    save(urn(rng, 22, 30), os.path.join(out, "barril.png"))
    save(chest(rng, SAND), os.path.join(out, "caixa.png"))
    props = {
        "coluna1": column(rng, 70), "coluna2": column(rng, 52), "coluna3": column(rng, 34),
        "coluna_inteira": column(rng, 84, broken=False), "tambor": column_drum(rng), "entulho": rubble(rng),
        "entulho2": rubble(rng, 32, 16), "urna": urn(rng), "urna2": urn(rng, 16, 22),
        "estela": stele(rng, element="vento"), "estela2": stele(rng, element="agua"), "lanterna": stone_lantern(rng),
        "cabeca_caida": fallen_head(rng), "braseiro": brazier(rng),
        "cristais_cristal": crystal(26, 30, ELEMENTS["cristal"], rng), "cristais_gelo": crystal(22, 26, ELEMENTS["gelo"], rng),
        "moita": bush(40, 28, LEAF, rng), "moita_flor": bush(36, 26, LEAF, rng, flowers=FLOWERS),
        "colunata": colonnade(rng, 3, h=118), "colunata2": colonnade(rng, 2, h=104, broken_end=False),
        "carvalho1": oak(84, 120, rng), "carvalho2": oak(70, 104, rng),
        "obelisco_fogo": obelisk(rng, element="fogo"), "obelisco_agua": obelisk(rng, element="agua", h=96),
        "santuario": ruined_temple(rng), "cristal_grande": great_crystal(rng),
        "grama1": tuft(18, 12, GRASS, rng), "grama2": tuft(16, 10, GRASS, rng, flowers=FLOWERS),
        "pedrinhas": pebbles(20, 8, SAND, rng), "flores": tuft(14, 10, LEAF, rng, blades=5, flowers=FLOWERS),
    }
    for el in EL_ORDER:
        props["altar_" + el] = altar(rng, el)
        props["estatua_" + el] = statue(rng, el)
    save_props(out, props)


# =============================================================================
# Catacumbas (fase 2)
# =============================================================================

def chest(rng, stone=SAND, w=30, h=24, line=LINE):
    out = np.zeros((h, w, 4), np.uint8)
    body = rect_mask(w, h, 0, 7, w, h)
    out[body] = surface(body, stone, rng, base=0.55, side=0.25, grain=0.1)[body]
    lid = Mask(w, h).rect(0, 3, w - 1, 8).ellipse(0, 0, w - 1, 7).get()
    out[lid] = surface(lid, stone, rng, base=0.72, side=0.25, grain=0.06)[lid]
    for x in (4, w - 7):
        out[rect_mask(w, h, x, 1, x + 3, h)] = GOLD[2]
    out[rect_mask(w, h, w // 2 - 2, 9, w // 2 + 2, 14)] = GOLD[3]
    return finish(out, line)


def sarcophagus(rng, stone=CRYPT, w=60, h=30):
    out = np.zeros((h, w, 4), np.uint8)
    base = rect_mask(w, h, 2, 12, w - 2, h)
    out[base] = surface(base, stone, rng, base=0.5, side=0.25, grain=0.12)[base]
    for x in range(8, w - 8, 12):
        out[rect_mask(w, h, x, 16, x + 7, h - 4)] = stone[1]
    lid = Mask(w, h).poly([(0, 13), (4, 4), (w - 5, 4), (w - 1, 13)]).get()
    out[lid] = surface(lid, stone, rng, base=0.7, side=0.25, vert=0.2, grain=0.08)[lid]
    # figura de cavaleiro deitado na tampa
    fig = Mask(w, h).ellipse(8, 0, 18, 8).rect(16, 1, w - 12, 7).rect(w - 14, 0, w - 8, 6).get() & ~(rect_mask(w, h, 0, 8, w, h))
    out[fig] = surface(fig, stone, rng, base=0.8, side=0.2, grain=0.05)[fig]
    out[rect_mask(w, h, 22, 2, w - 16, 3)] = IRON[3]
    crack = Mask(w, h).line([(w * 0.6, 4), (w * 0.55, 10), (w * 0.62, 18)], 1).get()
    out[crack & (out[..., 3] > 0)] = stone[0]
    return finish(out, LINE_NIGHT)


def candles(rng, w=24, h=20):
    out = np.zeros((h, w, 4), np.uint8)
    wax = pal("6a5e50", "a09478", "d0c4a0", "ece2c4")
    puddle = Mask(w, h).ellipse(0, h - 5, w - 1, h - 1).get()
    out[puddle] = wax[1]
    for i in range(int(rng.integers(3, 6))):
        cw = int(rng.integers(2, 4))
        ch = int(rng.integers(5, 13))
        x = int(rng.integers(1, w - cw - 1))
        c = rect_mask(w, h, x, h - 3 - ch, x + cw, h - 2)
        out[c] = wax[2]
        out[rect_mask(w, h, x, h - 3 - ch, x + 1, h - 2)] = wax[3]
        fy = h - 3 - ch
        out[max(0, fy - 3):fy, x + cw // 2] = GLOW[4]
        out[max(0, fy - 2):fy, x + cw // 2] = GLOW[3]
    halo(out, w / 2, h / 2, w * 0.7, GLOW[4], 0.25)
    return finish(out, LINE_NIGHT)


def skull_pile(rng, w=36, h=22):
    out = np.zeros((h, w, 4), np.uint8)
    spots = [(2, 10), (12, 10), (22, 10), (7, 3), (17, 3)]
    for x, y in spots[:int(rng.integers(3, 6))]:
        s = skull(rng)
        over(out, s, x + int(rng.integers(-1, 2)), y)
    bn = bones(rng, w, 8)
    tmp = np.zeros_like(out)
    over(tmp, bn, 0, h - 8)
    keep = out[..., 3] > 0
    tmp[keep] = out[keep]
    return trim(tmp)


def wall_torch(rng, w=16, h=48):
    """Tocha num suporte de ferro em pé (o fogo dá a luz da catacumba)."""
    out = np.zeros((h, w, 4), np.uint8)
    pole = rect_mask(w, h, 7, 16, 9, h)
    out[pole] = IRON[2]
    out[rect_mask(w, h, 4, h - 3, 12, h)] = IRON[1]
    cup = Mask(w, h).poly([(3, 12), (12, 12), (10, 18), (5, 18)]).get()
    out[cup] = IRON[3]
    fl = Mask(w, h).poly([(3, 12), (7, 0), (9, 5), (11, 2), (12, 12)]).get()
    t = np.tile(np.linspace(0.2, 1.0, h)[:, None], (1, w))
    out[fl] = ramp(np.clip(t * 4, 0, 1), GLOW)[fl]
    halo(out, w / 2, 8, 14, GLOW[4], 0.3)
    return finish(out, LINE_NIGHT)


def crypt_arch(rng, w=100, h=130, stone=CRYPT):
    out = np.zeros((h, w, 4), np.uint8)
    m = Mask(w, h).rect(0, 30, 20, h - 1).rect(w - 21, 30, w - 1, h - 1).ellipse(0, 0, w - 1, 90).get()
    inner = Mask(w, h).ellipse(20, 20, w - 21, 110).rect(20, 64, w - 21, h - 1).get()
    m &= ~inner
    out[m] = surface(m, stone, rng, base=0.5, side=0.25, grain=0.12)[m]
    stones(out, m, rng, stone, 12, 8)
    key = Mask(w, h).poly([(w // 2 - 6, 18), (w // 2 + 6, 18), (w // 2 + 4, 4), (w // 2 - 4, 4)]).get()
    out[key] = stone[4]
    out[Mask(w, h).circle(w // 2, 11, 2).get()] = ELEMENTS["cristal"][4]
    for x in (0, w - 21):
        out[rect_mask(w, h, x, h - 8, x + 21, h)] = stone[3]
    return finish(out, LINE_NIGHT)


def ossuary_wall(rng, w=120, h=96, stone=CRYPT):
    """Parede com nichos cheios de crânios (as galerias das catacumbas)."""
    out = np.zeros((h, w, 4), np.uint8)
    body = rect_mask(w, h, 0, 0, w, h)
    out[body] = surface(body, stone, rng, base=0.45, side=0.15, grain=0.14)[body]
    stones(out, body, rng, stone, 14, 8)
    for r in range(3):
        for c in range(4):
            x, y = 8 + c * 28, 8 + r * 28
            n = Mask(w, h).rect(x, y + 6, x + 20, y + 22).ellipse(x, y, x + 20, y + 12).get()
            out[n] = pal("08080c")[0]
            for k in range(2):
                sk = skull(rng, 9, 8)
                over(out, sk[1:-1, 1:-1], x + 2 + k * 9, y + 14)
    top = rect_mask(w, h, 0, 0, w, 4)
    out[top] = stone[4]
    return finish(out, LINE_NIGHT)


def pillar_big(rng, w=34, h=140, stone=CRYPT):
    out = np.zeros((h, w, 4), np.uint8)
    body = rect_mask(w, h, 4, 10, w - 4, h - 8)
    out[body] = shade(body, stone, cyl=True, ambient=0.3)[body]
    stones(out, body, rng, stone, 14, 10, y0=10)
    lum = np.linspace(0.2, -0.25, w)[None, :] * np.ones((h, 1))
    mortar = (out[..., :3] == stone[0][:3]).all(-1)
    tone = ramp(np.clip(0.5 + lum + (rng.random((h, w)) - 0.5) * 0.1, 0, 1), stone)
    out[body & ~mortar] = tone[body & ~mortar]
    for y0, y1 in ((0, 10), (h - 8, h)):
        b = rect_mask(w, h, 0, y0, w, y1)
        out[b] = surface(b, stone, rng, base=0.65, side=0.3, grain=0.05)[b]
    chain = rect_mask(w, h, w - 9, 10, w - 8, 60)
    out[chain] = IRON[2]
    for y in range(12, 60, 4):
        out[y, w - 10:w - 7] = IRON[3]
    return finish(out, LINE_NIGHT)


def sealed_door(rng, w=120, h=130, stone=CRYPT):
    """Porta selada do rei, com os 8 cristais apagados em volta e um rasgo de ferrugem."""
    out = np.zeros((h, w, 4), np.uint8)
    frame = Mask(w, h).rect(0, 30, w - 1, h - 1).ellipse(0, 0, w - 1, 64).get()
    out[frame] = surface(frame, stone, rng, base=0.55, side=0.2, grain=0.1)[frame]
    stones(out, frame, rng, stone, 14, 9)
    door = Mask(w, h).rect(22, 46, w - 23, h - 1).ellipse(22, 22, w - 23, 72).get()
    out[door] = surface(door, IRON, rng, base=0.35, side=0.25, grain=0.12)[door]
    out[rect_mask(w, h, w // 2 - 1, 22, w // 2 + 1, h) & door] = IRON[0]
    for y in range(40, h - 4, 18):
        out[rect_mask(w, h, 22, y, w - 23, y + 2) & door] = IRON[3]
    rust = (fbm(w, h, 6, 6, rng) > 0.6) & door
    out[rust] = ramp(noise(w, h, 30, 30, rng), RUST[1:5])[rust]
    for i, name in enumerate(EL_ORDER):
        a = math.pi * (1.05 + i / 7 * 0.9)
        x = w / 2 + math.cos(a) * (w / 2 - 10)
        y = 46 + math.sin(a) * 38
        gem = Mask(w, h).poly([(x, y - 4), (x + 3, y), (x, y + 4), (x - 3, y)]).get()
        out[gem] = ELEMENTS[name][2]
        out[gem & (np.arange(w)[None, :] < x)] = ELEMENTS[name][3]
    sk = skull(rng, 16, 14)
    over(out, sk, w // 2 - 8, 26)
    return finish(out, LINE_NIGHT)


def catacumbas(out, rng):
    # --- fundo: teto e parede de pedra no escuro ---
    s = sky(["0c0c12", "10101a", "141420", "1a1a28", "202030"], span=(150, 310))
    for _ in range(40):
        x, y = int(rng.integers(0, BG_W)), int(rng.integers(220, 300))
        l = int(rng.integers(6, 18))
        s[y:y + l, x] = col("1e1e2c")
    save(s, os.path.join(out, "bg_1.png"))
    # --- caverna ao longe com veios de cristal ---
    m, hts = mountains(rng, 336, 80, pal("12121c", "181824", "1e1e2c", "262636"))
    for _ in range(40):
        x = int(rng.integers(0, BG_W))
        y = int(hts[x]) + int(rng.integers(6, 40))
        p = ELEMENTS[EL_ORDER[int(rng.integers(0, 8))]]
        if y < BG_H - 4:
            m[y:y + 3, x:x + 2] = p[3]
            m[y, x] = p[4]
    save(haze(m, "2a2a44", 0.25), os.path.join(out, "bg_2.png"))
    # --- arcadas no escuro ---
    far = np.zeros((BG_H, BG_W, 4), np.uint8)
    fp = pal("141420", "1a1a28", "222232", "2a2a3c")
    for xx in range(0, BG_W, 80):
        a = crypt_arch(rng, 80, 100, fp.repeat(2, axis=0)[:6] if False else pal("121220", "181826", "1e1e2e", "262636", "2e2e40", "363648"))
        over(far, a, xx, 312 - a.shape[0])
    wall = rect_mask(BG_W, BG_H, 0, 306, BG_W, BG_H)
    far[wall] = surface(wall, fp, rng, base=0.5, side=0.0, grain=0.12)[wall]
    save(haze(far, "262640", 0.15), os.path.join(out, "bg_3.png"))
    # --- parede com nichos de crânios e tochas ---
    near = np.zeros((BG_H, BG_W, 4), np.uint8)
    xx = 0
    while xx < BG_W:
        o = ossuary_wall(rng, 120, 96, pal("181822", "20202c", "2a2a38", "343446", "40405a", "50506c"))
        over(near, o, xx, 312 - o.shape[0])
        xx += o.shape[1]
        p = pillar_big(rng, 26, 110, pal("1c1c28", "262634", "323244", "3e3e54", "4c4c66", "5c5c7a"))
        over(near, p, xx - 13, 314 - p.shape[0])
        t = wall_torch(rng)
        over(near, t, xx - 30, 260)
    over(near, np.zeros((1, 1, 4), np.uint8))
    floor = rect_mask(BG_W, BG_H, 0, 310, BG_W, BG_H)
    near[floor] = surface(floor, pal("141418", "1a1a20", "22222a"), rng, base=0.5, side=0.0, grain=0.2)[floor]
    save(near, os.path.join(out, "bg_4.png"))
    # --- chão ---
    save(flagstones(256, 128, rng, pal("262630", "32323e", "40404c", "4e4e5c", "5e5e6e", "70707e"),
                    pal("0c0c10", "121216", "18181e"), moss=pal("1c2a22", "24342a", "2e4030"), size=(28, 14)),
         os.path.join(out, "chao.png"))
    from gerar_reino import earth
    save(earth(256, 128, rng, pal("141418", "1a1a20", "22222a", "2a2a32", "32323a"),
               specks_pal=[col("4a4850"), col("6e6a60"), col("0c0c10"), col("8a8270")]), os.path.join(out, "chao_fundo.png"))
    save(step_edge(256, 8, rng, pal("16161e", "22222c", "30303c", "40404e", "54546a", "6c6c84")), os.path.join(out, "borda.png"))
    save(urn(rng, 22, 30, stone=pal("1e1c22", "2e2a30", "403a40", "544c50", "6a6064"), band=pal("3a2a14", "5a4020", "7a5a2a", "9a7838")),
         os.path.join(out, "barril.png"))
    save(chest(rng, pal("1e1e26", "2a2a34", "383844", "484856", "5a5a6a", "6e6e80"), line=LINE_NIGHT), os.path.join(out, "caixa.png"))
    cs = pal("1e1e26", "2a2a34", "383844", "484856", "5a5a6a", "6e6e80")
    props = {
        "sarcofago": sarcophagus(rng), "sarcofago2": sarcophagus(rng, w=52), "velas": candles(rng), "velas2": candles(rng, 18, 16),
        "cranios": skull_pile(rng), "ossos": bones(rng), "cranio": skull(rng), "tocha": wall_torch(rng),
        "urna": urn(rng, 18, 24, stone=pal("1e1c22", "2e2a30", "403a40", "544c50", "6a6064"), band=pal("3a2a14", "5a4020", "7a5a2a", "9a7838")),
        "coluna1": column(rng, 64, stone=cs, moss=False), "coluna2": column(rng, 40, stone=cs, moss=False),
        "entulho": rubble(rng, stone=cs), "armaduras": armor_pile(rng), "elmo": helmet(rng),
        "espada1": sword_in_ground(rng, 34), "espada2": sword_in_ground(rng, 30, tilt=4),
        "escudo": shield_kite(rng), "escudo_redondo": shield_round(rng),
        "cristais_cristal": crystal(26, 30, ELEMENTS["cristal"], rng, line=LINE_NIGHT),
        "cristais_gelo": crystal(22, 26, ELEMENTS["gelo"], rng, line=LINE_NIGHT),
        "cristais_fogo": crystal(20, 24, ELEMENTS["fogo"], rng, line=LINE_NIGHT),
        "arco": crypt_arch(rng), "pilar": pillar_big(rng), "ossuario": ossuary_wall(rng),
        "armadura_gigante": giant_armor(rng), "porta_selada": sealed_door(rng),
        "pedrinhas": pebbles(20, 8, cs, rng, line=LINE_NIGHT), "elmo_peq": helmet(rng, 14, 11),
    }
    for name in ("estatua_metal", "estatua_terra"):
        st = statue(rng, name.split("_")[1])
        a = st[..., 3] > 0
        st[a] = mix(st[a], col("1a1a28"), 0.45)
        props[name] = st
    save_props(out, props)


SCENES = {"ruinas": ruinas, "catacumbas": catacumbas}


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
