Shader "BG/Techo19" {
 Properties{ _BaseMap("Placas",2D)="white"{} _Parte("Parte",Float)=0 }
 SubShader{
 Tags{"RenderPipeline"="UniversalPipeline" "RenderType"="Opaque"}
 Pass{
 HLSLPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
 TEXTURE2D(_BaseMap);SAMPLER(sampler_BaseMap);
 CBUFFER_START(UnityPerMaterial)
 float4 _BaseMap_ST;
 float _Parte;
 CBUFFER_END
 float4 _Fallo20;
 struct V{float4 clip:SV_POSITION;float3 p:TEXCOORD0;float2 uv:TEXCOORD1;float3 n:TEXCOORD2;};
 V vert(float4 p:POSITION,float2 uv:TEXCOORD0,float3 n:NORMAL){
 V o;o.p=TransformObjectToWorld(p.xyz);o.clip=TransformWorldToHClip(o.p);o.uv=TRANSFORM_TEX(uv,_BaseMap);o.n=TransformObjectToWorldNormal(n);return o;}
 half4 frag(V i):SV_Target{
 float2 cell=round((i.p.xz-float2(1.75,-22.25))/3.5);
 float2 q=abs(i.p.xz-float2(1.75,-22.25)-cell*3.5);
 float3 c=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv).rgb;
 #if defined(UNITY_COLORSPACE_GAMMA)
 c=SRGBToLinear(c);
 #endif
 float2 d=max(0,q-float2(.54,.24));
 float3 tinte=lerp(float3(1,.89,.67),float3(.88,.96,1),step(i.p.x,24)*.55);
 float3 n=normalize(i.n);
 float oscuro=1-.87*(1-smoothstep(21,27,i.p.x))*smoothstep(-1,2,i.p.z)*(1-smoothstep(11,15,i.p.z));
 if(_Parte==0){
   c*=tinte*(.32+.25*exp(-dot(d,d)*1.8))*(.8+.2*sin(i.p.x*.54+i.p.z*.46));
 }else if(_Parte==1){
   float led=exp(-abs(q.y-.13)*13)*(1-smoothstep(.48,.55,q.x));
   float ala=saturate(-n.y*.6+abs(n.z)*.35+.24);
   float espesor=(i.p.z<0?4.2:4.8)-i.p.y;
   float fondo=1-smoothstep(.021,.03,espesor);
   float luz=1-step(.5,1-abs(fmod(cell.x*17+cell.y*7,13)-1));
   luz*=1-step(15.5,cell.x)*step(1.5,cell.y)*step(cell.y,3.5);
   float moldura=.105+.204*ala+.24*abs(n.z);
   float chapa=.16+.43*led+.095*abs(n.y);
   c=tinte*lerp(moldura,chapa,fondo)*lerp(.42,1,luz);
 }else if(_Parte==2){
   float borde=1-smoothstep(.454,.53,q.x);
   c=float3(1,.987,.885)*(2.4+2.6*borde)*(.8+.2*abs(n.y));
 }else if(_Parte==4)c=tinte*(.12+.09*abs(n.y));
 else c=tinte*(.055+.16*abs(n.y));
 float2 delta=cell*3.5+float2(1.75,-22.25)-_Fallo20.xy;
 float corte=_Fallo20.z*(1-step(.01,dot(delta,delta)));
 if(_Parte==2)c=lerp(c,tinte*.09,saturate(corte*1.03));
 else if(_Parte==1)c*=1-.62*corte;
 else if(_Parte==0)c*=1-.28*corte*exp(-dot(d,d)*1.6);
 c*=oscuro;
 #if defined(UNITY_COLORSPACE_GAMMA)
 c=LinearToSRGB(c);
 #endif
 return float4(c,1);
 }
 ENDHLSL
 }
 }
}

