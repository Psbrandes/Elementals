"""Camadas de parallax do horizonte (céu, montanhas, mar de nuvens, ilhas e picos).

O templo fica no alto de uma montanha, num terraço na beira do penhasco. Atrás da luta
dá para ver o céu e o horizonte: montanhas ao longe, um mar de nuvens, ilhas flutuantes
com ruínas e picos de pedra mais perto. Cada camada fica numa distância diferente e corre
numa velocidade diferente quando a câmera anda (scripts/stage_scenery.gd, _parallax).

Todas as imagens têm o mesmo tamanho (LW x LH) e o horizonte na mesma linha (HZ): o jogo
estica cada camada na mesma faixa da tela, então elas se encaixam. As bordas da esquerda
e da direita emendam (a camada se repete na horizontal).

Usado por tools/gerar_templo.py (fase 1 de manhã e fase 2 ao anoitecer).
"""
import math

import numpy as np
from scipy import ndimage as ndi

from pixel import Mask, col, fbm, mix, noise, outline, over, pal, ramp, shade
from gerar_cenarios import ridge

LW, LH = 640, 105     # 1 px da imagem = 1 px da tela
HZ = 52               # linha do horizonte


def _wrap(img, piece, x, y):
    """Cola a peça e repete do outro lado, para a camada emendar."""
    for dx in (0, -LW, LW):
        over(img, piece, x + dx, y)
    return img


def _periodic(rng, terms):
    x = np.arange(LW) / LW
    out = np.zeros(LW)
    for k, a in terms:
        out += a * np.sin(2 * math.pi * (k * x + rng.random()))
    return out


def blank():
    return np.zeros((LH, LW, 4), np.uint8)


# --- céu ------------------------------------------------------------------------

def sky(stops, rows, sun=None, sun_color=None, glow=None, stars=0, rng=None):
    """Degradê em faixas limpas (stops nas linhas rows), sol com auréola e estrelas."""
    img = np.zeros((LH, LW, 4), np.uint8)
    y = np.arange(LH)
    t = np.interp(y, rows, np.linspace(0, 1, len(rows)))
    palette = pal(*stops)
    idx = np.clip(np.round(t * (len(stops) - 1)).astype(int), 0, len(stops) - 1)
    img[:] = palette[idx][:, None, :]
    if stars and rng is not None:
        for _ in range(stars):
            sx, sy = int(rng.integers(0, LW)), int(rng.integers(0, HZ - 22))
            c = col("fff4e0") if rng.random() < 0.7 else col("c8d8ff")
            img[sy, sx] = mix(img[sy, sx], c, 0.5 + 0.5 * (1 - sy / HZ))
            if rng.random() < 0.12:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= sx + dx < LW and 0 <= sy + dy < LH:
                        img[sy + dy, sx + dx] = mix(img[sy + dy, sx + dx], c, 0.35)
    if sun is not None:
        sx, sy, r = sun
        yy, xx = np.mgrid[0:LH, 0:LW]
        d = np.hypot(xx - sx, (yy - sy) * 1.0)
        for k, (rr, a) in enumerate(((r * 4.2, 0.12), (r * 2.8, 0.2), (r * 1.8, 0.32))):
            m = d < rr
            img[m] = mix(img[m], col(glow), a)
        m = d < r
        img[m] = col(sun_color)
    return img


def wisps(img, rng, light, shade_c, count, rows, length=(40, 120)):
    """Nuvens altas em fiapos horizontais (duas cores, borda de baixo reta)."""
    for _ in range(count):
        w = int(rng.integers(*length))
        h = int(rng.integers(3, 7))
        m = Mask(w, h + 2)
        for i in range(int(rng.integers(2, 5))):
            cx = rng.uniform(w * 0.15, w * 0.85)
            rw = rng.uniform(w * 0.2, w * 0.45)
            m.ellipse(cx - rw, rng.uniform(0, h * 0.4), cx + rw, h + 1)
        mask = m.get()
        piece = np.zeros(mask.shape + (4,), np.uint8)
        piece[mask] = col(light)
        lower = mask & ~np.roll(mask, 2, axis=0)
        bottom = mask & np.roll(mask, -2, axis=0) == False
        piece[mask & ~np.roll(mask, -2, axis=0)] = col(shade_c)
        x, y = int(rng.integers(0, LW)), int(rng.integers(*rows))
        _wrap(img, piece, x, y)
    return img


# --- montanhas ao longe --------------------------------------------------------------

def far_mountains(rng, base, amp, palette, snow=None, rim=None, terms=None):
    """Cordilheira: encosta virada para a luz (esquerda) clara, a outra na sombra, neve nos picos."""
    h = base - amp * (0.5 + 0.5 * _periodic(rng, terms or [(2, 0.45), (3, 0.3), (5, 0.25), (11, 0.1), (23, 0.04)]))
    img = ridge(LW, LH, h, pal(*palette), rng=rng)
    if snow is not None:
        sn = pal(*snow)
        slope = np.roll(h, -1) - np.roll(h, 1)
        line = base - amp * 0.62
        for x in range(LW):
            top = int(round(h[x]))
            if top < line:
                n = int((line - top) * 0.55 + 1 + 2 * math.sin(x * 0.7))
                img[max(0, top):max(0, top) + max(1, n), x] = sn[1] if slope[x] > 0 else sn[0]
    if rim is not None:
        for x in range(LW):
            top = int(round(h[x]))
            if 0 <= top < LH:
                img[top, x] = col(rim)
    return img


def cloud_sea(rng, top, colors, rows=4, rmax=14, gap=None):
    """Mar de nuvens: fileiras de bolhas (de trás para a frente), cada uma com luz no alto
    à esquerda e sombra embaixo, até o fim da imagem."""
    img = blank()
    c = pal(*colors)
    span = LH - top
    yy, xx = np.mgrid[0:LH, 0:LW + 2 * rmax * 3]
    off = rmax * 3
    canvas = np.zeros((LH, LW + 2 * off, 4), np.uint8)
    for r_i in range(rows):
        y_base = top + span * r_i / rows * 0.9
        x = -off + rng.uniform(0, rmax)
        while x < LW + off:
            r = rng.uniform(rmax * 0.45, rmax) * (1 + 0.25 * r_i / rows)
            cy = y_base + rng.uniform(-2, 3) + r * 0.55
            cx = x + off
            d = np.hypot(xx - cx, (yy - cy) * 1.15)
            m = d <= r
            # luz do alto à esquerda
            lx, ly = (xx - cx) / r, (yy - cy) / r
            lit = -(lx * 0.45 + ly * 0.9)
            k = np.where(lit > 0.62, 0, np.where(lit > -0.55, 1, 2))
            k = np.clip(k + (1 if r_i == 0 and rows > 2 else 0), 0, len(c) - 1)
            canvas[m] = c[k[m]]
            # o corpo da nuvem desce até embaixo
            body = (yy > cy) & (np.abs(xx - cx) < r * 0.9)
            body &= ~m
            canvas[body] = c[min(len(c) - 1, 2 if r_i == 0 and rows > 2 else 1)]
            x += r * rng.uniform(1.1, 1.6)
    img[:] = canvas[:, off:off + LW]
    # emenda: mistura as bordas com o que passou do outro lado
    left = canvas[:, off + LW:off + LW + off]
    right = canvas[:, :off]
    a = left[..., 3] > 0
    img[:, :off][a] = left[a]
    a = right[..., 3] > 0
    img[:, LW - off:][a] = right[a]
    return img


# --- ilhas flutuantes ---------------------------------------------------------------

def floating_island(rng, w, rock, grass, line, water=None, ruin=None, crystal_pal=None, tree=None):
    """Ilha de pedra em cone de cabeça para baixo, grama em cima, cachoeira e ruína."""
    h = int(w * 0.9)
    m = Mask(w, h)
    top = int(h * 0.28)
    pts = [(0, top)]
    n = 7
    for i in range(1, n):
        x = w * i / n
        pts.append((x, top + rng.uniform(-1, 2)))
    pts.append((w - 1, top))
    tip = w * rng.uniform(0.4, 0.6)
    bottom = [(tip, h - 1)]
    for i in range(1, n):
        x = w * i / n
        f = 1 - abs(x - tip) / (w * 0.55)
        y = top + 5 + (h - top - 6) * max(0.0, f) ** 1.8 * rng.uniform(0.8, 1.0)
        bottom.append((x, y))
    pts += sorted(bottom, key=lambda p: -p[0])
    m.poly(pts)
    mask = m.get()
    img = shade(mask, pal(*rock), ambient=0.3, soft=1.2)
    # estratos horizontais
    for y in range(top + 4, h, 5):
        row = mask[y] & (np.arange(w) % 9 != 0)
        img[y][row] = mix(img[y][row], col(rock[0]), 0.35)
    # tampa de grama com franja
    gm = np.zeros_like(mask)
    gm[top - 2:top + 3] = mask[top:top + 5].any(0)[None, :] if top >= 2 else False
    for x in range(w):
        if mask[top + 2, x] and rng.random() < 0.45:
            gm[top + 3:top + 3 + int(rng.integers(1, 4)), x] = True
    gm &= ndi.binary_dilation(mask, iterations=2)
    gp = pal(*grass)
    gimg = np.zeros_like(img)
    gimg[gm] = gp[1]
    gimg[top - 2][gm[top - 2]] = gp[2]
    gimg[top + 2:][gm[top + 2:]] = gp[0]
    over(img, gimg)
    mask = (img[..., 3] > 0)
    canvas = np.zeros((h + 40, w + 20, 4), np.uint8)
    over(canvas, img, 10, 40)
    gy = top + 40 - 2
    if tree is not None:
        t = tree
        over(canvas, t, 10 + int(w * 0.12), gy - t.shape[0] + 2)
    if ruin is not None:
        over(canvas, ruin, 10 + int(w * 0.5 - ruin.shape[1] / 2), gy - ruin.shape[0] + 2)
    if crystal_pal is not None:
        cp = pal(*crystal_pal)
        cx = 10 + int(w * 0.78)
        for k, (dx, hh) in enumerate(((0, 12), (3, 8), (-3, 6))):
            for yy in range(hh):
                half = max(0, int((1 - yy / hh) * 2.2))
                canvas[gy - yy, cx + dx - half:cx + dx + half + 1] = cp[2]
                canvas[gy - yy, cx + dx - half] = cp[3]
    canvas = outline(canvas, col(line))
    if water is not None:
        wp = pal(*water)
        wx = 10 + int(w * rng.uniform(0.68, 0.85))
        for x in range(wx, wx + 3):
            for y in range(gy, h + 40 + 30):
                if y < canvas.shape[0]:
                    canvas[y, x] = wp[(y // 3 + x) % 2] if y < h + 40 + 30 else canvas[y, x]
        # espuma onde a água sai
        canvas[gy - 1:gy + 1, wx - 1:wx + 4] = wp[1]
        # a cachoeira se desfaz em névoa embaixo
        canvas = np.concatenate([canvas, np.zeros((30, canvas.shape[1], 4), np.uint8)], 0)
        for y in range(h + 40, h + 40 + 30):
            for x in range(wx - 1, wx + 4):
                if rng.random() < 1 - (y - h - 40) / 30:
                    canvas[y, x] = wp[1]
    return canvas


def tiny_ruin(rng, stone, line, kind="arco"):
    """Ruína pequena de ilha: arco, duas colunas ou um templinho."""
    s = pal(*stone)
    if kind == "arco":
        w, h = 22, 20
        m = Mask(w, h).rect(0, 4, 4, h - 1).rect(w - 5, 4, w - 1, h - 1).rect(0, 2, w - 1, 6)
        m.ellipse(4, 6, w - 5, 16, v=0)
        mask = m.get()
        mask[:2, w - 8:] = False
    elif kind == "templo":
        w, h = 30, 24
        m = Mask(w, h).poly([(0, 7), (w / 2, 0), (w - 1, 7)]).rect(1, 7, w - 2, 9)
        for x in range(3, w - 3, 6):
            m.rect(x, 10, x + 2, h - 3)
        m.rect(0, h - 3, w - 1, h - 1)
        mask = m.get()
    else:
        w, h = 18, 22
        m = Mask(w, h).rect(1, 2, 5, h - 1).rect(11, 9, 15, h - 1).rect(0, 0, 7, 3)
        mask = m.get()
    img = shade(mask, s, ambient=0.35, soft=0.6)
    return outline(np.pad(img, ((1, 1), (1, 1), (0, 0))), col(line))


def pine(rng, h, leaf, line, trunk="3a2a24"):
    w = int(h * 0.55) | 1
    m = Mask(w, h)
    tiers = 3 + h // 14
    for i in range(tiers):
        y0 = h * i / (tiers + 0.6)
        hw = w / 2 * (0.35 + 0.65 * (i + 1) / tiers)
        m.poly([(w / 2, y0), (w / 2 - hw, y0 + h / tiers * 1.4), (w / 2 + hw, y0 + h / tiers * 1.4)])
    mask = m.get()
    mask[int(h * 0.88):] = False
    img = shade(mask, pal(*leaf), ambient=0.35, soft=0.8)
    img[int(h * 0.86):h, w // 2 - 1:w // 2 + 1] = col(trunk)
    return outline(np.pad(img, ((1, 1), (1, 1), (0, 0))), col(line))


# --- picos de pedra perto -------------------------------------------------------

def spire(rng, w, h, rock, line, cap=None, cap_pal=None):
    """Pilar de pedra que sobe de baixo das nuvens, com fendas e estratos."""
    m = Mask(w, h)
    left = [(w * rng.uniform(0.0, 0.12), h - 1)]
    right = [(w * rng.uniform(0.88, 1.0), h - 1)]
    for i in range(1, 6):
        y = h - 1 - h * i / 5.5
        narrow = 0.12 + 0.2 * i / 6
        left.append((w * (narrow + rng.uniform(-0.05, 0.05)), y))
        right.append((w * (1 - narrow + rng.uniform(-0.05, 0.05)), y))
    top_y = h * 0.02
    pts = left + [(w * 0.38, top_y), (w * 0.5, top_y + rng.uniform(0, 3)), (w * 0.62, top_y)] + right[::-1]
    m.poly(pts)
    mask = m.get()
    img = shade(mask, pal(*rock), ambient=0.25, soft=1.5, cyl=True)
    for y in range(6, h, 7):
        row = mask[y]
        img[y][row] = mix(img[y][row], col(rock[0]), 0.4)
    for _ in range(w // 8):
        x = int(rng.integers(w // 4, 3 * w // 4))
        y0 = int(rng.integers(h // 6, h - 10))
        for y in range(y0, min(h, y0 + int(rng.integers(5, 14)))):
            if mask[y, x]:
                img[y, x] = col(rock[0])
            x += int(rng.integers(-1, 2))
            x = int(np.clip(x, 0, w - 1))
    img = outline(np.pad(img, ((1, 1), (1, 1), (0, 0))), col(line))
    if cap_pal is not None:
        gp = pal(*cap_pal)
        rows = np.where(mask.any(1))[0]
        y = rows[0] + 1
        xs = np.where(mask[rows[0] + 2])[0]
        for x in range(xs[0] - 1, xs[-1] + 4):
            img[y:y + 2, x] = gp[1]
            img[y - 1, x] = gp[2]
            if rng.random() < 0.4:
                img[y + 2:y + 2 + int(rng.integers(1, 4)), x] = gp[0]
    return img


def banner(rng, h, cloth, pole="2a2024", line="1c1216"):
    w = 10
    img = np.zeros((h, w + 2, 4), np.uint8)
    img[:, 1] = col(pole)
    cp = pal(*cloth)
    for y in range(2, int(h * 0.55)):
        n = 7 - (1 if y > h * 0.45 and y % 2 else 0)
        img[y, 2:2 + n] = cp[1]
        img[y, 2] = cp[2]
        img[y, 1 + n] = cp[0]
    return outline(img, col(line))


def watchtower(rng, stone, roof, line, lit=None):
    """Torrezinha de vigia em ruínas (topo do pico), com janela acesa opcional."""
    w, h = 18, 34
    m = Mask(w, h).rect(2, 8, w - 3, h - 1).rect(0, 6, w - 1, 9)
    for x in range(0, w, 4):
        m.rect(x, 3, x + 1, 6)
    mask = m.get()
    mask[3:12, w - 6:] = False
    img = shade(mask, pal(*stone), ambient=0.3, soft=0.6, cyl=True)
    win = (slice(14, 19), slice(w // 2 - 1, w // 2 + 1))
    img[win] = col(lit) if lit else col(stone[0])
    return outline(np.pad(img, ((1, 1), (1, 1), (0, 0))), col(line))


def big_crystal(rng, h, cp, line):
    w = h // 2 | 1
    m = Mask(w, h).poly([(w / 2, 0), (w - 1, h * 0.35), (w * 0.7, h - 1), (w * 0.3, h - 1), (0, h * 0.35)])
    mask = m.get()
    p = pal(*cp)
    img = np.zeros(mask.shape + (4,), np.uint8)
    img[mask] = p[2]
    left = mask & (np.arange(w)[None, :] < w / 2)
    img[left] = p[3]
    img[mask & (np.arange(w)[None, :] < w * 0.3)] = p[4] if len(p) > 4 else p[3]
    return outline(np.pad(img, ((1, 1), (1, 1), (0, 0))), col(line))


def chains(img, x0, y0, x1, y1, color):
    n = int(max(abs(x1 - x0), abs(y1 - y0)))
    for i in range(n):
        t = i / n
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t + math.sin(t * math.pi) * 4)
        if 0 <= y < img.shape[0] and 0 <= x < img.shape[1] and i % 3:
            img[y, x] = color
    return img


def birds(colors, line):
    """Folha de 2 quadros (asa em cima / asa embaixo) de um passarinho de 7x5."""
    up = ["x.....x", ".x...x.", "..xox..", ".......", "......."]
    down = [".......", ".......", "..xox..", ".x...x.", "x.....x"]
    out = np.zeros((5, 14, 4), np.uint8)
    for f, art in enumerate((up, down)):
        for y, row in enumerate(art):
            for x, ch in enumerate(row):
                if ch == "x":
                    out[y, f * 7 + x] = col(colors[0])
                elif ch == "o":
                    out[y, f * 7 + x] = col(colors[1])
    return out
