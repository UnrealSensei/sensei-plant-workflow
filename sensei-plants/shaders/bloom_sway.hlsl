// Bloom sway: flower heads that must move as one rigid piece (petals, disc and the last stalk ring together).
// Moving petals separately deforms the heads; this nods each head as one transform with its own timing,
// then adds a shared gust that translates and slightly rolls the whole plant.
//
// Custom node: output float3 -> World Position Offset. Inputs:
//   HeadArm      float3 vertex offset from its head's pivot (baked per vertex, see README.md)
//   HeadPhase    scalar 0..1 per head (baked per vertex)
//   Weights      float2: x = the head's own nod, y = the shared wave (baked per vertex)
//   ArmWS        float3 vertex position minus the plant root, world space
//   Origin       Object Position;  Seconds  Time;  SampleTime  -1 = live
//   PeriodSeconds, Strength, NodDegrees (clamped 0..6; 5.2), TimingSpread (seconds; 0.85)
//   WindDirection float3;  Bend float3 and Roll from custom primitive data 0..3 (zero = defaults below)
float bendWeight = saturate(Weights.x);
float sharedWeight = saturate(Weights.y);
if ((bendWeight + sharedWeight) < .000001 || Strength == 0) return float3(0,0,0);
float period = max(1.0,PeriodSeconds);
float t = SampleTime >= 0.0 ? SampleTime : Seconds;
float seedSigned = 2.0*HeadPhase-1.0;
float phase = dot(Origin.xy,float2(.0016,.0021));
float cycle = 6.2831853*(t + clamp(TimingSpread,0.0,1.2)*seedSigned*bendWeight)/period;
float gust = .76*sin(cycle+phase) + .19*sin(.63*cycle+phase*.66+.8) + .05*sin(1.58*cycle+phase*.82+1.1);
float2 dir = WindDirection.xy / max(.001,length(WindDirection.xy));
float2 side = float2(-dir.y,dir.x);
float2 breeze = dir*gust + side*(.13*sin(.83*cycle+phase+.75));
float3 axis=float3(side,0);
float angle=radians(clamp(NodDegrees,0.,6.))*Strength*bendWeight*sin(cycle+phase+.85+seedSigned*.55);
float3 nod=cross(axis,HeadArm)*sin(angle)+cross(axis,cross(axis,HeadArm))*(1-cos(angle));
float wave=Strength*sharedWeight;
float excursion=Bend.x;
float roll=Roll;
if (dot(abs(Bend),float3(1,1,1)) < .001) { excursion=2.65; roll=1.; }
float broadAngle=.014*gust*wave*roll;
float3 arm=ArmWS+nod;
float3 rollOffset=cross(axis,arm)*sin(broadAngle)+cross(axis,cross(axis,arm))*(1-cos(broadAngle));
return nod + rollOffset + float3(excursion*breeze,-.10*excursion*dot(breeze,breeze))*wave;
