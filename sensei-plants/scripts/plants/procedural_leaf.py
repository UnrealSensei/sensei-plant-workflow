"""Procedural leaf and petal textures, for when no image model is available (the agent on its own).

Plain Python 3 with numpy and Pillow:

    python sensei-plants/scripts/plants/procedural_leaf.py <out-folder> --shape ovate --palette temperate --variants 4
    python sensei-plants/scripts/plants/procedural_leaf.py <out-folder> --shape obovate --palette petal_pink --veins 0.3
    python sensei-plants/scripts/plants/procedural_leaf.py --list            # shapes and palettes

One leaf fills the frame, stem end at the bottom, tip at the top (the same layout as an image-model leaf, so every
later step is the same). For each variant it writes, in <out-folder>:

    <name>_albedo.png        colour, bled past the outline (no background at the edges), no baked shading
    <name>_alpha.png         the outline, linear, anti-aliased (keep it separate so serrations survive)
    <name>_normal.png        OpenGL / Blender convention (green up); flip green on import into Unreal
    <name>_roughness.png
    <name>_translucency.png  the colour of light coming through the leaf (subsurface / two-sided foliage)
    <name>_height.png        for checks, or for a displacement test
    <name>.json              the leaf's profile: stem end and tip in pixels, length, widest half-width, settings

--atlas also packs all variants into one <name>_atlas_*.png set with each cell's profile in <name>_atlas.json.

What makes it read as real (pipeline/procedural.md has the reasons): a hierarchy of veins (midrib, arching
secondaries, a fine tertiary net), veins lighter than the blade on the top side and sunk into it, soft colour
drift across the blade, a little wear at the margin, the outline's own teeth, every variant different, and no
light or shadow painted into the albedo. Judge the result lit in the engine, never by the flat albedo.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

import imgtools as it

# Leaf outlines: half-width along the leaf, v = 0 at the stem end, 1 at the tip (normalised to a peak of 1).
def _sin(x):
    return np.clip(np.sin(np.pi * np.clip(x, 0, 1)), 0, None)


SHAPES = {
    "ovate": lambda v: _sin(v) ** 0.75 * (1 - 0.35 * v),
    "elliptic": lambda v: _sin(v) ** 0.9,
    "lanceolate": lambda v: np.sqrt(np.clip(v, 0, 1)) * np.clip(1 - v, 0, 1) ** 1.25,
    "cordate": lambda v: _sin((v + 0.1) / 1.1) ** 0.65 * (1 - 0.3 * v),
    "obovate": lambda v: _sin(np.clip(v, 0, 1) ** 1.6) ** 0.7,
    "linear": lambda v: np.clip(1 - v, 0, 1) ** 0.55 * np.clip(v * 25, 0, 1),
}
DEFAULT_ASPECT = {"ovate": 0.62, "elliptic": 0.5, "lanceolate": 0.3, "cordate": 0.8, "obovate": 0.62, "linear": 0.06}

# sRGB colours of real leaves and petals, top side, under neutral daylight. base = blade, vein = vein tint,
# edge = margin wear, rough = roughness, trans = light through the leaf.
PALETTES = {
    "temperate": dict(base="#4b6a2a", vein="#7d9a45", edge="#8a7a3a", rough=0.55, trans="#8fbf3a"),
    "young": dict(base="#6e8f2c", vein="#a3bd5a", edge="#9a9040", rough=0.5, trans="#b4d84a"),
    "glossy": dict(base="#2e4a1c", vein="#5f7d3a", edge="#5a5a2a", rough=0.33, trans="#6f9f2c"),
    "blue_green": dict(base="#4a6650", vein="#7a9080", edge="#7a7a5a", rough=0.6, trans="#86a86a"),
    "autumn": dict(base="#b0702a", vein="#d0a050", edge="#6a3a1a", rough=0.6, trans="#e0a030"),
    "dry": dict(base="#8a7a55", vein="#a89a70", edge="#5a4a30", rough=0.75, trans="#b0a070"),
    "petal_white": dict(base="#e9e6db", vein="#f4f2ea", edge="#d8d0b0", rough=0.5, trans="#fff8e0"),
    "petal_pink": dict(base="#d9879b", vein="#e8a8b8", edge="#b86078", rough=0.5, trans="#ffb0c0"),
    "petal_blue": dict(base="#5a6fc0", vein="#7a8ed0", edge="#40509a", rough=0.5, trans="#90a0ff"),
    "petal_red": dict(base="#b8202a", vein="#d04040", edge="#801820", rough=0.5, trans="#ff5040"),
    "petal_yellow": dict(base="#e6b820", vein="#f0d050", edge="#c09010", rough=0.5, trans="#ffe060"),
}


def segment_distance(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))


def polyline_field(points, shape, width):
    """Soft line mask (1 on the line, 0 beyond `width` px) for a polyline; width may vary per point."""
    h, w = shape
    field = np.zeros(shape, np.float32)
    for (ax, ay, aw), (bx, by, bw) in zip(points[:-1], points[1:]):
        r = max(aw, bw) * 2 + 2
        x0, x1 = int(max(0, min(ax, bx) - r)), int(min(w, max(ax, bx) + r + 1))
        y0, y1 = int(max(0, min(ay, by) - r)), int(min(h, max(ay, by) + r + 1))
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = segment_distance(xx, yy, ax, ay, bx, by)
        ww = (aw + bw) / 2
        val = np.clip(1 - d / max(ww, 0.5), 0, 1) ** 1.5
        field[y0:y1, x0:x1] = np.maximum(field[y0:y1, x0:x1], val)
    return field


def voronoi_edges(mask, n_cells, rng, res=384):
    """A fine net (tertiary veins): bright where two Voronoi cells meet, computed small and scaled up."""
    h, w = mask.shape
    small = it.resize(mask, (res, res), Image.BILINEAR) > 0.2
    ys, xs = np.nonzero(small)
    if len(xs) < n_cells:
        return np.zeros(mask.shape, np.float32)
    pick = rng.choice(len(xs), n_cells, replace=False)
    pts = np.stack([xs[pick] + rng.random(n_cells), ys[pick] + rng.random(n_cells)], 1).astype(np.float32)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32)
    f1 = np.full((res, res), 1e9, np.float32)
    f2 = np.full((res, res), 1e9, np.float32)
    for px, py in pts:
        d = np.hypot(xx - px, yy - py)
        f2 = np.where(d < f1, f1, np.minimum(f2, d))
        f1 = np.minimum(f1, d)
    edge = np.clip(1 - (f2 - f1) / 1.6, 0, 1)
    return it.resize(edge, (w, h), Image.BILINEAR)


def make_leaf(size=1024, shape="ovate", palette="temperate", aspect=None, seed=1, teeth=0, tooth_depth=0.03,
              bend=0.06, veins=1.0, secondaries=8, vein_angle=50, petiole=0.12, edge_wear=0.35, blemish=0.15,
              ss=2):
    """Build one leaf. Returns a dict of float arrays and the profile."""
    rng = np.random.default_rng(seed)
    pal = PALETTES[palette]
    aspect = DEFAULT_ASPECT[shape] if aspect is None else aspect
    S = size * ss
    margin = 0.03 * S
    is_blade = shape == "linear"
    pet = 0.0 if is_blade else petiole
    L = (S - 2 * margin) / (1 + pet)  # blade length in px
    # A wide leaf must also fit across: shrink it until it does.
    L = min(L, (S - 2 * margin) / max(aspect, 1e-3))
    base_y = S - margin - pet * L
    tip_y = base_y - L
    hw_max = aspect * L / 2
    cx = S / 2

    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    v = (base_y - yy) / L
    curve = bend * L * np.sin(np.pi * np.clip(v, 0, 1)) * 0.5
    u = xx - cx - curve  # across the leaf, measured from the (curved) midrib
    side = np.sign(u)

    vg = np.linspace(0, 1, 2001)
    fn = SHAPES[shape]
    peak = fn(vg).max()
    f = lambda vv: fn(vv) / peak
    hw = hw_max * f(np.clip(v, 0, 1))

    # serration: teeth pointing toward the tip, fading out at the stem end and the tip
    if teeth > 0:
        phase = np.where(side > 0, 0.0, 0.37)
        saw = np.mod(v * teeth + phase, 1.0)
        fade = np.clip(v * 6, 0, 1) * np.clip((1 - v) * 8, 0, 1)
        hw = hw * (1 - tooth_depth * (1 - saw) * fade)
    # a little unevenness, so no two sides are mirror images
    wobble = it.value_noise((S, S), S / 6, rng, octaves=2)
    hw = hw * (0.97 + 0.06 * wobble)
    blade = ((v >= 0) & (v <= 1) & (np.abs(u) <= hw)).astype(np.float32)
    if shape == "cordate":  # the two lobes reach past the stem end, with a notch between them
        lobe_v = 0.1
        vv = np.clip(v, -lobe_v, 0)
        lobe_hw = hw_max * f(np.zeros_like(v)) * np.sqrt(np.clip(1 - (vv / lobe_v) ** 2, 0, 1))
        notch = hw_max * 0.35 * (-vv / lobe_v)
        lobes = (v < 0) & (v >= -lobe_v) & (np.abs(u) <= lobe_hw) & (np.abs(u) >= notch)
        blade = np.maximum(blade, lobes.astype(np.float32))

    # petiole: a short stalk from the stem end down
    stalk_w = max(1.5 * ss, hw_max * 0.035)
    petiole_mask = np.zeros_like(blade)
    if pet > 0:
        stalk_pts = [(cx + 0.02 * L * np.sin(k), base_y + pet * L * k, stalk_w * (1.2 - 0.4 * k)) for k in np.linspace(0, 1, 8)]
        petiole_mask = (polyline_field(stalk_pts, (S, S), stalk_w * 1.2) > 0.25).astype(np.float32)
    alpha_hi = np.maximum(blade, petiole_mask)

    # veins: the midrib, arching secondaries, a fine net
    mid_pts = []
    for k in np.linspace(0, 0.97, 40):
        y = base_y - k * L
        c = bend * L * np.sin(np.pi * k) * 0.5
        mid_pts.append((cx + c, y, max(ss * 1.2, hw_max * 0.03 * (1 - 0.8 * k))))
    midrib = polyline_field(mid_pts, (S, S), hw_max * 0.03)
    sec = np.zeros_like(midrib)
    n_sec = 0 if is_blade else secondaries
    for i in range(n_sec):
        for s_ in (-1, 1):
            v0 = 0.06 + 0.86 * (i + 0.5 * (s_ > 0) + rng.uniform(-0.15, 0.15)) / n_sec
            if v0 >= 0.95:
                continue
            ang = np.radians(vein_angle + rng.uniform(-6, 6))
            x = cx + bend * L * np.sin(np.pi * v0) * 0.5
            y = base_y - v0 * L
            dxv, dyv = s_ * np.sin(ang), -np.cos(ang)
            pts = []
            wid = max(ss * 0.9, hw_max * 0.012)
            for step in range(60):
                vv = (base_y - y) / L
                if vv > 1 or vv < 0:
                    break
                c = bend * L * np.sin(np.pi * vv) * 0.5
                lim = hw_max * f(np.clip(vv, 0, 1))
                frac = abs(x - cx - c) / max(lim, 1e-3)
                pts.append((x, y, wid * (1 - 0.6 * min(frac, 1))))
                if frac > 0.9:
                    break
                # arch toward the tip as the vein nears the margin
                turn = 0.012 + 0.22 * frac ** 3
                dxv, dyv = dxv * (1 - turn), dyv - turn
                n = np.hypot(dxv, dyv)
                dxv, dyv = dxv / n, dyv / n
                stepl = L * 0.018
                x, y = x + dxv * stepl, y + dyv * stepl
            if len(pts) > 2:
                sec = np.maximum(sec, polyline_field(pts, (S, S), wid))
    net = voronoi_edges(blade, 220 if not is_blade else 0, rng) * blade if not is_blade else np.zeros_like(blade)
    if is_blade:  # grass: parallel veins along the blade
        par = 0.5 + 0.5 * np.cos(u / max(hw_max, 1) * np.pi * 9)
        sec = (par ** 8) * blade * 0.6
    veins_all = np.clip(veins * (midrib + 0.65 * sec + 0.18 * net), 0, 1) * blade

    # distance to the margin (px) for edge wear
    inside_frac = np.clip(1 - np.abs(u) / np.maximum(hw, 1e-3), 0, 1)
    edge_band = np.clip(1 - inside_frac / 0.12, 0, 1) * blade

    # colour, in linear light
    base = it.srgb_to_linear(it.hex_rgb(pal["base"]))
    vein_c = it.srgb_to_linear(it.hex_rgb(pal["vein"]))
    edge_c = it.srgb_to_linear(it.hex_rgb(pal["edge"]))
    n1 = it.value_noise((S, S), S / 3, rng)
    n2 = it.value_noise((S, S), S / 14, rng)
    petal = palette.startswith("petal")
    if petal:  # petals: an even colour with a faint drift
        tone = 1 + 0.07 * (n1 - 0.5) + 0.04 * (n2 - 0.5)
    else:
        tone = (0.86 + 0.28 * n1) * (0.75 + 0.25 * n2) / 0.875
    warm = (n1 - 0.5) * (0.04 if petal else 0.12)  # drift toward yellow in places, toward blue-green in others
    col = base[None, None, :] * tone[..., None]
    col[..., 0] *= 1 + warm
    col[..., 2] *= 1 - warm
    col = col * (1 - 0.6 * veins_all[..., None]) + vein_c * 0.6 * veins_all[..., None]
    wear = edge_band * edge_wear * (0.4 + 0.6 * it.value_noise((S, S), S / 10, rng))
    col = col * (1 - wear[..., None]) + edge_c * wear[..., None]
    if blemish > 0 and not is_blade and not petal:
        spots = it.value_noise((S, S), S / 30, rng, octaves=2)
        spot = np.clip((spots - (1 - 0.08 * blemish)) / (0.08 * blemish + 1e-6), 0, 1) * blade
        col = col * (1 - 0.5 * spot[..., None]) + edge_c * 0.5 * spot[..., None]
    # the stalk: a little lighter and yellower than the blade
    col = np.where(petiole_mask[..., None] > 0, vein_c[None, None, :] * 0.85, col)

    # height: veins sunk into the top side, the blade puckered between them
    height = 0.5 + 0.18 * (it.value_noise((S, S), S / 8, rng) - 0.5) - 0.32 * veins_all - 0.1 * midrib * blade
    height = np.where(alpha_hi > 0, height, 0.5)
    rough = np.clip(pal["rough"] + 0.08 * (n2 - 0.5) + 0.06 * veins_all, 0.05, 1)
    trans_c = it.srgb_to_linear(it.hex_rgb(pal["trans"]))
    trans = trans_c[None, None, :] * (0.75 + 0.5 * n1[..., None]) * (1 - 0.55 * veins_all[..., None])

    # down to the output size (supersampled, so the outline is anti-aliased)
    out = (size, size)
    alpha = it.resize(alpha_hi, out, Image.BOX)
    albedo = it.linear_to_srgb(it.resize(col, out, Image.BOX))
    albedo = it.bleed(albedo, alpha)
    h_small = it.resize(height, out, Image.BOX)
    normal = it.normal_from_height(it.blur(h_small, 0.6), strength=6.0)
    normal = np.where(alpha[..., None] > 0.01, normal, np.array([0.5, 0.5, 1.0], np.float32))
    rough_s = it.bleed(np.repeat(it.resize(rough, out, Image.BOX)[..., None], 3, -1), alpha)[..., 0]
    trans_s = it.bleed(it.linear_to_srgb(it.resize(trans, out, Image.BOX)), alpha)

    k = size / S
    profile = {
        "image_px": [size, size],
        "stem_end_px": [round(cx * k, 1), round((S - margin if pet else base_y) * k, 1)],
        "blade_base_px": [round(cx * k, 1), round(base_y * k, 1)],
        "tip_px": [round((cx) * k, 1), round(tip_y * k, 1)],
        "blade_length_px": round(L * k, 1),
        "max_half_width_px": round(hw_max * k, 1),
        "uv_note": "v = 1 - y / height; stem end at the bottom (low V), tip at the top",
        "settings": dict(shape=shape, palette=palette, aspect=aspect, seed=seed, teeth=teeth,
                         tooth_depth=tooth_depth, bend=bend, veins=veins, secondaries=secondaries,
                         vein_angle=vein_angle, petiole=pet, edge_wear=edge_wear, blemish=blemish),
    }
    return dict(albedo=albedo, alpha=alpha, normal=normal, roughness=rough_s, translucency=trans_s,
                height=np.clip(h_small, 0, 1)), profile


def write(folder, name, maps, profile):
    folder = Path(folder)
    for key, arr in maps.items():
        it.save(folder / f"{name}_{key}.png", arr)
    (folder / f"{name}.json").write_text(json.dumps(profile, indent=1), encoding="utf-8")


def atlas(folder, name, items, size):
    """Pack variants into a square grid. Overlap-free cells; each cell's profile in UV space."""
    n = len(items)
    cols = int(np.ceil(np.sqrt(n)))
    rows = int(np.ceil(n / cols))
    cell = size
    W, H = cols * cell, rows * cell
    keys = items[0][0].keys()
    sheets = {k: np.zeros((H, W, 3) if items[0][0][k].ndim == 3 else (H, W), np.float32) for k in keys}
    sheets["normal"][...] = (0.5, 0.5, 1.0)
    cells = []
    for i, (maps, prof) in enumerate(items):
        r, c = divmod(i, cols)
        y0, x0 = r * cell, c * cell
        for k in keys:
            sheets[k][y0:y0 + cell, x0:x0 + cell] = maps[k]
        to_uv = lambda p: [round((x0 + p[0]) / W, 5), round(1 - (y0 + p[1]) / H, 5)]
        cells.append({"cell": [c, r], "uv_min": [x0 / W, 1 - (y0 + cell) / H], "uv_max": [(x0 + cell) / W, 1 - y0 / H],
                      "stem_end_uv": to_uv(prof["stem_end_px"]), "tip_uv": to_uv(prof["tip_px"]),
                      "settings": prof["settings"]})
    for k, arr in sheets.items():
        it.save(Path(folder) / f"{name}_atlas_{k}.png", arr)
    (Path(folder) / f"{name}_atlas.json").write_text(json.dumps({"grid": [cols, rows], "cells": cells}, indent=1),
                                                     encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", nargs="?", help="output folder")
    ap.add_argument("--name", default="leaf")
    ap.add_argument("--list", action="store_true", help="list shapes and palettes")
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--shape", default="ovate", choices=sorted(SHAPES))
    ap.add_argument("--palette", default="temperate", choices=sorted(PALETTES))
    ap.add_argument("--aspect", type=float, help="widest width / length (default per shape)")
    ap.add_argument("--teeth", type=int, default=0, help="serration teeth per side (0 = smooth margin)")
    ap.add_argument("--tooth-depth", type=float, default=0.03)
    ap.add_argument("--bend", type=float, default=0.06, help="sideways curve of the midrib, fraction of length")
    ap.add_argument("--veins", type=float, default=1.0, help="vein strength (petals about 0.3)")
    ap.add_argument("--secondaries", type=int, default=8, help="secondary veins per side")
    ap.add_argument("--vein-angle", type=float, default=50, help="degrees from the midrib")
    ap.add_argument("--petiole", type=float, default=0.12, help="stalk length, fraction of blade length")
    ap.add_argument("--edge-wear", type=float, default=0.35)
    ap.add_argument("--blemish", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--variants", type=int, default=1, help="how many different leaves (seed, size and tint vary)")
    ap.add_argument("--atlas", action="store_true", help="also pack the variants into one atlas")
    a = ap.parse_args()
    if a.list or not a.out:
        print("shapes:  ", ", ".join(sorted(SHAPES)))
        print("palettes:", ", ".join(sorted(PALETTES)))
        return
    items = []
    for i in range(a.variants):
        rng = np.random.default_rng(a.seed * 1000 + i)
        jitter = 1 if a.variants == 1 else rng.uniform(0.92, 1.08)
        maps, prof = make_leaf(a.size, a.shape, a.palette, (a.aspect or DEFAULT_ASPECT[a.shape]) * jitter,
                               a.seed * 1000 + i, a.teeth, a.tooth_depth, a.bend * (rng.uniform(-1, 1) if i else 1),
                               a.veins, a.secondaries, a.vein_angle, a.petiole, a.edge_wear, a.blemish)
        name = a.name if a.variants == 1 else f"{a.name}_{i:02d}"
        write(a.out, name, maps, prof)
        items.append((maps, prof))
        print("wrote", Path(a.out) / f"{name}_*.png")
    if a.atlas and len(items) > 1:
        atlas(a.out, a.name, items, a.size)
        print("wrote", Path(a.out) / f"{a.name}_atlas_*.png")


if __name__ == "__main__":
    main()
