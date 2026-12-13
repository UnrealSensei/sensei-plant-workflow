# Unreal: import, materials, live levels, moving plants

Tested on Unreal Engine 5.8 with Lumen, virtual shadow maps and Nanite. The agent drives the editor through the
Unreal MCP server and Unreal Python (remote execution into the open editor), or headless for read-only work.

Contents:

- [Importing a plant](#importing-a-plant)
- [Wind materials by script](#wind-materials-by-script)
- [Nanite and bounds](#nanite-and-bounds)
- [Working in a live level](#working-in-a-live-level)
- [Captures that don't change the scene](#captures-that-dont-change-the-scene)
- [Headless runs](#headless-runs)
- [Moving plants to another project](#moving-plants-to-another-project)

## Importing a plant

- Import **only the plant's own meshes and materials**, by name. A general sync helper that also imports "everything
  missing" is too broad for a live level.
- FBX options: vertex colour import **Replace** when colours carry wind; normals and tangents imported; no automatic
  material creation when materials are built by script; combine meshes off.
- Normal maps: tick **Flip Green Channel** on each normal texture (the workflow writes green-up). Alpha and
  translucency textures: no sRGB on the alpha.
- Put the plant in a test level first (a ground plane, a sky, a directional light): the shoot test and the first look
  never happen in someone's working level.

## Wind materials by script

- **New private parents and instances** for every new wind material; never edit a shared parent to test wind.
- After reparenting an existing look onto a wind parent, **copy the instance's textures, scalars, vectors and static
  switches** onto the new instance so the appearance doesn't change.
- **Custom node:** paste the shader from [`../shaders/`](../shaders/README.md), name its inputs exactly as the code uses
  them (`P`, `Origin`, `Color`, `UV`, `Time`/`Seconds`, the parameters), output `float3` into World Position Offset, and
  keep the freeze input (`OverrideTime` / `SampleTime`, −1 = live).
- In Unreal's Python graph API, unary nodes (Sine, Saturate, ComponentMask) take the empty input name `""`. **A wrong
  input name compiles to the default checkerboard material and the asset still "exists"**: after building any
  material, check it compiled and **look at a frame**.
- Foliage shading: two-sided foliage (or subsurface) with the translucency texture as subsurface colour, masked with
  the alpha, specular low.

## Nanite and bounds

- ⚙ `nanite: on`: Nanite on every foliage mesh, **Shape Preservation: Preserve Area** (or small leaves erode at
  distance), at most four UV channels.
- Measure the largest WPO on the real mesh (sample the shader's offset over a cycle on the mesh's vertices, in Python)
  and set the material's **Max World Position Offset Displacement** and the component **bounds scale** from it with a
  margin.
- ⚙ `nanite: off` gives classic meshes; then the four-UV limit doesn't apply but the WPO bounds still do.

## Working in a live level

- **The user may be working in the editor while the agent runs.** Re-read actor transforms right before writing; if one
  changed since the inventory, the user moved it: keep their change and skip that actor.
- A request to make a variant is not a request to swap placed actors. New plants go into the project (and a showcase
  or "zoo" area if the project has one); the user places them unless asked otherwise.
- Replacing placed plants: keep each actor's transform and the old assets; swap only what was named.
- Save after each task: the changed assets and the level.

## Captures that don't change the scene

- `get_editor_property('settings')` on a post-process volume returns a **reference**: copy it with `.copy()` before a
  temporary override, and compare every volume's full `export_text()` before and after. Checking actor transforms
  alone doesn't protect lighting.
- Quick captures are **motion-blurred** right after the camera jumps: capture each pose three or four times and keep
  the last, or turn `r.MotionBlurQuality` off for the capture and restore its value after.
- For A/B, freeze the wind (`OverrideTime` / `SampleTime`) at the same values for both settings.

## Headless runs

`UnrealEditor-Cmd.exe <project>.uproject -run=pythonscript -script=<script.py> -unattended -nop4 -nosplash -NullRHI -stdout`,
with `EditorLoadingAndSavingUtils.load_map()` and the `EditorActorSubsystem`. Read-only inventories this way never
touch the open editor. Don't run it on a project that is open in the editor for anything that writes.

## Moving plants to another project

What it takes to hand a set of finished plants to another project, with their wind intact:

1. **Inventory placed actors, not meshes.** The level holds what was approved: component materials, custom primitive
   data and transforms live on actors.
2. **Close the dependencies over the materials the components actually render with**, not only over the meshes: wind
   instances used only as level overrides are referenced by nothing else (20 were missed the first time this was done).
   `AssetRegistry.get_dependencies()` with hard and soft references, recursively.
3. **Copy packages with their paths unchanged** (`.uasset`, `.uexp`, `.ubulk`), as Migrate does, so nothing needs
   redirectors. Move or rename inside the editor afterwards, never in the file system.
4. **Copy the custom primitive data** with the transforms and set it again on the new components: flower and bloom wind
   depend on it.
5. **Painted foliage** isn't in the actor list: copy the foliage types, or place mesh copies.
6. **Plugins** the materials need (Marso's base material, if used, needs the Marso Unreal plugin), Python and Editor
   Scripting to rerun scripts, Niagara for falling leaves.
7. **Fab base:** the user downloads their own Megascans plant in the new project ([megascans.md](megascans.md)); never
   copy Fab content into anything shared.
8. **Project settings** that change the look (Lumen, virtual shadow maps, ray tracing, Substrate) go with it; remove
   any tokens from copied config.
9. **Verify:** every component has a real material (none fell back to the default or the world grid), custom data where
   expected, wind running in a frame pair, the level saved.
