// Superficies del mapa de la Revisión 22. La luz viene horneada desde Blender: en mapas de luz para
// la arquitectura y en los vértices para muebles y molduras. Un juego lleva la luz fija con su color y
// sus rebotes; el otro, solo las lámparas que parpadean (G grupo A, B grupo B). El suelo se moja según
// se acerca uno a las piscinas y refleja los paneles.
Shader "BG/Mapa22"
{
    Properties
    {
        _BaseMap ("Textura", 2D) = "white" {}
        _BumpMap ("Normal", 2D) = "bump" {}
        _AO ("Oclusion", 2D) = "white" {}
        _Luz ("Mapa de luz", 2D) = "black" {}
        _LuzColor ("Mapa de luz de color", 2D) = "black" {}
        _Tinte ("Color (lineal)", Vector) = (1,1,1,1)
        _Emision ("Emision (lineal)", Vector) = (0,0,0,0)
        _Tile ("Repeticiones por metro", Float) = 1
        _Rugoso ("Rugosidad", Float) = .8
        _Metal ("Metal", Float) = 0
        _Relieve ("Fuerza del normal", Float) = 0
        _Clase ("0 moqueta, 1 pared, 2 otro", Float) = 2
        _Mojable ("Se moja", Float) = 0
        _Vertice ("Luz en los vertices", Float) = 0
        _Corte ("Recorte por alfa", Float) = 0
        _Alfa ("Opacidad", Float) = 1
        [HideInInspector] _SrcBlend ("Src", Float) = 1
        [HideInInspector] _DstBlend ("Dst", Float) = 0
        [HideInInspector] _ZWrite ("ZWrite", Float) = 1
        [HideInInspector] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _Tinte, _Emision;
            float _Tile, _Rugoso, _Metal, _Relieve, _Clase, _Mojable, _Vertice, _Corte, _Alfa;
        CBUFFER_END
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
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
        void Recortar(float2 uv)
        {
            if (_Corte > 0) clip(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv * _Tile).a - _Corte);
        }
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Blend [_SrcBlend] [_DstBlend]
            ZWrite [_ZWrite]
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Fragmento
            #pragma target 3.5
            #include "Mapa22Comun.hlsl"

            TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
            TEXTURE2D(_AO); SAMPLER(sampler_AO);
            TEXTURE2D(_Luz); SAMPLER(sampler_Luz);
            TEXTURE2D(_LuzColor); SAMPLER(sampler_LuzColor);
            TEXTURE2D(_M22Humedad); SAMPLER(sampler_M22Humedad);
            TEXTURE2D(_M22Ruido); SAMPLER(sampler_M22Ruido);
            TEXTURE2D(_M22Muros);
            TEXTURE2D(_M22Lamp);        // por celda de 2 m: potencia, grupo, desvio x, desvio z
            TEXTURE2D(_M22LampB);       // alto, medio ancho, medio largo
            float4 _M22Plano;           // tamaño del mapa (x, z) y celdas de la rejilla (z, w)

            float Contraste(float x) { return saturate((x - .5) * 1.6 + .5); }

            float Ruido(float2 p, int canal)
            {
                float4 r = SAMPLE_TEXTURE2D(_M22Ruido, sampler_M22Ruido, p);
                return canal == 0 ? r.r : canal == 1 ? r.g : canal == 2 ? r.b : r.a;
            }

            // ¿Hay muro entre dos puntos del plano? (para que el charco no refleje la sala de al lado)
            bool Tapado(float2 a, float2 b)
            {
                float2 d = b - a;
                int n = (int)min(ceil(length(d) / .45), 16);
                [loop] for (int k = 1; k < n; k++)
                {
                    float2 q = a + d * ((float)k / n);
                    if (SAMPLE_TEXTURE2D_LOD(_M22Muros, sampler_PointClamp, q / _M22Plano.xy, 0).r > .5) return true;
                }
                return false;
            }

            float4 Celda(float2 c) { return SAMPLE_TEXTURE2D_LOD(_M22Lamp, sampler_PointClamp, (c + .5) / _M22Plano.zw, 0); }
            float4 CeldaB(float2 c) { return SAMPLE_TEXTURE2D_LOD(_M22LampB, sampler_PointClamp, (c + .5) / _M22Plano.zw, 0); }

            // Reflejo del techo en el suelo mojado: qué panel cae en la dirección reflejada.
            float3 Reflejo(float2 p, float y, float3 R, float rugoso, float3 ambiente)
            {
                float alto = 2.7;
                float4 b0 = CeldaB(floor((p + R.xz * (2.7 / R.y)) / 2.0));
                if (b0.x > y + .4) alto = b0.x - y;
                float t = alto / R.y;
                float2 toca = p + R.xz * t;
                float borroso = .03 + rugoso * rugoso * t * 1.4;
                float2 base = floor(toca / 2.0 - .5);
                float3 suma = 0; float cubierto = 0;
                for (int i = 0; i < 4; i++)
                {
                    float2 c = base + float2(i & 1, i >> 1);
                    float4 l = Celda(c);
                    if (l.r < .001) continue;
                    float4 m = CeldaB(c);
                    float2 centro = (c + .5) * 2.0 + l.ba;
                    float2 d = abs(toca - centro);
                    float panel = (1 - smoothstep(m.y - borroso, m.y + borroso, d.x)) * (1 - smoothstep(m.z - borroso, m.z + borroso, d.y));
                    if (panel < .001) continue;
                    float tubo = abs(frac((toca.x - centro.x) / .3) - .5) * .3;          // los cuatro tubos
                    panel *= lerp(1 - smoothstep(.035, .075 + borroso, tubo), .5, saturate(borroso * 6));
                    if (panel > .001 && !Tapado(p, toca)) { suma += CALIDO * 3.5 * l.r * Destello(l.g * 2.0) * panel; cubierto = max(cubierto, panel); }
                }
                float lejos = saturate(1 - (t - 7) / 12);
                return (suma + ambiente * (1 - cubierto)) * lejos;
            }

            float3x3 Tangentes(float3 N, float3 p, float2 uv)
            {
                float3 dp1 = ddx(p), dp2 = ddy(p);
                float2 du1 = ddx(uv), du2 = ddy(uv);
                float3 a = cross(dp2, N), b = cross(N, dp1);
                float3 T = a * du1.x + b * du2.x, B = a * du1.y + b * du2.y;
                float k = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
                return float3x3(T * k, B * k, N);
            }

            half4 Fragmento(Varyings i, bool cara : SV_IsFrontFace) : SV_Target
            {
                float3 w = i.ws;
                float2 p = w.xz - _N0Origen.xy;                 // metros sobre el plano
                float3 ng = normalize(i.n) * (cara ? 1 : -1);
                float3 n = ng;
                float3 aCamara = _WorldSpaceCameraPos - w;
                float dist = length(aCamara);
                float3 V = aCamara / dist;

                float2 uv = i.uv0 * _Tile;
                float4 tex = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv);
                if (_Corte > 0) clip(tex.a - _Corte);
                float3 albedo = ALineal(tex.rgb) * _Tinte.rgb;
                float rugoso = _Rugoso, mojado = 0, charco = 0;
                int clase = (int)(_Clase + .5);

                float3 lm, color;
                if (_Vertice > .5) { lm = i.uv1; color = i.uv2; }
                else
                {
                    // Unity guarda los .exr ya en gamma (el proyecto trabaja en gamma)
                    lm = ALineal(SAMPLE_TEXTURE2D(_Luz, sampler_Luz, i.uv1.xy).rgb);
                    color = ALineal(SAMPLE_TEXTURE2D(_LuzColor, sampler_LuzColor, i.uv1.xy).rgb);
                }
                float cantidad = lm.r * _N0Parpadeo.x + lm.g * _N0Parpadeo.y + lm.b * _N0Parpadeo.z;
                float3 luz = CALIDO * cantidad + color + float3(.004, .003, .0018);

                if (_Relieve > 0)
                {
                    float3 nt = UnpackNormal(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uv));
                    nt.xy *= _Relieve;
                    n = normalize(mul(normalize(nt), Tangentes(ng, w, uv)));
                    albedo *= 1 + clamp(dot(n - ng, float3(.35, .2, .25)), -.25, .25);
                }

                if (clase == 0)                                  // su moqueta: relieve del pelo y manchas de humedad vieja
                {
                    albedo *= lerp(1, SAMPLE_TEXTURE2D(_AO, sampler_AO, uv).r, .6);
                    float m = Contraste(Ruido(p * .03, 3));
                    albedo = lerp(albedo, float3(.20, .15, .07), smoothstep(.62, .80, m) * .55);
                    albedo *= lerp(.82, 1.08, Contraste(Ruido(p * .11, 0)));
                }
                else if (clase == 1)                             // papel: suciedad junto al zócalo y manchas grandes
                {
                    float2 a = float2(p.x + p.y, w.y);
                    float r1 = Contraste(Ruido(a * .45, 0));
                    float bajo = (1 - smoothstep(0, .55, abs(w.y))) * .55 * r1;
                    albedo = lerp(albedo, float3(.30, .22, .10), bajo);
                    albedo *= lerp(.84, 1.05, Contraste(Ruido(float2(p.x + p.y * .7, w.y + p.x * .3) * .07, 3)));
                }

                if (_Mojable > .5 && ng.y > .9)                  // cerca de las piscinas
                {
                    float4 h = SAMPLE_TEXTURE2D(_M22Humedad, sampler_M22Humedad, p / _M22Plano.xy);
                    mojado = h.r; charco = h.g;
                    albedo = lerp(albedo, albedo * float3(.70, .66, .57), mojado);
                    albedo = lerp(albedo, float3(.11, .09, .05), h.b * .3);
                    albedo = lerp(albedo, float3(.08, .065, .035), charco * .5);
                    rugoso = lerp(rugoso, min(rugoso, .3), mojado) * (1 - .93 * charco);
                    n = normalize(lerp(n, float3(0, 1, 0), saturate(charco + mojado * .6)));
                }

                float3 col = albedo * luz * (1 - _Metal * .35);

                // reflejos: suelo empapado y suelos pulidos
                float brillo = saturate(mojado * .55 + charco + (ng.y > .9 ? saturate((.35 - _Rugoso) * 2.5) : 0));
                if (brillo > .01)
                {
                    float3 R = reflect(-V, lerp(n, float3(0, 1, 0), saturate(charco + .6)));
                    if (R.y > .03)
                    {
                        float F = .06 + .94 * pow(1 - saturate(dot(n, V)), 4);
                        col = col * (1 - F * brillo) + Reflejo(p, w.y, R, rugoso, CALIDO * cantidad * .55 + color * .5) * F * brillo;
                    }
                }
                if (_Metal > .5) col += albedo * luz * pow(saturate(dot(reflect(-V, n), float3(0, 1, 0))), 4) * .6;

                col += Linterna(w, n, V, albedo, rugoso, charco);
                col += _Emision.rgb * (_Vertice > .5 ? max(ALineal(tex.rgb), .35) : 1);
                return half4(Salida(Niebla(Grado(col) * _N0Parpadeo.w, dist)), tex.a * _Alfa);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Prof
            half4 Prof(Varyings i) : SV_Target { Recortar(i.uv0); return i.pos.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            ZWrite On
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Norm
            half4 Norm(Varyings i) : SV_Target { Recortar(i.uv0); return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }
}
