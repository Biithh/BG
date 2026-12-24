// El pasillo que se ve por un ventanal: no hay geometría detrás de la pared. Cada píxel del plano lanza el rayo
// dentro de un pasillo imaginario (el de Blender/Verticalidad/raros.py: pilares, un tabique con puerta, un cajón y
// tubos en el techo), así que tiene profundidad de verdad al moverse, cabe en cualquier pared y no se puede entrar.
// Espacio del objeto: x a lo ancho, y desde el suelo, z hacia dentro de la pared.
Shader "BG/Ventanal"
{
    Properties
    {
        _Papel ("Papel", 2D) = "white" {}
        _Moqueta ("Moqueta", 2D) = "white" {}
        _Placas ("Techo", 2D) = "white" {}
        _Semilla ("Variante", Float) = 0
        _Fuerza ("Luz de los tubos", Float) = 1.3
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float _Semilla, _Fuerza;
        CBUFFER_END
        struct Attributes { float4 pos : POSITION; };
        struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; float3 os : TEXCOORD1; };
        Varyings Vertice(Attributes i)
        {
            Varyings o;
            o.os = i.pos.xyz;
            o.ws = TransformObjectToWorld(i.pos.xyz);
            o.pos = TransformWorldToHClip(o.ws);
            return o;
        }
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Fragmento
            #pragma target 3.5
            #include "Assets/Mapa/Mapa22Comun.hlsl"

            TEXTURE2D(_Papel); TEXTURE2D(_Moqueta); TEXTURE2D(_Placas);
            SAMPLER(sampler_Papel);

            #define ANCHO 2.1
            #define ALTO 2.7
            #define FONDO 9.0
            #define CAJAS 8
            #define TUBOS 3

            float Azar(float n) { return frac(sin((_Semilla + 1) * 12.9898 + n * 78.233) * 43758.5453); }

            void Caja(int k, out float3 a, out float3 b)
            {
                float dx = (Azar(k) - .5) * .7, dz = (Azar(k + 9) - .5) * .9;
                float puerta = (Azar(21) - .5) * 1.6;
                if (k < 4)                                       // pilares
                {
                    float4 xs = float4(-1.25, 1.0, -.9, 1.35), zs = float4(2.6, 3.9, 6.0, 6.5);
                    float2 c = float2(xs[k] + dx, zs[k] + dz);
                    a = float3(c.x - .19, 0, c.y - .19); b = float3(c.x + .19, ALTO, c.y + .19);
                }
                else if (k == 4) { a = float3(-ANCHO, 0, 7.4); b = float3(puerta - .55, ALTO, 7.55); }
                else if (k == 5) { a = float3(puerta + .55, 0, 7.4); b = float3(ANCHO, ALTO, 7.55); }
                else if (k == 6) { a = float3(puerta - .55, 2.1, 7.4); b = float3(puerta + .55, ALTO, 7.55); }
                else { float2 c = float2((Azar(31) - .5) * 1.8, 4.3 + Azar(32) * 2); a = float3(c.x - .24, 0, c.y - .22); b = float3(c.x + .24, .52, c.y + .22); }
            }

            // Primer choque con las cajas antes de «hasta»; n queda con la cara tocada.
            float Cajas(float3 p, float3 d, float hasta, inout float3 n, inout int cual)
            {
                float3 inv = 1 / d;
                for (int k = 0; k < CAJAS; k++)
                {
                    float3 a, b; Caja(k, a, b);
                    float3 t0 = (a - p) * inv, t1 = (b - p) * inv;
                    float3 lo = min(t0, t1), hi = max(t0, t1);
                    float entra = max(lo.x, max(lo.y, lo.z)), sale = min(hi.x, min(hi.y, hi.z));
                    if (entra <= .001 || entra > sale || entra >= hasta) continue;
                    hasta = entra; cual = k;
                    n = lo.x >= lo.y && lo.x >= lo.z ? float3(-sign(d.x), 0, 0) : lo.y >= lo.z ? float3(0, -sign(d.y), 0) : float3(0, 0, -sign(d.z));
                }
                return hasta;
            }

            float Encendido(int k) { return k == 1 ? 1 : step(.4, Azar(40 + k)); }
            float ZTubo(int k) { return k == 0 ? 1.6 : k == 1 ? 4.6 : 8.4; }

            float3 Foto(TEXTURE2D_PARAM(t, s), float2 uv, float lod) { return ALineal(SAMPLE_TEXTURE2D_LOD(t, s, uv, lod).rgb); }

            half4 Fragmento(Varyings i) : SV_Target
            {
                float3 ro = TransformWorldToObject(_WorldSpaceCameraPos);
                float3 d = normalize(i.os - ro);
                clip(d.z - .001);                                    // desde dentro de la pared no hay ventana
                d.x = abs(d.x) < 1e-4 ? 1e-4 : d.x; d.y = abs(d.y) < 1e-4 ? 1e-4 : d.y;
                float3 p = i.os;

                // la sala: la cara por la que sale el rayo
                float tx = ((d.x > 0 ? ANCHO : -ANCHO) - p.x) / d.x;
                float ty = ((d.y > 0 ? ALTO : 0) - p.y) / d.y;
                float tz = (FONDO - p.z) / d.z;
                float t = min(tx, min(ty, tz));
                float3 n = t == tx ? float3(-sign(d.x), 0, 0) : t == ty ? float3(0, -sign(d.y), 0) : float3(0, 0, -1);
                int cual = -1;
                t = Cajas(p, d, t, n, cual);
                float3 h = p + d * t;

                float recorrido = length(_WorldSpaceCameraPos - i.ws) + t;
                float lod = clamp(log2(recorrido * 1.3), 0, 6);
                bool suelo = cual < 0 && n.y > .5, techo = cual < 0 && n.y < -.5;
                float3 albedo = suelo ? Foto(TEXTURE2D_ARGS(_Moqueta, sampler_Papel), h.xz * .926, lod) * float3(.86, .78, .55)
                    : techo ? Foto(TEXTURE2D_ARGS(_Placas, sampler_Papel), h.xz * 2, lod)
                    : Foto(TEXTURE2D_ARGS(_Papel, sampler_Papel), float2(abs(n.x) > .5 ? h.z : h.x, h.y) * 2, lod);
                if (cual == CAJAS - 1) albedo = float3(.5, .46, .28);

                float luz = .016;
                float3 emite = 0;
                for (int k = 0; k < TUBOS; k++)
                {
                    float on = Encendido(k);
                    if (techo && abs(h.x) < .34 && abs(h.z - ZTubo(k) - .07) < .07)
                        emite = float3(1, .93, .68) * (on > 0 ? 1.7 : .05);
                    if (on <= 0) continue;
                    float3 L = float3(clamp(h.x, -.3, .3), ALTO - .03, ZTubo(k) + .07) - h;
                    float d2 = dot(L, L), largo = sqrt(d2);
                    float3 ld = L / largo;
                    float directa = saturate(dot(n, ld)) * saturate(ld.y + .2) / (1 + d2 * .45);
                    if (directa > .004)
                    {
                        float3 nn = 0; int otra = -1;
                        ld.x = abs(ld.x) < 1e-4 ? 1e-4 : ld.x; ld.z = abs(ld.z) < 1e-4 ? 1e-4 : ld.z;
                        if (Cajas(h + n * .01, ld, largo, nn, otra) < largo) directa *= .12;
                    }
                    luz += directa * _Fuerza + .06 * _Fuerza / (1 + d2 * .35);        // y el rebote
                }
                // rincones
                float2 rincon = float2(ANCHO - abs(h.x), min(h.y, ALTO - h.y));
                float ao = (abs(n.x) > .5 ? 1 : saturate(.45 + rincon.x * 1.4)) * (abs(n.y) > .5 ? 1 : saturate(.45 + rincon.y * 1.4));
                float3 col = albedo * luz * ao * float3(1, .94, .76) + emite;

                // el cristal: un velo cálido, más fuerte mirando de lado
                float3 nw = TransformObjectToWorldDir(float3(0, 0, -1));
                float fresnel = pow(1 - saturate(dot(nw, normalize(_WorldSpaceCameraPos - i.ws))), 4);
                col = col * (1 - fresnel * .6) + float3(.035, .03, .016) * fresnel + float3(.0012, .0011, .0006);
                float vista = length(_WorldSpaceCameraPos - i.ws) + t * .6;
                return half4(Salida(Niebla(Grado(col) * _N0Parpadeo.w, vista)), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Prof
            half4 Prof(Varyings i) : SV_Target { return i.pos.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            ZWrite On
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Norm
            half4 Norm(Varyings i) : SV_Target { return half4(TransformObjectToWorldDir(float3(0, 0, -1)), 0); }
            ENDHLSL
        }
    }
}
