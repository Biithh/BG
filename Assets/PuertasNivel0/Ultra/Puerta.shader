// Puertas ultrarrealistas en el mapa: la misma luz horneada en los vértices, parpadeo, color, niebla y
// linterna que Mapa22.shader, más lo que hace falta para que el barniz y el latón se lean como tales:
// rugosidad, barniz y metal por textura, y el reflejo de los paneles cercanos.
Shader "BG/Puerta"
{
    Properties
    {
        _BaseMap ("Color", 2D) = "white" {}
        _BumpMap ("Normal", 2D) = "bump" {}
        _Mascara ("R rugoso, G barniz, B rugoso del barniz, A metal", 2D) = "black" {}
        _Realce ("Realce de la madera", Float) = 3
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float _Realce;
        CBUFFER_END
        struct Attributes { float4 pos : POSITION; float3 nor : NORMAL; float2 uv0 : TEXCOORD0; float3 uv1 : TEXCOORD1; float3 uv2 : TEXCOORD2; };
        struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float2 uv0 : TEXCOORD2; float3 uv1 : TEXCOORD3; float3 uv2 : TEXCOORD4; };
        Varyings Vertice(Attributes i)
        {
            Varyings o;
            o.ws = TransformObjectToWorld(i.pos.xyz);
            o.pos = TransformWorldToHClip(o.ws);
            o.n = TransformObjectToWorldNormal(i.nor);
            o.uv0 = i.uv0; o.uv1 = i.uv1; o.uv2 = i.uv2;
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

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
            TEXTURE2D(_Mascara); SAMPLER(sampler_Mascara);
            TEXTURE2D(_M22Muros);
            TEXTURE2D(_M22Lamp);
            TEXTURE2D(_M22LampB);
            float4 _M22Plano;

            float3x3 Tangentes(float3 N, float3 p, float2 uv)
            {
                float3 dp1 = ddx(p), dp2 = ddy(p);
                float2 du1 = ddx(uv), du2 = ddy(uv);
                float3 a = cross(dp2, N), b = cross(N, dp1);
                float3 T = a * du1.x + b * du2.x, B = a * du1.y + b * du2.y;
                float k = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
                return float3x3(T * k, B * k, N);
            }

            bool Tapado(float2 a, float2 b)
            {
                float2 d = b - a;
                int n = (int)min(ceil(length(d) / .45), 12);
                [loop] for (int k = 1; k < n; k++)
                {
                    float2 q = a + d * ((float)k / n);
                    if (SAMPLE_TEXTURE2D_LOD(_M22Muros, sampler_PointClamp, q / _M22Plano.xy, 0).r > .5) return true;
                }
                return false;
            }

            // Lóbulo especular (GGX) de una luz; a es la rugosidad al cuadrado.
            float Lobulo(float3 n, float3 H, float a)
            {
                float c = saturate(dot(n, H)), a2 = a * a;
                float d = c * c * (a2 - 1) + 1;
                return a2 / max(3.14159 * d * d, 1e-5);
            }

            // Lo que se ve reflejado cuando no es un panel: la sala, más clara hacia arriba y con algo de estructura.
            float3 Sala(float3 R, float3 luz, float rugoso)
            {
                float alto = smoothstep(-.6, .8, R.y);
                float formas = sin(R.x * 7 + R.z * 3) * sin(R.y * 5 + R.z * 4);
                return luz * lerp(.35, 1.2, alto) * (1 + .45 * formas * (1 - rugoso));
            }

            half4 Fragmento(Varyings i, bool cara : SV_IsFrontFace) : SV_Target
            {
                float3 w = i.ws;
                float3 ng = normalize(i.n) * (cara ? 1 : -1);
                float3 aCamara = _WorldSpaceCameraPos - w;
                float dist = length(aCamara);
                float3 V = aCamara / dist;

                float3 pintado = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv0).rgb;
                float3 albedo = ALineal(pintado);
                float4 m = SAMPLE_TEXTURE2D(_Mascara, sampler_Mascara, i.uv0);
                float rugoso = m.r, barniz = m.g, rugosoBarniz = m.b, metal = m.a;
                albedo *= lerp(_Realce, 1, metal);
                float3 nt = UnpackNormal(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv0));
                float3 n = normalize(mul(nt, Tangentes(ng, w, i.uv0)));

                float cantidad = i.uv1.r * _N0Parpadeo.x + i.uv1.g * _N0Parpadeo.y + i.uv1.b * _N0Parpadeo.z;
                float3 luz = CALIDO * cantidad + i.uv2 + float3(.004, .003, .0018);

                // paneles de alrededor: su brillo en el barniz y el latón, y de dónde viene la luz
                float2 p = w.xz - _N0Origen.xy;
                float2 desde = p + ng.xz * .3;
                float2 base = floor(p / 2.0) - 1;
                float a = max(rugoso * rugoso, .03), ac = max(rugosoBarniz * rugosoBarniz, .02);
                float brillo = 0, brilloBarniz = 0;
                float3 viene = float3(0, .3, 0);
                float3 nBarniz = normalize(lerp(ng, n, .4));
                [loop] for (int k = 0; k < 9; k++)
                {
                    float2 c = base + float2(k % 3, k / 3);
                    float2 uvc = (c + .5) / _M22Plano.zw;
                    float4 l = SAMPLE_TEXTURE2D_LOD(_M22Lamp, sampler_PointClamp, uvc, 0);
                    if (l.r < .001) continue;
                    float y = SAMPLE_TEXTURE2D_LOD(_M22LampB, sampler_PointClamp, uvc, 0).x;
                    float2 centro = (c + .5) * 2.0 + l.ba;
                    float3 d = float3(centro.x - p.x, y - w.y, centro.y - p.y);
                    float d2 = dot(d, d);
                    float3 L = d * rsqrt(max(d2, 1e-4));
                    float fuerza = l.r * Destello(l.g * 2.0) * saturate(1 - d2 / 36) / (1 + d2 * .25);
                    if (fuerza < .002 || dot(ng, L) <= 0 || Tapado(desde, centro)) continue;
                    viene += L * fuerza * 3;
                    float3 H = normalize(L + V);
                    float ancho = .25 / max(sqrt(d2), .8);              // el panel no es un punto
                    brillo += fuerza * saturate(dot(n, L)) * Lobulo(n, H, saturate(a + ancho * .5));
                    brilloBarniz += fuerza * saturate(dot(nBarniz, L)) * Lobulo(nBarniz, H, saturate(ac + ancho * .35));
                }
                float3 Ld = normalize(viene);

                float relieve = 1 + clamp(dot(n - ng, Ld) * 1.6, -.4, .4);
                float3 difuso = albedo * (1 - metal);
                float3 col = difuso * luz * relieve;

                float NoV = saturate(dot(n, V));
                float3 F0 = lerp(float3(.035, .035, .035), albedo, metal);
                float3 F = F0 + (1 - F0) * pow(1 - NoV, 5) * (1 - rugoso);
                float3 R = reflect(-V, n);
                col += F * Sala(R, luz, rugoso) * lerp((1 - rugoso) * .5, 1.05, metal);
                col += F * CALIDO * brillo * lerp(.9, .95, metal);

                float Fb = barniz * (.045 + .955 * pow(1 - saturate(dot(nBarniz, V)), 5));
                col = col * (1 - Fb * .6) + Fb * Sala(reflect(-V, nBarniz), luz, rugosoBarniz) * (1 - rugosoBarniz);
                col += barniz * .016 * CALIDO * brilloBarniz;

                // El moho es aterciopelado y devuelve algo de luz aun siendo oscuro; se reconoce por su verde.
                float vello = (1 - metal) * smoothstep(.82, .98, pintado.g / max(pintado.r, .004)) * (1 - barniz * .5);
                col += vello * (albedo * .6 + float3(.012, .014, .010)) * luz;
                col *= AmbienteZona(w + ng * .14);
                col += Linterna(w, n, V, difuso, lerp(rugoso, rugosoBarniz, barniz), 0);
                col += Linterna(w, n, V, F0 * metal * 1.5, rugoso, 0);
                return half4(Salida(Niebla(Grado(col) * _N0Parpadeo.w, dist)), 1);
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
            half4 Norm(Varyings i) : SV_Target { return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }
}
