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
 Cull Off
 HLSLPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
 TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
 TEXTURE2D(_Relieve); SAMPLER(sampler_Relieve);
 TEXTURE2D(_Superficie); SAMPLER(sampler_Superficie);
 CBUFFER_START(UnityPerMaterial)
 float _Completo,_Agarre,_Suelo,_Gira,_Trepa;float4 _Cuello;
 CBUFFER_END
 struct V{float4 pos:SV_POSITION;float3 world:TEXCOORD0;float3 n:TEXCOORD1;float4 t:TEXCOORD2;float2 uv:TEXCOORD3;float4 bind:TEXCOORD4;};
 V vert(float4 p:POSITION,float3 n:NORMAL,float4 t:TANGENT,float2 uv:TEXCOORD0,float4 bind:TEXCOORD1){
    // Trepando el tronco va inclinado: en vez de aplastarlo en vertical se recorta abajo.
    V o;o.world=TransformObjectToWorld(p.xyz);if(_Completo<.5&&_Trepa<.5){
        float dorsal=smoothstep(.94,1.19,bind.y)*_Suelo*step(bind.w,.49);
        o.world.y-=dorsal*(max(0,-bind.z-.018)+.12*smoothstep(1.05,1.39,bind.y));
        // De pie o agachado, cuello y cabeza se cierran en un punto sobre el pecho.
        // Borrarlos dejaba la chaqueta abierta y se veía el suelo a través.
        float radio=length(float2(bind.x,bind.z-.04));
        float cuello=1-smoothstep(0,.025,radio-lerp(.085,.17,saturate((bind.y-1.50)/.05)));
        float cierre=saturate((bind.y-1.40)/.05)*cuello*step(_Suelo,.5)*step(bind.w,.49);
        o.world.xz=lerp(o.world.xz,_Cuello.xz,cierre);
        o.world.y-=max(0,bind.y-1.27)*.96*(1-_Suelo)*step(bind.w,.49);
    }
    o.pos=TransformWorldToHClip(o.world);
    o.uv=uv;o.bind=bind;o.n=TransformObjectToWorldNormal(n);
    o.t=float4(TransformObjectToWorldDir(t.xyz),t.w);return o;
 }
 float4 frag(V i,bool cara:SV_IsFrontFace):SV_Target{
    float h=i.bind.y,x=abs(i.bind.x);
    bool arm=i.bind.w>.49;
    // La mano siempre es el guante del equipo. Tumbado, o con la linterna, también su manga.
    bool guante=arm&&(_Suelo>.5||(i.bind.x>0&&_Agarre>.5));
    if(_Completo<.5 && ((arm&&h>1.39) || (!arm&&_Suelo>.5&&h>lerp(1.25,1.445,_Gira)) || guante))discard;
    if(_Completo<.5 && _Trepa>.5 && h>(arm?1.33:1.26))discard;
    // Capucha y correas por encima del cuello quedan fuera de la primera persona.
    if(_Completo<.5 && _Suelo<.5 && !arm && h>1.45 && length(float2(i.bind.x,i.bind.z-.04))>lerp(.11,.195,saturate((h-1.50)/.05)))discard;
    // Corte perpendicular al antebrazo, justo dentro del puño del guante.
    if(arm && (x-.497)*.613-(h-.970)*.790>.016)discard;
    // En primera persona, por cualquier abertura se ve el forro de la prenda y no el suelo.
    // Desde fuera se siguen ocultando las caras interiores, como antes.
    if(!cara){
        if(_Completo>.5)discard;
        float3 forro=h>.95?float3(.055,.08,.055):float3(.045,.045,.05);
        #if defined(UNITY_COLORSPACE_GAMMA)
        forro=LinearToSRGB(forro);
        #endif
        return float4(forro,1);
    }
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
    c*=lerp(1,float3(.048,.09,.13),smoothstep(.45,.47,x)*(1-smoothstep(.99,1.03,h))*(arm?0:1));
    c.r*=.85;
    // En primera persona el cierre del cuello se ve como tela de la chaqueta, no como un hueco.
    float radio=length(float2(i.bind.x,i.bind.z-.04));
    float tapa=_Completo<.5&&_Suelo<.5&&!arm?saturate((h-1.35)/.04)*(1-smoothstep(0,.03,radio-lerp(.095,.17,saturate((h-1.50)/.05)))):0;
    float cremallera=(1-smoothstep(.008,.013,x))*step(.05,i.bind.z);
    c=lerp(c,lerp(float3(.068,.095,.066),float3(.018,.016,.016),cremallera),tapa);
    float3 n=normalize(i.n),t=normalize(i.t.xyz),b=cross(n,t)*i.t.w;
    float3 map=SAMPLE_TEXTURE2D(_Relieve,sampler_Relieve,i.uv).xyz*2-1;
    float rough=SAMPLE_TEXTURE2D(_Superficie,sampler_Superficie,i.uv).g;
    if(!eye)n=normalize(n+.54*(t*map.x+b*map.y));
    else c=float3(i.uv.x-2,i.uv.y,i.uv.y*1.14);
    n=normalize(lerp(n,float3(0,1,0),tapa*.6));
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