Shader "Cartografo/Orbita"{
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

 float shadow(float2 p,float2 b){
 float2 d=abs(p)-b;
 return smoothstep(-.02,.52,length(max(d,0)));}
 float4 frag(V i):SV_Target{
 float3 p=i.w,n=normalize(i.n),v=normalize(_WorldSpaceCameraPos-p);
 if(dot(v,n)<0)n=-n;
 float2 uv=abs(n.y)>.62?p.xz:(abs(n.x)>.65?p.zy:p.xy);
 float3 c=_Pigmento.rgb;
 if(_Tipo.z>.5)return float4(pow(abs(c),.42)*.76+.24,1);
 float2 st=i.s.xy/i.s.w;
 float grain=noise(uv*116);
 c*=.93+.14*grain;
 if(_Tipo.y==1){
 float row=floor(uv.y*8);
 float2 board=float2(uv.x/2.6+hash(row.xx),uv.y*8);
 float2 edge=min(frac(board),1-frac(board));
 c*=(.73+.19*hash(floor(board))+.25*noise(uv*float2(2,56)))*(.77+.23*smoothstep(0,.009,min(edge.x*15,edge.y)));
 }
 if(_Tipo.y==2)c*=.65+.5*grain+.13*sin(uv.y*18+2*sin(uv.x*2));
 float3 L=.047,shine=0;
 float z=clamp(round((p.z-70.5)/4),0,3)*4+70.5;
 float x=clamp(round((p.x-77)/7),0,2)*7+77;
 float3 cool=float3(.67,.87,1),hot=float3(1,.48,.21);
 float3 r=reflect(-v,n);
 for(int j=0;j<2;j++){
 float3 a=float3(69+4*j,3,p.z*.0+z)-p;
 L+=hot*4.4*glow(a,n,v);
 }
 for(int h=-1;h<=1;h++){
 float X=x+7*h;
 if(X<76||X>92)continue;
 float3 d=float3(X,3.55,z+clamp(p.z-z,-1.24,1.24))-p;
 L+=cool*8.6*glow(d,n,v);
 }
 L+=hot*.28*exp(-abs(p.x-68)-.35*abs(p.z-76.5));
 float ao=.32+.68*smoothstep(0,.62,min(min(p.z-67.09,85.91-p.z),min(p.x-65.13,95.88-p.x)));
 if(abs(n.y)<.8)ao=.37+.63*smoothstep(0,.45,p.y);
 if(p.y<.03){
 ao*=.22+.78*shadow(p.xz-float2(72.45,z),float2(.45,1.16));
 ao*=.24+.76*shadow(p.xz-float2(74.1,z),float2(.24,.91));
 ao*=.23+.77*shadow(p.xz-float2(68.1,76.5),float2(.45,3.01));
 ao*=.25+.75*shadow(p.xz-float2(70,p.z<76?68:85),float2(2,.45));
 if(p.x>75){
 float2 q=p.xz+r.xz*3.67/max(.01,r.y);
 float2 diff=abs(q-float2(77,70.5)-clamp(round((q-float2(77,70.5))/float2(7,4)),0,float2(2,3))*float2(7,4));
 shine+=cool*exp(-diff.x*diff.x*.94-2.8*pow(max(0,diff.y-1.3),2))*.46;
 ao*=.55+.45*smoothstep(.03,.25,abs(frac((p.z-68.5)*.5)-.5)*-2+1);
 }}
 if(p.x>92)L+=float3(.65,.39,.2)*exp(-abs(1.13-p.y));
 if(p.y>4)L*=.3;
 float3 rgb=(L*c+shine)*ao;
 rgb=rgb/(1+.53*rgb);
 rgb*=1-.53*dot(st-.5,st-.5);
 return float4(pow(max(0,rgb),.454545),1);
 }
 ENDHLSL
 }}
}
