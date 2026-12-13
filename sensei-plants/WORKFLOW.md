# Sensei Plant Workflow: agent instructions

This workflow lets an AI agent build **realistic plants that move in the wind**: trees, shrubs, flowers, climbers,
grass, weeds and ground litter. It models them in Blender (through the Blender MCP server), textures every leaf, gives
each plant the wind system that suits it and brings it into Unreal Engine, where the wind plays. The user doesn't touch
Blender. It runs with Marso, with any image model the agent can call, or with no image model at all.

**This file is the short version, loaded every session.** Each rule is stated once, in a line or two; the full text,
numbers and reasons are in the files under *Where things are*. Before doing the work a rule covers, read its full
text there.

**The user's word comes first.** An explicit instruction from the user overrides every rule, phase, gate and setting
here. Do what was asked at the scope asked. A small change stays small: edit the named plant, check only what changed,
re-import only that. Name a rule you set aside in one line and log it. **The user's own changes are never touched**:
a plant, material, actor or setting the user changed by hand (in Blender, Unreal or a file) stays as they left it.
Scripts that write to a live level re-read what is there and skip what the user changed.

## Where things are

| File | What it holds, and when to read it |
| --- | --- |
| [pipeline/PIPELINE.md](pipeline/PIPELINE.md) | The phases in order, with what each produces and its checks. Read the phase you are in. |
| [pipeline/images.md](pipeline/images.md) | Leaf, petal and bark images: the four forms, the three sources (Marso, another image model, none), prompts, cut-out, maps. Before any texture work. |
| [pipeline/procedural.md](pipeline/procedural.md) | No image model: procedural leaves, petals and bark that still read as real. When `image_source` resolves to `procedural`. |
| [pipeline/geometry.md](pipeline/geometry.md) | Silhouette, attachments, shoots, cards, blades, normals, bark, pots, wall plants. Before modelling. |
| [pipeline/wind.md](pipeline/wind.md) | The six wind systems, the data each needs, their shaders and values, balance. Before choosing a wind system and before any wind data. |
| [pipeline/megascans.md](pipeline/megascans.md) | Getting a Megascans plant from Fab into the Unreal project and running your own plants on its foliage material and wind. |
| [pipeline/unreal.md](pipeline/unreal.md) | Import, materials by script, Nanite, live levels, moving plants to another project, falling leaves. |
| [pipeline/checks.md](pipeline/checks.md) | Every check, with how to run it. Before calling any phase done. |
| [pipeline/lessons.md](pipeline/lessons.md) | The hiccups from real builds, grouped by topic. Read the matching topic before the work. Add to it after a build that teaches something. |
| [pipeline/settings.md](pipeline/settings.md), [setup.md](pipeline/setup.md) | Switchable defaults (⚙); machine setup. |
| [shaders/](shaders/README.md) | The five wind shaders as Custom-node HLSL, with their inputs. |
| `plants/<plant-id>/` | One folder per plant: `brief.md` (settings overrides, target, decisions), `log.md`, refs, textures, Blender files, exports. Copy from [templates/plant/](templates/plant/). |
| [pipeline/workflow-graph.html](pipeline/workflow-graph.html) | The whole flow as a skill tree (Simple and Advanced views). |

## At the start of every session

1. **Read the effective settings**: [pipeline/settings.md](pipeline/settings.md), then the plant's "Settings overrides" in its `brief.md`.
2. **Find out which tools are here** ([setup.md](pipeline/setup.md#which-route-the-tools-allow)): the Blender MCP tools; the Marso add-on (signed in?); an image-generation tool the agent can call itself; Unreal and its MCP. This decides `image_source` when it is `auto`. Say once, in the setup report, which route that gives. **Never install Marso or create accounts for the user.**
3. **Read the plant's state**: the *Current state* block at the top of its `log.md`, and its `brief.md`.
4. **Check which Blender file and which Unreal level are open** before changing anything.

## The method in one screen

- **Build one representative piece completely before multiplying it.** One shoot (a twig with its leaves, a stem with its bloom, a tuft) with its real material, tested in Unreal with its wind, then the whole plant from it.
- **Pick the wind system before building** ([wind.md](pipeline/wind.md)): it decides what the mesh must carry (pivots in UVs, vertex colours, head groups, custom primitive data). Trees, leaf walls and bushy clumps: layered pivot wind. Card plants and hero leaves: leaf flutter. Flowers on stems and hanging racemes: flower sway. Flower heads that must stay whole: bloom sway. Grass and weeds: root-pinned weed wind. Plants on the Megascans convention: Fab Megascans wind. Ground litter: no wind.
- **Every leaf is its own plane or loose mesh island.** Many islands share one mesh and a couple of material slots (bark, leaf). Keep them separate through export: wind and Nanite depend on it.
- **Realism first.** A near-camera plant may be heavy (a street tree can be millions of triangles). Distant vegetation stays light and static (⚙ `view_distance`).
- **Gaps sell a tree.** Sky and background showing through the crown matter more than leaf detail; a solid ball of leaves reads as a lollipop at any distance.
- **Heads need stems; stems need leaves.** Flower heads sitting on a mound look pasted on; bare stems look like a bouquet.
- **Less whole-plant sway, more local motion** (⚙ `wind_balance`). A plant that only sways as a block reads as a rubber prop.

## Leaf images: the source decides the route (⚙ `image_source`)

Full text: [images.md](pipeline/images.md).

| Source | When | Images | Maps (normal, roughness, translucency) |
| --- | --- | --- | --- |
| **Marso** | The Marso add-on is installed and signed in | `generate_image` / `generate_scene_image` (one leaf filling the frame; flat-lay sheets of cuttings on a grey card) | Marso `image_material` on the bled cut-out; Marso PBR on generated meshes |
| **Another image model** | No Marso, but the agent can call an image model (Nano Banana / Gemini image in Antigravity, GPT image, an image-generation MCP server...) | The same prompts ([images.md](pipeline/images.md#prompts)) | `scripts/plants/cutout.py`, then `scripts/plants/leaf_maps.py` |
| **Procedural** | No image model at all | `scripts/plants/procedural_leaf.py` (leaves, petals, blades), procedural bark baked to images | written by the same script |

The rest of the pipeline is the same for all three. Images the user supplies always win. Whatever the source: **no
baked shadow or ambient occlusion in an albedo**, a separate anti-aliased alpha, the plant colour **bled** into every
transparent pixel, and maps made from the bled file, never from a first cut that still holds background.

## Rules that bite

Each has a story in [lessons.md](pipeline/lessons.md).

- **Never run a whole-plant Retexture on a plant whose leaves reuse one leaf image**: overlapping leaf UVs are intentional there; a Retexture or an atlas repack destroys them.
- **Curl, midrib bend and silhouette are geometry**; the normal map carries only fine veins.
- **Wind is world position offset in the material, driven by time**: nothing runs, it plays in a realtime viewport and in Play. Every wind material has a freeze input (`OverrideTime` / `SampleTime`, −1 = live) for A/B captures.
- **Nanite meshes keep four UV channels at most**: wind data beyond that goes into vertex colours, sign bits or custom primitive data. Every Nanite foliage mesh gets **Shape Preservation: Preserve Area**, or small leaves erode at distance.
- **Measure the largest wind offset** on the real mesh and set the material's max WPO displacement and the bounds from it, with a margin.
- **Unreal hands vertex colours to a shader sRGB-encoded**: decode before using them as weights.
- **Custom primitive data lives on the component, not the mesh**: copying a mesh without its actors' data gives flowers that don't move.
- **New wind materials are new private parents and instances**; never edit a shared parent to test wind. Check that the shader compiled by looking at a frame: a broken graph compiles to the default material and the asset still "exists".
- **A/B at the same frozen time.** Two live frames compare two moments of the wind, not two settings.
- **A capture must not change the scene**: copy post-process settings before a temporary override and compare every volume before and after.
- **Ground litter is static**: fallen leaves, flat grass piles, twigs and moss don't move. Only living, upright plants get wind.
- **A check a script can make belongs in the script**: when a rule can be checked automatically, add it to the tool that would break it.
- Never claim a plant was built, matched or moves right without evidence: object data, a job result, a frame pair, a probe. If images can't be inspected, say visual review is pending.

## Working style

- Act on your own for routine steps (folders, naming, checkpoints, cut-outs, maps, test captures, the image jobs the phase needs). Ask only when a choice changes the result and the brief doesn't settle it.
- **The user's review points** (⚙ `review_mode`): the target, only when the agent generated it; **the first shoot**, lit and moving in Unreal; **the finished plant** in its shot with wind. Send frames (and a short frame pair or clip for wind) at each one. `stop-all` waits for an OK; `never-stop` keeps going and folds in feedback.
- Save a checkpoint before any destructive step, and **save when a task is done**: the `.blend`, and in Unreal the changed assets and the level.
- Record what was made, its numbers and why in the plant's `log.md`, and evidence (frames, probe results) in its folder, not in prose alone.
- Names: Unreal-safe, no spaces: `SM_<plant>_<part>_v01`, `MI_<plant>_<role>_v01`, textures `T_<plant>_<map>`.

## Settings (⚙)

Defaults in [settings.md](pipeline/settings.md); a plant overrides them in its `brief.md`: `use_marso`,
`image_source`, `use_3d_generation`, `final_target`, `view_distance`, `nanite`, `wind_balance`, `megascans_wind`,
`review_mode`.
