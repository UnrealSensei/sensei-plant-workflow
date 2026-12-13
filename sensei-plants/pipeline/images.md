# Leaf, petal and bark images

How every leaf, petal, blade and bark surface gets its texture, from any of the three sources. The geometry that wears
them is in [geometry.md](geometry.md); without any image model, read [procedural.md](procedural.md) too.

Contents:

- [Three sources](#three-sources)
- [Four forms](#four-forms)
- [Prompts](#prompts)
- [Looking at an image before using it](#looking-at-an-image-before-using-it)
- [Cut-out, bleed and grade](#cut-out-bleed-and-grade)
- [Maps](#maps)
- [Bark and stems](#bark-and-stems)
- [Rules for every texture](#rules-for-every-texture)

## Three sources

⚙ `image_source` (default `auto`) picks one per plant; `auto` takes the first that is available, in this order.

| Source | Available when | Images come from | Maps come from |
| --- | --- | --- | --- |
| `marso` | The Marso Blender add-on is installed and signed in (⚙ `use_marso`) | Marso `generate_image` (single leaves, bark), `generate_scene_image` mode `object` (flat-lay sheets, with an appearance reference) | Marso `image_material` (`non_tiled` for a leaf, `make_tileable` for bark) on the bled cut-out; Marso PBR on a generated mesh |
| `image-ai` | The agent can call an image model itself: Nano Banana (Gemini image) in Google Antigravity, GPT image, an image-generation MCP server, a local model | That tool, with the [prompts](#prompts) below | [`scripts/plants/leaf_maps.py`](../scripts/plants/leaf_maps.py) on the bled cut-out; bark made seamless in Blender or by script |
| `procedural` | No image model at all (the agent on its own) | [`scripts/plants/procedural_leaf.py`](../scripts/plants/procedural_leaf.py); bark from a Blender procedural shader baked to images ([procedural.md](procedural.md)) | The same script; the bake |

**Images the user supplies always win**: their photos or scans are cut out and used like generated images.

Everything after the maps is the same for every source. The agent states the source in the plant's `brief.md` and in
its setup report, and never installs Marso or creates an account for the user.

**Using another image model.** Save each result into the plant's `textures/_source/` with the prompt next to it
(`<name>.prompt.txt`). Ask for a square image at the tool's largest size (2048 px where it allows; 1024 is the
minimum that works for a leaf). If the tool can take a reference image, give it a board of crops from the target,
as Marso's appearance reference would be: it keeps colour and species far closer than words.

## Four forms

Pick by what the plant needs ([PIPELINE.md, phase 1](PIPELINE.md#1-plan-silhouette-attachments-wind-system)).

### A. One leaf filling the frame (near trees, hero leaves)

One leaf on a plain background filling most of a square image. That gives far more pixels per leaf than spreading
thousands of leaves over one atlas. Keep a **separate linear alpha** so the serrations survive. Make 3–6 different
leaves (shape, size, colour, a blemish or two) and spread them over the plant: **every leaf of a plant reuses a few
images, and their UV islands overlap on purpose**. So never run a whole-plant Retexture or repack the leaves into one
unique atlas: it destroys exactly that.

The leaf's curl, midrib bend and outline are **geometry**; the normal map carries only the fine veins.

### B. Flat-lay sheets of cuttings (flowers, street planting, litter)

Six cuttings laid flat on a plain mid-grey card in a 3 × 2 grid, photographed from above: flower heads, stems with
leaves, sprigs, fallen leaves. Each cutting becomes a card (or a few) on the plant ([geometry.md](geometry.md#cards-for-flowers-and-small-planting)).

- With Marso, pass a board of crops of the target as the **appearance reference at 2048 px**; without one,
  `generate_scene_image` returns a 1024 px cut-out.
- Each cutting has a **life length** (a flower head 0.17 m, a hanging raceme 0.42 m, a fallen leaf 0.07 m) and its stem
  end position in its box: the cut-out records the box and stem end, the brief records the life length.
- A sheet doesn't always come back in the grid asked for. `cutout.py --sheet 3x2` finds the cuttings wherever they
  are and says when the count differs; check `<name>_check.jpg`.

### C. A generated mesh wearing an atlas leaf by leaf (broad-leaved potted plants)

When a 3D-generated plant (⚙ `use_3d_generation`: Tripo through Marso, or a generator the user has) has the right
form but mushy leaves, keep its form and give each leaf a sharp atlas leaf:

- Split the mesh into leaves. A generator fuses leaves at the foot (22 leaves came back as 17 pieces once). A tip is a
  maximum of geodesic distance from the piece's foot, more than 0.35 of the piece's length out and at least 5 cm
  from a longer tip; each tip's shortest path to the foot stands in for the midrib; each face goes to the nearest path.
- Measure each atlas leaf from its alpha: midline and half-width from stalk end to tip.
- Give every vertex a place along its leaf (geodesic distance from the foot) and across it (offset from the midrib
  over the local half-width), and map that onto an atlas leaf: stalk onto stalk, blade onto blade, the outline at
  0.9 of the atlas leaf's width so the alpha test never cuts the mesh's own edge.
- Choose the atlas leaf per mesh leaf by the generator's own colour, so yellowed and pale leaves stay where they were.
  A distinctive atlas leaf (a pale centre band) used on many leaves reads as a pattern: use marked images once, spread
  the plain ones.

### D. Modelled blades shaped by a generated blade (grass, weeds)

Each modelled blade's width follows the measured profile of an image blade (from a sheet, or `procedural_leaf.py
--shape linear`), scaled to a real width, with a shallow V crease and a twist; its UVs land inside that blade's alpha.
Lean and spread set the footprint: leaning blades to 48° made a tuft wider than the plant it was meant to halve.

## Prompts

Fill in the brackets. The same prompts work in Marso and in other image models; keep the plain background and the
even light, which make the cut-out clean and keep shading out of the albedo.

**One leaf (form A):**

> A single fresh [species] leaf, top side up, lying perfectly flat, photographed straight down, filling most of the
> square frame, stem end at the bottom and tip at the top, on a plain uniform mid-grey background. Soft even diffuse
> light, no shadow under the leaf, no reflections, sharp focus, true natural colour, botanical scan. [season and
> condition: e.g. mid-summer, healthy, a few small blemishes]

For variants ask for the same leaf "a little smaller and more yellow", "with a torn edge", "younger and lighter".

**Flat-lay sheet (form B):**

> Six [species] cuttings laid flat on a plain mid-grey card in a 3 by 2 grid, each cutting separate with space around
> it, each with its stem end pointing down, photographed straight down. [what each cutting is: e.g. three flower
> heads with a short stalk, two stems with leaves, one bud]. Even diffuse light, no cast shadows, sharp focus, true
> colour, botanical flat-lay scan.

On white paper instead of grey, cut out with `--card white` (blue-deficit rule); it fails for blue flowers, so use grey
for those.

**Flower head from above (bloom on a dome card):**

> One [species] flower head seen from directly above, filling the frame, on a plain mid-grey background, even diffuse
> light, no shadows, sharp focus, true colour.

**Grass blade (form D):**

> A single [grass species] blade lying perfectly flat and straight, base at the bottom and tip at the top, filling the
> frame top to bottom, on a plain mid-grey background, even diffuse light, no shadows, sharp focus.

**Bark swatch:**

> Seamless tileable [species] bark texture, about [width] wide, photographed straight on, even diffuse light, no
> shadows or highlights, sharp focus, true colour.

**Target concept (only when the user brought no picture):**

> A photograph of a [species] [tree / shrub / potted plant] [where: in a cobbled street, against a stone wall, in a
> terracotta pot], [season, light], [camera: eye level, 3 m away], realistic, natural light.

## Looking at an image before using it

Look at each image before any work goes into it. Make it again (cheap) when:

- it holds more than one leaf (form A), or the leaf is cut off by the frame;
- the background isn't plain, or has a cast shadow or a gradient strong enough to read as light on the leaf;
- the leaf is curled or lit from one side (its shading would end up in the albedo);
- the species, season or colour is off against the target;
- a sheet's cuttings overlap each other.

## Cut-out, bleed and grade

[`scripts/plants/cutout.py`](../scripts/plants/cutout.py), for images from any source:

1. **Card estimate:** a wide blur of pixels that are surely card, so a gradient or soft shadow on the card is followed.
2. **Plant or card:** a pixel is plant when its colour is far enough from the card estimate. A darker pixel with no
   colour of its own is **card in shadow**, not plant. Near black, colour is noise, so it counts only in proportion to
   brightness (a leaf on black comes out clean). For a white card the **blue-deficit** rule works: a leaf has less
   blue than red and green; paper and its shadow don't.
3. Holes filled, specks dropped, the edge anti-aliased.
4. **Bleed** the nearest plant colour into every transparent pixel, so no card shows at an edge or in a mipmap.
5. **Grade** a cutting that came back too lime, cream, pale or dark with its own linear multiplier
   (`--grade 4:0.9,0.95,1.1`), **in the texture, never in the shader**, so every engine gets the same albedo.

Make every other map from the **bled** colour file, never from a first cut that still contains card: maps made from it
carry the card's shading.

## Maps

- **Marso:** `image_material` (`non_tiled`) on the bled colour file gives normal and roughness. Keep the separate
  alpha.
- **Without Marso:** [`scripts/plants/leaf_maps.py`](../scripts/plants/leaf_maps.py) on the bled file: `--delight`
  takes out slow light and shade an image model painted in; veins come from a high-pass of the brightness (sunk on the
  top side, `--veins raised` for an underside); roughness follows them a little; the translucency colour is the albedo
  made brighter and yellower, darker on the veins. Glossy leaves (ivy, laurel): `--rough 0.35`.
- Normal maps are written green-up (OpenGL, Blender). **Unreal expects green-down**: tick *Flip Green Channel* on the
  texture.
- Texture sizes: a near hero leaf 1024–2048 per leaf image; sheets 2048; mid plants 1024; far cards 512–1024.

## Bark and stems

- Bark is a **tileable** material on real-scale UVs along the branch (grain along the piece, never across it). Marso
  `image_material` with `make_tileable`, or a seamless image by other means, or a procedural bark baked to images
  ([procedural.md](procedural.md#bark)).
- Thin stems under flower heads read as stems when mapped on a strip of **even mid-green leaf tissue**; mapped on a
  leaf's own yellow stalk they read as sticks.

## Rules for every texture

- **No baked shadow or ambient occlusion in an albedo.** Leaves and ground with painted-in shading look wrong under
  real light. Judge swatches lit in the engine, never flat.
- A separate, linear, anti-aliased **alpha**; the colour **bled** past it.
- **Every leaf different enough**: several images per plant, spread so neighbours differ; a marked leaf used once.
- Check a crown's mean colour in a lit render against the texture's before touching the albedo: a crown that goes
  grey-blue under the sky is usually specular, not colour ([lessons.md](lessons.md#leaf-colour-and-light)).
- Keep raw images untouched in `textures/_source/`, with the prompt or the script settings that made them.
