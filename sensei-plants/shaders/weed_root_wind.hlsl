// Root-pinned weed wind: grass tufts and street weeds whose roots must never move.
// Vertex colour R = root weight (0 at every blade root, 0.88 at its tip), G/B = per-blade seeds.
// The FBX import hands Blender's linear colour weights to the shader as sRGB: decode R first.
//
// Custom node: output float3 -> World Position Offset. Inputs:
//   Color   Vertex Color;  Origin  Object Position;  Time;  OverrideTime  -1 = live
//   Wind    float3 direction;  WeedSpeed (1.7);  WeedAmplitudeCm (0.65);  WeedWindEnabled 0/1
float redLinear = Color.r <= 0.04045 ? Color.r/12.92 : pow((Color.r+0.055)/1.055,2.4);
float t = saturate(redLinear / 0.88);
float weight = t*t*(2.0-t);
float time = OverrideTime >= 0.0 ? OverrideTime : Time;
float phase = dot(Origin, float3(0.013,0.017,0.0));
float gust = 0.7 + 0.3*sin(time*0.43 + phase);
float broad = sin(time*WeedSpeed + phase);
float flutter = sin(time*(WeedSpeed*2.7) + phase + Color.g*6.2831853);
float crossMotion = sin(time*WeedSpeed*1.83 + Color.b*6.2831853 + phase);
float3 d = normalize(float3(Wind.x,Wind.y,0.0)+float3(0.0001,0.0,0.0));
float3 side = float3(-d.y,d.x,0.0);
float3 delta = (d*(0.72*broad+0.28*flutter) + side*(0.17*crossMotion))*WeedAmplitudeCm*gust*weight;
// A tiny vertical response on upper blades; the root row always has exactly zero offset.
delta.z = -abs(0.05*WeedAmplitudeCm*broad)*weight*weight;
return delta*WeedWindEnabled;
