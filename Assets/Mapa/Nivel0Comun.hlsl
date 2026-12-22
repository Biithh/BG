// Variables globales que mantiene Laberinto.cs: parpadeo, linterna y niebla.
#ifndef NIVEL0_COMUN
#define NIVEL0_COMUN
#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"

// El proyecto trabaja en espacio gamma, pero la luz horneada en Blender es lineal: se calcula en
// lineal y se codifica a sRGB a la salida (el postproceso de URP la vuelve a convertir).
float3 ALineal(float3 c)
{
#ifdef UNITY_COLORSPACE_GAMMA
    return SRGBToLinear(c);
#else
    return c;
#endif
}
float3 Salida(float3 c)
{
#ifdef UNITY_COLORSPACE_GAMMA
    return LinearToSRGB(max(c, 0));
#else
    return c;
#endif
}

float4 _N0Parpadeo;     // x fija, y grupo A, z grupo B, w exposición
float4 _N0Origen;       // plano -> mundo (x, z)
float4 _N0LinPos;       // posición, w alcance
float4 _N0LinDir;       // dirección, w coseno del borde
float4 _N0LinColor;     // color * intensidad, w coseno del centro
float4 _N0Niebla;       // color, w distancia inicial
float _N0NieblaFin;

static const float3 CALIDO = float3(1.0, .87, .66);

float Destello(float grupo) { return grupo < .5 ? _N0Parpadeo.x : grupo < 1.5 ? _N0Parpadeo.y : _N0Parpadeo.z; }

float3 Linterna(float3 w, float3 n, float3 V, float3 albedo, float rugoso, float charco)
{
    float3 L = _N0LinPos.xyz - w;
    float d2 = max(dot(L, L), .09);
    L *= rsqrt(d2);
    float cono = smoothstep(_N0LinDir.w, max(_N0LinColor.w, _N0LinDir.w + .001), dot(-L, _N0LinDir.xyz));
    float r2 = max(_N0LinPos.w * _N0LinPos.w, .01);
    float caida = saturate(1 - (d2 / r2) * (d2 / r2));
    float3 E = _N0LinColor.rgb * cono * caida * caida / d2;
    float3 H = normalize(L + V);
    float exp_ = lerp(6, 400, saturate(1 - rugoso) * saturate(1 - rugoso));
    float espejo = pow(saturate(dot(n, H)), exp_) * (.02 + charco * .5) * (exp_ + 8) / 25.0;
    return (albedo + espejo) * E * saturate(dot(n, L));
}

// Los renders aprobados (AgX en Blender) son más cálidos que la curva de la escena, que además
// desatura para la Sala 0: se compensa aquí, solo en el laberinto.
float3 Virado(float3 col)
{
    float l = dot(col, float3(.2126, .7152, .0722));
    float3 c = max(lerp(l.xxx, col, 1.18), 0) * float3(1.28, 1.13, .60);
    float lc = max(dot(c, float3(.2126, .7152, .0722)), 1e-5);
    return c * pow(lc / .3, .24);                       // contraste sin cambiar el tono
}

float3 Niebla(float3 col, float dist)
{
    return lerp(col, _N0Niebla.rgb, smoothstep(_N0Niebla.w, max(_N0NieblaFin, _N0Niebla.w + .01), dist));
}
#endif
