"""PBR maps for a cut-out leaf, petal or cutting sheet, without Marso.

Plain Python 3 with numpy and Pillow. Run it on cutout.py's output (the bled albedo and its alpha):

    python sensei-plants/scripts/plants/leaf_maps.py <out-folder>/<name>_albedo.png <out-folder>/<name>_alpha.png
    python sensei-plants/scripts/plants/leaf_maps.py ... --delight          # take baked light and shade out first
    python sensei-plants/scripts/plants/leaf_maps.py ... --veins raised     # veins stand proud (most undersides)
    python sensei-plants/scripts/plants/leaf_maps.py ... --rough 0.35       # glossy leaves (ivy, laurel)

With Marso, use its image_material on the bled albedo instead (pipeline/images.md): its maps are better. This is the
route when the image came from another image model (Nano Banana / Gemini image, GPT image, Flux ...) or a photo.

Writes next to the albedo: <name>_normal.png (OpenGL / Blender, green up: flip green on import into Unreal),
<name>_roughness.png, <name>_translucency.png and <name>_height.png. With --delight it also rewrites the albedo as
<name>_albedo_delit.png and makes the maps from that.

How (pipeline/images.md): veins are the fine light lines in a leaf's colour, so a high-pass of its brightness gives
their pattern; on the top side they are sunk into the blade. Roughness follows the same pattern a little. The
translucency colour is the albedo made brighter and yellower, darker on the veins (they are thicker). The leaf's curl
and its midrib bend are geometry, not normal map: the normal carries only fine relief.
"""
import argparse
from pathlib import Path

import numpy as np

import imgtools as it


def delight(rgb, alpha, radius):
    """Divide out slow changes of brightness across the leaf (light and shade baked in by the image model), keeping
    colour and fine detail. Only inside the alpha."""
    lin = it.srgb_to_linear(rgb)
    lum = lin.mean(-1)
    w = (alpha > 0.5).astype(np.float32)
    low = it.blur(lum * w, radius) / np.maximum(it.blur(w, radius), 1e-4)
    target = float(np.median(lum[w > 0])) if w.any() else 0.2
    gain = np.clip(target / np.maximum(low, 1e-4), 0.6, 1.6)
    return it.linear_to_srgb(lin * gain[..., None])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("albedo")
    ap.add_argument("alpha", nargs="?", help="the cut-out (default: the albedo's own alpha, or <name>_alpha.png)")
    ap.add_argument("--delight", action="store_true", help="remove baked light and shade before making the maps")
    ap.add_argument("--veins", choices=["sunk", "raised"], default="sunk")
    ap.add_argument("--strength", type=float, default=5.0, help="normal map strength")
    ap.add_argument("--rough", type=float, default=0.55, help="base roughness (glossy leaves 0.3-0.4, petals 0.5)")
    a = ap.parse_args()

    src = Path(a.albedo)
    stem = src.stem[:-7] if src.stem.endswith("_albedo") else src.stem
    rgb, own_alpha = it.load(src)
    if a.alpha:
        alpha = it.load(a.alpha)[0].mean(-1)
    elif own_alpha is not None:
        alpha = own_alpha
    elif (src.parent / f"{stem}_alpha.png").exists():
        alpha = it.load(src.parent / f"{stem}_alpha.png")[0].mean(-1)
    else:
        raise SystemExit("no alpha: give the cut-out's _alpha.png (run cutout.py first)")
    h, w = alpha.shape
    if a.delight:
        rgb = it.bleed(delight(rgb, alpha, radius=min(h, w) / 14), alpha)
        it.save(src.parent / f"{stem}_albedo_delit.png", rgb)

    lum = it.srgb_to_linear(rgb).mean(-1)
    inside = alpha > 0.5
    # fine detail: brightness minus its local average (veins are the light lines on most leaves)
    hp = lum - it.blur(lum, max(2.0, min(h, w) / 160))
    scale = np.percentile(np.abs(hp[inside]), 98) if inside.any() else 1.0
    detail = np.clip(hp / max(scale, 1e-5), -1, 1)
    sign = -1.0 if a.veins == "sunk" else 1.0
    height = np.clip(0.5 + 0.35 * sign * detail, 0, 1)
    # soften the step at the outline, so the normal map doesn't draw a rim
    height = np.where(alpha > 0.02, height, 0.5)
    height = it.blur(height, 0.7)
    normal = it.normal_from_height(height, a.strength)
    normal = np.where(alpha[..., None] > 0.02, normal, np.array([0.5, 0.5, 1.0], np.float32))
    rough = np.clip(a.rough + 0.06 * np.clip(detail, 0, 1) + 0.04 * (1 - lum / max(lum[inside].mean(), 1e-4) if inside.any() else 0), 0.05, 1)
    lin = it.srgb_to_linear(rgb)
    trans = lin * np.array([1.9, 2.1, 1.2], np.float32) * (1 - 0.35 * np.clip(detail, 0, 1))[..., None]
    trans = it.linear_to_srgb(np.clip(trans, 0, 1))

    out = src.parent
    it.save(out / f"{stem}_normal.png", normal)
    it.save(out / f"{stem}_roughness.png", it.bleed(np.repeat(rough[..., None], 3, -1), alpha)[..., 0])
    it.save(out / f"{stem}_translucency.png", it.bleed(trans, alpha))
    it.save(out / f"{stem}_height.png", height)
    print(f"wrote {out / stem}_normal / _roughness / _translucency / _height.png"
          + (f" and {stem}_albedo_delit.png" if a.delight else ""))


if __name__ == "__main__":
    main()
