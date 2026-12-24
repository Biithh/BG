// Paneles, tubos, cables y cristales del mapa de la Revisión 22 (los del Nivel 0, con su acabado).
// Color por vértice; uv0 = (emisión, grupo de parpadeo), uv1 = (luz que recibe, es cristal).
Shader "BG/Mapa22Lampara"
{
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
            #include "Mapa22Comun.hlsl"

            struct Attributes { float4 pos : POSITION; float3 nor : NORMAL; float4 color : COLOR; float2 uv0 : TEXCOORD0; float2 uv1 : TEXCOORD1; };
            struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float4 color : TEXCOORD2; float2 uv0 : TEXCOORD3; float2 uv1 : TEXCOORD4; };

            Varyings Vertice(Attributes i)
            {
                Varyings o;
                o.ws = TransformObjectToWorld(i.pos.xyz);
                o.pos = TransformWorldToHClip(o.ws);
                o.n = TransformObjectToWorldNormal(i.nor);
                o.color = i.color; o.uv0 = i.uv0; o.uv1 = i.uv1;
                return o;
            }

            half4 Fragmento(Varyings i, bool cara : SV_IsFrontFace) : SV_Target
            {
                float3 n = normalize(i.n) * (cara ? 1 : -1);
                float3 aCamara = _WorldSpaceCameraPos - i.ws;
                float dist = length(aCamara);
                float3 V = aCamara / dist;
                float d = Destello(i.uv0.y);
                float3 col;
                if (i.uv0.x > 0)                              // tubo encendido
                    col = i.color.rgb * i.uv0.x * d * float3(2.7, 2.35, 1.9);
                else
                {
                    float forma = .55 + .45 * saturate(dot(n, V));
                    col = i.color.rgb * (.012 + CALIDO * (i.uv1.x * d + .07) * forma);        // .07: rebote del techo en las apagadas
                    if (i.uv1.y > .5)                         // cristal: oscuro de frente, brilla de canto
                    {
                        float F = pow(1 - saturate(dot(n, V)), 3);
                        col = col * .35 + CALIDO * (.06 + F * .9) * i.uv1.x;
                    }
                    col *= AmbienteZona(i.ws);
                    col += Linterna(i.ws, n, V, i.color.rgb, i.uv1.y > .5 ? .05 : .6, i.uv1.y);
                }
                if (i.uv0.x <= 0) col = Grado(col);
                return half4(Salida(Niebla(col * _N0Parpadeo.w, dist)), 1);
            }
            ENDHLSL
        }
    }
}
