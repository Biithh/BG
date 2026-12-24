// Las Fosas y El Atrio: la luz de Blender va horneada en los vértices (uv2) y el acabado de color,
// la niebla y la linterna son los del mapa.
Shader "BG/Sala"
{
    Properties
    {
        _BaseMap ("Textura", 2D) = "white" {}
        _Tinte ("Color (lineal)", Vector) = (1,1,1,1)
        _Escala ("Repetición", Float) = 1
        _Emision ("Emisión", Float) = 0
        _Exposicion ("Exposición", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _Tinte;
            float _Escala, _Emision, _Exposicion;
        CBUFFER_END
        struct Attributes { float4 pos : POSITION; float3 nor : NORMAL; float2 uv : TEXCOORD0; float3 luz : TEXCOORD1; };
        struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; float3 luz : TEXCOORD3; };
        Varyings Vertice(Attributes i)
        {
            Varyings o;
            o.ws = TransformObjectToWorld(i.pos.xyz);
            o.pos = TransformWorldToHClip(o.ws);
            o.n = TransformObjectToWorldNormal(i.nor);
            o.uv = i.uv * _Escala; o.luz = i.luz;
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

            half4 Fragmento(Varyings i, bool cara : SV_IsFrontFace) : SV_Target
            {
                float3 n = normalize(i.n) * (cara ? 1 : -1);
                float3 aCamara = _WorldSpaceCameraPos - i.ws;
                float dist = length(aCamara);
                float3 albedo = ALineal(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb) * _Tinte.rgb;
                float3 col = albedo * i.luz * _Exposicion + _Tinte.rgb * _Emision;
                col += Linterna(i.ws, n, aCamara / dist, albedo, .9, 0);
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
