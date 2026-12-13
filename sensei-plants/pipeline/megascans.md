# Megascans (Quixel on Fab): the foliage material and its wind

Megascans plants (Quixel's scanned library, now on **Fab**, Epic's marketplace) come with a master foliage material,
`M_MS_Foliage`, whose wind is driven by vertex colours and one global set of wind values. A plant you build can run on
that same material and wind by carrying the same vertex-colour convention. It's worth it when:

- the scene already has Megascans plants, and yours should sway the same way under one global wind;
- the plant is a generated or modelled broad-leaved plant, grass clump or weed with no special motion needs;
- you want a known-good foliage material (two-sided, translucency, distance fading, billboard support) without
  building your own.

It's not needed for anything else: the five wind shaders in [`../shaders/`](../shaders/README.md) are this workflow's
own and need nothing from Fab. ⚙ `megascans_wind: auto` uses it when the Megascans base is in the project and the
plant suits it; `off` never does.

Contents:

- [Getting it into the project](#getting-it-into-the-project)
- [What arrives](#what-arrives)
- [The vertex-colour convention](#the-vertex-colour-convention)
- [Running your plant on it](#running-your-plant-on-it)
- [Static plants on the same material](#static-plants-on-the-same-material)
- [Licence](#licence)

## Getting it into the project

**The user does this step.** It needs their Epic account and accepting Fab's licence, which the agent never does for
them. The agent says exactly what to download and checks the result.

1. In the Unreal Editor, open **Fab** (Window → Fab, or the Fab button in the toolbar; the Fab plugin ships with
   Unreal 5.5 and later). Or use [fab.com](https://www.fab.com) and the Epic Games Launcher.
2. Search for a **Megascans plant** (filter: Megascans, Plants). Any one brings the shared base; pick one close to what
   you're making, it doubles as a look reference. Some are free.
3. **Add to My Library**, then **Add to Project** (or download, then add) at the quality you need.
4. Unreal imports it under `/Game/Fab/Megascans/...` with the shared base next to it.

**The agent then checks** (Unreal Python or the MCP): `M_MS_Foliage` exists; the plant's material instance is a child
of it; the `QMF_*` material functions and the `QMPC_GlobalFoliageActor` parameter collection exist. If any is missing,
ask the user to add the plant again; don't build a substitute and call it Megascans.

## What arrives

- **`M_MS_Foliage`** (and `M_MS_Billboard`, the base and surface masters, each also as a virtual-texture `_VT`
  version): the master materials.
- **`QMF_*` material functions**: wind animation and gusts, translucency, two-sided normal and roughness, distance
  opacity, health and season.
- **`QMPC_GlobalFoliageActor`**: the material parameter collection the Megascans wind reads. **`BP_GlobalFoliageActor`**
  (under the Megascans plants folder) writes it if you place one, so one actor steers every Megascans plant's wind;
  without it the collection's defaults drive the wind.
- The plant itself: several mesh variants, foliage types for the foliage paint tool, its material instance and a
  billboard instance, and its textures.

## The vertex-colour convention

Read from a Megascans plant's own mesh (check yours: open one variant and look at its vertex colours, or read them in
Python):

- **R**: a gradient along each leaf, 0 at its base, 1 at its tip;
- **G**, **B**: one random value per leaf (each leaf gets its own timing);
- **A**: how much the vertex moves with the whole plant: the plant's height gradient, 0 at the foot, 1 at the top.

**How the wind uses it:** the primary wind turns each mesh about **its own pivot** (`RotateAboutAxis` about the object
pivot, scaled by A); the secondary wind adds per-leaf motion from R, G and B. A uniform A makes a plant rock as one
piece; varying A changes the response while keeping the shared rotation centre.

## Running your plant on it

1. **Write the colours** in Blender with [`scripts/blender/megascans_colors.py`](../scripts/blender/megascans_colors.py)
   (`write(obj, kind)`), with A by kind of plant:
   - `free` (free-standing): the height gradient, so the foot stays and the top sways;
   - `tree` (trees and bushes with bark): R × 0.35, so each leaf swings about its stem end instead of leaving its still
     limb;
   - `wall` (fixed to a wall): R × 0.3, the wall is still;
   - `part` (a piece split off a plant): the whole R gradient. A part's pivot is 20–30 cm from its leaves where a whole
     plant's is up to a metre, so with the same wind it moved 36 times less: give it a **child instance with a stronger
     primary wind** (1.85 against 1.0 worked) and, for a hanging plant, tick *is Hanging Plant*.
2. **Export** FBX with the colour attribute; **import** with *Vertex Color Import Option: Replace*. Re-run the colour
   script after any rebuild: builders make new meshes without it.
3. **Material:** a child of the Megascans plant's instance (or of `M_MS_Foliage`) with your textures in its slots
   (albedo, opacity, normal, roughness, translucency). Copy the parent instance's switches, then set:
   wind animation on; *Local Primary* 0.15 and *Secondary* 0.72 with secondary animation on read well for a gentle
   street breeze.
4. **Check** a frame pair: the plant moves, the foot (or the wall contact) doesn't.

## Static plants on the same material

Ground litter that should look like the Megascans plants around it (flat grass piles, fallen leaves) uses a child
instance with the wind animation and primary, secondary and billboard wind switched **off** and both local strengths at
zero. It keeps the material's look and doesn't move.

## Licence

Fab content is under the user's Fab licence: fine in the user's own projects, **never redistributed on its own** and
never committed to a public repository. This workflow ships none of it: each user downloads their own. Keep
`/Game/Fab/` out of any public mirror.
