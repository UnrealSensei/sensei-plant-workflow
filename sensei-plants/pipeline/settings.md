# Settings (switchable)

Project-wide defaults for the choices that can be switched. **To change one for a single plant**, add it under
"Settings overrides" in that plant's `brief.md`, or just tell the agent. To change the project default, edit the value
here. On the workflow page, cards that depend on a setting show **⚙ setting_name** under their title.

| Setting | Default | Options | Notes |
| --- | --- | --- | --- |
| `use_marso` | `auto` | `auto` · `on` · `off` | Whether the Marso Blender add-on is used. **auto:** on when it is installed and signed in, off when it isn't. The agent never installs it, creates an account or asks the user to get one: when it's missing, it says once that the workflow runs without Marso, and carries on. **on:** Marso for images, maps and generated meshes. **off:** never, even when installed. |
| `image_source` | `auto` | `auto` · `marso` · `image-ai` · `procedural` | Where leaf, petal and bark images come from ([images.md](images.md#three-sources)). **auto:** Marso if `use_marso` is on; else an image model the agent can call itself (Nano Banana / Gemini image, GPT image, an image MCP server); else procedural. **marso**, **image-ai**, **procedural:** that source only. Images the user supplies always win. |
| `use_3d_generation` | `auto` | `auto` · `off` | Image-to-3D for broad-leaved plants whose form is hard to model ([images.md, form C](images.md#c-a-generated-mesh-wearing-an-atlas-leaf-by-leaf-broad-leaved-potted-plants)). **auto:** used when a generator is available (Tripo or Hunyuan through Marso, or one the user has) and the plant suits it. **off:** every plant is modelled. Trees, grass and fine forms are always modelled. |
| `final_target` | `unreal` | `unreal` · `blender` | **unreal:** built in Blender, finished and moving in Unreal (the wind is an Unreal material effect). **blender:** built, textured and rendered static in Blender; the Unreal phases are skipped (the wind data may still be written for later). |
| `view_distance` | `near` | `near` · `mid` · `far` | How close the camera gets. **near:** every leaf its own island, curled, realism first. **mid:** fewer, larger leaves or small sprigs. **far:** light card plants, static. Set per plant. |
| `nanite` | `on` | `on` · `off` | **on:** Nanite on every foliage mesh with Shape Preservation: Preserve Area, at most four UV channels, WPO bounds measured. **off:** classic meshes. Unreal's dedicated Nanite Foliage system isn't used either way. |
| `wind_balance` | `local` | `local` · `broad` | **local:** gentle shared sway, stronger motion of each leaf and head (reads as wind). **broad:** the plant sways more as a whole (strong gusts, a storm). |
| `megascans_wind` | `auto` | `auto` · `off` | Running plants on Fab's Megascans foliage material and global wind ([megascans.md](megascans.md)). **auto:** when the Megascans base is in the Unreal project and the plant suits it (generated broad-leaved plants, grass clumps, weeds). **off:** the workflow's own wind shaders only. |
| `review_mode` | `stop-all` | `stop-all` · `never-stop` | **stop-all:** wait for the user's OK at the first shoot and at the finished plant (and at the target, when the agent made it). **never-stop:** run end to end, still sending frames at each review point, and fold in feedback when it arrives. |
