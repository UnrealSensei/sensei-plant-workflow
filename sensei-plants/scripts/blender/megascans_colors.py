"""Megascans-convention wind colours, so a plant you made runs on Fab's own Megascans foliage material and its wind.

Runs inside Blender:

    import importlib.util
    spec = importlib.util.spec_from_file_location("megascans_colors", "<project>/sensei-plants/scripts/blender/megascans_colors.py")
    mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
    report = mc.write(obj, kind="free")      # free | tree | wall | part

The convention (read from a Megascans plant's own mesh; pipeline/megascans.md):
    R  a gradient along each leaf or blade, 0 at its base, 1 at its tip
    G  one random value per leaf (B too): each leaf gets its own timing
    B  a second random value per leaf
    A  how much the vertex moves with the whole plant: the plant's height gradient, 0 at the foot, 1 at the top

A by kind of plant (the Megascans wind turns each mesh about its own pivot, scaled by A):
    free  free-standing plant: the height gradient (the foot stays, the top sways)
    tree  trees and bushes with bark: R x 0.35, so each leaf card swings about its stem end, not off its still limb
    wall  plants fixed to a wall: R x 0.3 (the wall is still)
    part  a piece split off a plant (its pivot is close to its leaves): the whole R gradient, and give it a child
          material instance with a stronger primary wind, or it barely moves

Each loose island is one leaf. Its base is its vertex with the lowest V in UV0 (leaf cards are laid out stem end
down); pass base="lowest_z" for blades whose UVs don't follow that. Writes a byte colour attribute "Wind" on face
corners, made the active and render colour; the FBX export carries it and Unreal's FBX import must use
"Vertex Color Import Option: Replace". Marks the object `wind_own = "megascans"` so a later pass knows the colours
are deliberate. Rerun after any rebuild: builders make new meshes without the attribute.
"""
import numpy as np

import bpy

KINDS = ("free", "tree", "wall", "part")


def _islands(mesh):
    n = len(mesh.vertices)
    parent = np.arange(n)
    ev = np.empty(len(mesh.edges) * 2, np.int64)
    mesh.edges.foreach_get("vertices", ev)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in ev.reshape(-1, 2):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    roots = np.array([find(i) for i in range(n)])
    return np.unique(roots, return_inverse=True)[1]


def write(obj, kind="free", base="uv", seed=0, name="Wind"):
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    isl = _islands(me)
    lv = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", lv)
    if base == "uv" and me.uv_layers:
        luv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].data.foreach_get("uv", luv)
        vkey = np.full(n, np.inf, np.float32)
        np.minimum.at(vkey, lv, luv.reshape(-1, 2)[:, 1])
    else:
        vkey = co[:, 2].copy()
    # R: distance from each island's base vertex, over the island's own length
    r = np.zeros(n, np.float32)
    count = isl.max() + 1
    for i in range(count):
        verts = np.nonzero(isl == i)[0]
        b = verts[np.argmin(vkey[verts])]
        d = np.linalg.norm(co[verts] - co[b], axis=1)
        r[verts] = d / max(float(d.max()), 1e-6)
    rng = np.random.default_rng(seed)
    g_isl, b_isl = rng.random(count), rng.random(count)
    z = co[:, 2]
    height = (z - z.min()) / max(float(np.ptp(z)), 1e-6)
    a = {"free": height, "tree": r * 0.35, "wall": r * 0.3, "part": r}[kind]
    rgba = np.stack([r, g_isl[isl], b_isl[isl], a], 1).astype(np.float32)

    old = me.color_attributes.get(name)
    if old is not None:
        me.color_attributes.remove(old)
    attr = me.color_attributes.new(name, "BYTE_COLOR", "CORNER")
    # BYTE_COLOR stores sRGB bytes; write the values as given (the shaders that read them decode as they need)
    attr.data.foreach_set("color_srgb", np.ascontiguousarray(rgba[lv]).ravel())
    me.color_attributes.active_color = attr
    me.color_attributes.render_color_index = me.color_attributes.find(name)
    obj["wind_own"] = "megascans"
    return {"object": obj.name, "kind": kind, "leaves": int(count), "vertices": n,
            "R": [float(r.min()), float(r.max())], "A": [float(a.min()), float(a.max())]}
