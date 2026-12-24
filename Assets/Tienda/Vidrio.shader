// El cristal de los escaparates: casi invisible, con un brillo que crece al mirarlo de lado.
Shader "BG/Vidrio"
{
    Properties { _Color ("Color", Vector) = (.55,.6,.5,.05) }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off ZWrite Off Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Fragmento
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _Color;
            CBUFFER_END
            struct Attributes { float4 pos : POSITION; float3 nor : NORMAL; };
            struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; };
            Varyings Vertice(Attributes i)
            {
                Varyings o;
                o.ws = TransformObjectToWorld(i.pos.xyz);
                o.pos = TransformWorldToHClip(o.ws);
                o.n = TransformObjectToWorldNormal(i.nor);
                return o;
            }
            half4 Fragmento(Varyings i) : SV_Target
            {
                float lado = 1 - abs(dot(normalize(i.n), normalize(_WorldSpaceCameraPos - i.ws)));
                return half4(_Color.rgb, _Color.a + pow(lado, 4) * .25);
            }
            ENDHLSL
        }
    }
}
