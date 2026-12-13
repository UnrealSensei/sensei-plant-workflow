# Geometry: silhouette, attachments, shoots and cards

How a plant is modelled in Blender so it looks right and can move right. Textures are in [images.md](images.md), the
wind data each system needs in [wind.md](wind.md).

## Silhouette and gaps

- Identify the trunk or main stems, the outline of the crown or clump, and the **gaps** that let sky or wall show
  through. Gaps sell a tree more than leaf detail does: a solid ball of leaves reads as a lollipop at any distance.
- **Replacing an existing plant:** keep the old mesh's trunk path, footprint and gaps, and replace each multi-leaf card
  with a real hierarchy of shoots and leaves. A generic species generator matched worse than the old plant's own
  structure.
- **Crowns:** clumps spread from the top down over more than the crown's radius; the lowest limbs start around half the
  height.
- **Conifers:** a spruce reads as tiers of three clumps close to the stem, growing down the cone; a spiral of single
  clumps on long limbs doesn't.

## Attachments

Decide where each moving part attaches **before repeating it**: twig root on a branch, leaf petiole on a twig, flower
head on its stalk, blade root in the soil, runner on the wall. Each becomes a pivot or a pinned weight in the wind
data. Place, colour and wind are separate decisions: an upright living tuft and a flat pile can share a blade shape
with different colour, orientation and motion.

- **Heads need stems.** Flower heads sitting on a mound with nothing under them look pasted on. Curved stems from the
  crown to just under each head fix it. Bare stems alone read as a bouquet: two small leaf sprays on each stem's upper
  half make it a shrub again.
- **Potted plants:** measure the pot's inside opening at rim height. Keep stems inside it, let them spread above it,
  and check the clearance **through the whole wind cycle**, not only at rest.
- **Wall plants** have their origin at the attachment point on the wall face, x out of the wall, so a placement
  script can turn them to face out. **Hanging plants** carry their hang height and line their top up with the host.

## Shoots

- **A shoot is the reusable unit**: one twig with leaves (or a stem with its bloom, a tuft), with an attachment pivot.
  The plant is many shoots: vary tilt, twist, size and spacing with a **fixed seed**, so the plant rebuilds exactly.
- **Every leaf is its own plane or loose mesh island.** Many islands share one mesh object and a couple of material
  slots: a tree is one mesh with a bark slot and a leaf slot, not one object per leaf. Keep the islands disconnected
  through export.
- **Leaves are not flat**: a slight curl across, a bend along the midrib, a droop that grows toward the tip, each a
  little different. Two or three rows of quads along a leaf are enough for a near leaf; more for a hero leaf seen
  close.
- **Placement pieces** (single leaf, forked sprig, sparse and dense clusters) come from the same shoot source, for the
  user to place by hand.
- **Add new parts after the old random draws.** Building stems inside the leaf loop would reshuffle every leaf; record
  what is needed (head positions) and build the new parts afterwards.
- Big leaf counts are fine when the islands share a few meshes and materials: five near street trees held 11,528 to
  54,720 leaves and 1 to 4.5 million triangles each.

## Cards for flowers and small planting

- A cutting goes on a **strip of three vertex rows** (two quads) from its stem end to its tip, slightly bowed.
- `cross`: the same strip turned a quarter about the stem, so a stalk has body from every side.
- A flower head seen from above goes on a **shallow dome** of quads.
- Write card vertices **stem end first**, so a card's lowest vertex indices are its stem end; wind weights rely on it.

## Blades (grass, weeds)

Each blade is a modelled strip whose width follows the measured profile of an image blade, scaled to a real width,
with a shallow V crease and a twist; UVs inside that blade's alpha; the root row at the ground. Lean and spread set
the footprint. A flat pile is the same blade lying on the ground, each blade still its own island.

## Normals

- **Normals lean out of the plant**: custom normals pointing out of the crown, so a mound or crown shades as one
  rounded mass, not card by card.
- Bark tubes: outward normals; recalculate them **after** any repair (a twist repair can flip winding).

## Bark, branches and twigs

- Quad tubes, capped, with a tileable bark material on real-scale UVs along each piece.
- Branch junctions can produce tiny twisted quads: repair them, then recalculate outward normals.
- **Thin real geometry for twig litter:** closed twig islands on the twig's centreline and taper, with forks and broken
  tips, ground pivots.

## Generated plant meshes

A 3D generator (⚙ `use_3d_generation`) is worth it for broad-leaved plants whose overall form is hard to model (a
cast-iron plant, a fern-like clump): keep its form and give it sharp leaves leaf by leaf
([images.md, form C](images.md#c-a-generated-mesh-wearing-an-atlas-leaf-by-leaf-broad-leaved-potted-plants)). Never
generate fine, airy forms (grasses, ferns' leaflets, thin twigs): generators return them as lumps. Never generate a
whole tree for a near shot: build it from shoots.

## Levels of detail by distance (⚙ `view_distance`)

| Distance | Build |
| --- | --- |
| `near` (close to the camera, leaves readable) | Every leaf its own island, curled; realism first, no polygon budget imposed |
| `mid` | Fewer, larger leaves or small multi-leaf sprigs; simpler stems |
| `far` (background woods, hills) | Card trees and shrubs of a few hundred to two thousand triangles, sized from the target's canopy grain; static |

## Records

Write what the builder needs to rebuild the plant exactly (seed, shoot counts, sizes, the leaf images used) and what
the wind needs (pivots, head groups) into the plant's `log.md` and a JSON next to the `.blend`.
