# Procedural plants: realistic with no image model

When the agent has no image model at all (⚙ `image_source: procedural`, or `auto` with nothing to call), every leaf,
petal, blade and bark surface is made by script. This is the agent on its own, and it can still look real: a leaf's
look comes from a handful of things that can be written down and generated. What it can't do is copy a specific
species' exact markings; say so to the user when the target depends on them, and ask for a photo or scan if one
exists (a user's image always wins).

Contents:

- [What makes a leaf read as real](#what-makes-a-leaf-read-as-real)
- [Leaves, petals and blades: procedural_leaf.py](#leaves-petals-and-blades-procedural_leafpy)
- [Matching a target without an image model](#matching-a-target-without-an-image-model)
- [Bark](#bark)
- [Flower heads](#flower-heads)
- [In the engine](#in-the-engine)
- [Checks](#checks)

## What makes a leaf read as real

In order of how much each matters:

1. **The outline.** Species read from shape first: ovate, elliptic, lanceolate, heart-shaped, the teeth on the margin,
   the stalk. Curl and bend are geometry (the card or mesh), not texture.
2. **A hierarchy of veins.** A midrib, secondary veins that leave it at a steady angle and **arch toward the tip** near
   the margin, and a fine net between them. On the top side veins are a little **lighter and yellower** than the
   blade and **sunk** into it; on the underside they stand proud.
3. **Colour drift, not noise.** Real leaves shift slowly across the blade (a little yellower here, bluer there), not
   pixel by pixel. Two scales of soft noise, a few percent each.
4. **Every leaf different.** Size, aspect, bend, tint and wear vary from leaf to leaf. One perfect leaf repeated a
   thousand times reads as fake from any distance. Generate 4–8 variants and spread them.
5. **Wear at the margin and a few blemishes**: a thin band of yellow or brown at the edge, a few small spots. Petals
   get neither (an even colour with a faint drift).
6. **Light through the leaf.** Leaves are thin: lit from behind they glow yellow-green, darker on the veins. That is
   the translucency map, and it is half of what makes a crown look alive against the sky.
7. **No painted light.** No shading, highlight or shadow in the albedo: the engine lights the leaf.

Colours come from real leaves under neutral daylight (sRGB): a mature temperate leaf's top side sits around
`#4b6a2a`, a young one `#6e8f2c`, a glossy dark one (ivy, laurel) `#2e4a1c`; undersides are lighter and greyer.
Roughness: matte leaves about 0.55, glossy 0.3–0.4, petals 0.5.

## Leaves, petals and blades: procedural_leaf.py

[`scripts/plants/procedural_leaf.py`](../scripts/plants/procedural_leaf.py) writes, per leaf: albedo (bled past the
outline), a separate anti-aliased alpha, normal (green-up), roughness, translucency, height, and a profile (stem end,
tip, length, widest half-width), in the same layout as an image-model leaf, so every later step is the same.

```
python sensei-plants/scripts/plants/procedural_leaf.py --list
python sensei-plants/scripts/plants/procedural_leaf.py plants/<id>/textures/leaf --shape ovate --palette temperate --teeth 18 --variants 6 --atlas
python sensei-plants/scripts/plants/procedural_leaf.py plants/<id>/textures/ivy --shape cordate --palette glossy --variants 4
python sensei-plants/scripts/plants/procedural_leaf.py plants/<id>/textures/petal --shape obovate --palette petal_pink --veins 0.3 --petiole 0
python sensei-plants/scripts/plants/procedural_leaf.py plants/<id>/textures/blade --shape linear --palette young
```

| To get | Use |
| --- | --- |
| The species' outline | `--shape` (ovate, elliptic, lanceolate, cordate, obovate, linear) and `--aspect` (widest width over length) |
| Serrated margins (birch, elm, rose) | `--teeth 12–30`, `--tooth-depth 0.02–0.06` |
| Vein layout | `--secondaries` (pairs of side veins), `--vein-angle` (degrees from the midrib), `--veins` (strength; petals 0.3) |
| A bent midrib | `--bend` (fraction of length) |
| Season and health | `--palette` (temperate, young, glossy, blue_green, autumn, dry, petal_*), `--edge-wear`, `--blemish` |
| Variety | `--variants N` (seed, size, aspect, bend and tint vary), `--atlas` to pack them |

Generate, then **look at the leaves lit** (a quick render in Blender, or a frame in Unreal) before building the plant.

## Matching a target without an image model

The agent can still read the target image (the user's photo, or a frame of the shot) and measure it:

- **Colour:** sample the lit leaves in the target, average them, and set the palette's base so a lit render of the
  plant matches that average (compare the render, not the flat albedo).
- **Leaf shape:** trace one clear leaf's outline from the photo; pick the shape and aspect that fit, count the teeth
  along one side.
- **Leaf size against the plant:** count leaves across the crown in the target; that sets real leaf size.
- If the user supplies one clear photo of a leaf, use it as a form A image ([images.md](images.md#a-one-leaf-filling-the-frame-near-trees-hero-leaves)):
  cut it out and make maps from it with `leaf_maps.py`. That beats any procedural leaf.

## Bark

A Blender procedural material, **baked to images** (Unreal can't read Blender's node graph):

- Base: two scales of noise for colour (grey-brown, a few percent drift); stretched noise **along the branch** for
  the fissures (scale about 1 across, 8–12 along), driving both colour (darker in the fissures) and height; a Voronoi
  layer for plates on species with plated bark (pine, oak), lichen patches as a low-frequency mask with a pale
  grey-green.
- Roughness high (0.8–0.9), slightly lower on the plates.
- Bake albedo, normal and roughness to a tileable square (a plane with the material, baked at 2048; make it seamless
  by baking a texture whose noise is in 4D or wraps), then apply as a tileable on real-scale UVs along each branch.
- Grain runs **along** the branch, never across it.

## Flower heads

A head seen from above (hydrangea, geranium) is many small petals: generate 8–20 petals with `procedural_leaf.py`
(`--shape obovate`, a petal palette, `--veins 0.3`), then model the head as petals on a shallow dome, each petal its own
island, a darker disc at the centre for daisy-like flowers. Vary each petal's tint a little. That reads better than a
painted head on one card.

## In the engine

- Two-sided foliage (or subsurface) shading with the translucency map; roughness from the map; specular low (a lit
  crown going grey-blue under the sky is specular, see [lessons.md](lessons.md#leaf-colour-and-light)).
- Masked with the alpha; the albedo is bled, so mipmaps never show a halo.
- Check from the plant's camera and close up, at rest and moving.

## Checks

- Look at each set of leaves lit (sun from the side and from behind); the translucency should glow, the veins show.
- A crown's mean lit colour against the target's.
- Variety: no two neighbouring leaves the same.
- No visible repetition from the plant's camera.
