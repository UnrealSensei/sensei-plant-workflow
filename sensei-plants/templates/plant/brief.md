# <plant-id>: <Title>

## What it is
- **Plant:** <species, or the look if no species: e.g. a lime tree, a hydrangea in a pot, a tuft of dry grass>
- **Where it lives:** free-standing | in a pot (<pot inside opening, cm>) | on a wall | hanging | ground cover
- **Camera and distance** (⚙ `view_distance`): near | mid | far · <the shot it lives in, or a description>
- **Size:** <height × spread, m> · **Season and condition:** <e.g. mid-summer, healthy, a few yellowing leaves>
- **What makes it read as itself:** <outline, gaps, density, leaf size against the plant, colour range, where the flowers sit>

## Target
- **Target image:** `refs/target.png` · source: user image | frame of the existing shot | generated (user approved <date>)
- **Other references:** `refs/README.md`

## Route (resolved at the first session; see sensei-plants/pipeline/setup.md)
- **Images** (⚙ `image_source`): marso | image-ai (<which model>) | procedural · user images: <none / which>
- **Leaf form:** A one leaf per image | B flat-lay sheets | C generated mesh wearing an atlas | D modelled blades
- **3D generation** (⚙ `use_3d_generation`): <no / which parts, which generator>
- **Final target** (⚙ `final_target`): unreal | blender · Unreal project: <path or none>

## Plan
- **Silhouette and gaps:** <trunk or main stems, outline, where sky or wall shows through>
- **Attachments:** <twig roots on limbs, petioles on twigs, heads on stalks, roots in soil, runners on the wall>
- **Wind system:** layered pivot | leaf flutter | flower sway | bloom sway | root-pinned weed | Megascans | none
- **Wind data on the mesh:** <pivots in UV1-3 | vertex colours | head groups | custom primitive data indices and values>
- **Budget:** <leaf count, triangles, texture sizes>

## Settings overrides
<only the settings this plant changes, e.g. `review_mode: never-stop`>

## Decisions
<dated one-liners: what the user decided and why>
