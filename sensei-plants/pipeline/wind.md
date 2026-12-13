# Wind

All wind here is **world position offset (WPO) in the material, driven by time**. Nothing has to run: it plays in a
realtime viewport and in Play. Six systems, each suited to a kind of plant and each needing its own data on the mesh.
The shaders are in [`../shaders/`](../shaders/README.md) as Custom-node HLSL; the values given are ones that read well
in a tested street scene, a starting point to tune from the plant's camera.

Contents:

- [Pick the system by what the plant is](#pick-the-system-by-what-the-plant-is)
- [Layered pivot wind](#layered-pivot-wind)
- [Leaf flutter](#leaf-flutter)
- [Flower sway](#flower-sway)
- [Bloom sway](#bloom-sway)
- [Root-pinned weed wind](#root-pinned-weed-wind)
- [Fab Megascans wind](#fab-megascans-wind)
- [Balancing broad and local motion](#balancing-broad-and-local-motion)
- [Nanite, UV channels and custom primitive data](#nanite-uv-channels-and-custom-primitive-data)
- [Falling leaves](#falling-leaves)

## Pick the system by what the plant is

| Plant | System | Shader | Data the mesh carries |
| --- | --- | --- | --- |
| Trees, leaf walls, bushy clumps | **Layered pivot wind** | [pivot_wind.hlsl](../shaders/pivot_wind.hlsl) | twig and leaf pivots and masks in UV1–3 |
| Card plants, hero leaves, hanging cuttings | **Leaf flutter** | [leaf_flutter.hlsl](../shaders/leaf_flutter.hlsl) | vertex colour G/B seeds; UV0.y as the weight along each card |
| Flowers on stems, hanging racemes, a trailing plant on a wall | **Flower sway** | [flower_sway.hlsl](../shaders/flower_sway.hlsl) | custom primitive data from index 16; a root-mask texture for a wall trail |
| Flower heads that must move as whole heads (beds, pots, hydrangeas) | **Bloom sway** | [bloom_sway.hlsl](../shaders/bloom_sway.hlsl) | per-vertex head arm, phase and weights; custom primitive data from index 0 |
| Grass tufts, street weeds | **Root-pinned weed wind** | [weed_root_wind.hlsl](../shaders/weed_root_wind.hlsl) | vertex colour R root weight, G/B phase |
| Plants on the Megascans convention | **Fab Megascans wind** | Fab's `M_MS_Foliage` ([megascans.md](megascans.md)) | Megascans vertex colours |
| Fallen leaves, flat grass piles, twig litter, moss | **None** (static by design) | | |

Choose it in phase 1: it decides what the mesh must carry.

## Layered pivot wind

**The motion:** the trunk base and wall runners stay put; each **twig rotates about its root**; each **leaf rotates
about its petiole** on top of that, so leaves follow their twig and flutter on their own stems. Phases come from the
pivot positions, so every twig and leaf has its own timing with no random data.

**Data:** per vertex, the twig pivot xyz and a twig mask, the leaf pivot xyz and a leaf mask (masks exactly 0 or 1;
both 0 = pinned). Written by the builder as attributes and packed with
[`scripts/blender/pivot_pack.py`](../scripts/blender/pivot_pack.py):

- **Four UVs** (Nanite keeps at most four): UV0 stays the surface atlas, UV1–3 carry six pivot coordinates.
  Centimetres with Y negated (Blender → Unreal): UV1 = (twig.x, twig.y), UV2 = (twig.z, leaf.x), UV3 = (leaf.y, leaf.z).
- **The two masks ride in the sign of the x coordinates**: stored x = (4096 + x) × (mask ? 1 : −1). The shader reads
  mask = (stored ≥ 0) and x = |stored| − 4096. Coordinates stay within ±4095 cm of the mesh origin.
- V is flipped (Blender → Unreal UV convention) on the way out.
- Full-precision UVs on export and import. The packing error is below 0.001 cm; Nanite's own UV quantization moved
  leaf roots by under 0.115 mm in a test, which doesn't show.

**In the material:** decode TexCoord[1]–[3] into `D1`–`D4` (the node recipe is in
[the shaders README](../shaders/README.md)) and feed the Custom node. The bark slot uses the same pivots so twigs and their bark move
together.

**Values:** TwigDegrees 0.96 on trees, 0.6 on bushes and leaf walls; LeafDegrees 8.3; TwigSpeed 1.1, LeafSpeed 4.6;
`Enabled`, `OverrideTime` (−1 = live time; set a time to freeze a frame for A/B captures).

**Checks:** all masks exact on every vertex; pinned vertices stationary; rest geometry, UV0 and colours unchanged
against the source; the largest WPO measured on the source geometry (5.09 cm on a street tree) to size the bounds;
imported triangle count equal to the source.

## Leaf flutter

The weight rises along each card from its stem end (UV0.y past 0.246), so the stem end stays attached. The shared
term is small (0.12) on purpose: neighbouring leaves share a little gust and mostly move on their own.

**Data:** vertex colour G and B as per-leaf seeds; cards laid out stem end at low V.

**Values:** amplitude 0.7 cm on atlas card plants, 0.93 on a hero leaf wall; speed 0.87; phase spread 6.28.

**A hard spatial hash pulls neighbouring petals apart** on meshes whose vertex colours are all white: the shader's
white-colour branch uses a continuous field instead and keeps a bed together.

## Flower sway

All organs on a stem share one breeze; nearby plants see the same broad gust with a small spatial delay.

- **Stems:** the crown translates coherently and rolls slightly; the lower stem takes up the bend (a height band
  between bend bottom and bend top).
- **Hanging racemes:** a pendulum; the attachment ring is fixed.
- **Wall trail:** a root-mask texture painted from the wall attachment points says what may move.

**Data:** custom primitive data (CPD) on each component **from index 16**: the root xyz (16–18), the kind (19: 0 stem,
1 raceme, 2 wall trail), then a profile per family (20–23: excursion cm, bend top, bend bottom, roll). A hydrangea
used `3.25, 13, 1.7, 1`. CPD is in mesh-local space, so a copy anywhere works with the same values.

**Values:** period 4.7 s, strength 1; reduce roll on broad beds to keep the motion local. `SampleTime` ≥ 0 freezes it.

## Bloom sway

When petals of a head move separately, heads deform. Bloom sway moves **each head as one rigid transform**: petals,
disc and the last stalk ring together.

**Data:** the build groups vertices into heads and bakes per vertex: `HeadArm` (offset from the head's pivot),
`HeadPhase` (0–1 per head) and `Weights` (x = the head's own nod, y = the shared wave). These ride in spare UV channels
or vertex colours (mind the four-UV limit with Nanite). Per-component CPD from index 0 carries the plant's bend
profile; zero CPD falls back to excursion 2.65 and roll 1.

**The shader** nods each head about the cross-wind axis by up to `NodDegrees` (clamped 0–6) with its own timing
(`TimingSpread` seconds × the head's signed phase), then adds a shared gust that translates and slightly rolls the
whole plant.

**Values:** NodDegrees 5.2, TimingSpread 0.85 s. Scale tested: a bed of 288 heads in 86 groups; a hydrangea of 46
heads.

**Checks:** a probe per mesh (sample vertices of each head at fixed times: the head's own shape must not change, the
roots must not move) and a motion summary.

## Root-pinned weed wind

Vertex colour R is the root weight (0 at every blade root, 0.88 at its tip), G/B the phase; a quadratic falloff keeps
every root exactly fixed. **Unreal hands the shader sRGB-encoded vertex colours: linearize R before dividing by its
0.88 maximum** (the shader does).

**Values:** amplitude 0.65 cm, speed 1.7, a direction, `WeedWindEnabled` to pause only this wind. Measured largest
offset 0.855 cm against a 2 cm WPO bound.

## Fab Megascans wind

A plant you made can run on Fab's own Megascans foliage material and its global wind, by carrying the Megascans
vertex-colour convention (R gradient along each leaf, G/B random per leaf, A the plant's height gradient). Full steps,
including getting the material from Fab: [megascans.md](megascans.md). Colours:
[`scripts/blender/megascans_colors.py`](../scripts/blender/megascans_colors.py).

## Balancing broad and local motion

⚙ `wind_balance: local` (default): **less whole-plant sway, more local head and leaf motion.** On hydrangeas this took
whole-plant motion from 2.12 to 0.64 cm RMS (about −70 %) and local head motion from 0.77 to 1.34 cm (about +73 %). A
plant that only sways as a block reads as a rubber prop; leaves and heads moving on their own read as wind.

- Expose broad and local strength as **separate parameters** in every wind shader (gust/wave vs nod/flutter); start
  with a gentle shared sway and tune the smaller motions from the shot camera.
- **Measure, don't guess:** sample vertex motion at fixed times on the real meshes, split it into the part common to
  the plant and the part local to each head or leaf, and compare before and after.
- In a live level, rebalance with **level-specific copies** of the wind instances (tagged with the original's name in
  metadata), assigned as component material overrides. The originals stay untouched, other levels keep the old
  balance, and the change can be undone per actor.

## Nanite, UV channels and custom primitive data

- **Four UV channels at most** on Nanite meshes. Per-vertex wind data beyond that goes into vertex colours, sign bits
  (as above) or CPD.
- **Shape Preservation: Preserve Area** on every Nanite foliage mesh, or small leaves thin into holes at distance.
- **Masked foliage with WPO runs on Nanite.** Measure the largest offset on the real mesh and set the material's max
  WPO displacement and the component bounds from it with a margin (weeds: 0.855 cm measured, 2 cm bound, bounds scale
  at least 1.2), so culling never clips moving leaves.
- Unreal's dedicated *Nanite Foliage* system isn't needed: these are ordinary static meshes with Nanite on (⚙ `nanite`).
- **CPD is per component** (`set_default_custom_primitive_data_float_array(index, values)` in Python). It travels with
  the actor, **not** the mesh. Painted foliage (the foliage tool) carries no CPD and no per-actor overrides: use those
  systems only on placed actors.

## Falling leaves

A Niagara system of leaves that fall, tumble and come to rest on surfaces by scene-depth collision, with user
parameters for wind direction, wind speed (44 cm/s read well), spawn rate (2.4), spawn half-extent and spawn height
(250 cm). Author it in a small separate Unreal project and copy it in, so the target project isn't disturbed while
it's built. Use the plant's own leaf textures for the particles.
