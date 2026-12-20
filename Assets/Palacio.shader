Shader "Cartografo/Palacio"{
 Properties{_Pigmento("Color",Vector)=(1,1,1,1) _Tipo("Zona, acabado, brillo, metal",Vector)=(0,0,0,0)}
 SubShader{Tags{"RenderPipeline"="UniversalPipeline"} Pass{Cull Off
 HLSLPROGRAM
 #pragma target 4.5
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 TEXTURE2D(_Espejo);SAMPLER(sampler_Espejo);
 CBUFFER_START(UnityPerMaterial)
 float4 _Pigmento,_Tipo;
 CBUFFER_END
 struct A{float4 p:POSITION;float3 n:NORMAL;};
 struct V{float4 p:SV_POSITION;float3 w:TEXCOORD0;float3 n:TEXCOORD1;float4 s:TEXCOORD2;};
 V vert(A v){V o;o.w=TransformObjectToWorld(v.p.xyz);o.p=TransformWorldToHClip(o.w);o.s=ComputeScreenPos(o.p);o.n=TransformObjectToWorldNormal(v.n);return o;}
 float hash(float2 x){float3 p=frac(x.xyx*.1031);p+=dot(p,p.yzx+33.33);return frac((p.x+p.y)*p.z);}
 float noise(float2 p){float2 i=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(hash(i),hash(i+float2(1,0)),f.x),lerp(hash(i+float2(0,1)),hash(i+1),f.x),f.y);}
 float glow(float3 d,float3 n,float3 v){
 float r=dot(d,d);float3 l=d*rsqrt(max(.0001,r));
 return (.07+.93*saturate(dot(n,l))+(.07+.64*_Tipo.w)*pow(saturate(dot(reflect(-l,n),v)),44))/(r+.28);
 }
 float3 agua(float3 p,float3 v,float2 st){
 float t=_Time.y*.38;
 float2 q=p.xz*float2(2.4,4.2);
 float2 wave=float2(noise(q+float2(t,.23*t)),noise(.74*q.yx-float2(t,.65*t)))-.5;
 wave+=.48*(float2(noise(q*3.1-t),noise(3.2*q.yx+t))-.5);
 float2 uv=float2(st.x,1-st.y);
 float2 shift=wave*float2(.014,.028)*(.52+abs(v.y));
 float3 refl=0;
 for(int k=-2;k<=2;k++)refl+=SAMPLE_TEXTURE2D(_Espejo,sampler_Espejo,clamp(uv+shift+float2(.00067,.0013)*k,.002,.998)).rgb*.2;
 float fresnel=.20+.72*pow(1-saturate(v.y),3);
 float3 water=float3(.065,.604,.669)+wave.x*.086;
 water+=.065*pow(saturate(1-abs(noise(q*.47+wave*.5)-.45)*9),3);
 refl=lerp(refl,float3(.66,.88,.94),.14)+.18*smoothstep(.78,.97,refl.r);return lerp(water,refl,fresnel)*(.8+.2*smoothstep(0,.65,min(5-abs(p.x),11-abs(p.z-24))));
 }
 float4 frag(V i):SV_Target{
 float3 p=i.w-float3(55,0,0),n=normalize(i.n),v=normalize(_WorldSpaceCameraPos-i.w);
 float2 st=i.s.xy/i.s.w;
 if(_WorldSpaceCameraPos.y<-.15)clip(p.y+.001);
 if(dot(v,n)<0)n=-n;
 int k=(int)round(_Tipo.y);
 if(k==9)return float4(agua(p,v,st),1);
 float2 uv=abs(n.y)>.62?p.xz:(abs(n.x)>.65?p.zy:p.xy);
 float3 c=_Pigmento.rgb;
 if(_Tipo.x>1.5&&_Tipo.z>.4)return float4(.845,.846,.875,1);
 if(_Tipo.z>0)return float4(lerp(pow(abs(c),.4545),1,_Tipo.z),1);
 float a=noise(uv*5)*.6+.4*noise(uv*21);
 c*=.77+.28*a+.084*(hash(floor(uv*420))-.5)*saturate(1-length(fwidth(uv))*45);
 if(k==2||k==3){
 float2 u=uv/(k==2?.19:.45);
 float2 g=abs(frac(u+.5)-.5);float2 aa=max(fwidth(u),.0001);
 float2 grout=saturate((.008-g)/aa+.5)*saturate(.07/aa);
 c*=1-.68*max(grout.x,grout.y);
 }
 if(k==4)c*=.66+.44*noise(uv*float2(9,88)+noise(uv*2));
 float3 light=0;float spec=0;
 if(_Tipo.x<.5){
 float x=abs(p.x);float z=p.z;
 float edge=min(10-x,min(z-9,39-z));
 float col=length(float2(max(0,abs(x-6.2)-.45),max(0,abs(z-clamp(round((z-12)/5),0,5)*5-12)-.46)));
 float side=1-.48*smoothstep(4,9.7,x);
 light=float3(.41,.69,.78)*(.61+max(n.y,0)*.24)*side;
 float3 l=normalize(float3(-p.x,6.1-p.y,0));
 light+=float3(.56,.76,.82)*saturate(dot(n,l))*side;
 light+=float3(.025,.17,.18)*saturate(-n.y)*(1-smoothstep(2,7,x));
 light*=.71+.29*smoothstep(0,1.3,6-p.y);
 light+=float3(.095,.16,.17)+float3(.58,.8,.82)*exp(-.27*x*x)*smoothstep(4,6,p.y);
 light+=float3(.24,.34,.33)*smoothstep(28,39,z);
 light+=float3(.18,.37,.36)*saturate(n.y);
 
 light*=.66+.34*smoothstep(0,.75,p.y+.01+abs(n.y));
 if(p.y<.03&&n.y>.5)light*=.46+.54*smoothstep(0,1.1,min(edge,col));
 float3 r=reflect(-v,n);
 spec=pow(saturate(1-abs(p.x+r.x*(6-p.y)/max(r.y,.001))*.16),3)*saturate(r.y*6)*.18;
 spec+=_Tipo.w*(.14+.66*pow(abs(r.y),3));
 }else if(_Tipo.x<1.5){
 float x=abs(p.x);float z=p.z;
 light=float3(.102,.054,.032);
 float y0=z<52?40.85:55.22;
 float y=y0+4*clamp(round((z-y0-.93)/4),0,2)+.93;
 for(int s=-1;s<=1;s+=2){
 float3 d=float3(1.56*s,1.87,y)-p;
 light+=float3(1,.53,.215)*glow(d,n,v)*.92;
 }
 float center=min(66.,40+4*round((z-40)/4));
 light+=float3(1,.54,.24)*glow(float3(0,2.52,center)-p,n,v)*1.32;
 if(x>1.8&&abs(z-52)<1.64)light+=float3(1,.58,.29)*glow(float3(sign(p.x)*4.6,3,52)-p,n,v)*1.26;
 light*=1-.41*smoothstep(2.4,3.3,p.y);
 light*=.5+.5*smoothstep(.02,.74,p.y+abs(n.y)*max(0,1.88-x));
 if(x>2&&abs(z-52)<1.7){
  float2 g=max(abs(float2(x-4.86,abs(z-52)-1.14))-float2(.6,.32),0);
  light*=.52+.48*smoothstep(.01,.27,min(1.62-abs(z-52),6.94-x));
  if(p.y<.04)light*=(.15+.85*smoothstep(.05,.45,length(g)))*(.23+.77*smoothstep(.12,.62,length(float2(x-4.9,z-52))));
  if(x>6.25)light*=.48+.65*smoothstep(.015,.16,frac((p.y-.45)/.35));
 }
 if(x>1.73&&x<2&&k!=4)light*=.77+.23*smoothstep(.01,.3,abs(abs(z-y+.93)-.61));
 if(p.y<.03&&x<1.6)light*=float3(1.17,1.58,.71);
 }else{
 float x=abs(p.x);float z=p.z;
 light=float3(.053,.038,.049);
 light+=float3(.31,.43,.62)*(.11+saturate(dot(n,normalize(float3(-p.x,4-p.y,87.6-z)))))*(.43+.57*smoothstep(68,86,z));
 float y=69+3*clamp(round((z-69)/3),0,6);
 light+=float3(1,.21,.062)*glow(float3(sign(p.x)*9.4,3,y)-p,n,v)*1.65;
 light+=float3(1,.095,.023)*glow(float3(sign(p.x)*8.25,.78,85.9)-p,n,v)*6;
 light+=float3(.18,.064,.043)*max(0,n.y);
 if(p.y<.04){
 float gap=abs(frac((z-69.85)/1.36+.5)-.5);
 light*=lerp(1,.14+.43*gap,smoothstep(.64,1.1,x)*(1-smoothstep(8,8.5,x))*smoothstep(69,70,z)*(1-smoothstep(82,83,z)));
 light+=float3(1,.24,.05)*exp(-9*abs(x-.82)-5*gap);
 }
 if(k==6)light+=float3(.24,.019,.012)*pow(1-abs(dot(n,v)),2);
 if(k==6&&z>85){light+=float3(2.7,.45,.21)*(.18+.82*abs(n.z))*exp(-.44*abs(p.y-1.6));}
 if(p.y>7.55)spec+=.27*exp(-.053*x*x-3*pow(abs(sin((z-70)*.785)),2))*smoothstep(0,.7,-n.y);
 if(p.y<.04)spec+=.098*exp(-.49*x*x)*smoothstep(68,85,z);
 if(x>9.2)light+=float3(6,1.52,.62)*exp(-1.18*abs(y-z)-.64*abs(p.y-3));
 if(z<84&&x<9&&p.y>1.04&&p.y<1.26)spec+=.21*saturate(n.y)*pow(1-saturate(dot(v,n)),3);
 }
 float3 rgb=c*light+spec;
 rgb=rgb/(1+.53*rgb);
 rgb*=1-.53*dot(st-.5,st-.5);
 return float4(pow(max(0,rgb),.454545),1);
 }
 ENDHLSL
 }}
}