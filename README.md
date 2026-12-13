# Sensei Plant Workflow

A workflow that lets an AI coding agent build **realistic plants that move in the wind**: street trees, hedges, leaf walls, potted flowers, climbers, grass, weeds and ground litter. The agent models them in Blender through the Blender MCP server, textures every leaf, gives each plant the wind system that suits it and brings it into Unreal Engine, where the wind plays in the viewport and in Play. You don't touch Blender.

It runs three ways, depending on the tools you have:

- **With [Marso](https://marso.app/plugins/blender)** (optional): Marso paints the leaves, petals and bark, makes their maps and can generate broad-leaved plants from an image.
- **With any other image model the agent can call**: Nano Banana (Gemini image) in Google Antigravity, GPT image, an image-generation MCP server. Same prompts; cut-out and maps are made by script.
- **With no image model at all** (the agent on its own): a script draws the leaves, petals and blades, with real vein structure, tone drift, edge wear and serration, and writes every map. Bark is procedural, baked to images.

The agent checks which tools are there at the start of a session and says which route it takes. It never installs anything or creates accounts for you.

It installs into your own project folder, empty or not, and never removes or replaces anything already there: see [Installing it into your project](#installing-it-into-your-project).

![The workflow page, Simple view](sensei-plants/pipeline/graph-assets/overview.jpg)

**See the whole flow:** [open the workflow page](https://unrealsensei.github.io/sensei-plant-workflow/sensei-plants/pipeline/workflow-graph.html) in your browser, or open [`sensei-plants/pipeline/workflow-graph.html`](sensei-plants/pipeline/workflow-graph.html) from your project (it works offline). The **Simple** view shows the main path. **Advanced** shows every step, the six wind systems, the fallbacks and settings, and the **Tools** switches show the route the agent takes without Marso, without any image model, or without 3D generation. Click a card for its details.

## How it works

1. **You describe the plant**, with a photo or a frame of the shot if you have one. If the agent paints the target picture, you pick it.
2. **It plans the plant**: silhouette and gaps, where leaves and heads attach, how close the camera gets, and which wind system it needs. The wind system decides what the mesh must carry.
3. **It makes the leaf, petal and bark images** from the source the tools allow, cuts them out cleanly with the colour bled into the edges, and makes normal, roughness and translucency maps.
4. **It builds one shoot completely**: a twig with its leaves, a stem with its bloom, a tuft of blades, with its real material and wind data, and tests it lit and moving in Unreal. This is where leaf colour, pivots and stalks get fixed, while it costs minutes.
5. **It assembles the whole plant** from the approved shoot, keeping gaps open so it never reads as a solid ball.
6. **It writes the wind data, exports, imports into Unreal and balances the wind**: gentle whole-plant sway, livelier motion of each leaf and head, measured with probes and compared at the same frozen moment.

| Wind system | For | What the mesh carries |
| --- | --- | --- |
| Layered pivot wind | Trees, hedges, leaf walls | Twig and leaf pivots packed into three UV channels |
| Leaf flutter | Card plants, hero leaves | Nothing beyond the leaf's UV |
| Flower sway | Flowers on stems, hanging racemes | Per-flower timing in custom primitive data |
| Bloom sway | Flower heads that must stay whole | One pivot per head |
| Root-pinned weed wind | Grass and weeds | A bend weight in a vertex colour |
| Megascans wind | Plants on Fab's Megascans foliage material | The Megascans vertex-colour convention |
| None | Ground litter: fallen leaves, moss, twigs | Static by design |

The shaders are in [`sensei-plants/shaders/`](sensei-plants/shaders/README.md) as Unreal Custom-node HLSL, with their inputs and tested values. The hiccups from real builds, and what fixed them, are in [`sensei-plants/pipeline/lessons.md`](sensei-plants/pipeline/lessons.md).

By default it stops twice for your review: **the first shoot**, lit and moving, and **the finished plant** in its shot (plus the target picture, when the agent made it). Tell it not to stop (`review_mode: never-stop`) and it runs end to end, sending frames at each point. Whatever you tell it in chat overrides any rule in here.

The full guide is [`sensei-plants/pipeline/PIPELINE.md`](sensei-plants/pipeline/PIPELINE.md). The rules are in [`sensei-plants/WORKFLOW.md`](sensei-plants/WORKFLOW.md), the short version the agent loads every session.

## What you need

| | |
| --- | --- |
| **An AI coding agent** that can use MCP servers and run scripts | Claude Code loads the rules through `CLAUDE.md` (`@sensei-plants/WORKFLOW.md`). Codex, Antigravity and other agents are pointed to them from `AGENTS.md`. |
| **Blender 5.2 or newer** with the official Blender MCP server | How the agent builds the plants |
| **Python 3.10+ with numpy and Pillow** | The image scripts: cut-out, maps, procedural leaves |
| **Unreal Engine 5** (tested on 5.8) with Python remote execution | Where the plants move. Without it, plants can be finished as static Blender renders (`final_target: blender`). |
| *Optional:* **the [Marso](https://marso.app/plugins/blender) Blender add-on** and an account | Leaf and bark images, maps, image-to-3D. Used only when it's installed and signed in. |
| *Optional:* **an image model the agent can call** | Leaf images without Marso |
| *Optional:* **a Megascans plant from [Fab](https://www.fab.com/)** in your Unreal project | Fab's foliage material and global wind (`megascans_wind`). You add it yourself; the agent never downloads it, and nothing from Fab is part of this repository. |
| *Optional:* Git and Git LFS | Versioning `.blend` files, textures and exports |

Step-by-step setup, and how the agent decides the route: [`sensei-plants/pipeline/setup.md`](sensei-plants/pipeline/setup.md). All switchable settings: [`sensei-plants/pipeline/settings.md`](sensei-plants/pipeline/settings.md).

## Quick start

1. [Install the workflow into your project folder](#installing-it-into-your-project) and follow [`sensei-plants/pipeline/setup.md`](sensei-plants/pipeline/setup.md).
2. Open the project folder in your agent (a new session, so `CLAUDE.md` loads), with Blender running and its MCP server on.
3. Describe the plant, for example: *"A young linden street tree, seen from the pavement, moving gently in the wind."* Add a photo if you have one.
4. The agent creates `plants/<plant-id>/` from [`sensei-plants/templates/plant/`](sensei-plants/templates/plant/): the brief, the log, the target, textures, Blender files, exports and check frames. It then works through the phases and comes back to you at each review point.

Settings such as `view_distance`, `wind_balance`, `nanite`, `final_target` and `image_source` have defaults in [`settings.md`](sensei-plants/pipeline/settings.md). Change them for one plant in its `brief.md`, or just tell the agent.

## Installing it into your project

Start from your project folder. It can be empty or already hold your own files: **nothing in it is removed or replaced.** The easiest way is to open the folder in your agent, paste this repository's link and say *"install this"*. The agent then runs these steps (or run them yourself from the project folder):

```
git clone --depth 1 https://github.com/UnrealSensei/sensei-plant-workflow.git <temporary folder>
python <temporary folder>/sensei-plants/scripts/install.py .
```

Then delete the temporary folder and start a new agent session in the project folder. The installer prints what it added and what it left alone.

What ends up in your project:

```
your-project/                   everything already here stays as it is
  CLAUDE.md                     yours, with one marked block added: @sensei-plants/WORKFLOW.md (created if missing)
  AGENTS.md                     created with a pointer if missing; an existing one is left untouched
  .gitignore, .gitattributes, .ignore       one marked block added to each (created if missing)
  sensei-plants/                the workflow: rules (WORKFLOW.md), pipeline/, scripts/, shaders/, templates/, the workflow page
  plants/<plant-id>/            one folder per plant
```

- **Your files win.** A file that's already there is never replaced; the installer only appends its own marked block to `CLAUDE.md`, `AGENTS.md`, `.gitignore`, `.gitattributes` and `.ignore`. Where your rules in `CLAUDE.md` and the workflow's disagree, yours win. Its Git LFS rules cover only `sensei-plants/` and `plants/`. It never runs Git or deletes anything.
- **Already have an `AGENTS.md`?** It's left as it is. Using another agent too? Add `--agents-md` and a one-paragraph pointer is appended to it.
- **Project holds other work too?** Add `--light`: `CLAUDE.md` then tells the agent to read `sensei-plants/WORKFLOW.md` before plant work, in place of loading it every session.
- **Already using the Sensei Environment Workflow?** Both install side by side: different folders, different marked blocks.
- **Updating:** download the workflow again and rerun the installer. It updates only the files it installed and nobody changed since; a file you edited is kept and listed. `--dry-run` shows what would happen first.

## What's in here

| Path | What it is |
| --- | --- |
| [`sensei-plants/WORKFLOW.md`](sensei-plants/WORKFLOW.md) | The agent's instructions: the short version of every rule |
| [`sensei-plants/pipeline/`](sensei-plants/pipeline/) | The phase guide, images (all three sources), procedural plants, geometry, wind, Megascans, Unreal, checks, lessons, settings, setup and the workflow page |
| [`sensei-plants/shaders/`](sensei-plants/shaders/) | The five wind shaders as Custom-node HLSL |
| [`sensei-plants/scripts/plants/`](sensei-plants/scripts/plants/) | Image scripts: `procedural_leaf.py` (leaves, petals, blades with no image model), `cutout.py` (clean alpha and bleed from a leaf or a sheet of cuttings), `leaf_maps.py` (normal, roughness, translucency) |
| [`sensei-plants/scripts/blender/`](sensei-plants/scripts/blender/) | Blender helpers: `pivot_pack.py` (pivots into UV channels for layered pivot wind), `megascans_colors.py` (the Megascans vertex-colour convention) |
| [`sensei-plants/templates/plant/`](sensei-plants/templates/plant/) | What a new plant starts from |
| [`plants/`](plants/) | Your plants go here |
| `sensei-plants/Design Language/` | The visual style of the workflow page, read only when the page is rebuilt; not installed into your project |
| `index.html`, `.nojekyll` | Point the project's web address (GitHub Pages) at the workflow page |

Before you share your own fork, run `python sensei-plants/scripts/check_public.py`. It lists local paths, email addresses, broken links and any term from your own private list (`.private-terms.txt`, one pattern per line, which Git never commits).

## Licence

[MIT](LICENSE). Marso and Fab/Megascans content are separate products under their own terms; no Fab content is included here.
