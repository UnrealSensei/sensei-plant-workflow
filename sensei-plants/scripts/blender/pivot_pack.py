"""Layered pivot wind data: twig and leaf pivots packed into UV1-UV3, so a Nanite mesh (four UVs at most) carries it.

Runs inside Blender (through the Blender MCP's execute code, or `blender -b file.blend --python-expr ...`):

    import importlib.util, sys
    spec = importlib.util.spec_from_file_location("pivot_pack", "<project>/sensei-plants/scripts/blender/pivot_pack.py")
    pp = importlib.util.module_from_spec(spec); spec.loader.exec_module(pp)

    pp.leaf_pivots_from_islands(obj)           # optional: each loose leaf island's stem end -> leaf pivot
    pp.set_twig_pivots(obj, twig_of_vertex, twig_roots)   # from the builder: which twig each vertex belongs to
    report = pp.pack(obj)                       # writes UV1-3, verifies the decode, returns the numbers
    pp.verify(obj)                              # decodes UV1-3 again and compares with the attributes

The builder records, per vertex (point-domain attributes on the mesh, object space, metres):
    pp_twig_pivot  FLOAT_VECTOR  where the twig this vertex belongs to joins its branch
    pp_twig_mask   FLOAT         1 = moves with its twig, 0 = pinned (trunk, branches, wall runners)
    pp_leaf_pivot  FLOAT_VECTOR  the leaf's petiole (where it joins the twig)
    pp_leaf_mask   FLOAT         1 = flutters about its petiole, 0 = no leaf motion (bark, twig wood)
Masks are exactly 0 or 1.

Layout "signed-x-4096-4uv-v1" (pipeline/wind.md, shaders/pivot_wind.hlsl), in Unreal centimetres with Y negated:
    UV1 = (twig.x, twig.y)   UV2 = (twig.z, leaf.x)   UV3 = (leaf.y, leaf.z)
The two masks ride in the sign of the x coordinates: stored x = (4096 + x) * (mask ? 1 : -1); the shader reads
mask = stored >= 0 and x = |stored| - 4096. Every pivot must lie within +-4095 cm of the mesh origin. V is stored
as 1 - v (Blender to Unreal UV convention), and the Unreal side flips it back. UV0, the surface atlas, is never touched.
Export with full-precision UVs (FBX does), and in Unreal turn on "Use Full Precision UVs" on the mesh.
"""
import numpy as np

import bpy

LAYOUT = "signed-x-4096-4uv-v1"
NAMES = ("pp_twig_pivot", "pp_twig_mask", "pp_leaf_pivot", "pp_leaf_mask")
UV_NAMES = ("UV0", "pivot_twig_xy", "pivot_twigz_leafx", "pivot_leaf_yz")


def _attr(mesh, name, kind, n):
    a = mesh.attributes.get(name)
    if a is None or a.domain != "POINT":
        if a is not None:
            mesh.attributes.remove(a)
        a = mesh.attributes.new(name, kind, "POINT")
    return a


def _read(mesh, name, width):
    a = mesh.attributes.get(name)
    if a is None:
        raise KeyError(f"{mesh.name}: no attribute {name} (set the pivots first)")
    out = np.empty(len(mesh.vertices) * width, np.float32)
    a.data.foreach_get("vector" if width == 3 else "value", out)
    return out.reshape(-1, width) if width > 1 else out


def write_attributes(obj, twig_pivot, twig_mask, leaf_pivot, leaf_mask):
    """Store the four per-vertex arrays (object space, metres) on the mesh."""
    me = obj.data
    n = len(me.vertices)
    for name, kind, arr, width in ((NAMES[0], "FLOAT_VECTOR", twig_pivot, 3), (NAMES[1], "FLOAT", twig_mask, 1),
                                   (NAMES[2], "FLOAT_VECTOR", leaf_pivot, 3), (NAMES[3], "FLOAT", leaf_mask, 1)):
        arr = np.asarray(arr, np.float32).reshape(n, width) if width == 3 else np.asarray(arr, np.float32).reshape(n)
        _attr(me, name, kind, n).data.foreach_set("vector" if width == 3 else "value", arr.ravel())


def islands(mesh):
    """Loose parts: an island index per vertex (union-find over edges)."""
    n = len(mesh.vertices)
    parent = np.arange(n)
    ev = np.empty(len(mesh.edges) * 2, np.int64)
    mesh.edges.foreach_get("vertices", ev)
    ev = ev.reshape(-1, 2)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in ev:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    roots = np.array([find(i) for i in range(n)])
    _, idx = np.unique(roots, return_inverse=True)
    return idx


def leaf_pivots_from_islands(obj, is_leaf=None, uv_layer=None):
    """Each loose island marked as a leaf gets its pivot at its stem end: the island's vertex with the lowest V in
    UV0 (leaf cards and atlas leaves are laid out stem end down). is_leaf: per-island bool array, default every
    island whose material slot name contains "leaf". Writes pp_leaf_pivot / pp_leaf_mask; other vertices get mask 0
    and their own position as pivot."""
    me = obj.data
    n = len(me.vertices)
    isl = islands(me)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    uv = me.uv_layers[uv_layer] if uv_layer else me.uv_layers[0]
    luv = np.empty(len(me.loops) * 2, np.float32)
    uv.data.foreach_get("uv", luv)
    lv = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", lv)
    vmin = np.full(n, np.inf, np.float32)
    np.minimum.at(vmin, lv, luv.reshape(-1, 2)[:, 1])
    if is_leaf is None:
        mat_of_vertex = np.zeros(n, np.int64)
        for p in me.polygons:
            for v in p.vertices:
                mat_of_vertex[v] = p.material_index
        names = [(s.material.name.lower() if s.material else "") for s in obj.material_slots]
        leafy = np.array(["leaf" in nm for nm in names] or [True])
        vert_leaf = leafy[np.clip(mat_of_vertex, 0, len(leafy) - 1)]
        is_leaf = np.zeros(isl.max() + 1, bool)
        np.logical_or.at(is_leaf, isl, vert_leaf)
    pivot = co.copy()
    mask = np.zeros(n, np.float32)
    for i in np.nonzero(is_leaf)[0]:
        verts = np.nonzero(isl == i)[0]
        stem = verts[np.argmin(vmin[verts])]
        pivot[verts] = co[stem]
        mask[verts] = 1.0
    _attr(me, NAMES[2], "FLOAT_VECTOR", n).data.foreach_set("vector", pivot.ravel())
    _attr(me, NAMES[3], "FLOAT", n).data.foreach_set("value", mask)
    return {"leaf_islands": int(is_leaf.sum()), "islands": int(isl.max() + 1)}


def set_twig_pivots(obj, twig_of_vertex, twig_roots):
    """twig_of_vertex: per vertex the twig index, or -1 for pinned wood; twig_roots: (twigs, 3) object-space roots."""
    me = obj.data
    n = len(me.vertices)
    t = np.asarray(twig_of_vertex, np.int64)
    roots = np.asarray(twig_roots, np.float32).reshape(-1, 3)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    pivot = co.reshape(-1, 3).copy()
    mask = (t >= 0).astype(np.float32)
    pivot[t >= 0] = roots[t[t >= 0]]
    _attr(me, NAMES[0], "FLOAT_VECTOR", n).data.foreach_set("vector", pivot.ravel())
    _attr(me, NAMES[1], "FLOAT", n).data.foreach_set("value", mask)


def encode(data):
    """data: (n, 8) = twig xyz, twig mask, leaf xyz, leaf mask (metres, Blender axes). Returns the per-vertex
    (n, 6) UV values to store (u1, v1, u2, v2, u3, v3) and the largest decode error in cm."""
    xyz = data[:, [0, 1, 2, 4, 5, 6]].astype(np.float32, copy=True)
    xyz *= np.array([100, -100, 100, 100, -100, 100], np.float32)  # metres -> cm, Y negated (Blender -> Unreal)
    masks = data[:, [3, 7]]
    if not np.isfinite(data).all():
        raise ValueError("pivot data has NaN or inf")
    if not np.all((masks == 0) | (masks == 1)):
        raise ValueError("masks must be exactly 0 or 1")
    if np.abs(xyz[:, [0, 3]]).max() >= 4095:
        raise ValueError("a pivot is 40.95 m or more from the mesh origin: move the origin or split the mesh")
    enc = xyz.copy()
    enc[:, [0, 3]] = (4096 + xyz[:, [0, 3]]) * (2 * masks - 1)
    enc[:, 1::2] = 1 - enc[:, 1::2]  # V flip, Blender -> Unreal
    error = float(np.max(np.abs(decode(enc)[0] - xyz))) if len(enc) else 0.0
    if not np.array_equal(decode(enc)[1], masks):
        raise ValueError("sign-bit masks do not decode")
    if error >= 0.001:
        raise ValueError(f"packed pivot error {error} cm")
    return enc, error


def decode(enc):
    """The shader's side: (n, 6) stored UVs -> (n, 6) cm coordinates (twig xyz, leaf xyz) and (n, 2) masks."""
    ue = enc.astype(np.float32, copy=True)
    ue[:, 1::2] = 1 - ue[:, 1::2]
    masks = (ue[:, [0, 3]] >= 0).astype(np.float32)
    ue[:, [0, 3]] = np.abs(ue[:, [0, 3]]) - 4096
    return ue, masks


def pack(obj):
    """Write UV1-3 from the pp_* attributes. UV0 stays as it is; extra UV layers beyond four are refused."""
    me = obj.data
    if len(me.uv_layers) == 0:
        raise ValueError(f"{obj.name}: no UV0 (the surface atlas) to keep")
    data = np.concatenate([_read(me, NAMES[0], 3), _read(me, NAMES[1], 1)[:, None],
                           _read(me, NAMES[2], 3), _read(me, NAMES[3], 1)[:, None]], 1)
    enc, error = encode(data)
    uv0 = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv0)
    while len(me.uv_layers) < 4:
        me.uv_layers.new(name=UV_NAMES[len(me.uv_layers)])
    if len(me.uv_layers) > 4:
        raise ValueError(f"{obj.name}: {len(me.uv_layers)} UV layers; Nanite keeps four. Remove the extra ones first")
    lv = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", lv)
    for ch in range(3):
        layer = me.uv_layers[ch + 1]
        layer.data.foreach_set("uv", np.ascontiguousarray(enc[lv, ch * 2:ch * 2 + 2]).ravel())
    after = np.empty_like(uv0)
    me.uv_layers[0].data.foreach_get("uv", after)
    if not np.array_equal(uv0, after):
        raise RuntimeError("UV0 changed while packing")
    me.uv_layers.active_index = 0
    for i, l in enumerate(me.uv_layers):
        l.active_render = i == 0
    obj["pivot_layout"] = LAYOUT
    v = verify(obj)
    return {"object": obj.name, "layout": LAYOUT, "vertices": len(me.vertices),
            "twig_moving": int(data[:, 3].sum()), "leaf_moving": int(data[:, 7].sum()),
            "max_decode_error_cm": max(error, v["max_decode_error_cm"])}


def verify(obj):
    """Decode UV1-3 back and compare with the attributes (corner by corner)."""
    me = obj.data
    data = np.concatenate([_read(me, NAMES[0], 3), _read(me, NAMES[1], 1)[:, None],
                           _read(me, NAMES[2], 3), _read(me, NAMES[3], 1)[:, None]], 1)
    want = data[:, [0, 1, 2, 4, 5, 6]] * np.array([100, -100, 100, 100, -100, 100], np.float32)
    lv = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", lv)
    stored = np.empty((len(me.loops), 6), np.float32)
    for ch in range(3):
        buf = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[ch + 1].data.foreach_get("uv", buf)
        stored[:, ch * 2:ch * 2 + 2] = buf.reshape(-1, 2)
    got, masks = decode(stored)
    if not np.array_equal(masks, data[lv][:, [3, 7]]):
        raise RuntimeError(f"{obj.name}: masks in UV1-3 differ from the attributes")
    err = float(np.max(np.abs(got - want[lv]))) if len(lv) else 0.0
    if err >= 0.001:
        raise RuntimeError(f"{obj.name}: decoded pivots differ by {err} cm")
    return {"max_decode_error_cm": err, "masks_exact": True}
