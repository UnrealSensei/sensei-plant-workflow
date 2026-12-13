// Flower sway: flowers on stems, hanging racemes, a trailing plant pinned to a wall.
// All organs on a stem share one breeze; nearby plants see the same broad gust with a small spatial delay.
//
// Custom node: output float3 -> World Position Offset. Inputs:
//   WindDirection float3 (world);  Origin  Object Position;  Seconds  Time
//   SampleTime    scalar, -1 = live; set a time to freeze the wind for captures
//   PeriodSeconds scalar (gust period, 4.7);  Strength  scalar (1)
//   LocalPos      Local Position (cm);  ArmWS  vertex position minus root, in world space
//   Anchor        float3 root (custom primitive data 16-18, mesh-local)
//   Kind          scalar (custom primitive data 19): 0 stem plant, 1 hanging raceme, 2 wall trail
//   Bend          float3 (custom primitive data 20-22): excursion cm, bend top, bend bottom
//   Roll          scalar (custom primitive data 23)
//   RootMask      Texture object (wall trail only: white where the plant may move, black at its wall attachments)
float2 dir = WindDirection.xy / max(.001, length(WindDirection.xy));
float t = SampleTime >= 0.0 ? SampleTime : Seconds;
float phase = dot(Origin.xy, float2(.0016,.0021));
float cycle = 6.2831853*t/max(1.0,PeriodSeconds);
float gust = .76*sin(cycle+phase) + .19*sin(.63*cycle+phase*.66+.8)
           + .05*sin(1.58*cycle+phase*.82+1.1);
float crosswind = .13*sin(.83*cycle+phase+.75);
float2 side = float2(-dir.y,dir.x);
float2 breeze = dir*gust+side*crosswind;
float3 arm = ArmWS;
float3 offset;
if (Kind > .5 && Kind < 1.5)
{
    // A hanging raceme swings as a pendulum. The stem's attachment ring is fixed.
    float pin = smoothstep(.55,2.0,length(LocalPos-Anchor));
    float2 tilt = -breeze*(Bend.x*.017453293*Strength*pin);
    float angle = length(tilt);
    float3 axis = float3(-tilt.y,tilt.x,0)/max(angle,.000001);
    offset = cross(axis,arm)*sin(angle) + cross(axis,cross(axis,arm))*(1-cos(angle));
}
else
{
    float w = smoothstep(Bend.z, max(Bend.z+.01,Bend.y), abs(LocalPos.z-Anchor.z));
    if (Kind > 1.5)
    {
        // wall trail: the root mask covers the plant's extent in its local YZ plane (adjust to your mesh)
        float2 uv = (LocalPos.yz+float2(72,72))/float2(176,108);
        w = Texture2DSampleLevel(RootMask,RootMaskSampler,saturate(uv),0).r;
    }
    // The crown translates coherently and rolls slightly; the lower stem takes up the bend.
    // Reduce Roll on broad planting beds to keep the motion local.
    float wave = Strength*w;
    float tilt = .014*gust*wave*Roll;
    float3 axis = float3(-dir.y,dir.x,0);
    float3 rotation = cross(axis,arm)*sin(tilt) + cross(axis,cross(axis,arm))*(1-cos(tilt));
    offset = float3(Bend.x*breeze,-.10*Bend.x*dot(breeze,breeze))*wave + rotation;
}
return offset;
