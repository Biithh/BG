// La luminaria de rejilla (Blender/Luminarias). La luz de cada tubo viene horneada en texturas y aquí se
// suma según esté encendido, tenue, muerto, ausente o partido. Los tubos añaden lo que no se hornea:
// el resplandor del fósforo al apagarse, los cátodos en naranja y la serigrafía.
// Malla: uv0 = atlas; uv1.x = etiqueta (1-4 tubo, 11-14 casquillo, 5 lama). Ejes: x ancho, y alto, z largo.
Shader "BG/Luminaria"
{
    Properties
    {
        _Color ("Los cuatro encendidos", 2D) = "black" {}
        _Tubos ("Luz de cada tubo", 2D) = "black" {}
        _Ambiente ("Sin tubos", 2D) = "black" {}
        _Rotulo ("Serigrafía", 2D) = "black" {}
        _Estado ("Estado de cada tubo", Vector) = (0,0,0,0)
        _Grupo ("Grupo de parpadeo", Float) = 0
        _Potencia ("Potencia", Float) = 1
        _Rota ("Rota", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Fragmento
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Assets/Mapa/Mapa22Comun.hlsl"

            TEXTURE2D(_Color); SAMPLER(sampler_Color);
            TEXTURE2D(_Tubos); SAMPLER(sampler_Tubos);
            TEXTURE2D(_Ambiente); SAMPLER(sampler_Ambiente);
            TEXTURE2D(_Rotulo); SAMPLER(sampler_Rotulo);
            CBUFFER_START(UnityPerMaterial)
            float4 _Estado;
            float _Grupo, _Potencia, _Rota;
            CBUFFER_END
            // los pone Mapa22.Apagado.cs: un valor por tubo para cada grupo de parpadeo
            float4 _LumArcoA, _LumArcoB, _LumRestoA, _LumRestoB, _LumCatodoA, _LumCatodoB;

            #define ESCALA 8.0                  // las texturas guardan raíz(luz / 8)
            #define EXPOSICION 0.518            // de la exposición de sus renders a la tabla de color del mapa

            struct Attributes { float4 pos : POSITION; float3 nor : NORMAL; float2 uv : TEXCOORD0; float2 id : TEXCOORD1; };
            struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; float3 os : TEXCOORD3; nointerpolation float id : TEXCOORD4; float3 no : TEXCOORD5; float3 vo : TEXCOORD6; };

            Varyings Vertice(Attributes i)
            {
                Varyings o;
                float3 p = i.pos.xyz;
                if (_Rota > .5 && abs(i.id.x - 5) < .5)                 // la lama vencida cuelga de un extremo
                {
                    float dz = p.z - .578;
                    p.y += dz * .22; p.x -= dz * .16;
                }
                o.ws = TransformObjectToWorld(p);
                o.pos = TransformWorldToHClip(o.ws);
                o.n = TransformObjectToWorldNormal(i.nor);
                o.uv = i.uv; o.os = i.pos.xyz; o.id = i.id.x;
                o.no = i.nor; o.vo = TransformWorldToObject(_WorldSpaceCameraPos) - i.pos.xyz;
                return o;
            }

            float Azar(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            float Manchas(float2 p)
            {
                float2 c = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                return lerp(lerp(Azar(c), Azar(c + float2(1, 0)), f.x), lerp(Azar(c + float2(0, 1)), Azar(c + 1), f.x), f.y);
            }

            float3 Luz(float3 t) { return t * t * ESCALA; }

            half4 Fragmento(Varyings i, bool cara : SV_IsFrontFace) : SV_Target
            {
                float3 n = normalize(i.n) * (cara ? 1 : -1);
                float3 aCamara = _WorldSpaceCameraPos - i.ws;
                float dist = length(aCamara);
                float3 V = aCamara / dist;

                float4 e = _Estado;
                float4 entero = 1 - step(.5, e);
                float4 tenue = step(.5, e) * (1 - step(1.5, e));
                float4 muerto = step(1.5, e) * (1 - step(2.5, e));
                float4 vivo = entero + tenue;

                float4 arco = _N0Parpadeo.xxxx, resto = 0, catodo = 0;
                if (_Grupo > 1.5) { arco = _LumArcoB; resto = _LumRestoB; catodo = _LumCatodoB; }
                else if (_Grupo > .5) { arco = _LumArcoA; resto = _LumRestoA; catodo = _LumCatodoA; }
                float4 a = arco * (entero + tenue * .17);
                resto *= vivo; catodo *= vivo;

                float4 t4 = SAMPLE_TEXTURE2D(_Tubos, sampler_Tubos, i.uv);
                float4 L = t4 * t4 * ESCALA;
                float3 todos = Luz(SAMPLE_TEXTURE2D(_Color, sampler_Color, i.uv).rgb);
                float3 sinTubos = Luz(SAMPLE_TEXTURE2D(_Ambiente, sampler_Ambiente, i.uv).rgb);

                float3 col, brillo = 0;
                int id = (int)(i.id + .5);
                if (id >= 1 && id <= 4)                                  // el vidrio del tubo
                {
                    float4 sel = float4(id == 1, id == 2, id == 3, id == 4);
                    float s = dot(e, sel), z = i.os.z, ay = abs(z);
                    if (s > 2.5 && s < 3.5) discard;
                    if (s > 3.5 && z > -.29 && z < .40) discard;
                    float limbo = lerp(.42, 1, saturate(abs(dot(n, V)) / .85));
                    float puntas = lerp(1, .38, smoothstep(.40, .545, ay));
                    float d = (ay - .522) / .011;
                    float otros = max(dot(L, a) - dot(L * a, sel), 0);
                    float3 frio = float3(.50, .49, .43) * (.012 + .03 * _Potencia + otros * .25);
                    if (dot(muerto, sel) > .5)
                        frio *= lerp(1, .04, smoothstep(.43, .535, ay + (Manchas(float2(z * 90, i.os.x * 300)) - .5) * .12));
                    float manchas = lerp(.25, 1.45, smoothstep(.30, .70, Manchas(float2(z * 38 + id * 7, i.os.x * 90 + i.os.y * 90))));
                    float3 fosforo = float3(.80, 1, .60) * .42 * manchas * lerp(1, .25, smoothstep(.30, .545, ay)) * limbo;
                    float c = smoothstep(.47, .54, ay);
                    float3 cat = float3(1, .30, .045) * 2.6 * c * c * lerp(.6, 1.4, Manchas(float2(z * 140, i.os.x * 400)));
                    col = frio + fosforo * dot(resto, sel) + cat * dot(catodo, sel);
                    // el vidrio encendido se salta la tabla de color para que deslumbre
                    brillo = float3(3.1, 3.15, 2.76) * puntas * (1 - .6 * exp(-d * d)) * limbo * dot(a, sel)
                           * lerp(float3(1, 1, 1), float3(1, .72, .46), max(smoothstep(.45, .545, ay), dot(tenue, sel)));

                    // serigrafía, enrollada en el vidrio (en la malla los tubos van estirados en alto para que el mapa no los aplaste)
                    float xt = -.45 + .3 * (id - 1);
                    float giro = id == 1 ? .1 : id == 2 ? -.2 : id == 3 ? .25 : -.05;
                    float ang = atan2(i.os.x - xt, -(i.os.y + .048) * .55);
                    float2 r = float2((z + .435) / .2, (ang - giro) * .01313 / .0125 + .5);
                    if (all(r > 0) && all(r < 1)) { float tinta = 1 - .7 * SAMPLE_TEXTURE2D_LOD(_Rotulo, sampler_Rotulo, r, 0).r; col *= tinta; brillo *= tinta; }
                }
                else
                {
                    if (id >= 11 && id <= 14)
                    {
                        float s = dot(e, float4(id == 11, id == 12, id == 13, id == 14));
                        if (s > 2.5 && s < 3.5) discard;
                    }
                    float3 frente = float3(1, .69, .42);
                    float3 pesa = a.x * L.x * lerp(float3(1, 1, 1), frente, tenue.x)
                                + a.y * L.y * lerp(float3(1, 1, 1), frente, tenue.y)
                                + a.z * L.z * lerp(float3(1, 1, 1), frente, tenue.z)
                                + a.w * L.w * lerp(float3(1, 1, 1), frente, tenue.w);
                    col = todos * pesa / max(dot(L, 1), 1e-4);
                    col += dot(L, resto) * .022 * float3(.80, 1, .60) + dot(L, catodo) * .006 * float3(1, .30, .045);
                    if (id == 6)                                         // los tubos reflejados en el aluminio martillado
                    {
                        float3 m = normalize(i.no), Vo = normalize(i.vo);
                        float grano = .08 * saturate(1 - (dist - 2) / 5);        // de lejos el martillado parpadearía
                        m.x += (Manchas(i.os.xz * 140) - .5) * grano; m.z += (Manchas(i.os.zx * 140 + 17) - .5) * grano;
                        m = normalize(m);
                        float3 R = reflect(-Vo, dot(m, Vo) < 0 ? -m : m);
                        float espejo = 0;
                        for (int k = 0; k < 4; k++)
                        {
                            float2 c = float2(-.45 + .3 * k, -.048) - i.os.xy;
                            float t = dot(c, R.xy) / max(dot(R.xy, R.xy), 1e-4);
                            if (t > 0) espejo += a[k] * (1 - smoothstep(0, .07, length(c - R.xy * t))) * (1 - smoothstep(.40, .62, abs(i.os.z + R.z * t)));
                        }
                        col += CALIDO * .3 * espejo;
                    }
                }
                col += sinTubos * CALIDO * (.09 + .10 * _Potencia);      // lo que devuelve la sala
                float zona = AmbienteZona(i.ws);
                brillo *= zona;
                col = col * zona * EXPOSICION * float3(1.34, 1.52, 1.59) + Linterna(i.ws, n, V, saturate(sinTubos / .35), .4, 0);
                return half4(Salida(Niebla(max(Grado(col), brillo) * _N0Parpadeo.w, dist)), 1);
            }
            ENDHLSL
        }
    }
}
