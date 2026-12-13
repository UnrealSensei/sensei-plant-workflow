"""Cut leaves, petals and cuttings out of a generated image on a plain background.

Plain Python 3 with numpy and Pillow (scipy, if installed, makes the speck removal and the element split faster).

    python sensei-plants/scripts/plants/cutout.py <image> <out-folder>                     # one leaf, grey/plain card
    python sensei-plants/scripts/plants/cutout.py <image> <out-folder> --sheet 3x2         # a flat-lay sheet of cuttings
    python sensei-plants/scripts/plants/cutout.py <image> <out-folder> --card white        # white paper: blue-deficit rule
    python sensei-plants/scripts/plants/cutout.py <image> <out-folder> --sheet 3x2 --grade 4:0.9,0.95,1.1

Works for an image from any source: Marso, an image model the agent can call (Nano Banana / Gemini image, GPT
image, Flux and others), or a photo the user supplies. It writes, in <out-folder>:

    <name>_alpha.png       the cut-out, linear, anti-aliased
    <name>_albedo.png      the colour with the nearest plant colour bled into every transparent pixel, so no card
                           shows at an edge or in a mipmap. Make every other map from THIS file, never from the
                           first cut that still holds card: maps made from it carry the card's shading.
    <name>_check.jpg       the cut-out over magenta, for a look before going on
    <name>_elements.json   with --sheet: each cutting's box (pixels and UV), its stem end (the lowest opaque point
                           of the box, unless --stem top), its grade, and the grid cell it was found in

How it decides (pipeline/images.md): the card colour is estimated from pixels that are surely card, with a wide blur,
so a gradient or a shadow on the card is followed. A pixel is plant when its colour differs from the card estimate
enough; a darker pixel with no colour of its own is card in shadow, not plant. On a white card a "blue deficit" rule
works better: a leaf has less blue than red and green; paper and its shadow don't. Holes are filled and specks dropped.
Grades (--grade i:r,g,b) multiply one element's colour in linear light, so a cutting that came back too lime or too
pale is fixed in the texture, never in the shader, and the engine gets the same albedo.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import imgtools as it


def estimate_card(rgb, sure, sigma):
    """The card colour at every pixel, from the pixels that are surely card, blurred wide."""
    h, w, _ = rgb.shape
    k = max(1, int(min(h, w) / 256))
    small = (w // k, h // k)
    s = it.resize(sure.astype(np.float32), small, Image.BOX)
    c = it.resize(rgb * sure[..., None], small, Image.BOX)
    sb = it.blur(s, sigma / k)
    cb = it.blur(c, sigma / k)
    card = cb / np.maximum(sb, 1e-4)[..., None]
    return it.resize(card, (w, h), Image.BILINEAR)


def plant_mask(rgb, card="grey", chroma_t=0.06, lum_t=0.12):
    border = np.concatenate([rgb[:8].reshape(-1, 3), rgb[-8:].reshape(-1, 3), rgb[:, :8].reshape(-1, 3),
                             rgb[:, -8:].reshape(-1, 3)])
    if card == "white":
        deficit = np.minimum(rgb[..., 0], rgb[..., 1]) - rgb[..., 2]
        border_def = np.minimum(border[:, 0], border[:, 1]) - border[:, 2]
        t = max(0.05, float(np.percentile(border_def, 99)) + 0.03)
        return deficit > t
    med = np.median(border, 0)
    sure = np.linalg.norm(rgb - med, axis=-1) < 0.12
    card_rgb = estimate_card(rgb, sure, sigma=min(rgb.shape[:2]) / 12)
    # chroma: colour with brightness divided out, so a shadow on the card (darker, same colour) stays card
    eps = 1e-3
    chroma = rgb / (rgb.sum(-1, keepdims=True) + eps)
    card_chroma = card_rgb / (card_rgb.sum(-1, keepdims=True) + eps)
    lum = rgb.mean(-1)
    # near black, chroma is only noise: trust it in proportion to brightness (a dark card, a deep shadow)
    dc = np.linalg.norm(chroma - card_chroma, axis=-1) * np.clip(lum / 0.12, 0, 1)
    dl = lum - card_rgb.mean(-1)
    # brighter than the card (petals, pale leaves) counts as plant too; darker only when it also has its own colour
    return (dc > chroma_t) | (dl > lum_t) | ((dl < -lum_t) & (dc > chroma_t * 0.5))


def fill_holes(mask):
    h, w = mask.shape
    pad = np.zeros((h + 2, w + 2), np.uint8)
    pad[1:-1, 1:-1] = mask.astype(np.uint8) * 255
    img = Image.fromarray(pad).copy()  # an array-backed image is read-only: floodfill would do nothing
    ImageDraw.floodfill(img, (0, 0), 128)
    outside = np.asarray(img)[1:-1, 1:-1] == 128
    return ~outside


def label(mask):
    """Connected components (8-neighbour). Returns (labels, count)."""
    try:
        from scipy import ndimage
        return ndimage.label(mask, structure=np.ones((3, 3)))
    except ImportError:
        pass
    h, w = mask.shape
    labels = np.zeros((h, w), np.int32)
    n = 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if labels[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        labels[y0, x0] = n
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not labels[yy, xx]:
                        labels[yy, xx] = n
                        stack.append((yy, xx))
    return labels, n


def drop_specks(mask, min_frac=0.0004):
    lab, n = label(mask)
    if n == 0:
        return mask
    sizes = np.bincount(lab.ravel())
    keep = sizes >= max(16, min_frac * mask.size)
    keep[0] = False
    return keep[lab]


def dilate(mask, px):
    from PIL import ImageFilter
    img = Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(px * 2 + 1))
    return np.asarray(img) > 127


def elements(mask, grid, stem="bottom"):
    """One box per cutting. Nearby pieces of one cutting are joined first (a stalk cut from its bloom)."""
    h, w = mask.shape
    joined = dilate(mask, max(2, int(min(h, w) * 0.01)))
    lab, n = label(joined)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero((lab == i) & mask)
        if len(xs) < 0.001 * mask.size:
            continue
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
        if stem == "bottom":
            sy = int(ys.max())
            sx = int(np.median(xs[ys >= sy - 2]))
        else:
            sy = int(ys.min())
            sx = int(np.median(xs[ys <= sy + 2]))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cell = [min(grid[0] - 1, int(cx / w * grid[0])), min(grid[1] - 1, int(cy / h * grid[1]))]
        out.append({"cell": cell, "box_px": [x0, y0, x1, y1], "stem_end_px": [sx, sy],
                    "uv_min": [x0 / w, 1 - y1 / h], "uv_max": [x1 / w, 1 - y0 / h],
                    "stem_end_uv": [sx / w, 1 - sy / h], "pixels": int(len(xs))})
    out.sort(key=lambda e: (e["cell"][1], e["cell"][0], e["box_px"][0]))
    for i, e in enumerate(out):
        e["index"] = i
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("image")
    ap.add_argument("out")
    ap.add_argument("--name", help="file name prefix (default: the image's name)")
    ap.add_argument("--card", choices=["grey", "white"], default="grey", help="the background the image was made on")
    ap.add_argument("--sheet", help="a flat-lay sheet: columns x rows, e.g. 3x2")
    ap.add_argument("--stem", choices=["bottom", "top"], default="bottom", help="where the stem ends sit")
    ap.add_argument("--chroma", type=float, default=0.06, help="colour difference that counts as plant")
    ap.add_argument("--lum", type=float, default=0.12, help="brightness difference that counts as plant")
    ap.add_argument("--grade", action="append", default=[],
                    help="i:r,g,b  multiply element i's colour (linear); repeat for more elements")
    a = ap.parse_args()

    rgb, given_alpha = it.load(a.image)
    name = a.name or Path(a.image).stem
    if given_alpha is not None and given_alpha.min() < 0.5:
        mask = given_alpha > 0.5  # the image already has a cut-out: keep it
    else:
        mask = plant_mask(rgb, a.card, a.chroma, a.lum)
    mask = drop_specks(fill_holes(mask))
    alpha = np.clip(it.blur(mask.astype(np.float32), 0.6) * 1.15 - 0.075, 0, 1)
    if given_alpha is not None and given_alpha.min() < 0.5:
        alpha = given_alpha

    grid = [1, 1]
    if a.sheet:
        grid = [int(v) for v in a.sheet.lower().split("x")]
    els = elements(mask, grid, a.stem)
    if a.grade:
        lin = it.srgb_to_linear(rgb)
        for g in a.grade:
            idx, mul = g.split(":")
            mul = np.array([float(v) for v in mul.split(",")], np.float32)
            e = els[int(idx)]
            x0, y0, x1, y1 = e["box_px"]
            region = mask[y0:y1, x0:x1]
            lin[y0:y1, x0:x1][region] *= mul
            e["grade"] = mul.tolist()
        rgb = it.linear_to_srgb(lin)
    albedo = it.bleed(rgb, alpha)

    out = Path(a.out)
    it.save(out / f"{name}_alpha.png", alpha)
    it.save(out / f"{name}_albedo.png", albedo)
    check = albedo * alpha[..., None] + np.array([1, 0, 1], np.float32) * (1 - alpha[..., None])
    Image.fromarray((check * 255).astype(np.uint8)).save(out / f"{name}_check.jpg", quality=85)
    h, w = mask.shape
    info = {"image": Path(a.image).name, "size_px": [w, h], "card": a.card, "grid": grid, "elements": els,
            "coverage": round(float(mask.mean()), 4)}
    (out / f"{name}_elements.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    found = len(els)
    expected = grid[0] * grid[1] if a.sheet else 1
    print(f"wrote {out / name}_*: {found} element(s), {info['coverage'] * 100:.1f}% of the image is plant")
    if found != expected:
        print(f"note: expected {expected} element(s) for {a.sheet or 'one leaf'}, found {found}: check {name}_check.jpg "
              "(a sheet doesn't always come back in the grid asked for; pieces may touch or be split)")


if __name__ == "__main__":
    main()
