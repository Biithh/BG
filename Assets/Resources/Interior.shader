Shader "Cartografo/Interior" {
 Properties { _MainTex("Acabado", 2D) = "white" {} }
 SubShader {
 Tags { "RenderType"="Opaque" "Queue"="Geometry" }
 Pass {
 HLSLPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 struct Input { float4 p:POSITION; float2 uv:TEXCOORD0; float4 c:COLOR; };
 struct Raster { float4 p:SV_POSITION; float2 uv:TEXCOORD0; float3 c:TEXCOORD1; float3 world:TEXCOORD2; };
 TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
 Raster vert(Input i) {
 Raster o;
 o.world=TransformObjectToWorld(i.p.xyz);
 o.p=TransformWorldToHClip(o.world);
 o.uv=i.uv;
 o.c=i.c.rgb;
 #ifndef UNITY_COLORSPACE_GAMMA
 o.c=pow(o.c,2.2);
 #endif
 return o;
 }
 half4 frag(Raster i):SV_Target {
 float3 rgb=SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,i.uv).rgb*i.c;
 float2 q=i.p.xy/_ScreenParams.xy-.5;
 float grain=frac(52.982*frac(dot(floor(i.p.xy),float2(.06711056,.00583715))))-.5;
 return half4(rgb*(1-.38*dot(q,q)+.037*grain),1);
 }
 ENDHLSL
 }
 }
}
