// El tirón al cruzar: la imagen entera se arremolina y se mete hacia el centro. Cubre la pantalla.
Shader "BG/Remolino"
{
    Properties { _Fuerza ("Fuerza", Range(0,1)) = 0 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+900" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off ZWrite Off ZTest Always Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Fragmento
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float _Fuerza;
            CBUFFER_END
            struct Attributes { float4 pos : POSITION; };
            struct Varyings { float4 pos : SV_POSITION; };
            Varyings Vertice(Attributes i)
            {
                Varyings o;
                o.pos = float4(i.pos.xy * 2, UNITY_NEAR_CLIP_VALUE, 1);
                return o;
            }
            float3 Mirar(float2 c, float forma) { return SampleSceneColor(c / float2(forma, 1) + .5); }
            half4 Fragmento(Varyings i) : SV_Target
            {
                float forma = _ScaledScreenParams.x / _ScaledScreenParams.y, f = _Fuerza;
                float2 c = (GetNormalizedScreenSpaceUV(i.pos) - .5) * float2(forma, 1);
                float r = length(c);
                float giro = f * f * 2.8 * saturate(1 - r / 1.05), s, co;
                sincos(giro, s, co);
                float2 d = float2(c.x * co - c.y * s, c.x * s + c.y * co) * (1 - .45 * f * f);
                d += normalize(c + 1e-4) * sin(r * 38 - _Time.y * 14) * .014 * f;
                float3 color = float3(Mirar(d * (1 + .035 * f), forma).r, Mirar(d, forma).g, Mirar(d * (1 - .035 * f), forma).b);
                color *= 1 - f * smoothstep(.15, .95, r) * .85;
                color += float3(.008, .04, .11) * f * pow(saturate(sin(r * 26 - _Time.y * 11 + atan2(c.y, c.x) * 2)), 5);
                return half4(color, saturate(f * 6));
            }
            ENDHLSL
        }
    }
}
