# Wind shaders

Five world-position-offset shaders, each the body of an Unreal **Custom** material node: paste the file, add the inputs
it names (exactly those names), set the output type to `CMOT Float 3`, and connect the output to **World Position
Offset**. Which plant gets which, the data each needs and the values that read well: [../pipeline/wind.md](../pipeline/wind.md).

| Shader | For | Mesh data | Freeze input |
| --- | --- | --- | --- |
| [pivot_wind.hlsl](pivot_wind.hlsl) | Trees, leaf walls, bushy clumps | Twig and leaf pivots and masks, packed in UV1–3 (`scripts/blender/pivot_pack.py`) | `OverrideTime` |
| [leaf_flutter.hlsl](leaf_flutter.hlsl) | Card plants, hero leaves, hanging cuttings | Vertex colour G/B seeds; UV0.y along the card | `Seconds` (pass a fixed value) |
| [flower_sway.hlsl](flower_sway.hlsl) | Flowers on stems, hanging racemes, a trailing plant on a wall | Custom primitive data 16–23; a root-mask texture for a wall trail | `SampleTime` |
| [bloom_sway.hlsl](bloom_sway.hlsl) | Flower heads that move as whole heads | Per-vertex head arm, phase and weights; custom primitive data 0–3 | `SampleTime` |
| [weed_root_wind.hlsl](weed_root_wind.hlsl) | Grass tufts and weeds with pinned roots | Vertex colour R root weight, G/B seeds | `OverrideTime` |

Common inputs: `P` / `LocalPos` = Local Position; `Origin` = Object Position; `Color` = Vertex Color; `UV` =
TexCoord[0]; `Time` / `Seconds` = Time; directions are float3 parameters. Every shader has an on/off or strength
parameter and a freeze input (−1 = live time) so a capture can show two settings at the same moment of the wind.

**Decoding the pivots (layered pivot wind).** `pivot_pack.py` stores V as 1 − v and Unreal's FBX import flips it
back, so in the material TexCoord[1]–[3] read the values directly (centimetres, Unreal local space):

```
TexCoord[1] = (twig.x*, twig.y)     TexCoord[2] = (twig.z, leaf.x*)     TexCoord[3] = (leaf.y, leaf.z)
x* carries a mask in its sign:  x = abs(x*) - 4096,  mask = x* >= 0
```

Build the Custom node's inputs from them (a few Abs, Subtract, Step and Append nodes, or a small Custom node):

```
D1 = (abs(TC1.x) - 4096, TC1.y)          // twig.x, twig.y
D2 = (TC2.x, TC1.x >= 0 ? 1 : 0)         // twig.z, twig mask
D3 = (abs(TC2.y) - 4096, TC3.x)          // leaf.x, leaf.y
D4 = (TC3.y, TC2.y >= 0 ? 1 : 0)         // leaf.z, leaf mask
```

Turn on *Use Full Precision UVs* on the mesh so the coordinates survive.

Measure the largest offset each shader makes on the real mesh and set the material's *Max World Position Offset
Displacement* from it ([../pipeline/unreal.md](../pipeline/unreal.md#nanite-and-bounds)).
