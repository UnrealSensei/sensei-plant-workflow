// Layered pivot wind: trees, leaf walls, bushy clumps.
// Each twig rotates about its root; each leaf rotates about its petiole on top of that, so leaves
// follow their twig and flutter on their own stems. Vertices with both masks 0 (trunk, wall runners) never move.
//
// Custom node: output float3 -> World Position Offset. Inputs (names must match):
//   P            Local Position (instance space, cm, rest pose)
//   D1 D2 D3 D4  the decoded pivot data (see README.md: four-UV packing), float2 each
//   Wind         float3 wind direction in instance space
//   Time         engine time in seconds
//   OverrideTime scalar, -1 = live time; set a time to freeze the wind for A/B captures
//   Enabled      scalar 0/1
//   TwigDegrees  scalar (values that read well: 0.96 on trees, 0.6 on bushes and leaf walls)
//   LeafDegrees  scalar (8.3)
//   TwigSpeed, LeafSpeed  scalars (1.1 and 4.6)
float3 twig = float3(D1.x,D1.y,D2.x);
float3 leaf = float3(D3.x,D3.y,D4.x);
float twigMask = saturate(D2.y);
float leafMask = saturate(D4.y);
float t = OverrideTime >= 0 ? OverrideTime : Time;
float3 axis = normalize(cross(float3(0,0,1),Wind)+float3(0.001,0.001,0.10));
float twigPhase = dot(twig,float3(0.039,0.057,0.071));
float leafPhase = dot(leaf,float3(0.49,0.37,0.53));
float angleLeaf = Enabled*LeafDegrees*0.01745329252*leafMask*
  (sin(t*LeafSpeed+leafPhase)+0.22*sin(t*LeafSpeed*1.73+leafPhase*0.61))/1.22;
float angleTwig = Enabled*TwigDegrees*0.01745329252*twigMask*
  (sin(t*TwigSpeed+twigPhase)+0.28*sin(t*TwigSpeed*0.47+twigPhase*1.17))/1.28;
float3 leafAxis = normalize(axis+float3(0,0,0.42*sin(leafPhase)));
// rotate about the leaf pivot (Rodrigues), then the result about the twig pivot
float3 v = P-leaf;
float sl=sin(angleLeaf),cl=cos(angleLeaf);
float3 q = leaf + v*cl + cross(leafAxis,v)*sl + leafAxis*dot(leafAxis,v)*(1-cl);
v=q-twig;
float st=sin(angleTwig),ct=cos(angleTwig);
float3 animated = twig + v*ct + cross(axis,v)*st + axis*dot(axis,v)*(1-ct);
return animated-P;
