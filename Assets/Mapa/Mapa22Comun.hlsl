// Lo común del mapa de la Revisión 22: la linterna, la niebla y el parpadeo son los del Nivel 0;
// el acabado de color es el de los renders aprobados de este mapa.
#ifndef MAPA22_COMUN
#define MAPA22_COMUN
#include "Nivel0Comun.hlsl"

// La curva de los renders (AgX), como tabla 3D: entrada lineal de la escena en log2 (de -10 a 4),
// salida lo que hay que dar para que el posproceso de la escena deje ese color. La hace grado.py.
TEXTURE3D(_M22Tabla);
TEXTURE2D(_M22Ambiente);

float AmbienteZona(float3 w)
{
    float2 uv = (w.xz - _N0Origen.xy) / float2(220,200);
    if (any(uv < 0) || any(uv > 1)) return 1;       // salas aparte, fuera del mapa
    float3 capas = SAMPLE_TEXTURE2D_LOD(_M22Ambiente, sampler_LinearClamp, uv, 0).rgb;
    float luz = lerp(capas.r, capas.g, smoothstep(4.35,5.32,w.y));
    return max(.045, lerp(luz, capas.b, 1 - smoothstep(-1.1,-.15,w.y)));
}

float3 Grado(float3 c)
{
    float3 u = saturate((log2(max(c, 1.0 / 1024)) + 10) / 14);
    return SAMPLE_TEXTURE3D_LOD(_M22Tabla, sampler_LinearClamp, u * (32.0 / 33) + .5 / 33, 0).rgb;
}
#endif
