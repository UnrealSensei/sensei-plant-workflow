"""Shared image helpers for the plant scripts: noise, normals from height, colour bleed, saving.

Plain Python 3 with numpy and Pillow. Imported by procedural_leaf.py, leaf_maps.py and cutout.py; not run on its own.
Arrays are float32 in 0..1, shape (H, W) or (H, W, 3); images are written as 8-bit PNG.
"""
from pathlib import Path

import numpy as np
from PIL import Image


def srgb_to_linear(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(np.asarray(c, np.float32), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def resize(a, size, resample=Image.BICUBIC):
    """Resize a float array (H, W) or (H, W, C) to size = (W, H)."""
    a = np.asarray(a, np.float32)
    if a.ndim == 2:
        return np.asarray(Image.fromarray(np.ascontiguousarray(a, np.float32)).resize(size, resample), np.float32)
    return np.stack([resize(a[..., i], size, resample) for i in range(a.shape[2])], -1)


def value_noise(shape, scale, rng, octaves=4, persistence=0.5):
    """Smooth fractal noise in 0..1. scale = size of the coarsest feature in pixels."""
    h, w = shape
    out = np.zeros(shape, np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        cell = max(2.0, scale / (2 ** o))
        gh, gw = int(h / cell) + 3, int(w / cell) + 3
        grid = rng.random((gh, gw)).astype(np.float32)
        layer = resize(grid, (int(gw * cell), int(gh * cell)))[:h, :w]
        out += amp * layer
        total += amp
        amp *= persistence
    out /= total
    lo, hi = np.percentile(out, 1), np.percentile(out, 99)
    return np.clip((out - lo) / max(hi - lo, 1e-6), 0, 1)


def blur(a, radius):
    """Gaussian blur (separable, edges clamped). radius = sigma in pixels."""
    a = np.asarray(a, np.float32)
    if a.ndim == 3:
        return np.stack([blur(a[..., i], radius) for i in range(a.shape[2])], -1)
    r = max(1, int(radius * 3))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / max(radius, 1e-3)) ** 2).astype(np.float32)
    k /= k.sum()
    p = np.pad(a, r, mode="edge")
    p = sum(w * p[:, i:i + a.shape[1]] for i, w in enumerate(k))
    return sum(w * p[i:i + a.shape[0], :] for i, w in enumerate(k))


def normal_from_height(height, strength=4.0, green_up=True):
    """Tangent-space normal map (0..1 RGB) from a height field (0..1). green_up=True is OpenGL / Blender;
    Unreal expects DirectX (green down): flip the green channel on import, or pass green_up=False."""
    h = np.asarray(height, np.float32)
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    n = np.stack([-dx, dy if green_up else -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def bleed(rgb, alpha, threshold=0.5):
    """Fill the colour of transparent pixels from the nearest opaque ones (push-pull), so mipmaps and alpha-tested
    edges never show the background. rgb (H, W, 3), alpha (H, W)."""
    rgb = np.asarray(rgb, np.float32)
    known = (np.asarray(alpha) >= threshold).astype(np.float32)
    levels = [(rgb * known[..., None], known)]
    while min(levels[-1][1].shape) > 2:
        c, k = levels[-1]
        h, w = k.shape
        size = (max(1, w // 2), max(1, h // 2))
        k2 = resize(k, size, Image.BOX)
        c2 = resize(c, size, Image.BOX)
        levels.append((c2, k2))
    c, k = levels[-1]
    filled = c / np.maximum(k, 1e-6)[..., None]
    for c, k in reversed(levels[:-1]):
        h, w = k.shape
        up = resize(filled, (w, h), Image.BILINEAR)
        own = c / np.maximum(k, 1e-6)[..., None]
        filled = np.where(k[..., None] > 0.999, own, own * k[..., None] + up * (1 - k[..., None]))
    return np.where(known[..., None] > 0, rgb, filled)


def save(path, a):
    """Save a float array (0..1) as 8-bit PNG: (H, W) grey, (H, W, 3) RGB, (H, W, 4) RGBA."""
    a = np.clip(np.asarray(a, np.float32), 0, 1)
    img = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return Path(path)


def load(path):
    """Load an image as float arrays: (rgb (H, W, 3) sRGB 0..1, alpha (H, W) or None)."""
    im = Image.open(path)
    alpha = None
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        a = np.asarray(im, np.float32) / 255
        return a[..., :3], a[..., 3]
    return np.asarray(im.convert("RGB"), np.float32) / 255, alpha
