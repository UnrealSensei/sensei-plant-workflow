# Lessons: the hiccups, and what fixed them

Evidence from real plant builds (near street trees, a leaf wall, climbers, wisteria, flower beds and pots, hydrangeas,
grass, weeds, twig litter, falling leaves), grouped by topic. Read the topic before the work it covers. Add to it after
every build that teaches something: what happened, why, what fixed it.

Contents: [Leaf colour and light](#leaf-colour-and-light) · [Textures](#textures) · [Geometry](#geometry) ·
[Wind](#wind) · [Nanite and data](#nanite-and-data) · [Unreal](#unreal) · [Working with the user](#working-with-the-user) ·
[Blender](#blender)

## Leaf colour and light

- **Leaves went grey-blue under the sky.** Bent normals put most cards at grazing angles and the default specular (0.5)
  reflected the sky. Specular IOR level 0.06 in Blender (and low specular in Unreal) fixed it. Check a crown's mean lit
  colour against the texture's **before** touching the albedo: it is usually the specular, not the colour.
- **A mound shaded card by card** looked like a pile of cards. Custom normals pointing out of the crown made it shade as
  one rounded mass.

## Textures

- **Baked shadow or AO in an albedo** (leaves, ground) was rejected: it looks dirty and double-shaded under real light.
  Judge swatches lit in the engine, never flat.
- **Maps made from a cut-out that still held card** carried the card's shading into the normal and roughness. Make maps
  from the bled colour file only.
- **Card at the edges.** Without bleeding the plant colour into transparent pixels, mipmaps pulled the background
  colour into the leaf edges as a halo at distance.
- **A sheet came back bunched in the middle**, not in the grid asked for: find the cuttings by their outlines, not by
  cutting the image into a fixed grid.
- **A cutting came back too lime.** Graded in the sheet with its own multiplier; grading in the shader would have made
  the engines disagree.
- **Spreading thousands of leaves over one whole-tree atlas** gave each leaf a few pixels. One leaf per image, filling
  the frame, gave sharp leaves; reusing a few images across a tree is fine.
- **A whole-plant Retexture on a leaf-reuse plant** destroyed the deliberately overlapping leaf UVs. Never on those.
- **A distinctive leaf (a pale centre band) on many leaves** read as a stripe pattern. Use marked images once.

## Geometry

- **Hydrangea heads sitting on a mound** looked pasted on. Curved stems from the crown to under each head fixed it;
  mapped on even mid-green leaf tissue they read as stems, on the leaf's own yellow stalk as sticks. Bare stems then
  read as a bouquet: two small leaf sprays on each stem made it a shrub.
- **A generic species generator** matched an existing plant worse than keeping that plant's own trunk path, footprint
  and gaps and replacing its cards with real shoots.
- **A conifer** read wrong as a spiral of single clumps on long limbs; tiers of three clumps close to the stem, down the
  cone, read as a spruce.
- **Building new stems inside the leaf loop** would have reshuffled every leaf. Record what's needed and build new parts
  after the old random draws.
- **Leaning blades to 48°** made a tuft wider than the plant it was meant to halve: lean and spread set the footprint.
- **Branch junctions** made tiny twisted quads; a twist repair can flip winding. Repair, then recalculate normals.
- **Potted stems** that cleared the rim at rest went through it in the wind. Check clearance through the cycle.
- **A generated plant fused 22 leaves into 17 pieces** at the foot: split by geodesic tips before mapping leaves.

## Wind

- **Petals of a flower head moving separately** deformed the heads. Rigid heads (bloom sway) fixed it.
- **A hard spatial hash for per-petal phase** tore neighbouring petals apart on meshes with all-white vertex colours. A
  continuous field keeps a bed together.
- **Whole-plant sway too strong** read as a rubber prop. Turning the broad gust down about 70 % and the local motion up
  about 70 % read as wind.
- **Vertex colours read as linear** gave wrong root weights: Unreal sends them sRGB-encoded. Decode first.
- **A split-off plant part barely moved** on the Megascans wind: its pivot was 20–30 cm from its leaves against up to a
  metre for a whole plant, so it moved 36 times less. A child instance with a stronger primary wind fixed it.
- **Comparing two live frames** compared two moments of the wind, not two settings. Freeze the time for A/B.
- **Ground litter is static by design**: fallen leaves, flat grass piles, twigs and moss don't move; only living,
  upright plants get wind.

## Nanite and data

- **A fifth UV channel on a Nanite mesh** was dropped (Nanite keeps four). Packing six pivot coordinates and two masks
  (in the sign bits) into UV1–3 fixed it.
- **Small leaves thinned into holes at distance** under Nanite. Shape Preservation: Preserve Area on every foliage mesh.
- **A WPO bound smaller than the motion** lets culling bounds clip moving leaves. Measure the largest offset on the
  real mesh, then set the bound with a margin.
- **Flower and bloom wind read custom primitive data on the component**, which a mesh copy doesn't carry: copied
  without it, heads don't move or move wrongly.

## Unreal

- **A material "existed" but rendered as a checkerboard**: a wrong input name in the Python graph API compiled to the
  default material. Look at a frame after every material build.
- **A general import helper** brought in other missing assets too, which was too broad for a live level. Import by name.
- **A capture override changed a post-process volume for good**: the settings struct was a reference. Copy it; compare
  every volume before and after.
- **Frames right after a camera jump were blurred** by motion blur. Capture three or four times and keep the last, or
  switch motion blur off for the capture and restore it.
- **Copying plants to a new project without the level's overrides** gave plants without their wind: 20 wind instances
  were referenced only by the level. Close dependencies over the materials actually rendered.

## Working with the user

- **The user moved two plants mid-run.** Re-reading transforms right before writing caught it; the run kept their moves
  and changed only materials on those two.
- **A request for variants is not a request to swap placed plants.** New plants go into the project; the user places
  them.
- **Distant vegetation built as heavy as near vegetation** is pointless; card trees sized from the target's canopy grain
  read as a wood from 150 m.

## Blender

- **Blender crashed writing a newly created scene to an asset library before the main file was saved.** Save the main
  checkpoint first; don't use that path.
- **Vertex colours a mesh writes itself** got overwritten by a later generic weight pass. Mark them (`wind_own`) so
  later passes skip them.
