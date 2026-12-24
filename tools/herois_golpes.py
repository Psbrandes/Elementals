"""Golpes e especiais de cada herói (arte original do projeto, CC0).

Cada golpe tem três poses que importam: a carga (wind), o contato (hit, no quadro do
golpe que o jogo usa) e o fim (follow). O especial de cada um desenha o seu elemento.
"""
import math

import herois_fx as fx
from herois_anim import Clip, K
from herois_core import add, lerp, lerp2, smooth, ease_out
from herois_rig import Z_BACK_FX, Z_FX


def strike(h, n, wind, hit, follow, fx_fn=None, src="F", start=None):
    keys = []
    if h >= 2:
        keys.append(K(0, **(start or {})))
    if h >= 3:
        keys.append(K(max(h - 3, 0.6), **wind))
    if h >= 1:
        deep = dict(wind)
        deep["sq"] = wind.get("sq", 1.0) * 0.97
        deep["y"] = wind.get("y", 2.0) + 0.8
        keys.append(K(h - 1 if h >= 2 else 0.0, **deep))
    keys.append(K(h, ease="out", **hit))
    if n - 1 > h:
        keys.append(K(min(h + 1.5, n - 1), ease="out", **follow))
        if n - 1 > h + 3:
            keys.append(K(lerp(h + 1.5, n - 1, 0.45), **follow))
        keys.append(K(n - 1))
    c = Clip(keys, fx_fn)
    c.smear = [h]
    c.smear_src = src
    return c


def tuck(**kw):
    d = dict(fF=(4.5, -8.0), fB=(-2.5, -5.0), y=-1.0, lean=8.0, toeF=-20.0, toeB=-40.0)
    d.update(kw)
    return d


def window(f, a, b):
    return 0.0 if f < a or f > b else (f - a) / max(b - a, 1e-6)


# =====================================================================================
# Brasa (espadão de fogo)
# =====================================================================================
def brasa_clips(H, A):
    N = lambda k: A[k]["frames"]
    h = lambda k: A[k]["hit"]
    c = {}
    two = dict(two=1.0)
    c["atk1"] = strike(h("atk1"), N("atk1"),
                       dict(hF=(-1.0, -6.0), w=-120.0, lean=0.0, y=2.0, **two),
                       dict(hF=(8.0, 3.0), w=15.0, lean=16.0, y=3.0, fF=(8.0, 0.0), **two),
                       dict(hF=(7.0, 6.0), w=45.0, lean=18.0, y=3.5, fF=(8.0, 0.0), **two))
    c["atk2"] = strike(h("atk2"), N("atk2"),
                       dict(hF=(0.0, 8.0), w=160.0, lean=6.0, y=3.0, fF=(5.0, 0.0), **two),
                       dict(hF=(8.0, -3.0), w=-35.0, lean=8.0, y=1.0, fF=(8.0, 0.0), **two),
                       dict(hF=(5.0, -7.0), w=-80.0, lean=6.0, y=1.0, fF=(8.0, 0.0), **two))

    def slam_fx(cv, H, f, P, J, hh=h("atk3")):
        k = f - hh
        if 0 <= k <= 3:
            for i in range(4):
                x = 18 + i * 7 + k * 2
                fx.flame(cv, (x, -2.0), 3.6 - i * 0.5 - k * 0.4, fx.E["fogo"], Z_FX + i, f * 0.2, seed=i)
            fx.sparks(cv, (26, -6), 10, 12, k / 4, (255, 200, 80), seed=7)
    c["atk3"] = strike(h("atk3"), N("atk3"),
                       dict(hF=(-2.0, -8.0), w=-150.0, y=0.5, sq=1.03, lean=2.0, glow=0.6, **two),
                       dict(hF=(9.0, 7.0), w=35.0, lean=24.0, y=5.0, sq=0.92, fF=(10.0, 0.0), fB=(-6.0, 0.0),
                            glow=1.0, **two),
                       dict(hF=(9.0, 8.0), w=38.0, lean=22.0, y=5.0, sq=0.97, fF=(10.0, 0.0), fB=(-6.0, 0.0),
                            glow=0.6, **two), slam_fx)
    c["air_atk"] = strike(h("air_atk"), N("air_atk"),
                          tuck(hF=(-1.0, -7.0), w=-130.0, **two),
                          tuck(hF=(8.0, 6.0), w=55.0, lean=20.0, **two),
                          tuck(hF=(7.0, 8.0), w=70.0, lean=20.0, **two), start=tuck(**two))
    # especial: lâmina pega fogo e solta uma onda de chamas
    n = N("sp_atk")
    imp, end = 12, 14

    def sp_fx(cv, H, f, P, J):
        if f < imp:
            k = f / imp
            tip = add(J["handF"], (math.cos(math.radians(J["w"])) * 20, math.sin(math.radians(J["w"])) * 20))
            for i in range(int(2 + 5 * k)):
                p = lerp2(J["handF"], tip, 0.3 + 0.7 * i / 7)
                fx.flame(cv, p, 1.6 + 1.6 * k, fx.E["fogo"], Z_FX + i * 0.01, f * 0.3, seed=i + f)
            fx.sparks(cv, tip, 8, 8 + 6 * k, k * 3, (255, 190, 80), seed=f)
        else:
            k = (f - imp) / (n - 1 - imp)
            front = 14 + 82 * ease_out(min(1.0, (f - imp + 1) / (end - imp + 1)))
            fade = max(0.0, (f - end) / max(n - 1 - end, 1))
            for i in range(9):
                x = 12 + (front - 12) * i / 8
                hgt = (6 + 16 * math.sin(math.pi * (i + 1) / 10)) * (1 - fade) * (0.6 + 0.4 * (i / 8))
                if hgt > 1.5:
                    fx.flame(cv, (x, -hgt * 0.35), hgt * 0.42, fx.E["fogo2"], Z_FX + i * 0.02, f * 0.4, seed=i)
                    fx.flame(cv, (x + 2, -hgt * 0.25), hgt * 0.28, fx.E["fogo"], Z_FX + 0.5 + i * 0.02, f * 0.4,
                             seed=i + 20)
            fx.sparks(cv, (front * 0.6, -18), 24, 26, k * 1.6, (255, 180, 60), seed=11, rise=1.6)
    c["sp_atk"] = Clip([
        K(0, hF=(4.0, 6.0), w=-60.0, two=1.0),
        K(4, hF=(2.0, -10.0), w=-90.0, lean=0.0, y=1.0, glow=0.6, two=1.0),
        K(7, hF=(2.0, -10.5), w=-92.0, lean=0.0, y=0.5, glow=1.0, two=1.0, sq=1.02),
        K(imp - 1, hF=(-3.0, -6.0), w=-160.0, y=3.5, sq=0.95, lean=4.0, glow=1.0, two=1.0),
        K(imp, ease="out", hF=(9.0, 6.0), w=30.0, lean=22.0, y=5.0, fF=(10.0, 0.0), fB=(-6.0, 0.0), glow=1.0,
          two=1.0, sq=0.94),
        K(end + 1, hF=(9.0, 7.0), w=36.0, lean=22.0, y=5.0, fF=(10.0, 0.0), fB=(-6.0, 0.0), glow=0.8, two=1.0),
        K(n - 1, hF=(5.0, 7.0), w=-40.0, two=1.0, glow=0.2),
    ], sp_fx)
    c["sp_atk"].smear = [imp, imp + 1]
    return c


# =====================================================================================
# Metal (lâmina longa)
# =====================================================================================
def metal_clips(H, A):
    N = lambda k: A[k]["frames"]
    h = lambda k: A[k]["hit"]
    c = {}
    one = dict(two=0.0, hB=(-4.0, 6.0))
    c["atk1"] = strike(h("atk1"), N("atk1"),
                       dict(hF=(2.0, -4.0), w=-105.0, lean=4.0, **one),
                       dict(hF=(10.0, 1.0), w=12.0, lean=14.0, fF=(8.0, 0.0), **one),
                       dict(hF=(8.0, 5.0), w=42.0, lean=14.0, fF=(8.0, 0.0), **one))
    c["atk2"] = strike(h("atk2"), N("atk2"),
                       dict(hF=(-2.0, 4.0), w=-5.0, lean=2.0, y=3.0, **one),
                       dict(hF=(12.0, 0.0), w=-2.0, lean=20.0, y=3.5, fF=(10.0, 0.0), **one),
                       dict(hF=(11.0, 0.5), w=0.0, lean=18.0, y=3.5, fF=(10.0, 0.0), **one))
    c["atk3"] = strike(h("atk3"), N("atk3"),
                       dict(hF=(-6.0, 2.0), w=170.0, lean=8.0, y=3.0, **one),
                       dict(hF=(10.0, -2.0), w=-10.0, lean=16.0, fF=(9.0, 0.0), y=2.0, **one),
                       dict(hF=(6.0, -6.0), w=-62.0, lean=14.0, fF=(9.0, 0.0), y=2.0, **one))
    c["air_atk"] = strike(h("air_atk"), N("air_atk"),
                          tuck(hF=(0.0, -6.0), w=-110.0, **one),
                          tuck(hF=(8.0, 6.0), w=70.0, lean=18.0, **one),
                          tuck(hF=(6.0, 8.0), w=85.0, lean=18.0, **one), start=tuck(**one))
    # especial: furacão de lâminas em volta dela (acerta atrás também)
    n = N("sp_atk")
    imp, end = 3, 8

    def sp_fx(cv, H, f, P, J):
        if imp <= f <= end + 1:
            k = (f - imp) / (end - imp)
            fade = 1.0 if f <= end else 0.4
            c0 = (0.0, -16.0)
            for i in range(2):
                a0 = (f - imp) * 70 + i * 180
                fx.slash_arc(cv, c0, 30 + 8 * i, a0, a0 + 140, 5.0 * fade, fx.E["metal"], Z_FX + i, "arc%d" % i, ys=0.42)
            for i in range(5):
                a = math.radians((f - imp) * 55 + i * 72)
                p = add(c0, (math.cos(a) * 40, math.sin(a) * 14 - 2))
                d = (math.cos(a + 1.57) * 4, math.sin(a + 1.57) * 4)
                cv.poly([add(p, d), add(p, (d[1] * 0.3, -d[0] * 0.3)), add(p, (-d[0], -d[1]))],
                        fx.E["metal"], Z_FX + 3 + i * 0.01, "flyblade", shade=5, edge=False)
            fx.sparks(cv, c0, 16, 40, k, (210, 235, 255), seed=f)
    spin = lambda w, x: dict(hF=(x, -1.0), w=w, lean=10.0, y=3.0, two=0.0, hB=(-4.0, 4.0), fF=(7.0, 0.0),
                             fB=(-7.0, 0.0))
    c["sp_atk"] = Clip([
        K(0, hF=(5.0, 6.5), w=-25.0, two=1.0),
        K(imp - 1, hF=(-5.0, 3.0), w=175.0, lean=14.0, y=5.0, sq=0.94, two=0.0, hB=(-3.0, 6.0)),
        K(imp, ease="out", **spin(-5.0, 11.0)),
        K(imp + 1.5, **spin(-120.0, 2.0)),
        K(imp + 3, **spin(150.0, -8.0)),
        K(end, **spin(10.0, 11.0)),
        K(n - 1, hF=(5.0, 6.5), w=-25.0, two=1.0),
    ], sp_fx)
    c["sp_atk"].smear = list(range(imp, end + 1))
    return c


# =====================================================================================
# Vento (duas adagas)
# =====================================================================================
def vento_clips(H, A):
    N = lambda k: A[k]["frames"]
    h = lambda k: A[k]["hit"]
    c = {}
    c["atk1"] = strike(h("atk1"), N("atk1"), {},
                       dict(hF=(10.0, 0.0), w=0.0, lean=22.0, fF=(9.0, 0.0), hB=(-3.0, 4.0), w2=170.0, y=3.5),
                       dict(hF=(9.0, 1.0), w=8.0, lean=20.0, fF=(9.0, 0.0), hB=(-3.0, 4.0), w2=170.0, y=3.5))
    c["atk2"] = strike(h("atk2"), N("atk2"),
                       dict(hF=(-3.0, 4.0), hB=(-5.0, 2.0), w=170.0, w2=170.0, lean=6.0, y=4.0),
                       dict(hB=(11.0, -1.0), w2=-10.0, hF=(-2.0, 5.0), w=180.0, lean=22.0, fF=(9.0, 0.0), y=3.5),
                       dict(hB=(8.0, -5.0), w2=-50.0, hF=(-2.0, 5.0), w=180.0, lean=20.0, fF=(9.0, 0.0), y=3.5),
                       src="B")

    def rise_fx(cv, H, f, P, J, hh=h("atk3")):
        k = f - hh
        if -1 <= k <= 2:
            fx.slash_arc(cv, (6.0, -26.0), 16, 40, -80 - 20 * k, 4.0 - abs(k), fx.E["vento"], Z_FX, "rise")
    c["atk3"] = strike(h("atk3"), N("atk3"),
                       dict(y=7.0, lean=25.0, hF=(2.0, 6.0), hB=(0.0, 7.0), w=120.0, w2=130.0, sq=0.92),
                       dict(y=-6.0, fF=(4.0, -6.0), fB=(-3.0, -3.0), hF=(7.0, -9.0), hB=(6.0, -8.0), w=-70.0,
                            w2=-60.0, lean=0.0, sq=1.08, lift=-0.4),
                       dict(y=-5.0, fF=(4.0, -5.0), fB=(-3.0, -2.0), hF=(5.0, -10.0), hB=(4.0, -9.0), w=-100.0,
                            w2=-95.0, lean=0.0, lift=-0.2), rise_fx)
    c["air_atk"] = strike(h("air_atk"), N("air_atk"),
                          tuck(hF=(-2.0, -4.0), w=-120.0, hB=(-3.0, -3.0), w2=-130.0),
                          tuck(hF=(8.0, 7.0), w=50.0, hB=(7.0, 8.0), w2=60.0, lean=30.0),
                          tuck(hF=(7.0, 8.0), w=60.0, hB=(6.0, 9.0), w2=70.0, lean=30.0), start=tuck())
    # especial: redemoinho na frente e uma rajada de cortes
    n = N("sp_atk")
    imp, end = 8, 27

    def sp_fx(cv, H, f, P, J):
        if f < imp:
            k = f / imp
            for i in range(3):
                a = f * 50 + i * 120
                fx.slash_arc(cv, (2.0, -18.0), 10 + 6 * k, a, a + 90, 2.0 + k, fx.E["vento"], Z_FX + i, "g%d" % i)
        elif f <= end + 1:
            k = (f - imp) / (end - imp)
            grow = min(1.0, (f - imp + 1) / 3)
            x = 26 + 30 * smooth(min(1.0, k * 1.5))
            fade = 1.0 if f <= end else 0.5
            fx.tornado(cv, (x, 0.0), 46 * grow * fade, 13 * grow, f * 0.11, Z_BACK_FX + 2)
            a = (f * 67) % 360
            fx.slash_arc(cv, (x - 4, -20.0), 16, a, a + 120, 4.0 * fade, fx.E["vento"], Z_FX, "cut", ys=0.6)
            fx.sparks(cv, (x, -20), 14, 24, k * 4, (200, 255, 235), seed=f)
    keys = [K(0), K(imp - 1, y=7.0, lean=28.0, hF=(0.0, 6.0), hB=(1.0, 6.0), w=150.0, w2=160.0, sq=0.92)]
    t = imp
    i = 0
    while t <= end:
        if i % 2 == 0:
            keys.append(K(t, ease="out", hF=(11.0, -1.0), w=-15.0, hB=(-4.0, 5.0), w2=170.0, lean=22.0,
                          fF=(9.0, 0.0), y=3.0, wind=0.7))
        else:
            keys.append(K(t, ease="out", hB=(11.0, 1.0), w2=15.0, hF=(-3.0, 5.0), w=180.0, lean=24.0,
                          fF=(9.0, 0.0), y=3.5, wind=0.7))
        t += 2
        i += 1
    keys.append(K(n - 1))
    c["sp_atk"] = Clip(keys, sp_fx)
    c["sp_atk"].smear = list(range(imp, end + 1))
    c["sp_atk"].smear_src = "F"
    return c


# =====================================================================================
# Folha (arco)
# =====================================================================================
def arrow_fx(start_f, speed=16.0, y=-30.0, x0=10.0, ang=0.0):
    def f_(cv, H, f, P, J):
        k = f - start_f
        if 0 <= k <= 3:
            x = x0 + 12 + k * speed
            a = math.radians(ang)
            p = (x * math.cos(a), y + x * math.sin(a))
            q = (p[0] - 12 * math.cos(a), p[1] - 12 * math.sin(a))
            cv.capsule(q, p, 0.5, 0.9, fx.E["folha"], Z_FX, "arrowfx", flat=True, bias=1)
            cv.circle(p, 1.3, fx.E["folha"], Z_FX + 0.5, "arrowfxh")
            for j in range(3):
                fx.leaf(cv, lerp2(q, p, -0.2 - j * 0.35), 30 + j * 50 + f * 40, 1.6, fx.E["folha"],
                        Z_FX - 0.5, "trail")
    return f_


def folha_clips(H, A):
    N = lambda k: A[k]["frames"]
    h = lambda k: A[k]["hit"]
    c = {}
    shoot = dict(hF=(8.0, -1.0), w=0.0, hB=(-2.0, -1.5), draw=1.0, arrow=1.0, lean=4.0, fF=(6.0, 0.0),
                 fB=(-5.0, 0.0), eB=1.0)
    rel = dict(hF=(8.0, -1.0), w=0.0, hB=(-5.0, -2.0), draw=0.0, arrow=0.0, lean=2.0, fF=(6.0, 0.0),
               fB=(-5.0, 0.0))
    c["atk1"] = strike(h("atk1"), N("atk1"), shoot, rel, dict(rel, hF=(7.0, 0.0), w=-6.0),
                       arrow_fx(h("atk1"), 18.0, -31.0))
    c["atk1"].smear = []
    c["atk2"] = strike(h("atk2"), N("atk2"),
                       dict(hF=(0.0, -6.0), w=-120.0, lean=0.0, hB=(-3.0, 5.0)),
                       dict(hF=(9.0, 3.0), w=20.0, lean=18.0, fF=(9.0, 0.0), hB=(-4.0, 4.0)),
                       dict(hF=(8.0, 6.0), w=45.0, lean=18.0, fF=(9.0, 0.0), hB=(-4.0, 4.0)))
    c["atk3"] = strike(h("atk3"), N("atk3"),
                       dict(y=2.0, fF=(2.0, -4.0), lean=2.0, sq=0.97, hF=(4.0, 5.0), w=-60.0),
                       dict(fF=(15.0, -16.0), toeF=-40.0, lean=-8.0, y=-1.0, hF=(-2.0, 4.0), hB=(-5.0, 3.0),
                            w=-80.0),
                       dict(fF=(12.0, -12.0), toeF=-30.0, lean=-6.0, y=-0.5, hF=(-2.0, 4.0), hB=(-5.0, 3.0),
                            w=-80.0), src="footF")
    c["air_atk"] = strike(h("air_atk"), N("air_atk"),
                          tuck(hF=(7.0, 4.0), w=35.0, hB=(-1.0, 1.0), draw=1.0, arrow=1.0),
                          tuck(hF=(7.0, 4.0), w=35.0, hB=(-4.0, 0.0)),
                          tuck(hF=(6.0, 5.0), w=30.0, hB=(-4.0, 1.0)), arrow_fx(h("air_atk"), 14.0, -20.0, 4.0, 35.0),
                          start=tuck())
    c["air_atk"].smear = []
    n = N("sp_atk")
    imp, end = 9, 12

    def sp_fx(cv, H, f, P, J):
        bow = J["handF"]
        if f < imp:
            k = f / imp
            for i in range(6):
                a = f * 0.5 + i * 1.05
                r = 12 * (1 - k) + 3
                p = add(bow, (8 + math.cos(a) * r, math.sin(a) * r * 0.7))
                fx.leaf(cv, p, math.degrees(a) + 90, 1.8, fx.E["folha"], Z_FX + i * 0.01, "gather")
            cv.circle(add(bow, (9, 0)), 1.0 + 2.2 * k, fx.E["folha"], Z_FX + 1, "charge")
        elif f <= end + 2:
            k = (f - imp) / (end - imp)
            thick = 4.5 * (1 - 0.7 * max(0.0, (f - end) / 2))
            length = 30 + 75 * ease_out(min(1.0, (f - imp + 1) / 2))
            a = add(bow, (4, 0))
            b = add(bow, (4 + length, 0))
            cv.capsule(a, b, thick * 0.6, thick, fx.E["folha"], Z_FX, "beam")
            cv.capsule(a, b, thick * 0.25, thick * 0.4, fx.E["folha"], Z_FX + 0.5, "beamcore", flat=True, bias=2)
            for i in range(10):
                x = 6 + (length - 6) * ((i * 0.13 + k * 0.5) % 1.0)
                yy = math.sin(i * 2.1 + f) * (thick + 3)
                fx.leaf(cv, add(bow, (x, yy)), i * 40 + f * 30, 1.8, fx.E["folha"], Z_FX + 1 + i * 0.01, "lf")
    draw = lambda d, **kw: dict(hF=(9.0, -2.0), w=-5.0, hB=(-2.0 - 3.0 * d, -2.0), draw=d, arrow=1.0, lean=4.0,
                                fF=(7.0, 0.0), fB=(-6.0, 0.0), glow=d, **kw)
    c["sp_atk"] = Clip([
        K(0), K(3, **draw(0.4)), K(imp - 1, **draw(1.0, y=2.0, sq=0.97)),
        K(imp, ease="out", hF=(9.0, -2.0), w=-5.0, hB=(-7.0, -3.0), draw=0.0, arrow=0.0, lean=-2.0, x=-1.5,
          fF=(7.0, 0.0), fB=(-6.0, 0.0), glow=1.0),
        K(end + 1, hF=(8.0, -1.0), w=-5.0, hB=(-7.0, -2.0), lean=0.0, x=-1.0, fF=(7.0, 0.0), fB=(-6.0, 0.0)),
        K(n - 1),
    ], sp_fx)
    return c


# =====================================================================================
# Terra (punhos de pedra)
# =====================================================================================
def terra_clips(H, A):
    N = lambda k: A[k]["frames"]
    h = lambda k: A[k]["hit"]
    c = {}
    c["atk1"] = strike(h("atk1"), N("atk1"), dict(hF=(3.0, 2.0), lean=6.0),
                       dict(hF=(12.0, -1.0), lean=14.0, fF=(8.0, 0.0), hB=(3.0, 4.0)),
                       dict(hF=(10.0, 0.0), lean=13.0, fF=(8.0, 0.0), hB=(3.0, 4.0)))
    c["atk2"] = strike(h("atk2"), N("atk2"), dict(hB=(-2.0, 4.0), hF=(4.0, 0.0), lean=4.0, y=3.0),
                       dict(hB=(14.0, -1.0), hF=(2.0, 4.0), lean=20.0, fF=(9.0, 0.0), y=3.5),
                       dict(hB=(12.0, 0.0), hF=(2.0, 4.0), lean=18.0, fF=(9.0, 0.0), y=3.5), src="B")

    def up_fx(cv, H, f, P, J, hh=h("atk3")):
        k = f - hh
        if -2 <= k <= 1:
            for i in range(4):
                cv.circle((8 + i * 3, -1.5 - (k + 2) * (1 + i % 2)), 1.6, fx.ROCK2, Z_FX + i * 0.01, "deb")
    c["atk3"] = strike(h("atk3"), N("atk3"),
                       dict(y=7.0, sq=0.93, lean=22.0, hF=(3.0, 8.0), fF=(7.0, 0.0), hB=(2.0, 5.0)),
                       dict(y=-1.0, sq=1.06, lean=6.0, hF=(7.0, -13.0), fF=(7.0, 0.0), fB=(-5.0, 0.0),
                            hB=(2.0, 3.0), glow=1.0),
                       dict(y=0.0, lean=6.0, hF=(6.0, -11.0), fF=(7.0, 0.0), fB=(-5.0, 0.0), hB=(2.0, 3.0)), up_fx)
    c["air_atk"] = strike(h("air_atk"), N("air_atk"), tuck(hF=(1.0, -6.0), lean=0.0),
                          tuck(hF=(6.0, 10.0), lean=30.0, hB=(4.0, 8.0)),
                          tuck(hF=(6.0, 10.0), lean=32.0, hB=(4.0, 8.0)), start=tuck())
    n = N("sp_atk")

    def sp_fx(cv, H, f, P, J):
        # pilar (8 a 10 acerta, depois desce)
        if 8 <= f <= 15:
            hgt = 38 * ease_out(min(1.0, (f - 7) / 3)) * (1.0 if f <= 13 else max(0.0, 1 - (f - 13) / 3))
            fx.rock_pillar(cv, (40.0, 0.0), hgt * 1.2, 8.0, Z_FX)
            if f <= 10:
                fx.sparks(cv, (40, -4), 10, 16, (f - 8) / 3, (255, 200, 120), seed=f)
        # bola de terra que se forma em cima e esmaga (19 a 21)
        if 16 <= f <= 24:
            if f < 19:
                k = (f - 16) / 3
                for i in range(6):
                    a = math.radians(i * 60 + f * 40)
                    rr = 16 * (1 - k) + 5
                    cv.circle((46 + math.cos(a) * rr, -40 + math.sin(a) * rr * 0.6), 2.6, fx.ROCK,
                              Z_FX + i * 0.01, "orb")
            elif f <= 21:
                k = (f - 19) / 2
                y = -40 + 30 * ease_out(k)
                cv.circle((46.0, y), 11.0, fx.ROCK2, Z_FX, "ball")
                for i in range(5):
                    a = math.radians(i * 72 + 20)
                    cv.circle((46 + math.cos(a) * 8, y + math.sin(a) * 8), 3.2, fx.ROCK, Z_FX + 0.5 + i * 0.01,
                              "ballb")
                cv.capsule((40, y - 2), (50, y + 1), 0.6, 0.6, fx.E["terra"], Z_FX + 1, "crack", flat=True)
            else:
                k = (f - 21) / 3
                for i in range(7):
                    x = 46 + (i - 3) * (5 + 8 * k)
                    yy = -2 - 10 * math.sin(math.pi * min(1.0, k + 0.2)) * (1 - abs(i - 3) / 4)
                    cv.circle((x, yy), 2.6 - k, fx.ROCK if i % 2 else fx.ROCK2, Z_FX + i * 0.01, "deb2")
                fx.sparks(cv, (46, -6), 16, 22, k, (255, 200, 120), seed=f)
    c["sp_atk"] = Clip([
        K(0), K(3, hF=(2.0, -12.0), hB=(3.0, 5.0), lean=2.0, y=0.0, sq=1.03, glow=0.5),
        K(7, hF=(1.0, -13.0), hB=(3.0, 4.0), lean=0.0, y=1.0, sq=1.04, glow=1.0),
        K(8, ease="out", hF=(8.0, 13.0), hB=(3.0, 8.0), lean=36.0, y=8.0, sq=0.9, fF=(9.0, 0.0), fB=(-6.0, 0.0),
          glow=1.0),
        K(13, hF=(8.0, 12.0), hB=(3.0, 8.0), lean=32.0, y=7.0, fF=(9.0, 0.0), fB=(-6.0, 0.0)),
        K(16, hF=(5.0, -12.0), hB=(4.0, -12.0), lean=0.0, y=1.0, sq=1.04, glow=1.0, fF=(7.0, 0.0)),
        K(18, hF=(6.0, -13.0), hB=(5.0, -13.0), lean=-2.0, y=0.0, sq=1.05, glow=1.0, fF=(7.0, 0.0)),
        K(19, ease="out", hF=(11.0, 4.0), hB=(10.0, 5.0), lean=26.0, y=5.0, sq=0.93, fF=(9.0, 0.0), glow=1.0),
        K(22, hF=(10.0, 5.0), hB=(9.0, 6.0), lean=24.0, y=5.0, fF=(9.0, 0.0)),
        K(n - 1),
    ], sp_fx)
    c["sp_atk"].smear = []
    return c


# =====================================================================================
# Cristal (punhos de cristal)
# =====================================================================================
def cristal_clips(H, A):
    N = lambda k: A[k]["frames"]
    h = lambda k: A[k]["hit"]
    c = {}
    c["atk1"] = strike(h("atk1"), N("atk1"), dict(hF=(1.0, 3.0), lean=8.0, y=3.0),
                       dict(hF=(12.0, 0.0), lean=18.0, fF=(9.0, 0.0), y=3.0),
                       dict(hF=(10.0, 1.0), lean=16.0, fF=(9.0, 0.0), y=3.0))
    c["atk2"] = strike(h("atk2"), N("atk2"), dict(hB=(-3.0, 3.0), hF=(4.0, 3.0), lean=6.0, y=3.0),
                       dict(hB=(13.0, -1.0), hF=(1.0, 5.0), lean=22.0, fF=(9.0, 0.0), y=3.5),
                       dict(hB=(11.0, 1.0), hF=(1.0, 5.0), lean=20.0, fF=(9.0, 0.0), y=3.5), src="B")

    def slam_fx(cv, H, f, P, J, hh=h("atk3")):
        k = f - hh
        if 0 <= k <= 3:
            for i in range(4):
                fx.spike(cv, (16 + i * 8, 0.0), (10 - i * 1.5) * min(1.0, (k + 1) / 2) * (1 - 0.25 * k), 2.4,
                         fx.CRYS, Z_FX + i * 0.01, lean=0.15, part="sp%d" % i)
    c["atk3"] = strike(h("atk3"), N("atk3"),
                       dict(hF=(-1.0, -12.0), hB=(-2.0, -12.0), y=0.0, sq=1.04, lean=0.0, glow=1.0),
                       dict(hF=(9.0, 10.0), hB=(8.0, 10.0), y=6.0, sq=0.9, lean=30.0, fF=(9.0, 0.0)),
                       dict(hF=(9.0, 11.0), hB=(8.0, 11.0), y=6.0, sq=0.95, lean=28.0, fF=(9.0, 0.0)), slam_fx)
    c["air_atk"] = strike(h("air_atk"), N("air_atk"), tuck(hF=(0.0, -10.0), hB=(-1.0, -10.0), lean=0.0),
                          tuck(hF=(7.0, 10.0), hB=(6.0, 10.0), lean=30.0),
                          tuck(hF=(7.0, 11.0), hB=(6.0, 11.0), lean=32.0), start=tuck())
    n = N("sp_atk")
    imp, end = 8, 12

    def sp_fx(cv, H, f, P, J):
        if f < imp:
            k = f / imp
            for s in "FB":
                fx.sparks(cv, J["hand" + s], 6, 6 + 6 * k, k * 2, (235, 190, 255), seed=f + (s == "B"))
        else:
            for i in range(7):
                born = imp + i * 0.6
                if f >= born:
                    age = f - born
                    grow = min(1.0, (age + 1) / 1.5)
                    shrink = 1.0 if f <= end else max(0.0, 1 - (f - end) / 2.5)
                    hgt = (20 + 9 * math.sin(i * 1.7) + i * 1.2) * grow * shrink
                    if hgt > 1:
                        fx.spike(cv, (16 + i * 11, 0.0), hgt, 4.0, fx.CRYS, Z_FX + i * 0.01, lean=0.1 * (i % 3 - 1),
                                 part="cs%d" % i)
                        fx.spike(cv, (21 + i * 11, 0.0), hgt * 0.55, 2.0, fx.E["cristal"], Z_FX + 0.5 + i * 0.01,
                                 lean=0.3, part="cs2%d" % i)
            if f > end:
                fx.sparks(cv, (50, -10), 20, 40, (f - end) / 3, (235, 190, 255), seed=f)
    c["sp_atk"] = Clip([
        K(0), K(3, hF=(-1.0, -12.0), hB=(-2.0, -12.0), y=-1.0, sq=1.05, lean=0.0, glow=1.0),
        K(imp - 1, hF=(0.0, -13.0), hB=(-1.0, -13.0), y=-3.0, sq=1.06, lean=2.0, glow=1.0, fF=(6.0, -2.0)),
        K(imp, ease="out", hF=(9.0, 11.0), hB=(8.0, 11.0), y=7.0, sq=0.88, lean=32.0, fF=(9.0, 0.0), glow=1.0),
        K(end, hF=(9.0, 11.0), hB=(8.0, 11.0), y=6.0, sq=0.95, lean=30.0, fF=(9.0, 0.0), glow=0.6),
        K(n - 1),
    ], sp_fx)
    c["sp_atk"].smear = []
    return c


# =====================================================================================
# Água (cajado)
# =====================================================================================
def agua_clips(H, A):
    N = lambda k: A[k]["frames"]
    h = lambda k: A[k]["hit"]
    c = {}
    c["atk1"] = strike(h("atk1"), N("atk1"), dict(hF=(2.0, 4.0), w=-10.0, lean=2.0, hB=(-3.0, 6.0)),
                       dict(hF=(10.0, 1.0), w=-4.0, lean=14.0, fF=(8.0, 0.0), hB=(-4.0, 5.0)),
                       dict(hF=(9.0, 2.0), w=-2.0, lean=13.0, fF=(8.0, 0.0), hB=(-4.0, 5.0)))

    def splash(cv, H, f, P, J, hh=h("atk2")):
        k = f - hh
        if 0 <= k <= 3:
            for i in range(6):
                a = math.radians(-160 + i * 28)
                p = add((22.0, -4.0), (math.cos(a) * (3 + k * 4), math.sin(a) * (3 + k * 4)))
                cv.circle(p, 1.8 - k * 0.35, fx.E["agua"], Z_FX + i * 0.01, "spl")
    c["atk2"] = strike(h("atk2"), N("atk2"), dict(hF=(1.0, -8.0), w=-150.0, lean=0.0, hB=(-3.0, 4.0)),
                       dict(hF=(9.0, 4.0), w=30.0, lean=16.0, fF=(8.0, 0.0), hB=(-4.0, 4.0)),
                       dict(hF=(8.0, 6.0), w=40.0, lean=16.0, fF=(8.0, 0.0), hB=(-4.0, 4.0)), splash)
    hh3 = h("atk3")

    def cast(cv, H, f, P, J):
        orb = add(J["handF"], (math.cos(math.radians(J["w"])) * 18, math.sin(math.radians(J["w"])) * 18))
        if f < hh3:
            k = f / hh3
            if k > 0.3:
                for i in range(4):
                    a = f * 0.6 + i * 1.57
                    cv.circle(add(orb, (math.cos(a) * 6 * (1.2 - k), math.sin(a) * 6 * (1.2 - k))), 1.2,
                              fx.E["agua"], Z_FX + i * 0.01, "cast")
        else:
            for i in range(5):
                cv.circle(add(orb, (6 + i * 6, math.sin(i) * 2)), 3.6 - i * 0.4, fx.E["agua2"], Z_FX + i * 0.01,
                          "burst")
    c["atk3"] = strike(hh3, N("atk3"), dict(hF=(2.0, -9.0), w=-90.0, glow=1.0, hB=(-2.0, -4.0)),
                       dict(hF=(10.0, -2.0), w=-20.0, lean=10.0, glow=1.0, fF=(7.0, 0.0), hB=(-4.0, 4.0)),
                       dict(hF=(10.0, -2.0), w=-20.0, lean=10.0, glow=1.0, fF=(7.0, 0.0), hB=(-4.0, 4.0)), cast)
    c["air_atk"] = strike(h("air_atk"), N("air_atk"), tuck(hF=(1.0, -6.0), w=-120.0),
                          tuck(hF=(7.0, 6.0), w=70.0, lean=20.0), tuck(hF=(6.0, 7.0), w=80.0, lean=20.0),
                          start=tuck())
    n = N("sp_atk")
    imp, end = 12, 22

    def sp_fx(cv, H, f, P, J):
        orb = add(J["handF"], (math.cos(math.radians(J["w"])) * 18, math.sin(math.radians(J["w"])) * 18))
        if f < imp:
            k = f / imp
            cv.circle(orb, 2.0 + 4.0 * k, fx.E["agua2"], Z_FX, "big")
            for i in range(5):
                a = f * 0.7 + i * 1.25
                rr = 10 * (1 - k) + 6
                cv.circle(add(orb, (math.cos(a) * rr, math.sin(a) * rr * 0.8)), 1.3, fx.E["agua"],
                          Z_FX + 1 + i * 0.01, "drop")
        elif f <= end + 3:
            k = (f - imp) / (end - imp)
            x = 8 + 60 * ease_out(min(1.0, k))
            fade = 1.0 if f <= end else max(0.0, 1 - (f - end) / 3)
            fx.wave(cv, x - 10, 36, 26 * fade * min(1.0, (f - imp + 1) / 2), f * 0.1, Z_FX)
            fx.sparks(cv, (x + 14, -18), 14, 18, k * 3, (190, 235, 255), seed=f)
        else:
            k = (f - end - 3) / max(n - 1 - end - 3, 1)
            fx.sparks(cv, (70, -10), 18, 26, k, (190, 235, 255), seed=5, rise=0.6)
    c["sp_atk"] = Clip([
        K(0), K(4, hF=(2.0, -10.0), w=-88.0, glow=0.5, hB=(-1.0, -5.0), y=0.0, sq=1.02),
        K(imp - 1, hF=(1.0, -11.0), w=-95.0, glow=1.0, hB=(0.0, -6.0), y=-0.5, sq=1.03),
        K(imp, ease="out", hF=(11.0, -1.0), w=-8.0, lean=14.0, fF=(8.0, 0.0), glow=1.0, hB=(-5.0, 3.0), y=3.0,
          sq=0.95),
        K(end, hF=(10.0, 0.0), w=-6.0, lean=12.0, fF=(8.0, 0.0), glow=0.6, hB=(-5.0, 3.0), y=2.0),
        K(n - 1),
    ], sp_fx)
    return c


CLIPS = {"fire_knight": brasa_clips, "metal_bladekeeper": metal_clips, "wind_hashashin": vento_clips,
         "leaf_ranger": folha_clips, "ground_monk": terra_clips, "crystal_mauler": cristal_clips,
         "water_priestess": agua_clips}
