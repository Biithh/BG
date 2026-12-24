Shader "BG/Portal"
{
    Properties { _Destino ("Vista", 2D) = "black" {}
        _Fuerza ("Fuerza", Range(0,1)) = 0 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+10" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off ZWrite Off ZTest Always Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Fragmento
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_Destino); SAMPLER(sampler_Destino);
            CBUFFER_START(UnityPerMaterial)
                float _Fuerza;
            CBUFFER_END
            struct Attributes { float4 pos : POSITION; float2 uv : TEXCOORD0; };
            struct Varyings { float4 pos : SV_POSITION; float4 pantalla : TEXCOORD0; float2 uv : TEXCOORD1; };
            Varyings Vertice(Attributes i)
            {
                Varyings o;
                float4 marco = TransformObjectToHClip(i.pos.xyz);
                // Al alcanzar el papel el marco sale del campo de visión.
                float2 esquina = (i.uv*2-1)*float2(-1,_ProjectionParams.x);
                float4 todo = float4(esquina*1.04,UNITY_NEAR_CLIP_VALUE,1);
                o.pos = lerp(marco,todo*max(.15,marco.w),smoothstep(.55,.96,_Fuerza));
                o.pantalla = ComputeScreenPos(o.pos);
                o.uv = i.uv;
                return o;
            }
            half4 Fragmento(Varyings i) : SV_Target
            {
                float2 uv = i.pantalla.xy/i.pantalla.w;
                half3 color = SAMPLE_TEXTURE2D(_Destino,sampler_Destino,uv).rgb;
                float2 borde = min(i.uv,1-i.uv)*float2(.92,2.1);
                float marco = smoothstep(0,.04,min(borde.x,borde.y));
                float a = smoothstep(.04,.93,_Fuerza)*lerp(marco,1,smoothstep(.48,.84,_Fuerza));
                return half4(color,a);
            }
            ENDHLSL
        }
    }
}
