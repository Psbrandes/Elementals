"""Os 7 heróis: cores, medidas, roupa, cabelo e arma (arte original do projeto, CC0)."""
import math

from herois_core import Material, add, glow_ramp, lerp2, mul, polar, ramp, rotate
from herois_rig import (Hero, Z_ARM_F, Z_CHAIN, Z_CHEST, Z_HAIR, Z_HEAD, Z_LEG_F, Z_SKIRT, Z_TORSO,
                        Z_WEAPON_B, chain)


def M(name, base, emissive=False, outline=None):
    return Material(name, ramp(base, outline), emissive)


def G(name, core, mid, edge):
    return Material(name, glow_ramp(core, mid, edge), True)


def face_mats(hid, skin, eye="f4f0e8", brow="3a2420"):
    return {"skin": M(hid + "skin", skin), "hand": M(hid + "hand", skin),
            "eye": M(hid + "eye", eye), "eye_dark": M(hid + "eyed", "201828"),
            "brow": M(hid + "brow", brow)}


def head_fn(H, J):
    c = J["head"]
    ang = J["head_ang"]
    return lambda v: add(c, rotate(v, (0, 0), ang))


# =====================================================================================
# Brasa, Cavaleiro de Fogo: armadura vermelha com filetes dourados, espadão com fio em brasa
# =====================================================================================
def brasa_extra(cv, H, J, P, t):
    m = H.m
    s = H.size
    fx = head_fn(H, J)
    r = H.d["head_r"]
    # cabelo espetado ruivo, para trás
    cv.circle(fx((-1.7, -1.9)), r * 0.9, m["hair"], Z_HAIR, "hair")
    for i, (a, ln) in enumerate(((-150, 5.5), (-175, 6.0), (160, 5.0), (-120, 4.2))):
        base = fx((-1.5, -2.0))
        tip = add(base, polar(a + J["head_ang"] + 4 * math.sin(t * 6.283 + i), ln * s))
        side = polar(a + J["head_ang"] + 90, 1.8 * s)
        cv.poly([add(base, side), tip, add(base, mul(side, -1))], m["hair"], Z_HAIR + 0.1 + i * 0.01, "hair", 3)
    cv.poly([fx((-0.5, -r * 1.05)), fx((r * 0.9, -r * 0.7)), fx((r * 0.5, -r * 0.34)), fx((-1.0, -r * 0.4))],
            m["hair"], Z_HAIR + 0.2, "hair", 4)
    # peitoral e ombreiras
    up = polar(J["up_ang"] - 90.0, 1.0)
    fwd = polar(J["up_ang"], 1.0)
    cv.capsule(lerp2(J["belly"], J["chest"], 0.3), J["chest"], H.d["belly_r"] + 0.4, H.d["chest_r"] + 0.5,
               m["armor"], Z_CHEST, "plate")
    cv.capsule(add(J["chest"], mul(fwd, 3.5 * s)), add(lerp2(J["belly"], J["chest"], 0.3), mul(fwd, 3.8 * s)),
               0.9, 0.9, m["gold"], Z_CHEST + 0.5, "trim", flat=True, bias=1)
    cv.pixel(add(J["chest"], add(mul(fwd, 2.0 * s), mul(up, -1.5 * s))), m["core"], Z_CHEST + 0.8, "core", 4)
    # saiote de placas
    hip = J["hip"]
    for i, off in enumerate((-2.5, 0.0, 2.5)):
        a = add(hip, mul(fwd, off * s))
        b = add(a, (off * 0.4 * s + 0.5, 5.5 * s))
        cv.capsule(a, b, 2.0 * s, 1.6 * s, m["armor2"], Z_SKIRT + i * 0.01, "tasset" + str(i))
    # capa curta
    chain(cv, add(J["shB"], (0, -0.5)), 4, 3.4 * s, 100.0, P, t, m["cape"], Z_CHAIN, "cape", 2.6 * s, 2.0 * s,
          sway=8, phase=0.4)


def brasa():
    hid = "brasa"
    mats = face_mats(hid, "e2a27a", eye="ffd27a")
    mats.update({
        "hair": M(hid + "hair", "5c2420"), "top": M(hid + "top", "2e2a3e"), "pants": M(hid + "pants", "2e2a3e"),
        "boots": M(hid + "boots", "4a2a2a"), "sleeve": M(hid + "sleeve", "2e2a3e"),
        "glove": M(hid + "glove", "c8402a"), "armor": M(hid + "armor", "d0482c"),
        "armor2": M(hid + "armor2", "7a2620"), "gold": M(hid + "gold", "e8b24a"),
        "cape": M(hid + "cape", "8a1e22"), "belt": M(hid + "belt", "4a2a20"), "buckle": M(hid + "buckle", "e8b24a"),
        "pauldron": M(hid + "paul", "d0482c"), "kneepad": M(hid + "knee", "d0482c"),
        "core": G(hid + "core", "fff4c0", "ffb040", "c83010"),
    })
    mats["eye"] = G(hid + "eyeg", "fff0b0", "ffc040", "c86020")
    H = Hero("fire_knight", "fogo", (255, 140, 40), {"shoulder_r": 2.8, "chest_r": 5.7, "thigh_r": 3.0}, mats,
             "greatsword", [brasa_extra], size=1.0)
    H.wm = {"grip": M(hid + "grip", "4a2a20"), "gold": M(hid + "wgold", "e8b24a"),
            "blade": M(hid + "blade", "5e5c6e"), "blade_dark": M(hid + "bladed", "3a3848"),
            "edge": G(hid + "edge", "ffe090", "ff8a2a", "b83a14"),
            "edge_hot": G(hid + "edgeh", "ffffff", "ffe070", "ff6a1a")}
    H.stance = {"y": 1.5, "lean": 5, "fF": (5.5, 0), "fB": (-5.5, 0), "hF": (4.5, 7.0), "w": -62, "two": 1.0}
    return H


# =====================================================================================
# Vento, Assassino do Vento: capuz, máscara e cachecol comprido; duas adagas
# =====================================================================================
def vento_extra(cv, H, J, P, t):
    m = H.m
    s = H.size
    fx = head_fn(H, J)
    r = H.d["head_r"]
    # capuz
    cv.circle(fx((-0.9, -0.9)), r * 1.12, m["hood"], Z_HAIR, "hood")
    cv.poly([fx((-r * 0.6, -r * 1.0)), fx((-r * 1.9, -r * 0.4)), fx((-r * 0.9, r * 0.2))], m["hood"],
            Z_HAIR + 0.1, "hood", 3)
    # rosto aparece na frente do capuz
    cv.circle(fx((r * 0.45, 0.2)), r * 0.62, m["skin"], Z_HAIR + 0.3, "face")
    # máscara cobre a boca
    cv.poly([fx((r * 0.0, r * 0.15)), fx((r * 1.05, r * 0.1)), fx((r * 0.9, r * 0.8)), fx((-r * 0.2, r * 0.9))],
            m["scarf"], Z_HAIR + 0.4, "mask", 3)
    eye = fx((r * 0.55, -r * 0.1))
    cv.pixel(eye, m["eye"], Z_HAIR + 1, "face", 4)
    cv.pixel(add(eye, (-1, 0)), m["eye"], Z_HAIR + 1, "face", 3)
    cv.pixel(add(eye, (0, -1)), m["eye_dark"], Z_HAIR + 1, "face", 1)
    # cachecol comprido
    chain(cv, add(J["neck"], (-1.0 * s, 0.5)), 7, 3.2 * s, 135.0, P, t, m["scarf"], Z_CHAIN, "scarf",
          1.6 * s, 0.9 * s, sway=16, phase=0.0)
    cv.capsule(J["neck"], add(J["neck"], (-1.5, 0.5)), 2.2 * s, 2.2 * s, m["scarf"], Z_CHEST + 1, "scarfn")
    # faixas no tronco
    fwd = polar(J["up_ang"], 1.0)
    cv.capsule(add(J["belly"], mul(fwd, -3 * s)), add(J["chest"], mul(fwd, 3 * s)), 0.8, 0.8, m["wrap"],
               Z_CHEST, "wrap", flat=True)
    # tira da cintura
    chain(cv, add(J["hip"], (-2.0 * s, -1.0)), 3, 3.0 * s, 115.0, P, t + 0.3, m["scarf"], Z_CHAIN - 1, "sash",
          1.0 * s, 0.6 * s, sway=12)


def vento():
    hid = "vento"
    mats = face_mats(hid, "d9a882", eye="e8fff8")
    mats.update({
        "hood": M(hid + "hood", "2f5f62"), "top": M(hid + "top", "2a3e48"), "pants": M(hid + "pants", "2a3e48"),
        "boots": M(hid + "boots", "1e2a30"), "sleeve": M(hid + "sleeve", "2a3e48"),
        "glove": M(hid + "glove", "d8e4dc"), "scarf": M(hid + "scarf", "8fe0c4"),
        "wrap": M(hid + "wrap", "d8e4dc"), "belt": M(hid + "belt", "1e2a30"),
    })
    mats["eye"] = G(hid + "eyeg", "ffffff", "b8ffe8", "4ab894")
    H = Hero("wind_hashashin", "vento", (150, 255, 215),
             {"torso": 12.5, "chest_r": 4.8, "belly_r": 4.0, "hip_r": 3.8, "thigh_r": 2.5, "shin_r": 2.0,
              "boot_r": 2.1, "arm_r": 1.8, "fore_r": 1.6}, mats, "daggers", [vento_extra], size=0.98)
    H.custom_eyes = True
    H.wm = {"grip": M(hid + "grip", "1e2a30"), "gold": M(hid + "wgold", "8fe0c4"),
            "blade": M(hid + "blade", "c8d8e0"), "edge": G(hid + "edge", "ffffff", "b8ffe8", "4ab894")}
    H.stance = {"y": 3.0, "lean": 14, "fF": (6.5, 0), "fB": (-6.0, 0), "hF": (5.0, 3.0), "hB": (-2.0, 5.5),
                "w": 15, "w2": 160, "eB": 1.0}
    return H


# =====================================================================================
# Folha, Arqueira da Folha: capa verde com capuz baixado, trança loira, arco com folhas
# =====================================================================================
def folha_extra(cv, H, J, P, t):
    m = H.m
    s = H.size
    fx = head_fn(H, J)
    r = H.d["head_r"]
    cv.circle(fx((-1.6, -1.8)), r * 0.9, m["hair"], Z_HAIR, "hair")
    cv.poly([fx((-0.8, -r * 1.1)), fx((r * 1.0, -r * 0.55)), fx((r * 0.5, -r * 0.34)), fx((-0.5, -r * 0.6))],
            m["hair"], Z_HAIR + 0.2, "hair", 4)
    # orelha pontuda
    cv.poly([fx((-0.5, -0.3)), fx((-3.2, -2.8)), fx((-1.2, 0.8))], m["skin"], Z_HAIR + 0.3, "ear", 3)
    # trança
    pts = chain(cv, fx((-r * 0.8, 0.0)), 5, 2.4 * s, 100.0, P, t, m["hair"], Z_CHAIN + 2, "braid",
                1.5 * s, 1.0 * s, sway=8, phase=1.0)
    cv.circle(pts[-1], 1.2 * s, m["leaf"], Z_CHAIN + 3, "braidtie")
    # capuz baixado e capa
    cv.capsule(add(J["neck"], (-1.5 * s, 0.5)), add(J["neck"], (1.0 * s, 1.2)), 2.8 * s, 2.0 * s, m["cloak"],
               Z_CHEST + 1, "hoodcol")
    chain(cv, add(J["shB"], (-0.5, -0.6)), 5, 3.5 * s, 98.0, P, t + 0.2, m["cloak"], Z_CHAIN, "cloak",
          3.0 * s, 2.4 * s, sway=7)
    # gibão com cinto de couro
    fwd = polar(J["up_ang"], 1.0)
    cv.capsule(add(J["chest"], mul(fwd, 2.0)), add(J["hip"], mul(fwd, 3.4)), 0.7, 0.7, m["strap"], Z_CHEST,
               "strap", flat=True)
    # aljava nas costas
    up = polar(J["up_ang"] - 90.0, 1.0)
    qa = add(add(J["belly"], mul(fwd, -4.5 * s)), mul(up, -1))
    qb = add(add(J["chest"], mul(fwd, -6.5 * s)), mul(up, 3.5 * s))
    cv.capsule(qa, qb, 1.7 * s, 1.9 * s, m["strap"], Z_CHAIN + 1, "quiver")
    for k in (-1.0, 0.6):
        cv.pixel(add(qb, (k, -2.0)), m["leaf"], Z_CHAIN + 1.2, "fletch", 4)


def folha():
    hid = "folha"
    mats = face_mats(hid, "ecbb92", eye="2a6a2a", brow="b08a30")
    mats.update({
        "hair": M(hid + "hair", "f0cf6a"), "top": M(hid + "top", "5f8a3a"), "pants": M(hid + "pants", "4a3a2e"),
        "boots": M(hid + "boots", "7a5034"), "sleeve": M(hid + "sleeve", "5f8a3a"),
        "glove": M(hid + "glove", "7a5034"), "cloak": M(hid + "cloak", "2f6a3a"),
        "strap": M(hid + "strap", "7a5034"), "belt": M(hid + "belt", "7a5034"),
        "leaf": G(hid + "leaf", "f0ffb0", "9cf05a", "3a9a2a"),
    })
    H = Hero("leaf_ranger", "folha", (160, 255, 110),
             {"torso": 12.6, "chest_r": 4.9, "belly_r": 4.1, "hip_r": 4.2, "thigh_r": 2.6, "shin_r": 2.0,
              "arm_r": 1.8, "fore_r": 1.6}, mats, "bow", [folha_extra], size=1.0)
    H.wm = {"wood": M(hid + "wood", "9a6a34"), "grip": M(hid + "wgrip", "4a3a2e"),
            "string": M(hid + "string", "e8e0c0"), "leafglow": G(hid + "wleaf", "f0ffb0", "9cf05a", "3a9a2a")}
    H.stance = {"y": 1.0, "lean": 4, "fF": (5.0, 0), "fB": (-4.5, 0), "hF": (5.5, 6.0), "hB": (-1.0, 8.0),
                "w": -10}
    return H


# =====================================================================================
# Terra, Monge da Terra: careca com tatuagem, faixa na cintura, manoplas de pedra
# =====================================================================================
def terra_extra(cv, H, J, P, t):
    m = H.m
    s = H.size
    fx = head_fn(H, J)
    r = H.d["head_r"]
    # barba e marca na testa
    # faixa na testa, pontas soltas atrás
    cv.capsule(fx((-r * 0.95, -r * 0.35)), fx((r * 0.9, -r * 0.45)), 0.9, 0.9, m["sash"], Z_HAIR, "band",
               flat=True)
    chain(cv, fx((-r * 0.95, -r * 0.3)), 3, 2.4 * s, 150.0, P, t + 0.5, m["sash"], Z_CHAIN + 1, "bandend",
          0.9 * s, 0.6 * s, sway=14)
    cv.pixel(fx((r * 0.35, -r * 0.62)), m["mark"], Z_HAIR + 1, "mark", 4)
    cv.pixel(fx((r * 0.35 - 1, -r * 0.62)), m["mark"], Z_HAIR + 1, "mark", 3)
    # contas no pescoço
    fwd = polar(J["up_ang"], 1.0)
    for k in range(4):
        p = add(J["chest"], add(mul(fwd, (1.0 + k * 1.1) * s), (0, (0.4 + k * 0.8) * s)))
        cv.circle(p, 0.9 * s, m["bead"], Z_CHEST + 1 + k * 0.01, "bead")
    # faixa larga e pontas penduradas
    chain(cv, add(J["hip"], (-3.0 * s, -2.5 * s)), 3, 3.0 * s, 105.0, P, t, m["sash"], Z_CHAIN, "sashend",
          1.4 * s, 1.0 * s, sway=8)
    # gi aberto no peito: pele aparece
    cv.capsule(add(J["chest"], mul(fwd, 2.4 * s)), lerp2(J["belly"], J["chest"], 0.5), 1.6 * s, 0.8 * s,
               m["skin"], Z_CHEST, "chestskin")


def terra():
    hid = "terra"
    mats = face_mats(hid, "b97a52", eye="f8f0e0", brow="3a2418")
    mats.update({
        "top": M(hid + "top", "e09a3e"), "pants": M(hid + "pants", "3e3a4a"), "hips": M(hid + "hips", "3e3a4a"),
        "boots": M(hid + "boots", "2a2630"), "sleeve": M(hid + "sleeve", "b97a52"),
        "glove": M(hid + "glove", "e8dcc0"), "sash": M(hid + "sash", "b0302a"), "belt": M(hid + "belt", "8a2e1e"),
        "beard": M(hid + "beard", "3a2418"), "bead": M(hid + "bead", "6a4a2a"),
        "mark": G(hid + "mark", "fff0b0", "ffb85a", "c8742a"),
    })
    H = Hero("ground_monk", "terra", (255, 190, 110),
             {"torso": 12.5, "chest_r": 6.0, "belly_r": 5.4, "hip_r": 4.8, "thigh_r": 3.3, "shin_r": 2.5,
              "boot_r": 2.6, "arm_r": 2.4, "fore_r": 2.2, "thigh": 9.4, "shin": 9.0, "head_r": 4.9},
             mats, "fists", [terra_extra], size=1.0)
    H.wm = {"stone": M(hid + "stone", "8a8274"), "rune": G(hid + "rune", "fff0b0", "ffb85a", "c8742a")}
    H.stance = {"y": 2.5, "lean": 8, "fF": (6.5, 0), "fB": (-6.0, 0), "hF": (5.5, 3.0), "hB": (3.0, 5.0)}
    return H


# =====================================================================================
# Metal, Guardiã das Lâminas: armadura prateada, rabo de cavalo violeta, lâmina longa
# =====================================================================================
def metal_extra(cv, H, J, P, t):
    m = H.m
    s = H.size
    fx = head_fn(H, J)
    r = H.d["head_r"]
    cv.circle(fx((-1.6, -1.8)), r * 0.9, m["hair"], Z_HAIR, "hair")
    cv.poly([fx((-0.6, -r * 1.1)), fx((r * 1.05, -r * 0.6)), fx((r * 0.5, -r * 0.34)), fx((-0.6, -r * 0.5))],
            m["hair"], Z_HAIR + 0.2, "hair", 4)
    # diadema
    cv.capsule(fx((-r * 0.3, -r * 0.75)), fx((r * 0.85, -r * 0.4)), 0.6, 0.6, m["silver"], Z_HAIR + 0.4,
               "circlet", flat=True, bias=2)
    cv.pixel(fx((r * 0.8, -r * 0.45)), m["gem"], Z_HAIR + 0.5, "gem", 4)
    # rabo de cavalo longo
    chain(cv, fx((-r * 0.9, -r * 0.6)), 6, 3.0 * s, 115.0, P, t, m["hair"], Z_CHAIN + 2, "pony",
          1.8 * s, 0.8 * s, sway=12, phase=0.5)
    fwd = polar(J["up_ang"], 1.0)
    cv.capsule(lerp2(J["belly"], J["chest"], 0.45), J["chest"], H.d["belly_r"] + 0.3, H.d["chest_r"] + 0.4,
               m["silver"], Z_CHEST, "plate")
    cv.capsule(add(J["chest"], mul(fwd, 3.4 * s)), add(lerp2(J["belly"], J["chest"], 0.45), mul(fwd, 3.6 * s)),
               0.5, 0.5, m["gem"], Z_CHEST + 0.5, "trim", flat=True)
    # saia longa com fenda (painéis que seguem as coxas)
    hip = J["hip"]
    for i, (s_, off) in enumerate((("B", -1.5), ("F", 1.5))):
        knee = J["knee" + s_]
        a = add(hip, (off * s, -1.0))
        b = lerp2(knee, J["ank" + s_], 0.3)
        cv.capsule(a, b, 3.3 * s, 2.6 * s, m["skirt"], (Z_SKIRT if s_ == "F" else Z_TORSO - 1) + i * 0.01,
                   "skirt" + s_, bias=0 if s_ == "F" else -1)


def metal():
    hid = "metal"
    mats = face_mats(hid, "eab894", eye="d8e8ff", brow="3a2a4a")
    mats.update({
        "hair": M(hid + "hair", "5a3f86"), "top": M(hid + "top", "343a5a"), "pants": M(hid + "pants", "2a2e44"),
        "boots": M(hid + "boots", "a8b0c4"), "sleeve": M(hid + "sleeve", "343a5a"),
        "glove": M(hid + "glove", "a8b0c4"), "silver": M(hid + "silver", "c4ccd8"),
        "skirt": M(hid + "skirt", "343a5a"), "pauldron": M(hid + "paul", "c4ccd8"),
        "belt": M(hid + "belt", "c4ccd8"), "gem": G(hid + "gem", "ffffff", "a8d8ff", "4a7ac8"),
    })
    H = Hero("metal_bladekeeper", "metal", (175, 215, 255),
             {"torso": 12.8, "chest_r": 4.9, "belly_r": 4.0, "hip_r": 4.2, "thigh_r": 2.6, "shin_r": 2.0,
              "arm_r": 1.8, "fore_r": 1.7, "shoulder_r": 2.5, "thigh": 10.4, "shin": 10.0}, mats, "katana",
             [metal_extra], size=1.0)
    H.wm = {"grip": M(hid + "grip", "2a2e44"), "gold": M(hid + "wgold", "c4ccd8"),
            "blade": M(hid + "blade", "dfe6f0"), "edge": G(hid + "edge", "ffffff", "c8e8ff", "6a9ad8")}
    H.stance = {"y": 1.5, "lean": 6, "fF": (6.0, 0), "fB": (-5.0, 0), "hF": (5.0, 6.5), "w": -25, "two": 1.0}
    return H


# =====================================================================================
# Cristal, Esmagador de Cristal: gigante de barba, cristais nos ombros, punhos de cristal
# =====================================================================================
def cristal_extra(cv, H, J, P, t):
    m = H.m
    s = H.size
    fx = head_fn(H, J)
    r = H.d["head_r"]
    cv.circle(fx((-1.9, -2.2)), r * 0.78, m["hair"], Z_HAIR, "hair")
    cv.poly([fx((r * 0.0, r * 0.2)), fx((r * 1.05, r * 0.25)), fx((r * 0.8, r * 1.5)), fx((-r * 0.5, r * 1.1))],
            m["beard"], Z_HAIR + 0.2, "beard", 3)
    # coroa de cristais nos ombros
    up = polar(J["up_ang"] - 90.0, 1.0)
    fwd = polar(J["up_ang"], 1.0)
    for i, (off, ln, a) in enumerate(((-4.0, 7.5, -135), (-1.5, 9.5, -108), (1.2, 6.5, -82))):
        base = add(add(J["chest"], mul(fwd, off * s)), mul(up, -1.5 * s))
        tip = add(base, polar(a + J["up_ang"], ln * s))
        side = polar(a + J["up_ang"] + 90, 2.6 * s)
        cv.poly([add(base, side), tip, add(base, mul(side, -1))], m["crystal"], Z_CHAIN + 1 + i * 0.01,
                "scrys", 4)
    # cinturão largo
    cv.capsule(add(J["hip"], mul(up, 2.0)), add(J["hip"], mul(up, 4.0)), H.d["hip_r"] + 0.8,
               H.d["belly_r"] + 0.6, m["belt"], Z_CHEST, "bigbelt")
    cv.circle(add(add(J["hip"], mul(up, 3.0)), mul(fwd, H.d["belly_r"])), 1.6 * s, m["crystal"], Z_CHEST + 1,
              "beltgem")


def cristal():
    hid = "cristal"
    mats = face_mats(hid, "c48c72", eye="f8e8ff", brow="4a2a2a")
    mats.update({
        "hair": M(hid + "hair", "6a3a2e"), "beard": M(hid + "beard", "7a4232"),
        "top": M(hid + "top", "6e4f96"), "pants": M(hid + "pants", "3a3048"), "boots": M(hid + "boots", "2a2434"),
        "sleeve": M(hid + "sleeve", "5a447e"), "glove": M(hid + "glove", "3a3048"),
        "belt": M(hid + "belt", "5a4a3a"), "kneepad": M(hid + "knee", "6a5a7a"),
        "crystal": G(hid + "crys", "ffffff", "e0a8ff", "8a4ac8"),
    })
    H = Hero("crystal_mauler", "cristal", (225, 160, 255),
             {"torso": 13.5, "chest_r": 7.0, "belly_r": 6.2, "hip_r": 5.0, "thigh_r": 3.5, "shin_r": 2.8,
              "boot_r": 3.0, "arm_r": 2.8, "fore_r": 2.6, "upper": 7.6, "fore": 7.0, "head_r": 4.8,
              "thigh": 9.6, "shin": 9.2}, mats, "crystal", [cristal_extra], size=1.08)
    H.wm = {"crystal": G(hid + "wcrys", "ffffff", "e0a8ff", "8a4ac8"),
            "crystal_dark": M(hid + "wcd", "6a3a9a")}
    H.stance = {"y": 2.5, "lean": 12, "fF": (6.5, 0), "fB": (-6.5, 0), "hF": (5.0, 7.0), "hB": (2.0, 8.0)}
    return H


# =====================================================================================
# Água, Sacerdotisa da Água: túnica azul e branca, cabelo prateado longo, cajado com esfera
# =====================================================================================
def agua_extra(cv, H, J, P, t):
    m = H.m
    s = H.size
    fx = head_fn(H, J)
    r = H.d["head_r"]
    cv.circle(fx((-1.6, -1.8)), r * 0.9, m["hair"], Z_HAIR, "hair")
    cv.poly([fx((-0.4, -r * 1.12)), fx((r * 1.05, -r * 0.55)), fx((r * 0.5, -r * 0.34)), fx((-0.4, -r * 0.5))],
            m["hair"], Z_HAIR + 0.2, "hair", 4)
    # cabelo longo solto, duas mechas
    chain(cv, fx((-r * 0.7, -r * 0.2)), 6, 3.0 * s, 100.0, P, t, m["hair"], Z_CHAIN + 2, "hairl", 2.6 * s,
          1.2 * s, sway=8, phase=0.0)
    chain(cv, fx((-r * 0.2, r * 0.3)), 4, 2.8 * s, 95.0, P, t + 0.15, m["hair"], Z_CHAIN + 3, "hairl2",
          1.6 * s, 0.9 * s, sway=7, phase=0.7)
    # tiara com gota
    cv.pixel(fx((r * 0.7, -r * 0.75)), m["drop"], Z_HAIR + 0.5, "drop", 4)
    # túnica longa (painéis que seguem as pernas)
    hip = J["hip"]
    for i, s_ in enumerate("BF"):
        a = add(hip, (0, -1.5))
        b = add(lerp2(J["knee" + s_], J["ank" + s_], 0.75), (0, 0))
        cv.capsule(a, b, 4.2 * s, 3.4 * s, m["robe"], (Z_SKIRT if s_ == "F" else Z_TORSO - 1) + i * 0.01,
                   "robe" + s_, bias=0 if s_ == "F" else -1)
        cv.capsule(lerp2(a, b, 0.92), b, 3.4 * s, 3.4 * s, m["trim"], (Z_SKIRT if s_ == "F" else Z_TORSO - 1) + 0.5,
                   "robetrim" + s_, bias=0 if s_ == "F" else -1)
    fwd = polar(J["up_ang"], 1.0)
    cv.capsule(add(J["chest"], mul(fwd, 3.0 * s)), add(J["hip"], mul(fwd, 3.8 * s)), 0.8, 0.8, m["trim"],
               Z_CHEST, "front", flat=True, bias=1)
    # véu/capinha
    chain(cv, add(J["shB"], (0, -0.6)), 4, 3.2 * s, 100.0, P, t + 0.4, m["veil"], Z_CHAIN, "veil",
          2.6 * s, 2.0 * s, sway=8)


def agua():
    hid = "agua"
    mats = face_mats(hid, "f2c8a8", eye="3a7ad8", brow="8898b8")
    mats.update({
        "hair": M(hid + "hair", "dfe8f8"), "top": M(hid + "top", "2a5aa8"), "pants": M(hid + "pants", "24407a"),
        "boots": M(hid + "boots", "e8eef8"), "sleeve": M(hid + "sleeve", "2a5aa8"),
        "glove": M(hid + "glove", "e8eef8"), "robe": M(hid + "robe", "2a5aa8"), "trim": M(hid + "trim", "e8eef8"),
        "veil": M(hid + "veil", "5a9ad8"), "belt": M(hid + "belt", "e8c86a"),
        "drop": G(hid + "drop", "ffffff", "8ad8ff", "2a7ad8"),
    })
    H = Hero("water_priestess", "agua", (120, 200, 255),
             {"torso": 12.4, "chest_r": 4.7, "belly_r": 3.9, "hip_r": 4.2, "thigh_r": 2.5, "shin_r": 1.9,
              "arm_r": 1.8, "fore_r": 1.6}, mats, "staff", [agua_extra], size=0.98)
    H.wm = {"wood": M(hid + "wood", "d8c8a0"), "gold": M(hid + "wgold", "e8c86a"),
            "orb": G(hid + "orb", "ffffff", "8ad8ff", "2a7ad8")}
    H.stance = {"y": 1.0, "lean": 3, "fF": (4.0, 0), "fB": (-3.5, 0), "hF": (5.0, 5.0), "hB": (-1.5, 8.5),
                "w": -84}
    return H


HEROES = [brasa, vento, folha, terra, metal, cristal, agua]
