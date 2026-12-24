"""Animações dos heróis: poses-chave por arma e por herói, interpoladas quadro a quadro
(arte original do projeto, CC0).

Uma animação é uma lista de chaves (quadro, pose); o quadro do golpe (hit) e a
quantidade de quadros vêm do jogo, para os números de combate não mudarem.
"""
import math

import herois_fx as fx
from herois_core import add, lerp, lerp2, smooth, ease_out, polar
from herois_rig import POSE_KEYS, blank_pose, tip_of, Z_BACK_FX, Z_FX

TUPLE_KEYS = {k for k, v in POSE_KEYS.items() if isinstance(v, tuple)}


class Clip:
    def __init__(self, keys, fx_fn=None, smear=None, loop=False):
        self.keys = sorted(keys, key=lambda k: k[0])
        self.fx = fx_fn
        self.smear = smear or []  # quadros com rastro
        self.loop = loop


def K(t, ease="smooth", **kw):
    return (t, kw, ease)


def _mix(a, b, k, key):
    if key in TUPLE_KEYS:
        return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
    return lerp(a, b, k)


EASES = {"smooth": smooth, "out": ease_out, "in": lambda t: max(0.0, min(1.0, t)) ** 2.0,
         "lin": lambda t: max(0.0, min(1.0, t)), "step": lambda t: 0.0 if t < 1.0 else 1.0}


def pose_at(H, clip, f):
    base = blank_pose(H.stance)
    keys = clip.keys
    full = []
    for t, kw, ease in keys:
        acc = dict(base)
        acc.update(kw)
        full.append((t, acc, ease))
    if f <= full[0][0]:
        return dict(full[0][1])
    if f >= full[-1][0]:
        return dict(full[-1][1])
    for i in range(len(full) - 1):
        t0, p0, _ = full[i]
        t1, p1, ease = full[i + 1]
        if t0 <= f <= t1:
            k = EASES[ease]((f - t0) / max(t1 - t0, 1e-6))
            return {key: _mix(p0[key], p1[key], k, key) for key in p0}
    return dict(full[-1][1])


# --- laços ------------------------------------------------------------------------------
def idle_pose(H, f, n):
    P = blank_pose(H.stance)
    ph = f / n
    b = 0.5 - 0.5 * math.cos(2 * math.pi * ph)
    P["y"] += b * 1.1
    P["hF"] = (P["hF"][0], P["hF"][1] + b * 0.6)
    P["hB"] = (P["hB"][0], P["hB"][1] + b * 0.6)
    P["head"] += -b * 2.0
    P["lean"] += b * 1.0
    P["glow"] = 0.3 + 0.3 * math.sin(2 * math.pi * ph)
    return P


RUN_HOLD = {
    "greatsword": {"hF": (5.0, 7.5), "w": -150.0, "two": 0.0, "hB": None},
    "katana": {"hF": (3.0, 8.0), "w": 165.0, "two": 0.0, "hB": None},
    "daggers": {"w": 170.0, "w2": 170.0},
    "bow": {"w": -70.0},
    "staff": {"w": -60.0},
    "fists": {},
    "crystal": {},
}


def run_pose(H, f, n):
    P = blank_pose(H.stance)
    a = 2 * math.pi * f / n
    stride = 6.5 * H.size
    lift = 4.5 * H.size
    for s, ph in (("F", 0.0), ("B", math.pi)):
        x = stride * math.cos(a + ph)
        y = -lift * max(0.0, -math.sin(a + ph))
        P["f" + s] = (x + 1.0, y)
        P["toe" + s] = -25.0 * max(0.0, -math.sin(a + ph)) + 10.0 * max(0.0, math.sin(a + ph)) * 0
    bob = abs(math.sin(a))
    P["y"] = 1.5 + 1.6 * (1.0 - bob)
    P["lean"] = 14.0 + (6.0 if H.weapon in ("daggers",) else 0.0)
    P["head"] = -8.0
    hold = RUN_HOLD.get(H.weapon, {})
    swing = math.cos(a)
    P["hF"] = (2.0 - 5.0 * swing, 7.0 - 1.5 * abs(swing))
    P["hB"] = (1.0 + 5.0 * swing, 7.0 - 1.5 * abs(swing))
    P["two"] = 0.0
    for k, v in hold.items():
        if v is not None:
            P[k] = v
    if H.weapon == "greatsword":
        P["hF"] = (3.0 - 1.5 * swing, 7.0)
        P["w"] = -155.0 + 4.0 * swing
    if H.weapon == "katana":
        P["hF"] = (2.0 - 2.0 * swing, 8.0)
        P["w"] = 160.0 + 4.0 * swing
    if H.weapon == "staff":
        P["hF"] = (4.0 - 1.0 * swing, 4.0)
        P["w"] = -40.0
    if H.weapon == "bow":
        P["hF"] = (3.0 - 3.0 * swing, 6.0)
    if H.weapon == "daggers":
        P["w"] = 175.0 - 15 * swing
        P["w2"] = 175.0 + 15 * swing
    P["wind"] = 1.0
    P["sq"] = 1.0 + 0.03 * (bob - 0.5)
    return P


# --- poses comuns --------------------------------------------------------------------------
def tuck(H, **kw):
    d = dict(fF=(4.5, -8.0), fB=(-2.5, -5.0), y=-1.0, lean=8.0, toeF=-20.0, toeB=-40.0)
    d.update(kw)
    return d


def generic_clips(H, meta, down):
    A = meta["anims"]
    N = {k: v["frames"] for k, v in A.items()}
    c = {}
    c["j_up"] = Clip([K(0, **tuck(H, lift=-0.5)), K(N["j_up"] - 1, **tuck(H, lift=-0.7, fF=(4.0, -9.0)))])
    c["j_down"] = Clip([K(0, fF=(5.0, -3.0), fB=(-3.5, -1.5), y=-2.0, lean=4.0, toeF=30.0, toeB=40.0, lift=0.6),
                        K(N["j_down"] - 1, fF=(5.5, -1.0), fB=(-4.5, -0.5), y=-1.5, lean=2.0, toeF=20.0,
                          toeB=30.0, lift=0.9)])
    n = N["roll"]
    roll_pose = dict(y=10.0, fF=(5.0, -5.0), fB=(1.0, -4.0), lean=60.0, head=30.0, hF=(5.0, 6.0),
                     hB=(3.0, 6.0), ball=1.0, toeF=-30.0, toeB=-30.0, wind=0.8, two=0.0)
    c["roll"] = Clip([K(0, **roll_pose, rot=0.0), K(n - 1, ease="lin", **roll_pose, rot=330.0)])
    n = N["take_hit"]
    c["take_hit"] = Clip([K(0, ease="out", lean=-8.0, head=-18.0, x=-2.0, y=2.5, eyes=1.0, sq=0.94,
                            hF=(1.0, 5.0), hB=(-6.0, 4.0), fF=(4.0, 0.0), lift=0.3),
                          K(1, lean=-10.0, head=-20.0, x=-2.5, y=2.0, eyes=1.0, sq=0.97),
                          K(n - 1)])
    n = N["death"]
    dn = min(down, n - 1)
    lying = dict(rot=-88.0, pv=(-1.0, -4.0), lean=-4.0, head=-10.0, eyes=1.0, y=0.0, fF=(5.0, -1.0),
                 fB=(-1.0, -2.5), hF=(3.0, 9.0), hB=(-5.0, 6.0), lift=0.0, x=-2.0)
    keys = [K(0, ease="out", lean=-10.0, head=-20.0, x=-2.0, y=3.0, eyes=1.0, sq=0.95, hF=(2.0, 4.0),
              hB=(-5.0, 3.0)),
            K(max(dn * 0.4, 1), lean=-14.0, head=-24.0, x=-3.0, y=7.0, eyes=1.0, fF=(6.0, 0.0), fB=(-3.0, 0.0),
              rot=-20.0, pv=(0.0, 0.0)),
            K(dn, ease="in", **lying)]
    if n - 1 > dn:
        bounce = dict(lying)
        bounce["rot"] = -84.0
        keys.append(K(min(dn + 1, n - 1), ease="out", **bounce))
        keys.append(K(n - 1, **lying))
    death_fx = None
    if n - 1 > dn + 1:
        def death_fx(cv, H, f, P, J, n=n, dn=dn):
            if f > dn:
                k = (f - dn) / max(n - 1 - dn, 1)
                fx.sparks(cv, add(J["hip"], (0, -2)), 14, 14.0, k, H.rim, seed=3, rise=1.2)
    c["death"] = Clip(keys, death_fx)
    n = N["defend"]
    c["defend"] = Clip([K(0, ease="out", **DEFEND[H.weapon], glow=0.0),
                        K(min(2, n - 1), **DEFEND[H.weapon], glow=1.0),
                        K(n - 1, **DEFEND[H.weapon], glow=0.4)],
                       lambda cv, H, f, P, J: fx.sparks(cv, add(J["chest"], (5, 0)), 6, 8.0, f / 6.0, H.rim,
                                                         seed=f, rise=0.3))
    return c


DEFEND = {
    "greatsword": dict(y=3.0, lean=4.0, hF=(5.0, 2.0), w=-95.0, two=1.0, fF=(6.0, 0), fB=(-6.0, 0)),
    "katana": dict(y=3.5, lean=10.0, hF=(6.0, 3.0), w=-70.0, two=1.0, fF=(7.0, 0), fB=(-6.0, 0)),
    "daggers": dict(y=4.0, lean=10.0, hF=(5.0, 1.0), hB=(4.0, 2.0), w=-100.0, w2=-80.0, eB=-1.0),
    "bow": dict(y=3.0, lean=4.0, hF=(6.0, 1.0), w=-90.0, hB=(3.0, 3.0)),
    "staff": dict(y=2.5, lean=4.0, hF=(6.0, 2.0), w=-95.0, hB=(5.0, 6.0)),
    "fists": dict(y=4.0, lean=8.0, hF=(5.0, -2.0), hB=(4.0, -1.0), eF=1.0, eB=1.0),
    "crystal": dict(y=4.0, lean=8.0, hF=(5.0, -1.0), hB=(4.0, 0.0)),
}
