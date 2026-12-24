"""Gera a arte dos 7 heróis jogáveis: arte original do projeto (CC0), feita só por código.

Uso: python tools/gerar_herois.py [id ...]   (sem id, gera todos)

Desenha cada quadro com o esqueleto de herois_rig, as roupas de herois_elenco, as
poses de herois_anim/herois_golpes e os efeitos de herois_fx, e grava as folhas em
assets/characters/<id>/<anim>.png no mesmo formato de tools/pack_sprites.py.

Os números de jogo ficam como estavam: cada animação mantém a quantidade de quadros,
o quadro do golpe ("hit") e o alcance ("reach") do characters.json, então os
tempos de golpe, especial e queda não mudam. Só o tamanho do quadro, a âncora dos pés,
a altura e as colunas são recalculados.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import herois_fx as fx  # noqa: E402
from herois_anim import Clip, generic_clips, idle_pose, pose_at, run_pose  # noqa: E402
from herois_core import Canvas, add, polar  # noqa: E402
from herois_elenco import HEROES  # noqa: E402
from herois_golpes import CLIPS  # noqa: E402
from herois_rig import draw_hero, solve, tip_of  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "characters")
MAX_SHEET_WIDTH = 2048
CANVAS = (320, 180)
ORIGIN = (120, 158)
## Quadro "caído" da animação de morte (o mesmo `down` de scripts/characters.gd).
DOWN = {"fire_knight": 9, "wind_hashashin": 7, "leaf_ranger": 13, "ground_monk": 7, "metal_bladekeeper": 6,
        "crystal_mauler": 10, "water_priestess": 5}


def source_points(H, P, src):
    """(ponta, base) da parte que faz o rastro."""
    J = solve(H, P)
    if src == "F":
        return tip_of(H, P)
    if src == "B":
        if H.weapon == "daggers":
            return add(J["handB"], polar(J["w2"], 10.5 * H.size)), add(J["handB"], polar(J["w2"], 4.0 * H.size))
        return J["handB"], J["elbB"]
    if src == "footF":
        return J["toeF"], J["kneeF"]
    return tip_of(H, P)


def render_frame(H, name, clip, f, n):
    cv = Canvas(CANVAS[0], CANVAS[1], ORIGIN)
    if name == "idle":
        P = idle_pose(H, f, n)
    elif name == "run":
        P = run_pose(H, f, n)
    else:
        P = pose_at(H, clip, f)
    t = f / n
    J, tips = draw_hero(cv, H, P, t)
    if clip is not None and clip.fx:
        clip.fx(cv, H, f, P, J)
    if clip is not None and f in clip.smear and f > 0:
        src = getattr(clip, "smear_src", "F")
        pts = []
        for k in range(6):
            tt = f - 1 + k / 5
            pts.append(source_points(H, pose_at(H, clip, tt), src))
        fx.smear(cv, H, pts[:-1], pts[-1:], H.element)
    return cv.render(rim=H.rim)


def union_bbox(frames):
    box = None
    for im in frames:
        b = im.getchannel("A").getbbox()
        if b:
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    return box


def build(H, meta):
    A = meta["anims"]
    clips = generic_clips(H, meta, DOWN[H.id])
    clips.update(CLIPS[H.id](H, A))
    frames = {}
    for name, info in A.items():
        n = info["frames"]
        clip = clips.get(name)
        frames[name] = [render_frame(H, name, clip, f, n) for f in range(n)]
    return frames


def pack(cid, frames, old):
    box = union_bbox([im for fs in frames.values() for im in fs])
    box = (box[0], box[1], box[2], max(box[3], ORIGIN[1] + 1))
    size = (box[2] - box[0], box[3] - box[1])
    os.makedirs(os.path.join(OUT, cid), exist_ok=True)
    idle_box = union_bbox(frames["idle"])
    info = {"frame_size": list(size), "anchor": [ORIGIN[0] - box[0], ORIGIN[1] - box[1]],
            "height": idle_box[3] - idle_box[1], "anims": old["anims"]}
    columns = max(1, MAX_SHEET_WIDTH // size[0])
    info["columns"] = columns
    for name, fs in frames.items():
        assert len(fs) == old["anims"][name]["frames"], (cid, name)
        cols = min(columns, len(fs))
        rows = (len(fs) + columns - 1) // columns
        sheet = Image.new("RGBA", (size[0] * cols, size[1] * rows))
        for i, im in enumerate(fs):
            sheet.alpha_composite(im.crop(box), ((i % columns) * size[0], (i // columns) * size[1]))
        sheet.save(os.path.join(OUT, cid, name + ".png"))
    return info


def main(ids):
    path = os.path.join(OUT, "characters.json")
    meta = json.load(open(path))
    for make in HEROES:
        H = make()
        if ids and H.id not in ids:
            continue
        frames = build(H, meta[H.id])
        meta[H.id] = pack(H.id, frames, meta[H.id])
        print(H.id, meta[H.id]["frame_size"], meta[H.id]["anchor"], "altura", meta[H.id]["height"])
    with open(path, "w") as f:
        json.dump(meta, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main(sys.argv[1:])
