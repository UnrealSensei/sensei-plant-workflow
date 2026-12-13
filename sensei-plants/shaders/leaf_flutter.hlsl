// Leaf flutter: card plants, hero leaves, hanging cuttings.
// The weight rises along each card from its stem end (UV0.y past 0.246), so the stem end stays attached.
// The shared term is small on purpose: neighbouring leaves share a little gust and mostly move on their own.
//
// Custom node: output float3 -> World Position Offset. Inputs:
//   P          Local Position;  Origin  Object Position (world)
//   Color      Vertex Color (G = per-leaf seed, B = second seed)
//   UV         TexCoord[0]
//   Seconds    Time;  Speed (0.87);  Amp (cm: 0.7 on atlas plants, 0.93 on a hero leaf wall);  PhaseSpread (6.28)
//   Direction  float3 wind direction (world)
float instancePhase = dot(Origin.xy, float2(.029, .017));
float seed = Color.g * PhaseSpread + Color.b * 1.37;
float weight = saturate(UV.y - .246);
// Meshes whose vertex colours are all white get a continuous field across their stems:
// a hard spatial hash would pull neighbouring petals apart.
if (all(Color > .998)) {
    seed = dot(P.xy, float2(.087,.062)) + .47*sin(P.y*.11);
    weight = smoothstep(1.8,16.,abs(P.z));
}
float t = Seconds * Speed;
float common = .12 * sin(t*.72 + instancePhase);
float local = .78*sin(t*1.52 + seed + instancePhase)
            + .22*sin(t*2.35 + seed*1.64 + instancePhase*.81);
float3 drift = Direction * (common + local);
float3 lateral = float3(-Direction.y,Direction.x,.06);
return Amp * weight * (drift + lateral*.17*sin(t*1.82 + seed*1.23 + instancePhase));
