Shader "Cartografo/Nocturno09"{
 Properties{_Detalle("Sonda local",2D)="black"{} _Luz("Cycles",2D)="white"{} _Entorno("Sala",2D)="black"{} _Acabado("Acabado",Vector)=(0,0,0,0) _Pigmento("Color",Vector)=(1,1,1,1) _Tipo("Zona, acabado, brillo, metal",Vector)=(0,0,0,0)}
 SubShader{Tags{"RenderPipeline"="UniversalPipeline"} Pass{Cull Off
 HLSLPROGRAM
 #pragma target 4.5
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 TEXTURE2D(_Espejo);SAMPLER(sampler_Espejo);
 TEXTURE2D(_Detalle);SAMPLER(sampler_Detalle);
 TEXTURE2D(_Luz);SAMPLER(sampler_Luz);
 TEXTURE2D(_Entorno);SAMPLER(sampler_Entorno);
 CBUFFER_START(UnityPerMaterial)
 float4 _Pigmento,_Tipo,_Acabado;
 CBUFFER_END
 struct A{float4 p:POSITION;float3 n:NORMAL;float4 irradiance:COLOR;float2 uv:TEXCOORD0;};
 struct V{float4 p:SV_POSITION;float3 w:TEXCOORD0;float3 n:TEXCOORD1;float4 s:TEXCOORD2;float2 uv:TEXCOORD3;float3 irradiance:TEXCOORD4;};
 V vert(A v){V o;o.uv=v.uv;o.irradiance=v.irradiance.rgb*v.irradiance.rgb*4;o.w=TransformObjectToWorld(v.p.xyz);o.p=TransformWorldToHClip(o.w);o.s=ComputeScreenPos(o.p);o.n=TransformObjectToWorldNormal(v.n);return o;}
 float hash(float2 x){float3 p=frac(x.xyx*.1031);p+=dot(p,p.yzx+33.33);return frac((p.x+p.y)*p.z);}
 float noise(float2 p){float2 i=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(hash(i),hash(i+float2(1,0)),f.x),lerp(hash(i+float2(0,1)),hash(i+1),f.x),f.y);}
 float glow(float3 d,float3 n,float3 v){
 float r=dot(d,d);float3 l=d*rsqrt(max(.0001,r));
 return (.07+.93*saturate(dot(n,l))+(.07+.64*_Tipo.w)*pow(saturate(dot(reflect(-l,n),v)),44))/(r+.28);
 }

 float3 espejo(float2 uv,float2 r){
  float3 sum=0;
  [unroll]for(int j=-2;j<=2;j++){
   float3 c=SAMPLE_TEXTURE2D(_Espejo,sampler_Espejo,clamp(uv+r*j,.002,.998)).rgb;
   sum+=c*c*(.26-.05*abs(j));}
  return sum;
 }
 float3 agua(float3 p,float3 v,float2 st){
  float t=_Time.y*.29;
  float2 q=p.xz*float2(2.2,5.1);
  float2 w=float2(noise(q+t),noise(.72*q.yx-t))-.5;
  w+=.46*(float2(noise(q*3.1-t),noise(3.2*q.yx+t))-.5);
  float2 u=float2(st.x,1-st.y)+w*float2(.009,.015)*(.6+abs(v.y));
  float3 refl=espejo(u,float2(.0013,.0012));
  float border=min(5-abs(p.x),11-abs(p.z-24));
  float3 water=lerp(float3(.009,.151,.186),float3(.018,.285,.32),saturate(.6+w.x*.41+w.y*.6));
  water*=1-.48*(1-smoothstep(.04,.18,abs(frac((p.x-.965)/1.93)-.5)))*saturate(v.y);
  water+=.08*pow(saturate(1-abs(noise(q*.36+w*.67)-.52)*7),3);
  return sqrt(lerp(water,refl,.21+.74*pow(1-saturate(v.y),3))*(.44+.56*smoothstep(0,.66,border)));
 }
 float2 spherical(float3 d){
 d=normalize(d);
 return float2(.5+atan2(d.x,d.z+.00001)*.15915494,.5+asin(clamp(d.y,-1,1))*.31830989);
 }
 float3 correctRay(float3 pos,float3 d,float3 center,float3 low,float3 high){
 float3 hit=(lerp(low,high,step(0,d))-clamp(pos,low+.002,high-.002))/(d+step(0,d)*.00002-.00001);
 return normalize(pos+d*min(hit.x,min(hit.y,hit.z))-center);
 }
 float4 frag(V i):SV_Target{
 float3 p=i.w-float3(55,0,0),n=normalize(i.n),v=normalize(_WorldSpaceCameraPos-i.w);
 float2 st=i.s.xy/i.s.w;
 if(_WorldSpaceCameraPos.y<-.15)clip(p.y-(_Tipo.x>2.5?.012:-.001));
 if(dot(v,n)<0)n=-n;
 int k=(int)round(_Tipo.y);float z=p.z,x=abs(p.x);
 if(k==9)return float4(agua(p,v,st),1);
 float2 uv=abs(n.y)>.62?p.xz:(abs(n.x)>.65?p.zy:p.xy);
 float3 c=_Pigmento.rgb;
 float rough=_Acabado.x,metal=_Tipo.w;
 if(_Tipo.z>0){
 float3 lum=pow(abs(c),.435);
 if(k==10)lum=float3(.776,.784,.813)*(.88+.17*exp(-.039*x*x-.16*(p.y-4)*(p.y-4)));
 else lum=lerp(lum,1,_Tipo.z)*(.94+.05*saturate(dot(n,v)));
 return float4(lum,1);}
 float coarse=noise(uv*3.1)+noise(uv*23)*.41-.705;
 float grain=(noise(uv*139)-.5)*saturate(1-length(fwidth(uv))*36);
 c*=.93+.14*coarse+.105*grain;
 float3 refl=reflect(-v,n);
 float fres=pow(1-saturate(dot(v,n)),4);
 float lod=clamp(rough*rough*8+1.6,1.8,8.5);
 float3 d=refl;
 if(_Tipo.x==2)d=correctRay(i.w,refl,float3(55,1.36,74),float3(45,.01,67),float3(65,7.9,87.6));
 if(_Tipo.x==3)d=correctRay(i.w,refl,float3(74.2,1.08,74),float3(65,.01,67),float3(95,4.24,86));
 float3 env=SAMPLE_TEXTURE2D_LOD(_Entorno,sampler_Entorno,spherical(d),lod).rgb;
 if(k==11){
 float s=sign(p.x);
 float3 R=float3(refl.x*s,refl.y,refl.z);
 float3 local=float3(55+x,p.y,44.86+clamp(frac((z-44.86+2)/4)*4-2,-.68,.68));
 R=correctRay(local,R,float3(56.49,1.245,45.17),float3(53.22,0,42.85),float3(56.74,3.21,46.86));
 env=SAMPLE_TEXTURE2D_LOD(_Detalle,sampler_Detalle,spherical(R),rough*9+1.3).rgb;
 }
 if(k==8){
 env=SAMPLE_TEXTURE2D_LOD(_Detalle,sampler_Detalle,spherical(refl),1.85).rgb;
 }
 if(_Tipo.x==1&&x>2&&abs(z-52)<1.7)
 env=SAMPLE_TEXTURE2D_LOD(_Detalle,sampler_Detalle,spherical(float3(sign(p.x)*refl.x,refl.yz)),lod).rgb;
 if(k==2||k==3){
 float2 u=uv/(k==2?.19:.45);
 float2 g=abs(frac(u+.5)-.5);float2 aa=max(fwidth(u),.0001);
 float2 grout=saturate((.008-g)/aa+.5)*saturate(.13/aa);
 float seam=max(grout.x,grout.y);
 c*=1-.68*seam+.09*(hash(floor(u))-.5);
 rough=saturate(rough+seam*.45+coarse*.07);
 }
 if(k==4||k==5){
 float2 q=k==5?uv.yx:uv;
 float wood=lerp(.75,noise(q*float2(42,3)+coarse)+.5*noise(q*float2(141,6)+coarse),saturate(1-length(fwidth(q))*19));
 c*=.67+.34*wood; if(k==4)c*=.9+.14*noise(q*float2(94,2.4)+4*noise(q*1.6));
 if(k==5){
 float row=floor(uv.y*8);
 float2 a=float2(uv.x/2.63+hash(row.xx),uv.y*8);
 float2 edge=min(frac(a),1-frac(a));
 c*=(.86+.22*hash(floor(a)))*(.77+.23*smoothstep(0,.009,min(edge.x*15,edge.y)));
 }}
 if(k==6||k==7){
 float threads=(hash(floor(uv*385))-.5)*saturate(1-length(fwidth(uv))*36);
 c*=.94+.34*grain+.15*coarse+.23*threads;
 if(k==7&&_Tipo.x==1&&p.y<.01){
 float2 pat=abs(frac(float2(uv.x+uv.y,uv.x-uv.y)*2.1)-.5);
 float edge=max(pat.x,pat.y);float a=max(.014,fwidth(edge));float rim=(1-smoothstep(.013,.014+a,abs(edge-.235)))*(.014/a);
 c=lerp(c,float3(.58,.235,.055),.21*rim);
 }}
 if(k==8)c*=.58+1.15*noise(uv*35+coarse*4);
 float3 light=.1;
 float3 spec=0;
 if(_Tipo.x<.5){
 light=float3(.59,.83,.94)*(.68+.48*max(n.y,0))*(1-.5*smoothstep(4,10,x));
 light+=float3(.36,.6,.7)*saturate(dot(n,normalize(float3(-p.x,6-p.y,0))));
 }else if(_Tipo.x<1.5){
 light=float3(.084,.046,.023);
 float y0=z<52?41.78:56.15;
 float y=y0+4*clamp(round((z-y0)/4),0,2);
 for(int s=-1;s<=1;s+=2)light+=float3(1,.54,.24)*glow(float3(1.56*s,1.87,y)-p,n,v)*.94;
 float center=min(66.,40+4*round((z-40)/4));
 light+=float3(1,.54,.24)*glow(float3(0,2.52,center)-p,n,v)*1.32;
 if(x>1.8&&abs(z-52)<1.64){
 light+=float3(1,.58,.29)*glow(float3(sign(p.x)*4.6,3,52)-p,n,v)*2.9;
 light+=float3(1,.47,.12)*glow(float3(sign(p.x)*4.9,1,52.235)-p,n,v)*.24;
 }
 }else if(_Tipo.x<2.5){
 light=float3(.047,.031,.047);
 light+=float3(.47,.54,.66)*(.19+saturate(dot(n,normalize(float3(-p.x,4-p.y,87.6-z)))))*(.43+.57*smoothstep(68,86,z));
 float y=69+3*clamp(round((z-69)/3),0,6);
 light+=float3(1,.21,.062)*glow(float3(sign(p.x)*9.4,3,y)-p,n,v)*2.4;
 light+=float3(1,.095,.023)*glow(float3(sign(p.x)*8.25,.78,85.9)-p,n,v)*6;
 light+=float3(.21,.076,.044)*max(0,n.y);
 if(z>85&&k==6)light+=float3(2.7,.45,.21)*(.18+.82*abs(n.z))*exp(-.44*abs(p.y-1.6));
 if(k==6&&z<84){
 float seat=abs(frac((z-69.85)/1.36+.5)-.5);
 light*=.45+.55*smoothstep(.39,1.15,p.y);
 light*=.77+.23*smoothstep(.014,.15,seat);}
 }else{
 float Z=clamp(round((z-70.5)/4),0,3)*4+70.5;
 float X=clamp(round((i.w.x-77)/7),0,2)*7+77;
 light=float3(.038,.037,.039);
 for(int j=0;j<2;j++)light+=float3(1,.46,.18)*4.7*glow(float3(69+4*j,3,Z)-i.w,n,v);
 for(int h=-1;h<=1;h++){
 float xx=X+7*h;if(xx<76||xx>92)continue;
 light+=float3(.67,.87,1)*8.4*glow(float3(xx,3.55,Z+clamp(z-Z,-1.24,1.24))-i.w,n,v);}
 if(k==8)light*=smoothstep(-.2,.9,n.y)*.65+.35;
 if(k==5&&p.y<.01&&n.y>.8){
 float2 uv2=float2(st.x,1-st.y)+float2(.00045*grain,.0017*coarse);
 spec+=espejo(uv2,float2(.00098,.0032))*(.14+.62*fres);
 }}
 float3 lm=SAMPLE_TEXTURE2D_LOD(_Luz,sampler_Luz,saturate(i.uv),0).rgb;
 lm=lm*lm*4;
 float gain=_Tipo.x==0?.77:_Tipo.x==1?.87:_Tipo.x==2?.84:.84;light*=.68;
 bool curved=_Acabado.y>.5||(_Tipo.x==1&&k==7&&p.y>.07&&x>2);
 if(i.uv.x>=0&&!curved){
 light=lerp(light,lm*gain,.92);
 }else{
 light=lerp(light,i.irradiance*gain,curved?.79:.69);
 }
 if(k==8)light*=.92;
 if(k==6&&_Tipo.x==2)light+=float3(.014,.01,.009)*(.25+.75*saturate(n.z));
 if(k==7&&_Tipo.x==1&&p.y<.03)c*=float3(.76,.95,.93);
 float3 rgb=c*light;
 if(k==6){
 float nap=saturate(1-abs(dot(v,n)));
 float3 l=normalize(float3(0,4.2,87.55)-i.w);
 float facing=abs(dot(n,l));
 float backlight=pow(saturate(-dot(l,v)),3);
 float fuzz=pow(nap,2.35)*(.44+.54*facing);
 rgb+=float3(.28,.071,.047)*light*fuzz;
 if(_Tipo.x==2){
 float rim=pow(nap,3.25)*(.08+.45*backlight);
 rgb+=float3(.37,.155,.113)*rim*saturate(1.7*light.r+.04);
 rgb*=.86+.25*saturate(n.y*.58+.45);
 }
 }
 if(k==11){
 float3 section=float3(-sign(p.x)*.18,.92,.72);
 float glint=pow(saturate(dot(normalize(section),refl)),42);
 float edgeLight=pow(saturate(dot(normalize(float3(-sign(p.x),.55,-.17)),refl)),85);
 float stripes=noise(float2(uv.x*13,uv.y*712));
 float3 tint=lerp(float3(1,.52,.18),c,.27);
 spec+=tint*(glint*.56+edgeLight*.36)*metal;
 rgb*=.48+.034*stripes;
 if(p.y<1.16){
 float top=smoothstep(.35,.91,n.y);
 spec+=float3(.72,.31,.05)*top*top*metal;
 rgb*=.6+.4*saturate(n.y+.35);
 }
 
 }
 float weight=lerp(.028+.35*fres,.53,metal)*(1-rough*.96);
 if(k==6||k==7)weight=.0001;
 if(k==11){
 weight=metal*.86+.058+fres*.24;
 if(i.uv.y < -2.5){
   rgb=float3(.012,.006,.003)*(.65+.48*saturate(n.y+.22));
   spec=0;weight=.018;
 }
 if(abs(metal-.88)<.003&&p.y>1.59){
  rgb+=float3(.41,.208,.055)*(.35+.65*abs(n.x));
  weight*=.55;
 }
 }
 if(_Tipo.x==3&&curved&&k!=8){
 float3 f=normalize(float3(-.25,.84,-.48));
 spec+=float3(.49,.24,.093)*pow(saturate(dot(refl,f)),22);
 weight=.047+.24*fres;
 }
 if(_Tipo.x==3&&k==0&&metal>.49)weight*=.11;
 if(k==4)weight*=.52;
 if(k==0&&metal<.42)weight*=.25;
 if(_Tipo.x==3&&metal>.7){
 weight=.72;rgb*=.24;
 spec+=float3(.39,.49,.5)*pow(saturate(refl.y),9);
 }
 if(_Tipo.x==1&&k==4&&x>1.7&&x<1.79){
 float y0=z<52?40.85:55.22;
 float door=z-(y0+4.005*clamp(round((z-y0)/4.005),0,2));
 float contact=length(float2(door* .455,p.y-1.668));
 float lockDist=length(float2((door-.404)*2.5,p.y-.942));
 rgb*=.99-.61*exp(-max(0,contact-.071)*52)-.62*exp(-max(0,lockDist-.128)*24);
 }
 
 if(k==2||k==3)weight*=.61;
 if(_Tipo.x==3&&p.y>4)weight*=.1;
 if(k==8){
 weight=.19+.68*fres;
 float3 l=normalize(float3(-.26,.91,.32));
 float shine=pow(saturate(dot(refl,l)),108)+.86*pow(saturate(dot(refl,normalize(float3(.41,.78,-.31)))),112);
 spec+=float3(1,.83,.62)*shine*.85;
 }
 if(_Tipo.x==3&&p.y<.03&&k!=5)weight*=.14;
 if(_Tipo.x==3&&k==5&&p.y<.03)rgb*=float3(.88,.9,.98);
 if(k==5&&p.y<.01)weight=.008;
 spec+=env*weight*lerp(float3(1,1,1),c+.062,metal)*saturate((k==11?.98:.31)+dot(light,float3(.65,.94,.33)));
 if(_Tipo.x==3&&p.y<.03&&k==5){
 float2 q=i.w.xz+refl.xz*3.67/max(.005,refl.y);
 float2 delta=abs(q-float2(77,70.5)-clamp(round((q-float2(77,70.5))/float2(7,4)),0,float2(2,3))*float2(7,4));
 spec+=float3(.53,.73,.92)*.17*exp(-.64*delta.x*delta.x-2*pow(max(0,delta.y-1.42),2));
 }
 if(_Tipo.x==2){
 float nearStrip=abs(z-69-3*clamp(round((z-69)/3),0,6));
 float halo=length(float3(x-9.66,max(0,abs(p.y-2.96)-.66),nearStrip));
 spec+=float3(.31,.059,.011)*exp(-5.4*halo);
 }
 rgb+=spec;
 float3 outc=rgb*(2.18*rgb+.155)/(rgb*(2.24*rgb+.79)+.207);
 outc=lerp(outc,dot(outc,float3(.23,.68,.09)).xxx,.09);
 outc*=1-.58*dot(st-.5,st-.5);
 return float4(pow(saturate(outc),.454545),1);
 }
 ENDHLSL
 }}
}
