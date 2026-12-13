# Setup

What the workflow needs, what's optional, and how the agent decides which route the tools allow. Installing the
workflow itself into a project: [the README](../../README.md#installing-it-into-your-project).

## Prerequisites

| Needed | What it's for | How to get it |
| --- | --- | --- |
| **An AI coding agent** that can use MCP servers and run scripts | Drives everything | Claude Code loads the rules through `CLAUDE.md`; Codex, Antigravity and other agents are pointed to them from `AGENTS.md`. |
| **Blender 5.2 or newer** | Builds every plant | [blender.org/download](https://www.blender.org/download/) |
| **Official Blender MCP server** | Lets the agent drive Blender | [blender.org/lab/mcp-server](https://www.blender.org/lab/mcp-server/): install its Blender extension (the bridge answers on `localhost:9876`) and register the MCP server with your agent as the page describes. Start Blender with the extension's server running before a session that builds plants. |
| **Python 3.10+ with numpy and Pillow** | The image scripts (cut-out, maps, procedural leaves) | [python.org](https://www.python.org/downloads/), then `python -m pip install numpy pillow` (scipy optional, faster cut-outs). |
| **Unreal Engine 5** (tested on 5.8) | Where the plants move (⚙ `final_target: unreal`) | [unrealengine.com](https://www.unrealengine.com/). Enable **Python Editor Script Plugin** and **Editor Scripting Utilities**; turn on remote execution (Project Settings → Python → Enable Remote Execution) so the agent can run Python in the open editor. |
| **An Unreal MCP server** | Lets the agent inspect and drive the editor | Unreal 5.8 ships Model Context Protocol and toolset plugins; enable them, or use another Unreal MCP server your agent supports. |
| *Optional:* **the [Marso](https://marso.app/plugins/blender) Blender add-on** and an account | Leaf, sheet and bark images, PBR maps, image-to-3D (Tripo, Hunyuan), Retopology | Used only when it's installed and signed in (⚙ `use_marso: auto`). The agent never installs it for you. |
| *Optional:* **the [Marso skills](https://github.com/mxr-software/marso-skills)** | Marso's own methods for images, texturing and generation | Copy each complete skill folder into your agent's skills folder. |
| *Optional:* **an image model the agent can call** | Leaf images without Marso (⚙ `image_source: image-ai`) | Whatever your agent has: Nano Banana (Gemini image) in Google Antigravity, GPT image, an image-generation MCP server, a local model. |
| *Optional:* **a Megascans plant from Fab** | Fab's foliage material and global wind (⚙ `megascans_wind`) | The user adds one to the Unreal project ([megascans.md](megascans.md#getting-it-into-the-project)). |
| *Optional:* **Git and Git LFS** | Versioning `.blend` files, textures and exports | [git-lfs.com](https://git-lfs.com/), then `git lfs install`. |

## Which route the tools allow

At the start of a session the agent checks, in this order, and says once which route that gives:

1. **Blender MCP**: are the Blender tools in the session and does Blender answer? Without them nothing can be built:
   say so and stop.
2. **Marso**: is the add-on installed in that Blender and signed in? (Its panel or its command bridge answers.) Yes →
   `image_source` `auto` resolves to `marso`, and `use_3d_generation: auto` can use Tripo or Hunyuan through Marso.
3. **An image model**: does the agent itself have a tool that generates images (an image-generation tool, an MCP
   server for an image model)? Yes → `auto` resolves to `image-ai`.
4. Otherwise → `procedural`: leaves, petals and bark are made by script ([procedural.md](procedural.md)).
5. **Unreal**: is an editor open with remote execution, or an Unreal MCP? No → the plant can still be built in Blender
   and exported; the Unreal phases wait (or ⚙ `final_target: blender`).
6. **Megascans base** in the Unreal project? Only matters for ⚙ `megascans_wind`.

Record the resolved route in the plant's `brief.md`. A user's explicit choice ("use procedural leaves", "generate the
leaves with Nano Banana") always wins over `auto`.

## Versions known to work

| Component | Version |
| --- | --- |
| Blender | 5.2 |
| Unreal Engine | 5.8 (Lumen, virtual shadow maps, Nanite) |
| Python | 3.13 with numpy 2.3, Pillow 11.3 |
