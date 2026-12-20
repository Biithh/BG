Shader "Cartografo/Camara" {
 Properties { _MainTex("Papel",2D)="white"{} }
 SubShader { Tags {"RenderPipeline"="UniversalPipeline"}
 Pass {
 HLSLPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 TEXTURE2D(_MainTex);SAMPLER(sampler_MainTex);
 float _Carga,_Fase;
 struct In{float4 p:POSITION;float3 n:NORMAL;float4 c:COLOR;};
 struct Out{float4 p:SV_POSITION;float3 w:TEXCOORD0;float3 n:TEXCOORD1;float4 c:COLOR;};
 Out vert(In v){Out o;o.w=TransformObjectToWorld(v.p.xyz);o.p=TransformWorldToHClip(o.w);o.n=TransformObjectToWorldNormal(v.n);o.c=v.c;return o;}
 float hash(float2 p){float3 q=frac(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return frac((q.x+q.y)*q.z);}
 float3 shine(float3 d,float3 n,float3 v,float3 c){
 float r=dot(d,d);float3 l=normalize(d);
 return c*(.07+saturate(dot(l,n))+pow(saturate(dot(reflect(-l,n),v)),44)*1.5)/(1+r);
 }
 half4 frag(Out i):SV_Target {
 float3 p=i.w,n=normalize(i.n),v=normalize(_WorldSpaceCameraPos-p);
 int mode=(int)round(i.c.a*255);
 float3 col=i.c.rgb;
 if(mode==0&&distance(col,float3(35,83,174)/255)<.01&&p.z>16){
  float proximity=1-smoothstep(1.7,4.7,distance(p,_WorldSpaceCameraPos));
  clip(proximity-hash(floor(i.p.xy)));
 }
 float2 uv=abs(n.y)>.6?p.xz:abs(n.x)>.6?p.zy:p.xy;
 float grain=lerp(hash(floor(uv*380)),.5,saturate(length(fwidth(uv))*90));
 if(mode==2)return float4(col,1);
 if(mode==3){
 float2 q=float2(p.x,p.y-1.36);
 float t=max(0,_Fase-3);float a=atan2(q.y,q.x);
 float rad=length(q);
 float2 cell=float2(floor(a*88),floor(rad*4+t*6));
 float streak=pow(hash(cell),16)*pow(.5+.5*cos(rad*26+t*38),2);
 float ring=pow(saturate(cos(rad*13+t*8+sin(a*9+t*3))),9);
 float k=saturate(t*.32);
 return half4(.002+float3(.43,.79,1)*(streak*2+ring*.18+.13/(rad+.14))*k+_Carga*.16+smoothstep(6.75,7.8,_Fase)*1.3,1);
 }
 float3 light;
 if(p.z< -11.9&&abs(p.x)<10){
 light=float3(.035,.075,.135);
 light+=shine(float3(-3.2,3.8,-15)-p,n,v,float3(.4,2.5,5.6));
 light+=shine(float3(3,3.5,-16.5)-p,n,v,float3(.55,2.1,4));
 light+=shine(float3(0,3,-14.5)-p,n,v,float3(.58,1.45,2.1));
 light+=shine(float3(0,1.5,-12.95)-p,n,v,(_Fase>=8?float3(4,2.3,.35):0)+_Carga*float3(6,13,20));
 if(mode>=10){
 light*=float3(.45,.83,1.12)*.62;
 light+=shine(float3(clamp(p.x,-1.12,1.12),2.72,-13.21)-p,n,v,float3(.21,.56,.81));
 float metal=pow(saturate(dot(reflect(-v,n),normalize(float3(0,1,-1)))),17);
 col*=.89+.08*grain+.05*sin(uv.y*8+sin(uv.x*12));
 if(mode==12)light+=metal*float3(.24,.68,1.1);
 if(mode==11){
 float3 R=reflect(-v,n);float2 h=p.xz+R.xz*2.79/max(.01,R.y);
 light+=float3(.4,.86,1)*exp(-abs(h.y+13.04)*2)*saturate(2-abs(h.x));
 }
 }
 if(mode==4)col=lerp(col,1,saturate(_Carga));
 }else{
 float2 grid=floor((p.xz-float2(0,16))/6);
 float2 center=grid*6+float2(3,19);
 float3 tint=float3(1,.855,.638);
 light=.053*tint;
 for(int x=-1;x<=1;x++)for(int j=-1;j<=1;j++){
 float2 o=float2(x,j);float2 c=center+o*6;
 float power=hash(grid+o)<.18?.12:1;
 float2 delta=c-p.xz;
 light+=shine(float3(delta.x,2.78-p.y,delta.y),n,v,lerp(tint,float3(.84,.9,.93),.4*hash(grid+o))*power*2.7*saturate(1-length(delta)/6));
 }
 if(abs(p.x)>180){
 float shop=step(240,p.x);
 float roomX=lerp(220,260,shop);
 float2 loc=float2(p.x-roomX,p.z);
 float couch=clamp(round(loc.x/4.4),-2,2)*4.4;
 light=float3(.11,.096,.08);
 for(int m=-1;m<=1;m+=2){
 float3 lightPos=float3(roomX+lerp(2*m,couch,shop),2.93,shop*m*2.35);
 light+=shine(lightPos-p,n,v,float3(3.2,2.7,2.12));
 }
 if(shop>.5&&p.y<.03){
 float2 edge=max(abs(float2(loc.x-couch,abs(loc.y)-2.35))-float2(1.33,.53),0);
 light*=1-.88*exp(-dot(edge,edge)*10);
 }
 if(shop<.5&&p.y<.02){
 float2 edge=max(abs(float2(abs(loc.x)-4,loc.y+2))-.35,0);
 light*=1-.88*exp(-dot(edge,edge)*9);
 col*=.82+.14*hash(floor(uv/1.5));
 }
 }
 if(mode==1)col*=SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,uv/2.4).rgb;
 if(mode==5)col*=.74+.12*grain+.15*SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,uv*.42).rrr;
 if(mode==9)col*=.85+.22*grain;
 if(mode==6)light*=.56;
 if(mode==1)light*=.68+.32*saturate(p.y*2);
 if(mode==6)col*=1-.38*step(.488,max(abs(frac(uv/.6)-.5).x,abs(frac(uv/.6)-.5).y));
 if(mode==7)return half4(hash(grid)<.18?.17:lerp(tint,float3(.84,.9,.93),.4*hash(grid)),1);
 }
 if(p.z< -11.9&&abs(p.x)<10){
 float wave=exp(-pow((length(p-float3(0,1.4,-12.7))-(_Fase-8)*18)*1.8,2));
 light+=wave*float3(2,4,6);
 }
 float3 rgb=col*sqrt(max(light,0))*(.93+.13*grain);
 rgb*=.72+.28*saturate(p.y*4+abs(n.y));
 if(mode==4)rgb+=float3(.55,.9,1)*_Carga;
 if(mode==8)rgb+=_Carga*float3(.39,.73,1);
 return float4(lerp(rgb,float3(.13,.105,.065),smoothstep(30,77,distance(_WorldSpaceCameraPos,p))),1);
 }
 ENDHLSL
 }
 }
}