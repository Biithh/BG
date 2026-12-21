Shader "BG/Explorador" {
Properties {
 _BaseMap("Color",2D)="white"{}
 _Relieve("Relieve",2D)="bump"{}
 _Superficie("Superficie",2D)="white"{}
 _Completo("Cuerpo entero",Float)=0
 _Apoyo("Apoyo",Float)=0
}
SubShader {
 Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
 Pass {
 Tags {"LightMode"="SRPDefaultUnlit"}
 HLSLPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
 TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
 TEXTURE2D(_Relieve); SAMPLER(sampler_Relieve);
 TEXTURE2D(_Superficie); SAMPLER(sampler_Superficie);
 CBUFFER_START(UnityPerMaterial)
 float _Completo,_Apoyo,_Agarre,_Suelo;float4 _Retroceso;
 CBUFFER_END
 struct V{float4 pos:SV_POSITION;float3 world:TEXCOORD0;float3 n:TEXCOORD1;float4 t:TEXCOORD2;float2 uv:TEXCOORD3;float4 bind:TEXCOORD4;};
 V vert(float4 p:POSITION,float3 n:NORMAL,float4 t:TANGENT,float2 uv:TEXCOORD0,float4 bind:TEXCOORD1){
    V o;o.world=TransformObjectToWorld(p.xyz);if(_Completo<.5){
        float recorte=smoothstep(.28,1.32,bind.y)-.32*(1-smoothstep(.13,.5,bind.y));
        o.world.xyz-=_Retroceso.xyz*recorte;
        float dorsal=smoothstep(.94,1.19,bind.y)*_Suelo;
        o.world.y-=dorsal*(max(0,-bind.z-.018)+.12*smoothstep(1.05,1.39,bind.y));
    }
    o.pos=TransformWorldToHClip(o.world);
    o.uv=uv;o.bind=bind;o.n=TransformObjectToWorldNormal(n);
    o.t=float4(TransformObjectToWorldDir(t.xyz),t.w);return o;
 }
 float4 frag(V i):SV_Target{
    float h=i.bind.y,x=abs(i.bind.x);
    bool arm=i.bind.w>.49;
    bool glove=arm&&(i.bind.x>0?_Agarre>.5:_Apoyo>.5);
    if(_Completo<.5 && (h>lerp(1.21,1.445,_Suelo) || (arm&&glove)))discard;
    if(glove && x>.49)discard;
    bool eye=i.uv.x>1.8;
    float3 c=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv).rgb;
    #if defined(UNITY_COLORSPACE_GAMMA)
    c=SRGBToLinear(c);
    #endif
    float red=smoothstep(2.65,4.4,c.r/(c.g+.005));
    float jacket=red*max(1-smoothstep(1.51,1.56,h),(1-smoothstep(1.57,1.60,h))*(1-smoothstep(.14,.18,i.bind.z)));
    float hair=smoothstep(1.49,1.54,h)*smoothstep(1.42,3.55,c.g/(c.b+.006));
    c=lerp(c,c.r*float3(.183,.213,.185),jacket);
    c*=lerp(1,float3(.27,.33,.41),hair);
    c*=lerp(1,float3(.048,.09,.13),smoothstep(.45,.47,x)*(1-smoothstep(.99,1.03,h)));
    c.r*=.85;
    float3 n=normalize(i.n),t=normalize(i.t.xyz),b=cross(n,t)*i.t.w;
    float3 map=SAMPLE_TEXTURE2D(_Relieve,sampler_Relieve,i.uv).xyz*2-1;
    float rough=SAMPLE_TEXTURE2D(_Superficie,sampler_Superficie,i.uv).g;
    if(!eye)n=normalize(n+.54*(t*map.x+b*map.y));
    else c=float3(i.uv.x-2,i.uv.y,i.uv.y*1.14);
    float3 l=normalize(float3(-.44,.86,.54)),v=normalize(GetWorldSpaceViewDir(i.world));
    float facing=saturate(dot(n,l)*.65+.35);
    float gloss=pow(saturate(dot(n,normalize(v+l))),eye?114:lerp(95,18,rough));
    float edge=pow(1-saturate(dot(n,v)),4);
    float3 rgb=c*(.39+facing*.78)*float3(1,.907,.74)+gloss*(eye?.76:.023)+edge*.023;
    rgb*=lerp(1.13,1,_Completo);
    #if defined(UNITY_COLORSPACE_GAMMA)
    rgb=LinearToSRGB(rgb);
    #endif
    return float4(rgb,1);
 }
 ENDHLSL
 }
}
}