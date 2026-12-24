"""Esqueleto, roupas e armas dos heróis (arte original do projeto, CC0).

A pose é um dicionário de números (ver POSE_KEYS); `solve` transforma a pose em pontos
das juntas e `draw_hero` monta o boneco com as formas de herois_core.
"""
import math

from herois_core import (Material, add, dist, ik, lerp2, mul, polar, ramp, rotate, sub,
                         glow_ramp)

# z de cada camada (maior = mais na frente)
Z_BACK_FX, Z_CHAIN, Z_WEAPON_B, Z_ARM_B, Z_LEG_B, Z_TORSO, Z_LEG_F, Z_SKIRT, Z_CHEST, Z_HEAD, \
    Z_HAIR, Z_ARM_F, Z_WEAPON_F, Z_FX = range(0, 140, 10)

POSE_KEYS = {
    "x": 0.0, "y": 0.0,           # quadril (y + = para baixo)
    "lean": 0.0, "head": 0.0,     # tronco e cabeça, graus (+ = para a frente)
    "fF": (5.0, 0.0), "fB": (-5.0, 0.0),   # pés (perto e longe), em relação à raiz
    "toeF": 0.0, "toeB": 0.0,     # giro do pé
    "hF": (4.0, 8.0), "hB": (-3.0, 8.0),   # mãos em relação ao ombro
    "eF": 1.0, "eB": 1.0,         # lado do cotovelo (+1 baixo/atrás, -1 cima)
    "w": 0.0, "w2": 0.0,          # ângulo da arma (graus de tela: 0 frente, -90 cima)
    "two": 0.0,                   # 1 = mão de trás no cabo
    "rot": 0.0, "pv": (0.0, -20.0),  # giro do corpo inteiro em volta de pv
    "ball": 0.0,                  # 1 = giro em volta do centro do corpo, sem passar do chão
    "sq": 1.0,                    # amassa (<1) e estica (>1) pelos pés
    "draw": 0.0, "arrow": 0.0,    # arco: quanto a corda está puxada, flecha na corda
    "glow": 0.0,                  # brilho extra do elemento (0 a 1)
    "eyes": 0.0,                  # 1 = olhos fechados (dor, morte)
    "wind": 0.0, "lift": 0.0,     # vento nas tiras (0 parado, 1 correndo); lift + = sobe
}


def blank_pose(stance):
    p = dict(POSE_KEYS)
    p.update(stance)
    return p


class Hero:
    def __init__(self, hid, element, rim, dims, mats, weapon, extra=None, stance=None, size=1.0):
        self.id = hid
        self.element = element
        self.rim = rim
        self.size = size
        d = dict(thigh=10.0, shin=9.5, ankle=1.6, foot=4.2, torso=13.0, neck=1.4, head_r=5.6,
                 upper=7.4, fore=6.8, hip_r=4.3, chest_r=5.4, belly_r=4.6, arm_r=2.0, fore_r=1.8,
                 hand_r=1.9, thigh_r=2.9, shin_r=2.2, boot_r=2.3, shoulder_r=0.0)
        d.update(dims)
        for k, v in d.items():
            d[k] = v * size if k not in ("shoulder_r",) else v * size
        self.d = d
        self.hip_h = d["thigh"] + d["shin"] + d["ankle"] - 0.6
        self.m = {k: (v if isinstance(v, Material) else Material(hid + "_" + k, ramp(v))) for k, v in mats.items()}
        self.weapon = weapon
        self.extra = extra or []
        self.stance = stance or {}


def solve(H, P):
    d = H.d
    J = {}
    hip = (P["x"], -H.hip_h + P["y"])
    lean = P["lean"]
    up = polar(lean - 90.0, 1.0)
    J["hip"] = hip
    J["belly"] = add(hip, mul(up, d["torso"] * 0.45))
    J["chest"] = add(hip, mul(up, d["torso"]))
    J["neck"] = add(hip, mul(up, d["torso"] + d["neck"]))
    hd = polar(lean + P["head"] - 90.0, 1.0)
    J["head"] = add(J["neck"], mul(hd, d["head_r"] * 0.95))
    J["head_ang"] = lean + P["head"]
    sh = add(hip, mul(up, d["torso"] - 2.2))
    J["shF"] = add(sh, (0.8, 0.0))
    J["shB"] = add(sh, (-1.6, 0.4))
    J["hipF"] = add(hip, (1.0, 0.4))
    J["hipB"] = add(hip, (-1.0, 0.0))
    for s in "FB":
        foot = P["f" + s]
        ank_t = (foot[0], foot[1] - d["ankle"])
        knee, ank = ik(J["hip" + s], ank_t, d["thigh"], d["shin"], -1)
        J["knee" + s], J["ank" + s] = knee, ank
        J["toe" + s] = add(ank, polar(P["toe" + s], d["foot"]))
    knF, hF = ik(J["shF"], add(J["shF"], P["hF"]), d["upper"], d["fore"], P["eF"])
    J["elbF"], J["handF"] = knF, hF
    if P["two"] > 0.5:
        tgt = add(hF, polar(P["w"] + 180.0, 2.6 * H.size))
        hb = sub(tgt, J["shB"])
    else:
        hb = P["hB"]
    knB, hB = ik(J["shB"], add(J["shB"], hb), d["upper"], d["fore"], P["eB"])
    J["elbB"], J["handB"] = knB, hB
    # giro e amassa
    if P["rot"]:
        pv = P["pv"]
        if P["ball"] > 0.5:
            pts = [J[k] for k in ("hip", "chest", "head", "kneeF", "kneeB")]
            pv = (sum(p[0] for p in pts) / 5, sum(p[1] for p in pts) / 5)
        for k, v in list(J.items()):
            if isinstance(v, tuple):
                J[k] = rotate(v, pv, P["rot"])
        J["head_ang"] += P["rot"]
        if P["ball"] > 0.5:
            low = max(J["head"][1] + d["head_r"], J["toeF"][1], J["toeB"][1], J["kneeF"][1] + 2, J["kneeB"][1] + 2,
                      J["hip"][1] + d["hip_r"], J["chest"][1] + d["chest_r"])
            for k, v in list(J.items()):
                if isinstance(v, tuple):
                    J[k] = (v[0], v[1] - low)
    sq = P["sq"]
    if sq != 1.0:
        sx = 1.0 + (1.0 - sq) * 0.6
        for k, v in list(J.items()):
            if isinstance(v, tuple):
                J[k] = (v[0] * sx, v[1] * sq)
    J["w"] = P["w"] + P["rot"]
    J["w2"] = P["w2"] + P["rot"]
    J["up_ang"] = lean + P["rot"]
    return J


# --- partes do corpo -----------------------------------------------------------------
def limb(cv, a, b, ra, rb, m, z, part, bias=0):
    cv.capsule(a, b, ra, rb, m, z, part, bias)


def draw_leg(cv, H, J, s, z, bias):
    d, m = H.d, H.m
    hip, knee, ank, toe = J["hip" + s], J["knee" + s], J["ank" + s], J["toe" + s]
    limb(cv, hip, knee, d["thigh_r"], d["thigh_r"] * 0.85, m["pants"], z, "leg" + s, bias)
    mid = lerp2(knee, ank, 0.35)
    limb(cv, knee, mid, d["thigh_r"] * 0.8, d["shin_r"], m["pants"], z + 0.5, "leg" + s, bias)
    limb(cv, mid, ank, d["boot_r"], d["shin_r"] * 0.9, m["boots"], z + 1, "boot" + s, bias)
    limb(cv, ank, toe, d["shin_r"] * 0.95, 1.2 * H.size, m["boots"], z + 1.2, "boot" + s, bias)
    if "kneepad" in H.m:
        cv.circle(knee, d["thigh_r"] * 0.85, m["kneepad"], z + 1.5, "pad" + s, bias)


def draw_arm(cv, H, J, s, z, bias):
    d, m = H.d, H.m
    sh, el, hd = J["sh" + s], J["elb" + s], J["hand" + s]
    limb(cv, sh, el, d["arm_r"], d["arm_r"] * 0.9, m["sleeve"], z, "arm" + s, bias)
    limb(cv, el, hd, d["fore_r"] * 1.05, d["fore_r"] * 0.9, m["glove"], z + 0.5, "fore" + s, bias)
    cv.circle(hd, d["hand_r"], m["hand"], z + 1, "hand" + s, bias)
    if d["shoulder_r"] > 0 and "pauldron" in m:
        cv.circle(add(sh, (0, -0.4)), d["shoulder_r"], m["pauldron"], z + 2, "paul" + s, bias)


def draw_torso(cv, H, J, P):
    d, m = H.d, H.m
    cv.capsule(J["hip"], J["belly"], d["hip_r"], d["belly_r"], m["pants"] if "hips" not in m else m["hips"],
               Z_TORSO, "torso")
    cv.capsule(J["belly"], J["chest"], d["belly_r"], d["chest_r"], m["top"], Z_TORSO + 1, "torso")
    cv.capsule(J["chest"], J["neck"], d["chest_r"] * 0.6, 1.5 * H.size, m["skin"], Z_TORSO + 0.5, "neck")
    if "belt" in m:
        up = polar(J["up_ang"] - 90.0, 1.0)
        a = add(J["hip"], mul(up, d["torso"] * 0.22))
        b = add(J["hip"], mul(up, d["torso"] * 0.36))
        cv.capsule(a, b, d["hip_r"] + 0.5, d["belly_r"] + 0.3, m["belt"], Z_TORSO + 2, "belt", flat=False)
        if "buckle" in m:
            fwd = polar(J["up_ang"], 1.0)
            cv.circle(add(lerp2(a, b, 0.5), mul(fwd, d["belly_r"] * 0.9)), 1.0 * H.size, m["buckle"],
                      Z_TORSO + 3, "buckle")


def draw_head(cv, H, J, P):
    d, m = H.d, H.m
    c = J["head"]
    r = d["head_r"]
    ang = J["head_ang"]
    cv.circle(c, r, m["skin"], Z_HEAD, "head")
    # rosto: queixo um pouco para a frente
    cv.circle(add(c, rotate(polar(40, r * 0.55), (0, 0), ang)), r * 0.55, m["skin"], Z_HEAD + 0.2, "head")
    fx = lambda v: add(c, rotate(v, (0, 0), ang))
    s = H.size
    if not getattr(H, "custom_eyes", False):
        draw_eye(cv, H, fx, P)
    return fx


def draw_eye(cv, H, fx, P, z=None):
    """Olho de 2 pixels de altura, com brilho; fechado vira um risco."""
    m = H.m
    r = H.d["head_r"]
    z = Z_HAIR + 5 if z is None else z
    eye = fx((r * 0.52, -r * 0.02))
    if P["eyes"] > 0.5:
        cv.pixel(eye, m["eye_dark"], z, "face", shade=1)
        cv.pixel(add(eye, (-1, 0)), m["eye_dark"], z, "face", shade=2)
    else:
        cv.pixel(eye, m["eye_dark"], z, "face", shade=1)
        cv.pixel(add(eye, (0, -1)), m["eye"], z, "face", shade=4)
        cv.pixel(add(eye, (-1, 0)), m["eye"], z, "face", shade=3)


# --- tiras com atraso (cabelo, cachecol, capa) ---------------------------------------
def chain(cv, start, n, seg, base_ang, P, t, m, z, part, r0, r1, sway=10.0, phase=0.0, stiff=0.0):
    """Tira que pende de `start`: com vento ela vai para trás, subindo ela cai, caindo ela sobe."""
    wind = P["wind"]
    lift = P["lift"]
    pts = [start]
    ang = base_ang
    for i in range(n):
        k = (i + 1) / n
        target = base_ang * (1 - wind) + (172.0 - 6.0 * k) * wind
        target += lift * 40.0 * k
        wave = sway * (0.4 + 0.6 * k) * (1.0 - stiff) * math.sin(t * 2 * math.pi + phase - i * 0.9)
        ang = target + wave + P["rot"]
        pts.append(add(pts[-1], polar(ang, seg)))
    for i in range(n):
        ra = r0 + (r1 - r0) * i / n
        rb = r0 + (r1 - r0) * (i + 1) / n
        cv.capsule(pts[i], pts[i + 1], ra, rb, m, z + i * 0.01, part)
    return pts


# --- armas -----------------------------------------------------------------------------
def weapon_greatsword(cv, H, J, P, z, mats, glow_amt):
    s = H.size
    hd = J["handF"]
    ang = J["w"]
    d = polar(ang, 1.0)
    perp = polar(ang + 90.0, 1.0)
    pommel = add(hd, mul(d, -4.5 * s))
    cv.capsule(pommel, add(hd, mul(d, 1.5 * s)), 1.0 * s, 1.0 * s, mats["grip"], z, "grip")
    cv.circle(pommel, 1.3 * s, mats["gold"], z + 0.5, "grip")
    g = add(hd, mul(d, 2.0 * s))
    cv.capsule(add(g, mul(perp, -3.4 * s)), add(g, mul(perp, 3.4 * s)), 1.1 * s, 1.1 * s, mats["gold"], z + 1, "guard")
    base = add(hd, mul(d, 3.0 * s))
    tip = add(hd, mul(d, 27.0 * s))
    w0, w1 = 3.2 * s, 2.0 * s
    pts = [add(base, mul(perp, w0)), add(lerp2(base, tip, 0.85), mul(perp, w1)), tip,
           add(lerp2(base, tip, 0.85), mul(perp, -w1)), add(base, mul(perp, -w0))]
    cv.poly(pts, mats["blade"], z + 0.8, "blade", shade=3)
    # fio que brilha (lado de cima/fora)
    edge_m = mats["edge_hot"] if glow_amt > 0.3 else mats["edge"]
    cv.capsule(add(base, mul(perp, -w0 + 0.6)), add(lerp2(base, tip, 0.9), mul(perp, -w1 + 0.4)), 0.55, 0.45,
               edge_m, z + 0.9, "edge", flat=True, bias=1)
    # sulco no meio
    cv.capsule(add(base, mul(d, 1.0)), lerp2(base, tip, 0.6), 0.45, 0.45, mats["blade_dark"], z + 0.85, "fuller",
               flat=True, bias=-1)
    return tip, lerp2(base, tip, 0.35)


def weapon_dagger(cv, H, J, P, hand, ang, z, mats, length=8.0, part="dagger"):
    s = H.size
    d = polar(ang, 1.0)
    perp = polar(ang + 90.0, 1.0)
    cv.capsule(add(hand, mul(d, -2.0 * s)), add(hand, mul(d, 1.2 * s)), 0.9 * s, 0.9 * s, mats["grip"], z, part)
    g = add(hand, mul(d, 1.6 * s))
    cv.capsule(add(g, mul(perp, -1.8 * s)), add(g, mul(perp, 1.8 * s)), 0.7 * s, 0.7 * s, mats["gold"], z + 0.3,
               part + "g")
    base = add(hand, mul(d, 2.2 * s))
    tip = add(hand, mul(d, (2.2 + length) * s))
    pts = [add(base, mul(perp, 1.5 * s)), add(lerp2(base, tip, 0.6), mul(perp, 1.3 * s)), tip,
           add(base, mul(perp, -0.9 * s))]
    cv.poly(pts, mats["blade"], z + 0.2, part + "b", shade=4)
    cv.capsule(add(base, mul(perp, 1.0 * s)), add(lerp2(base, tip, 0.85), mul(perp, 0.4 * s)), 0.45, 0.4,
               mats["edge"], z + 0.25, part + "e", flat=True, bias=1)
    return tip, lerp2(base, tip, 0.3)


def weapon_katana(cv, H, J, P, z, mats):
    s = H.size
    hd = J["handF"]
    ang = J["w"]
    d = polar(ang, 1.0)
    perp = polar(ang + 90.0, 1.0)
    cv.capsule(add(hd, mul(d, -4.0 * s)), add(hd, mul(d, 1.0 * s)), 0.95 * s, 0.95 * s, mats["grip"], z, "grip")
    g = add(hd, mul(d, 1.7 * s))
    cv.ellipse(g, 0.9 * s, 2.2 * s, math.radians(ang), mats["gold"], z + 0.6, "guard")
    pts = []
    n = 6
    L = 21.0 * s
    for i in range(n + 1):
        k = i / n
        curve = -1.6 * s * (k ** 2)
        pts.append(add(add(g, mul(d, 1.0 * s + L * k)), mul(perp, curve)))
    top = [add(p, mul(perp, 1.1 * s * (1 - 0.6 * (i / n)))) for i, p in enumerate(pts)]
    bot = [add(p, mul(perp, -0.9 * s * (1 - 0.7 * (i / n)))) for i, p in enumerate(pts)]
    cv.poly(top + [add(pts[-1], mul(d, 1.5 * s))] + bot[::-1], mats["blade"], z + 0.4, "blade", shade=4)
    for i in range(n):
        cv.capsule(bot[i], bot[i + 1], 0.45, 0.45, mats["edge"], z + 0.5, "edge", flat=True, bias=1)
    return add(pts[-1], mul(d, 1.5 * s)), pts[2]


def weapon_bow(cv, H, J, P, z, mats):
    s = H.size
    hd = J["handF"]
    ang = J["w"]
    d = polar(ang, 1.0)
    perp = polar(ang - 90.0, 1.0)  # para cima quando o arco aponta para a frente
    L = 11.0 * s
    bend = 3.2 * s
    top_mid = add(add(hd, mul(perp, L * 0.55)), mul(d, -bend * 0.55))
    top = add(add(hd, mul(perp, L)), mul(d, -bend * 1.25))
    bot_mid = add(add(hd, mul(perp, -L * 0.55)), mul(d, -bend * 0.55))
    bot = add(add(hd, mul(perp, -L)), mul(d, -bend * 1.25))
    for a, b, part in ((hd, top_mid, "bowt"), (top_mid, top, "bowt"), (hd, bot_mid, "bowb"), (bot_mid, bot, "bowb")):
        cv.capsule(a, b, 1.15 * s, 0.75 * s, mats["wood"], z, part)
    cv.circle(top, 1.0 * s, mats["leafglow"], z + 0.5, "bowtip")
    cv.circle(bot, 1.0 * s, mats["leafglow"], z + 0.5, "bowtip")
    cv.capsule(add(hd, mul(perp, 1.2 * s)), add(hd, mul(perp, -1.2 * s)), 1.3 * s, 1.3 * s, mats["grip"], z + 0.3,
               "bowgrip")
    # corda
    if P["draw"] > 0.05:
        nock = add(hd, mul(d, -(bend * 1.25 + P["draw"] * 9.0 * s)))
    else:
        nock = add(hd, mul(d, -bend * 1.25))
    cv.line(top, nock, mats["string"], z - 0.5, "string", shade=4, width=0.9)
    cv.line(nock, bot, mats["string"], z - 0.5, "string", shade=4, width=0.9)
    tip = add(hd, mul(d, 4.0 * s))
    if P["arrow"] > 0.5:
        tip = add(nock, mul(d, 15.0 * s))
        cv.line(nock, tip, mats["wood"], z + 1, "arrow", shade=4, width=1.0)
        cv.circle(tip, 1.1 * s, mats["leafglow"], z + 1.2, "arrowtip")
        for k in (0.8, 2.0):
            fl = add(nock, mul(d, k * s))
            cv.pixel(add(fl, mul(perp, 1.0)), mats["leafglow"], z + 1.1, "fletch", shade=3)
            cv.pixel(add(fl, mul(perp, -1.0)), mats["leafglow"], z + 1.1, "fletch", shade=3)
        return tip, nock
    return tip, hd


def weapon_staff(cv, H, J, P, z, mats, glow_amt):
    s = H.size
    hd = J["handF"]
    ang = J["w"]
    d = polar(ang, 1.0)
    perp = polar(ang + 90.0, 1.0)
    butt = add(hd, mul(d, -13.0 * s))
    top = add(hd, mul(d, 15.0 * s))
    cv.capsule(butt, top, 0.95 * s, 0.95 * s, mats["wood"], z, "staff")
    cv.capsule(add(top, mul(d, -2.0 * s)), top, 1.3 * s, 1.3 * s, mats["gold"], z + 0.2, "staffcap")
    # forquilha em volta da esfera
    orb = add(top, mul(d, 3.2 * s))
    for sgn in (-1, 1):
        a = add(top, mul(perp, 1.0 * sgn * s))
        b = add(add(orb, mul(perp, 3.0 * sgn * s)), mul(d, 0.4 * s))
        c = add(orb, mul(d, 3.2 * s))
        cv.capsule(a, b, 0.6 * s, 0.6 * s, mats["gold"], z + 0.3, "fork")
        cv.capsule(b, lerp2(b, c, 0.6), 0.6 * s, 0.4 * s, mats["gold"], z + 0.3, "fork")
    r = (2.5 + 0.8 * glow_amt) * s
    cv.circle(orb, r, mats["orb"], z + 0.4, "orb")
    cv.pixel(add(orb, (0.6, -1.2)), mats["orb"], z + 0.5, "orb", shade=5)
    return orb, hd


def gauntlet(cv, H, J, s_, z, mats, big=False, bias=0):
    s = H.size
    hd = J["hand" + s_]
    el = J["elb" + s_]
    d = sub(hd, el)
    L = max(dist(hd, el), 0.1)
    d = (d[0] / L, d[1] / L)
    perp = (-d[1], d[0])
    if big:
        cv.capsule(lerp2(el, hd, 0.25), hd, 2.6 * s, 3.0 * s, mats["crystal_dark"], z, "gaunt" + s_, bias)
        cv.circle(add(hd, mul(d, 1.6 * s)), 3.4 * s, mats["crystal"], z + 0.5, "fist" + s_, bias)
        # pontas de cristal
        for k, (off, ln) in enumerate(((-0.4, 4.5), (0.5, 5.5), (0.0, 3.5))):
            base = add(lerp2(el, hd, 0.35 + 0.25 * k), mul(perp, -2.2 * s))
            tipp = add(add(base, mul(perp, -ln * s * 0.6)), mul(d, -ln * s * 0.5))
            cv.poly([add(base, mul(d, -1.2 * s)), tipp, add(base, mul(d, 1.2 * s))], mats["crystal"],
                    z + 0.6 + k * 0.01, "spike" + s_, shade=4)
        return add(hd, mul(d, 4.5 * s))
    cv.capsule(lerp2(el, hd, 0.35), hd, 2.1 * s, 2.4 * s, mats["stone"], z, "gaunt" + s_, bias)
    cv.circle(add(hd, mul(d, 1.0 * s)), 2.5 * s, mats["stone"], z + 0.5, "fist" + s_, bias)
    cv.pixel(lerp2(el, hd, 0.65), mats["rune"], z + 0.7, "rune" + s_, shade=4)
    return add(hd, mul(d, 3.2 * s))


# --- montagem ---------------------------------------------------------------------------
def draw_hero(cv, H, P, t, extras=True):
    """Desenha o herói na pose P (t = fase da animação, 0 a 1, para as tiras). Devolve as
    juntas e as pontas das armas (para o rastro)."""
    J = solve(H, P)
    tips = {}
    draw_arm(cv, H, J, "B", Z_ARM_B, -1)
    draw_leg(cv, H, J, "B", Z_LEG_B, -1)
    draw_torso(cv, H, J, P)
    draw_leg(cv, H, J, "F", Z_LEG_F, 0)
    draw_head(cv, H, J, P)
    draw_arm(cv, H, J, "F", Z_ARM_F, 0)
    for fn in H.extra:
        fn(cv, H, J, P, t)
    w = H.weapon
    mats = H.wm
    g = P["glow"]
    if w == "greatsword":
        tips["F"] = weapon_greatsword(cv, H, J, P, Z_WEAPON_F, mats, g)
    elif w == "daggers":
        tips["F"] = weapon_dagger(cv, H, J, P, J["handF"], J["w"], Z_WEAPON_F, mats, 8.5, "dagF")
        tips["B"] = weapon_dagger(cv, H, J, P, J["handB"], J["w2"], Z_WEAPON_B, mats, 8.5, "dagB")
    elif w == "katana":
        tips["F"] = weapon_katana(cv, H, J, P, Z_WEAPON_F, mats)
    elif w == "bow":
        tips["F"] = weapon_bow(cv, H, J, P, Z_WEAPON_F, mats)
    elif w == "staff":
        tips["F"] = weapon_staff(cv, H, J, P, Z_WEAPON_F, mats, g)
    elif w == "fists":
        tips["F"] = (gauntlet(cv, H, J, "F", Z_ARM_F + 1.5, mats), J["elbF"])
        tips["B"] = (gauntlet(cv, H, J, "B", Z_ARM_B + 1.5, mats, bias=-1), J["elbB"])
    elif w == "crystal":
        tips["F"] = (gauntlet(cv, H, J, "F", Z_ARM_F + 1.5, mats, big=True), J["elbF"])
        tips["B"] = (gauntlet(cv, H, J, "B", Z_ARM_B + 1.5, mats, big=True, bias=-1), J["elbB"])
    return J, tips


def tip_of(H, P):
    """Ponta da arma da mão da frente (sem desenhar), para o rastro do golpe."""
    from herois_core import Canvas
    cv = Canvas(8, 8, (4, 4))
    J = solve(H, P)
    s = H.size
    if H.weapon == "greatsword":
        return add(J["handF"], polar(J["w"], 27.0 * s)), add(J["handF"], polar(J["w"], 10.0 * s))
    if H.weapon == "katana":
        return add(J["handF"], polar(J["w"], 23.0 * s)), add(J["handF"], polar(J["w"], 8.0 * s))
    if H.weapon == "daggers":
        return add(J["handF"], polar(J["w"], 10.5 * s)), add(J["handF"], polar(J["w"], 4.0 * s))
    if H.weapon == "staff":
        return add(J["handF"], polar(J["w"], 18.0 * s)), add(J["handF"], polar(J["w"], 6.0 * s))
    # punhos e arco: a mão
    return J["handF"], J["elbF"]
