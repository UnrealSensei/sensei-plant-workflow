# Workflow graph: which tool does what

- **Two views**: the page opens in **Simple**, and a switch at the top left (**Simple** / **Advanced**) moves to **Advanced** (`?view=advanced` opens it directly). Simple is [workflow-graph-simple.json](workflow-graph-simple.json): 13 cards with plain titles and one branch point (leaf images from an image AI, or drawn by script), two reviews, and only the Loops flag. Its cards borrow the Advanced cards' pictures with `thumb_from`. Keep it in step with the Advanced graph when a change affects the beginner's picture of the flow.
- **Graph source (Advanced):** [workflow-graph.json](workflow-graph.json): nodes (title, tool, phase, caption, `detail` = the plain summary, `steps`, settings, image, position, `link` = the doc it comes from), edges, fallback edges, OR alternatives, `loops` (back-edges: `{"from", "to", "label", "why"}`) and `variations`. `steps` items are a string or `{"t": "step", "s": [substeps]}`. This is the single source of truth for the flow.
- **Viewer:** [workflow-graph.html](workflow-graph.html), a self-contained, left-to-right **skill tree** in the visual language of `Design Language/02-skill-tree-design-language.html`. **Hover** a card for its summary; **click** pins it with its settings and steps; **Esc**, × or a click on empty canvas unpins. Drag to pan, scroll to zoom, F to fit. All text on the page is short and plain; the detail lives in the pipeline docs.
- **Tools** (top left, remembered per browser): three toggles, **Marso**, **Image AI** and **3D generation**, all on by default: ⚙ `use_marso`, `image_source` and `use_3d_generation`. A card's `modes` swap its title, tool, picture, summary or steps, or hide it: `no-marso` applies with Marso off, `no-gen` with 3D generation off, `no-marso-no-img` with Marso and the image AI both off (applied last). An edge with a fourth element such as `{"marso": false, "img": false}` shows only under those toggles. Turning **Image AI** off alone changes nothing while Marso is on, since Marso is an image model too.
  - Marso off: the target and leaf images come from your image AI (Nano Banana / Gemini image in Antigravity, GPT image, an image MCP server); cut-out and maps by script; a generated mesh from any 3D generator you have.
  - Marso and Image AI off: procedural. The leaf card becomes *Procedural leaves*, the cut-out and maps cards disappear (the script writes alpha and maps), and the target is your photo or a description.
  - 3D generation off: the generated-mesh card disappears; every plant is modelled.
- **Variations** (top left; V opens or closes the list): Default, A tree, Flowers, Grass & weeds, Ground litter, Megascans wind, Without Marso, No image model, Edit a plant, Blender only, Never-stop. Only the selected variation's cards are shown; the cards it adds or changes glow. *Without Marso* and *No image model* set the Tools toggles.
- **Show flags:** Loops (L), Fallbacks, Choices (OR pills), Settings (⚙ lines). All start off.
- **Rebuild** after editing the JSON: `python sensei-plants/scripts/build_workflow_graph.py` (needs Pillow). Card pictures are in `sensei-plants/pipeline/graph-assets/` and embedded in the page.

New nodes go on a column grid (240 px apart in x); stacked alternatives need about 220 px between them in y so their OR pill sits in the gap.

## The tools (card colours)

| Dot colour | Tool | Role |
| --- | --- | --- |
| Yellow | **You** | Your plant and photo; review of the target (only when the AI made it), the first shoot and the finished plant; adding a Megascans plant from Fab |
| Orange | **AI agent** | Brief, tool check, plan, every decision, the checks |
| Pink | **Marso** (optional) | Target pictures, leaf and petal images, maps, generated meshes |
| Purple | **Image AI** | The same images when Marso isn't there: whatever image model the agent can call |
| Green | **Script** | Cut-out, maps without Marso, procedural leaves, wind data and the wind shaders |
| Blue | **Blender** | Shoots, the assembled plant, export |
| Teal | **Other 3D generator** | A generated mesh when Marso isn't there |
| Grey | **Unreal** | Shoot test, import, wind balance, the finished plant |

## Decisions inside the cards

| Card | Decision |
| --- | --- |
| **Which tools are here?** | The image source: Marso if installed and signed in; else an image model the agent can call; else procedural. Said once; never installs anything for you. |
| **Plan the plant** | The wind system (pivot, flutter, flower sway, bloom sway, weed wind, Megascans, none) and the leaf form. |
| **Leaf images** / **Generated plant mesh** (OR) | Modelled shoots wearing leaf images for most plants; a generated mesh only for broad-leaved plants hard to model. |
| **The wind cards** (OR) | One wind system per plant, chosen at the plan. |
| **Import into Unreal** / **Blender only** (OR) | `final_target`. |

## Switchable cards (⚙)

Cards with **⚙ setting_name** follow [settings.md](settings.md), overridable per plant in `brief.md`. The plain wording is `settings_plain` in the JSON; the build stops if it disagrees with settings.md, if a setting is on no card, or if a card's setting is missing here.

| Card | Setting(s) |
| --- | --- |
| Generated target | `use_marso`, `image_source` |
| You pick the target / You review the shoot / You review the plant | `review_mode` |
| Brief | `view_distance`, `final_target`, `review_mode` |
| Which tools are here? | `use_marso`, `image_source`, `use_3d_generation` |
| Plan the plant | `view_distance`, `wind_balance` |
| Leaf and petal images | `image_source`, `use_marso` |
| Generated plant mesh | `use_3d_generation` |
| Build one shoot / Assemble the plant | `view_distance` |
| Test the shoot in Unreal | `nanite`, `final_target` |
| Layered pivot wind / Flower sway / Export / Import into Unreal | `nanite` |
| Megascans wind / Get Megascans from Fab | `megascans_wind` |
| Balance the wind | `wind_balance` |
| Blender only | `final_target` |
