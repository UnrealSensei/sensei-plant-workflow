# The plant pipeline

Phase by phase, what the agent does, what each phase produces and what has to be true before the next one. The rules
behind each step are in the topic files linked from it. The whole flow as a picture: [workflow-graph.html](workflow-graph.html).

Contents:

- [The shape of the work](#the-shape-of-the-work)
- [0. Brief and target](#0-brief-and-target)
- [1. Plan: silhouette, attachments, wind system](#1-plan-silhouette-attachments-wind-system)
- [2. Leaf, petal and bark images](#2-leaf-petal-and-bark-images)
- [3. Cut-out and maps](#3-cut-out-and-maps)
- [4. One shoot](#4-one-shoot)
- [5. Shoot test in Unreal](#5-shoot-test-in-unreal)
- [6. Assemble the plant](#6-assemble-the-plant)
- [7. Wind data and export](#7-wind-data-and-export)
- [8. Import into Unreal](#8-import-into-unreal)
- [9. Balance the wind](#9-balance-the-wind)
- [10. Check, review, save](#10-check-review-save)
- [Variations](#variations)

## The shape of the work

**Build one representative piece completely before multiplying it.** Everything that goes wrong with a plant (leaf
colour under the sky, a stalk that reads as a stick, a head that deforms in the wind, a pivot in the wrong place) shows
up on one shoot, lit, in the engine, moving. Fixing it there costs minutes; fixing it on a finished tree means
rebuilding the tree.

Each plant lives in `plants/<plant-id>/`, copied from [`templates/plant/`](../templates/plant/):

```
plants/<plant-id>/
  brief.md        what the plant is, where it lives, its camera and distance, settings overrides, decisions
  log.md          a Current state block at the top (phase, newest .blend, what's in Unreal, open issues), then a dated log
  refs/           the target and any reference photos; refs/README.md says what each is for
  textures/       leaf, petal and bark maps; textures/_source/ keeps the raw generated images untouched
  blend/          <plant-id>_v###.blend, a new version at each phase checkpoint
  export/         the FBX files sent to Unreal and their records
  renders/        check frames, frame pairs, probes, review sheets
```

The **target** is what the plant must look like and how it must move: a reference photo, a frame of the shot it will
live in, or a description. **Unreal** is the final target by default (⚙ `final_target`): the wind is a material effect
that plays there. With `final_target: blender` the plant is built and rendered in Blender, static, and phases 5, 8 and 9
fall away.

## 0. Brief and target

- Copy `templates/plant/` to `plants/<plant-id>/` and fill in `brief.md`: species (or the look, if no species), where
  the plant lives (free-standing, in a pot, on a wall, hanging, ground cover), **its camera and distance** (⚙
  `view_distance`: near, mid, far), size, season and condition, and the settings overrides.
- **The target.** A picture the user brings is used as is. Otherwise, with an image source available, generate one
  ([images.md](images.md#prompts)) and show it to the user (the only time the target is reviewed). For a replacement
  in an existing scene, **capture the existing plant from the shot it lives in**: that frame is the target.
- Note what makes this plant read as itself: the outline of its crown or clump, the gaps, how dense it is, leaf size
  against the plant, colour range, where the flowers sit.
- Decide the route by what the tools allow ([setup.md](setup.md#which-route-the-tools-allow)) and write it in the brief.

**Produces:** `brief.md`, `refs/`. **Gate:** the target is agreed (user, only when the agent made it).

## 1. Plan: silhouette, attachments, wind system

Read [geometry.md](geometry.md) and [wind.md](wind.md).

- **Silhouette:** the trunk or main stems, the outline, and the **gaps** that let sky or wall show through. For a
  replacement, keep the old plant's trunk path, footprint and gaps.
- **Attachments:** where each moving part joins: twig root on a branch, leaf petiole on a twig, flower head on its
  stalk, blade root in the soil, runner on a wall. Each becomes a pivot or a pinned weight.
- **The wind system** ([wind.md](wind.md#pick-the-system-by-what-the-plant-is)), chosen **now**, because it decides
  what data the mesh carries. Write it in the brief with the data it needs.
- **The leaf form** ([images.md](images.md#four-forms)): one leaf filling the frame (hero leaves, near trees), flat-lay
  sheets of cuttings (flowers, street planting, litter), a generated mesh wearing an atlas leaf by leaf (broad-leaved
  potted plants), or modelled blades shaped by a generated blade (grass, weeds).
- **Polygon and texture budget** by distance: near plants realism first; mid plants fewer, larger leaves; far plants
  light card trees, static.

**Produces:** a plan section in `brief.md`: silhouette notes, attachment list, wind system, leaf form, budget.

## 2. Leaf, petal and bark images

Read [images.md](images.md) (and [procedural.md](procedural.md) without an image model).

By `image_source`:

- **marso:** Marso `generate_image` for single leaves and bark swatches; `generate_scene_image` (mode `object`) for
  flat-lay sheets, with a board of crops from the target as the appearance reference.
- **image-ai:** the same prompts through whatever image model the agent can call.
- **procedural:** `scripts/plants/procedural_leaf.py` for leaves, petals and blades; procedural bark baked to images.

Keep every raw image untouched in `textures/_source/`. **Look at each image** before going on: one leaf, whole, plain
background, the right species and season, no shadow cast on the card under it, no lighting gradient across it. A bad
image is regenerated (cheap) before any work goes into it.

**Produces:** raw images in `textures/_source/`. **Loop:** a bad image goes back to be made again.

## 3. Cut-out and maps

- **Cut out** every image (`scripts/plants/cutout.py`, any source): alpha, bled colour, element boxes for sheets.
  Check `<name>_check.jpg`: no background at the edges, no holes, the grid as expected.
- **Grade** a cutting that came back too lime, cream, pale or dark **in the texture** (`--grade`), never in the shader.
- **Maps:** with Marso, `image_material` (`non_tiled`) on the **bled** colour file; otherwise `scripts/plants/leaf_maps.py`
  (normal, roughness, translucency, height). Procedural leaves come with their maps.
- Record each leaf's profile: stem end, tip, length in pixels, and its real length in metres.

**Produces:** `textures/<set>/` with albedo, alpha, normal, roughness, translucency, and the profiles.

## 4. One shoot

Read [geometry.md](geometry.md).

- Build **one shoot** in Blender: a twig with its leaves, a stem with its bloom and leaves, a small tuft. Real size,
  pivots where they attach, every leaf its own island, the real material on it.
- Bake its wind data the same way the whole plant will carry it (a twig pivot and leaf pivots, or the Megascans
  colours, or the head groups).
- Check it in Blender: close-up and side view, leaves curled and angled (not flat), stalks reading as stalks, the
  colour of the lit leaves against the texture.

**Produces:** the shoot in `blend/<plant-id>_v###.blend`.

## 5. Shoot test in Unreal

Read [unreal.md](unreal.md).

- Export the shoot, import it into Unreal with its intended material, wind, scale and lighting.
- Look at it **close up at rest**, then **a short wind cycle** (two frames a couple of seconds apart, or a short clip).
- Fix it here: leaf colour under the sky, translucency, alpha edges, pivots (leaves must stay attached), wind strength.
  Each fix goes back to the step that owns it (images, geometry or wind data).
- **User review: the first shoot**, lit and moving. With `review_mode: stop-all`, wait for an OK.

**Produces:** an approved shoot. **Loop:** fix and test again until it reads right.

## 6. Assemble the plant

- Build the whole plant **from the tested shoot**: vary tilt, twist, size and spacing with a fixed seed. Keep the
  silhouette and gaps from phase 1.
- **Add new parts after the old random draws** so rebuilding doesn't reshuffle the plant.
- Compare the whole silhouette with the target **from its camera**: outline, gaps, density, leaf size. Also look close
  up and from a low angle, where flaws the main view hides show up.

**Produces:** the plant in Blender. **Loop:** silhouette off → adjust and rebuild.

## 7. Wind data and export

Read [wind.md](wind.md).

- Write the wind data for the chosen system on the final mesh: pivots packed into UV1–3
  (`scripts/blender/pivot_pack.py`), Megascans vertex colours (`scripts/blender/megascans_colors.py`), weed root
  weights, head groups and their per-vertex arms, or the custom primitive data values to set on the component.
- **Verify it** before export: masks exact, pinned vertices stationary, UV0 and colours unchanged, the decode error
  below 0.001 cm.
- Export FBX (real scale, Unreal-safe names, vertex colours kept, full-precision UVs). Origin at the attachment point:
  the ground for a free plant, the wall face for a wall plant (x out of the wall), the top for a hanging plant.

**Produces:** `export/<name>.fbx` and a record of its wind data.

## 8. Import into Unreal

Read [unreal.md](unreal.md).

- Import **only the plant's own meshes and materials** (vertex colour import option **Replace** when colours carry
  wind).
- Materials by script: **new private parents and instances**, two-sided foliage (or subsurface) with the
  translucency map, masked with the alpha, the wind Custom node into World Position Offset. **Look at a frame** to
  confirm the shader compiled.
- Nanite on (⚙ `nanite`) with **Preserve Area**; set the max WPO displacement and the bounds from the measured
  largest offset; set custom primitive data on components that need it.
- With Megascans wind, the plant gets a child instance of Fab's foliage material ([megascans.md](megascans.md)).

**Produces:** the plant in the Unreal project, placed in a test level or the target level.

## 9. Balance the wind

- From the **shot camera**, with same-time frozen frames for A/B: less whole-plant sway, more local motion
  (⚙ `wind_balance`). Expose broad and local strength as separate parameters and tune them separately.
- Measure, don't guess: sample vertex motion at fixed times, split it into the part common to the plant and the part
  local to each head or leaf, compare before and after.
- In a live level, change the balance with **level-specific copies** of the wind instances assigned as component
  overrides, so the originals stay as they were.

**Produces:** wind values recorded in `log.md`.

## 10. Check, review, save

Read [checks.md](checks.md).

- Close-up at rest; wind running (a frame pair differs on the plant and not the ground); wind right (roots pinned,
  leaves attached, heads whole, stems clear of a pot rim through the cycle); from the shot camera.
- **User review: the finished plant** in its shot, with a frame pair or short clip of the wind.
- Save the `.blend`, and in Unreal the changed assets and the level. Rewrite the *Current state* block in `log.md`.

**Produces:** the finished plant and its evidence in `renders/`.

## Variations

**A tree** (layered pivot wind): the shoot is a twig with leaves; the plant is a trunk and limbs with twigs placed
along them. Twig pivots at the twig roots, leaf pivots at the petioles; trunk and limbs pinned. Near trees are heavy;
that is fine.

**Flowers** (bloom sway or flower sway): heads on curved stems, two small leaf sprays on each stem's upper half; heads
that must stay whole get bloom sway; hanging racemes swing as pendulums (flower sway). Potted flowers stay inside the
pot's opening through the whole wind cycle.

**Grass and weeds** (root-pinned weed wind, or Megascans wind): modelled blades shaped by a generated or procedural
blade, roots exactly pinned.

**Ground litter** (no wind): fallen leaves, flat grass piles, dry twigs and moss. Static by design. Painted with the
foliage tool or placed.

**Far vegetation** (⚙ `view_distance: far`): light card plants sized from the target's canopy grain, static. Heavy
distant vegetation is pointless.

**Placement pieces:** single leaves, forked sprigs, sparse and dense clusters from the same source as the plant, for
hand placement.

**Editing an existing plant:** do only what was asked, at that scope: the relevant step on the named plant, check only
what changed, re-import only that.

**Megascans wind** (⚙ `megascans_wind`): a plant that follows Fab's Megascans vertex-colour convention runs on Fab's own
foliage material and its global wind ([megascans.md](megascans.md)).

**Without Marso / without an image model:** only phase 2 and 3 change ([images.md](images.md),
[procedural.md](procedural.md)); the rest is the same.

**Blender only** (⚙ `final_target: blender`): no Unreal phases; the plant is built, textured and rendered static in
Blender. The wind data can still be written so the plant is ready for Unreal later.
