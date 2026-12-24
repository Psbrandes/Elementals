"""Núcleo do gerador de heróis em pixel art (arte original do projeto, CC0).

Cada quadro é montado com formas simples (cápsulas, círculos e polígonos) presas a um
esqueleto 2D visto de lado, olhando para a direita. O desenho sai direto em pixels,
sem suavização:

- luz por volume: cada cápsula sabe a sua normal, então a luz (de cima e da frente)
  vira faixas de uma rampa de 5 tons com troca de matiz (sombra puxa para o azul e o
  roxo, luz puxa para o amarelo);
- contorno colorido: a borda de fora usa o tom mais escuro da cor que ela contorna, e
  uma peça na frente de outra ganha uma linha interna;
- luz de borda: as costas do herói recebem um fio da cor do elemento;
- materiais que brilham (lâmina, olhos, efeitos) ignoram a sombra e ganham um halo
  translúcido de 1 pixel.
"""
import colorsys
import math

import numpy as np
from PIL import Image, ImageDraw

LIGHT = np.array([0.45, -0.75, 0.55])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _toward(h, target, amount):
    d = ((target - h + 0.5) % 1.0) - 0.5
    return (h + d * amount) % 1.0


def ramp(base, outline=None):
    """Rampa de 6 tons: 0 contorno, 1 sombra funda, 2 sombra, 3 base, 4 luz, 5 brilho."""
    r, g, b = _hex(base)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    out = []
    for i in (-3, -2, -1, 0, 1, 2):
        if i < 0:
            hh = _toward(h, 0.70, 0.07 * -i)
            ss = min(1.0, s * (1.0 + 0.10 * -i) + 0.04 * -i)
            vv = v * (1.0 + 0.20 * i) if i > -3 else v * 0.30
        else:
            hh = _toward(h, 0.14, 0.06 * i)
            ss = max(0.0, s * (1.0 - 0.14 * i))
            vv = min(1.0, v * (1.0 + 0.16 * i) + 0.03 * i)
        out.append(tuple(int(round(c * 255)) for c in colorsys.hsv_to_rgb(hh, ss, vv)))
    if outline:
        out[0] = tuple(int(c * 255) for c in _hex(outline))
    return out


def glow_ramp(core, mid, edge):
    """Rampa de energia (fogo, água, vento): do contorno à cor do miolo."""
    e = ramp(edge)
    m = _hex(mid)
    c = _hex(core)
    mid_t = tuple(int(x * 255) for x in m)
    core_t = tuple(int(x * 255) for x in c)
    return [e[1], e[2], e[3], mid_t, tuple((a + b) // 2 for a, b in zip(mid_t, core_t)), core_t]


class Material:
    def __init__(self, name, colors, emissive=False):
        self.name = name
        self.colors = colors
        self.emissive = emissive


class Canvas:
    """Buffer de um quadro: material, tom, profundidade e peça de cada pixel."""

    def __init__(self, w, h, origin):
        self.w, self.h = w, h
        self.ox, self.oy = origin
        self.mat = np.full((h, w), -1, np.int16)
        self.shade = np.zeros((h, w), np.int8)
        self.z = np.full((h, w), -1e9, np.float32)
        self.part = np.full((h, w), -1, np.int16)
        self.materials = []
        self._mat_index = {}
        self.parts = {}
        self.overlay = []  # (x, y, rgba) por cima de tudo (halos, faíscas)

    # --- registro ------------------------------------------------------------------
    def mid(self, m):
        if m.name not in self._mat_index:
            self._mat_index[m.name] = len(self.materials)
            self.materials.append(m)
        return self._mat_index[m.name]

    def pid(self, name):
        if name not in self.parts:
            self.parts[name] = len(self.parts)
        return self.parts[name]

    def _grid(self, x0, y0, x1, y1):
        x0 = max(int(math.floor(x0 + self.ox)) - 1, 0)
        y0 = max(int(math.floor(y0 + self.oy)) - 1, 0)
        x1 = min(int(math.ceil(x1 + self.ox)) + 2, self.w)
        y1 = min(int(math.ceil(y1 + self.oy)) + 2, self.h)
        if x1 <= x0 or y1 <= y0:
            return None
        ys, xs = np.mgrid[y0:y1, x0:x1]
        return x0, y0, xs + 0.5 - self.ox, ys + 0.5 - self.oy

    def _put(self, x0, y0, inside, shade, m, z, part):
        h, w = inside.shape
        sl = (slice(y0, y0 + h), slice(x0, x0 + w))
        zz = self.z[sl]
        win = inside & (z >= zz)
        zz[win] = z
        self.mat[sl][win] = self.mid(m)
        self.shade[sl][win] = shade[win]
        self.part[sl][win] = self.pid(part)

    # --- formas ----------------------------------------------------------------------
    def capsule(self, a, b, ra, rb, m, z, part, bias=0, flat=False):
        ax, ay = a
        bx, by = b
        r = max(ra, rb)
        g = self._grid(min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r)
        if g is None:
            return
        x0, y0, px, py = g
        dx, dy = bx - ax, by - ay
        ll = dx * dx + dy * dy
        if ll < 1e-6:
            t = np.zeros_like(px)
        else:
            t = np.clip(((px - ax) * dx + (py - ay) * dy) / ll, 0.0, 1.0)
        cx, cy = ax + t * dx, ay + t * dy
        rr = np.maximum(ra + (rb - ra) * t, 1e-3)
        nx, ny = (px - cx) / rr, (py - cy) / rr
        d2 = nx * nx + ny * ny
        inside = d2 <= 1.0
        shade = self._lit(nx, ny, d2, bias, flat)
        self._put(x0, y0, inside, shade, m, z, part)

    def circle(self, c, r, m, z, part, bias=0, flat=False):
        self.capsule(c, c, r, r, m, z, part, bias, flat)

    def ellipse(self, c, rx, ry, ang, m, z, part, bias=0):
        cx, cy = c
        rr = max(rx, ry)
        g = self._grid(cx - rr, cy - rr, cx + rr, cy + rr)
        if g is None:
            return
        x0, y0, px, py = g
        ca, sa = math.cos(ang), math.sin(ang)
        lx = ((px - cx) * ca + (py - cy) * sa) / rx
        ly = (-(px - cx) * sa + (py - cy) * ca) / ry
        d2 = lx * lx + ly * ly
        nx = lx * ca - ly * sa
        ny = lx * sa + ly * ca
        self._put(x0, y0, d2 <= 1.0, self._lit(nx, ny, d2, bias, False), m, z, part)

    def poly(self, pts, m, z, part, shade=3, edge=True):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        g = self._grid(min(xs), min(ys), max(xs), max(ys))
        if g is None:
            return
        x0, y0, px, py = g
        h, w = px.shape
        im = Image.new("L", (w, h), 0)
        ImageDraw.Draw(im).polygon([(x + self.ox - x0 - 0.5, y + self.oy - y0 - 0.5) for x, y in pts], fill=255)
        inside = np.array(im) > 0
        sh = np.full(inside.shape, shade, np.int8)
        if edge and not m.emissive:
            pad = np.pad(inside, 1)
            up = ~pad[:-2, 1:-1] | ~pad[:-2, 2:]
            down = ~pad[2:, 1:-1] | ~pad[2:, :-2]
            sh = np.where(inside & up, np.minimum(shade + 1, 5), sh)
            sh = np.where(inside & down & ~up, np.maximum(shade - 1, 1), sh)
        self._put(x0, y0, inside, sh, m, z, part)

    def line(self, a, b, m, z, part, shade=4, width=1.0):
        self.capsule(a, b, width * 0.5, width * 0.5, m, z, part, flat=True, bias=shade - 3)

    def pixel(self, p, m, z, part, shade=4):
        x, y = int(math.floor(p[0] + self.ox)), int(math.floor(p[1] + self.oy))
        if 0 <= x < self.w and 0 <= y < self.h and z >= self.z[y, x]:
            self.z[y, x] = z
            self.mat[y, x] = self.mid(m)
            self.shade[y, x] = shade
            self.part[y, x] = self.pid(part)

    def _lit(self, nx, ny, d2, bias, flat):
        if flat:
            return np.full(nx.shape, 3 + bias, np.int8).clip(1, 5)
        nz = np.sqrt(np.clip(1.0 - d2, 0.0, 1.0))
        lum = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        band = np.select([lum > 0.86, lum > 0.52, lum > 0.12, lum > -0.30], [5, 4, 3, 2], 1)
        return (band + bias).clip(1, 5).astype(np.int8)

    # --- acabamento ------------------------------------------------------------------
    def render(self, rim=None, rim_side=-1):
        mat, shade, part = self.mat, self.shade.copy(), self.part
        filled = mat >= 0
        emis = np.zeros_like(filled)
        for i, m in enumerate(self.materials):
            if m.emissive:
                emis |= mat == i
        # linha interna: peça de trás encostada numa peça da frente escurece
        zf = np.where(filled, self.z, -1e9)
        inner = np.zeros_like(filled)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nz = np.roll(np.roll(zf, dy, 0), dx, 1)
            npart = np.roll(np.roll(part, dy, 0), dx, 1)
            nfill = np.roll(np.roll(filled, dy, 0), dx, 1)
            inner |= filled & nfill & (npart != part) & (nz > zf + 0.5)
        shade = np.where(inner & ~emis, np.maximum(shade - 2, 1), shade)
        # luz de borda nas costas
        rimmask = np.zeros_like(filled)
        if rim is not None:
            back = ~np.roll(filled, -rim_side, 1)  # vizinho do lado de trás vazio
            back_up = ~np.roll(np.roll(filled, -rim_side, 1), 1, 0)
            rimmask = filled & ~emis & (back | back_up) & (shade <= 3)
        # contorno
        outline = np.zeros_like(filled)
        omat = np.full(mat.shape, -1, np.int16)
        oz = np.full(mat.shape, -1e9, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nfill = np.roll(np.roll(filled, dy, 0), dx, 1)
            nm = np.roll(np.roll(mat, dy, 0), dx, 1)
            nzz = np.roll(np.roll(zf, dy, 0), dx, 1)
            take = ~filled & nfill & (nzz > oz)
            omat = np.where(take, nm, omat)
            oz = np.where(take, nzz, oz)
            outline |= ~filled & nfill
        img = np.zeros((self.h, self.w, 4), np.uint8)
        for i, m in enumerate(self.materials):
            cols = np.array(m.colors, np.uint8)
            sel = filled & (mat == i)
            img[sel, :3] = cols[shade[sel]]
            img[sel, 3] = 255
            sel = outline & (omat == i)
            img[sel, :3] = cols[1] if m.emissive else cols[0]
            img[sel, 3] = 255 if not m.emissive else 200
        if rim is not None:
            rc = np.array(rim, np.float32)
            base = img[rimmask, :3].astype(np.float32)
            img[rimmask, :3] = (base * 0.35 + rc * 0.65).astype(np.uint8)
        # halo dos materiais que brilham
        halo = np.zeros_like(filled)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            halo |= np.roll(np.roll(emis, dy, 0), dx, 1)
        halo &= ~filled & ~outline
        if halo.any():
            ys, xs = np.nonzero(halo)
            for y, x in zip(ys, xs):
                # cor do vizinho que brilha
                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < self.h and 0 <= xx < self.w and emis[yy, xx]:
                        m = self.materials[mat[yy, xx]]
                        img[y, x, :3] = m.colors[3]
                        img[y, x, 3] = 90
                        break
        for x, y, c in self.overlay:
            xi, yi = int(x + self.ox), int(y + self.oy)
            if 0 <= xi < self.w and 0 <= yi < self.h:
                a = c[3] / 255.0
                old = img[yi, xi].astype(np.float32)
                if old[3] == 0:
                    img[yi, xi] = c
                else:
                    img[yi, xi, :3] = (old[:3] * (1 - a) + np.array(c[:3]) * a).astype(np.uint8)
        return Image.fromarray(img, "RGBA")


# --- geometria ---------------------------------------------------------------------
def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def mul(a, k):
    return (a[0] * k, a[1] * k)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp2(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def polar(ang_deg, length):
    a = math.radians(ang_deg)
    return (math.cos(a) * length, math.sin(a) * length)


def rotate(p, pivot, ang_deg):
    a = math.radians(ang_deg)
    x, y = p[0] - pivot[0], p[1] - pivot[1]
    return (pivot[0] + x * math.cos(a) - y * math.sin(a), pivot[1] + x * math.sin(a) + y * math.cos(a))


def ik(a, t, l1, l2, sign):
    dx, dy = t[0] - a[0], t[1] - a[1]
    d = math.hypot(dx, dy)
    d = min(max(d, abs(l1 - l2) + 0.05), l1 + l2 - 0.02)
    th = math.atan2(dy, dx)
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    al = math.acos(max(-1.0, min(1.0, c)))
    mid = (a[0] + l1 * math.cos(th + sign * al), a[1] + l1 * math.sin(th + sign * al))
    end = (a[0] + d * math.cos(th), a[1] + d * math.sin(th))
    return mid, end


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = max(0.0, min(1.0, t))
    return t ** 2.2
