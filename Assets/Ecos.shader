Shader "Cartografo/Ecos" {
Properties {
 _Indirecta("Rebote",3D)="black"{}
 _AO("Contacto",3D)="white"{}
 _MainTex("Superficie",2D)="white"{}
 _Sombras("Visibilidad",2D)="white"{}
 _Luces("Tubos",2D)="white"{}
 _Tinte("Pigmento",Vector)=(1,1,1,1)
 _Datos("Acabado",Vector)=(0,0,0,0)
}
SubShader {
 Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" }
 Pass {
 HLSLPROGRAM
 #pragma target 4.5
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 TEXTURE2D(_MainTex);SAMPLER(sampler_MainTex);
 TEXTURE3D(_Indirecta);SAMPLER(sampler_Indirecta);
 TEXTURE3D(_AO);SAMPLER(sampler_AO);TEXTURE2D(_Sombras);TEXTURE2D(_Luces);
 CBUFFER_START(UnityPerMaterial)
 float4 _Tinte,_Datos;
 CBUFFER_END
 struct Input {float4 p:POSITION;float3 n:NORMAL;float2 uv:TEXCOORD0;};
 struct V {float4 p:SV_POSITION;float3 n:NORMAL;float2 uv:TEXCOORD0;float3 w:TEXCOORD1;};
 V vert(Input v){V o;o.w=TransformObjectToWorld(v.p.xyz);o.p=TransformWorldToHClip(o.w);o.n=TransformObjectToWorldNormal(v.n);o.uv=v.uv;return o;}
 float hash(float2 x){float3 p=frac(x.xyx*.1031);p+=dot(p,p.yzx+33.33);return frac((p.x+p.y)*p.z);}
 float noise(float2 p){float2 i=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(hash(i),hash(i+float2(1,0)),f.x),lerp(hash(i+float2(0,1)),hash(i+1),f.x),f.y);}
 float compareZ(int2 pix,float z,float b){return smoothstep(-b,b,LOAD_TEXTURE2D(_Sombras,pix).r-z+1.86*b);}
 float tap(float3 delta,float dist,int id,float nd,float2 offset){
 float2 uv=(-delta.xz/(dist+delta.y)*.5+.5)*192-.5;
 uv=clamp(uv+offset,0,190.99);
 int2 p=int2(uv)+int2(id%8,id/8)*192;
 float2 f=frac(uv);
 float b=.007+.008*dist/max(.15,nd);
 return lerp(lerp(compareZ(p,dist,b),compareZ(p+int2(1,0),dist,b),f.x),
 lerp(compareZ(p+int2(0,1),dist,b),compareZ(p+1,dist,b),f.x),f.y);
 }
 float4 _PersonaA,_PersonaB;
 float _Eco;
 float shadow(float3 d,float r,int id,float nd){
 float mid=tap(d,r,id,nd,0);
 float2 radius=float2(1.22,.69)*saturate(r*.53);
 return .28*mid+.18*(tap(d,r,id,nd,radius)+tap(d,r,id,nd,-radius)+tap(d,r,id,nd,radius*float2(1,-1))+tap(d,r,id,nd,radius*float2(-1,1)));
 }
 float penumbra(float3 p,float3 d,float3 person){
 float2 x=person.xz-p.xz;
 float t=clamp(dot(x,d.xz)/(.01+dot(d.xz,d.xz)),0,saturate((1.62-p.y)/max(.001,d.y)));
 float gap=length(x-d.xz*t);
 return 1-.66*(1-smoothstep(.14,.31+t*.48,gap))*saturate((1.72-p.y)*5);
 }
 float tube(float3 p){
 float zona=1-smoothstep(.55,2.1,distance(p.xz,float2(-9.15,19.25)));
 return 1-zona*_Eco*.86;
 }
 float4 frag(V i):SV_Target {
 float3 N=normalize(i.n),P=i.w,Vw=normalize(_WorldSpaceCameraPos-P);
 float3 baseCol=SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,i.uv).rgb;
 #ifdef UNITY_COLORSPACE_GAMMA
 baseCol=pow(abs(baseCol),2.2);
 #endif
 baseCol*=_Tinte.rgb;
 float kind=_Datos.z, rough=_Datos.x;
 if(kind==1)return float4(lerp(_Tinte.rgb,1,.73)*tube(P),1);
 if(kind==8)baseCol=lerp(baseCol,float3(.37,.26,.12),.55*smoothstep(3,10,distance(P,_WorldSpaceCameraPos)));
 float2 uv=abs(N.y)>.65?P.xz:(abs(N.x)>.65?P.zy:P.xy);
 float age=noise(uv*1.6)*.7+noise(uv*14)*.3;
 float grit=hash(floor(uv*520));
 float micro=1-saturate(length(fwidth(uv))*90);
 baseCol*=.89+.19*age+.085*(grit-.5)*micro;
 if(kind==2){
 float2 grain=abs(N.x)>.7?uv*float2(86,3):uv*float2(2,92);
 baseCol*=.38+.46*noise(grain+noise(uv*6)*2)+.16*noise(grain*3);
 }
 if(kind==3||kind==4||kind==5){
 float2 tile=uv*(kind==3?5:kind==4?2.5:1);
 float2 gap=abs(frac(tile+.5)-.5);
 float2 aa=max(fwidth(tile)*.5,.0001);
 float2 edge=1-saturate((min(gap+aa,.008)-max(gap-aa,-.008))/(2*aa));
 float fill=edge.x*edge.y;
 baseCol*=lerp(.32,.91+.13*hash(floor(tile)),fill);
 rough=lerp(.8,rough,fill);
 if(kind==5)baseCol*=.75+.28*noise(uv*100);
 }
 if(kind==6)baseCol*=.72+.28*saturate(abs(P.y-.13)*2.8);
 float3 illumination=float3(.069,.055,.036)*(.8+.2*N.y);
 float3 spec=0;
 [loop]for(int j=0;j<(int)_Datos.w;j++){
 float4 lamp=LOAD_TEXTURE2D(_Luces,int2(j,0));
 float3 d=lamp.xyz-P;
 float r=dot(d,d);
 if(r>64||d.y<.001)continue;
 float len=sqrt(max(r,.0001));
 float3 L=d/len;
 float nd=saturate(dot(L,N));
 float fall=saturate(1-r/64);
 float3 tint=lamp.w<0?float3(.84,.9,.91):float3(1,.845,.63);
 float3 power=tint*abs(lamp.w)*.285*fall*fall/(r+.65);
 power*=tube(lamp.xyz);
 illumination+=.014*power;
 if(nd<.001)continue;
 float visibility=shadow(d,len,j,nd);
 if(kind!=7&&abs(P.x)<10&&abs(P.z-4)<7)visibility*=penumbra(P,d,_PersonaA.xyz)*penumbra(P,d,_PersonaB.xyz);
 float3 direct=power*visibility*(.3+.7*L.y);
 illumination+=direct*nd;
 float3 R=reflect(-Vw,N);
 float3 nearLamp=d-clamp(d-R*max(0,dot(R,d)),float3(-.54,0,-.23),float3(.54,0,.23));
 float highlight=pow(saturate(dot(normalize(nearLamp),R)),lerp(195,8,rough));
 if((kind==4||kind==5)&&N.y>.9){
 float2 off=d.xz-R.xz*d.y/max(.02,R.y);
 float2 blur=max(abs(off)-float2(.54,.24),0);
 float g=exp(-dot(blur,blur)*1.8);
 spec+=tint*g*visibility*(.023+.15*pow(1-saturate(dot(Vw,N)),3))*(.2+.8*age);
 }
 spec+=direct*highlight*(.035+.68*pow(1-saturate(dot(Vw,N)),4)+_Datos.y*.29)*(1-rough)*2.5;
 }
 float core=1-smoothstep(13,19,abs(P.x));
 float stairs=core*(1-smoothstep(2,5,abs(P.z-8)));
 float hall=core*(1-smoothstep(6,14,abs(P.z)));
 float archive=smoothstep(15,19,P.z);
 illumination+=float3(.076,.043,.012)*hall+float3(.087,.054,.019)*stairs;
 illumination*=lerp(float3(1,1,1),float3(1.22,1.08,.88),core);
 illumination+=archive*float3(.039,.038,.029);
 float indirect=SAMPLE_TEXTURE3D(_Indirecta,sampler_Indirecta,(P+N*.29).xzy/float3(76.8,51.2,6.4)+float3(20/76.8,16/51.2,0)).r;
 float bounce=smoothstep(.025,.64,indirect);
 float3 sky=float3(.069,.055,.036)+float3(.076,.043,.012)*hall+float3(.087,.054,.019)*stairs+archive*float3(.039,.038,.029);
 illumination+=sky*(bounce*.79-.49);
 illumination+=float3(.041,.023,.005)*bounce*core;
 float ceiling=saturate(-N.y)*smoothstep(2.45,2.77,P.y);
 illumination*=lerp(float3(1,1,1),float3(.81,.69,.52),ceiling*core);
 illumination+=float3(.049,.021,.005)*stairs*(1-ceiling);
 illumination*=1+float3(.045,-.025,-.105)*core*(1-archive*.5);
 float3 rgb=baseCol*max(illumination,.012)+spec;
 if(kind==3||kind==4||kind==5){
 float3 refl=reflect(-Vw,N);
 float sheen=pow(1-saturate(dot(Vw,N)),3);
 rgb+=float3(.037,.053,.057)*sheen*(.58+age);
 rgb*=.86+.15*saturate(P.y*2)+.18*max(N.y,0);
 }
 float3 vol=(P+N*.107).xzy+float3(20,16,0);
 float occlusion=SAMPLE_TEXTURE3D(_AO,sampler_AO,vol/float3(76.8,51.2,8)).r;
 rgb*=max(.23,1-1.28*occlusion);
 if(P.y<.03){
  float2 a=(P.xz-_PersonaA.xz)*float2(2.4,3);
  float2 b=(P.xz-_PersonaB.xz)*float2(2.4,3);
  rgb*=1-.65*exp(-min(dot(a,a),dot(b,b)));
 }
 float haze=1-exp(-.00024*dot(P-_WorldSpaceCameraPos,P-_WorldSpaceCameraPos));
 rgb=lerp(rgb,float3(.14,.107,.067),haze);
 rgb=rgb/(1+rgb*.71);
 float2 q=i.p.xy/_ScreenParams.xy-.5;
 rgb*=1-.47*dot(q,q);
 #ifdef UNITY_COLORSPACE_GAMMA
 rgb=pow(max(0,rgb),1/2.2);
 #endif
 return float4(rgb,1);
 }
 ENDHLSL
 }
}
}
