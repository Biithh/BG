Shader "BG/Equipo15"
{
    Properties {
        _BaseColor("Color", Color)=(1,1,1,1)
        _Metallic("Metal",Range(0,1))=0
        _Smoothness("Brillo",Range(0,1))=0
        _Manga("Manga",Float)=0
        _Tipo("Acabado",Float)=0
    }
    SubShader {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass {
            Tags { "LightMode"="SRPDefaultUnlit" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _BaseColor;
            float _Metallic, _Smoothness, _Manga, _Tipo;
            float4 _Funda;float _AjusteFunda;
            CBUFFER_END
            float _VistaBG, _FlexionBG;
            struct V { float4 clip:SV_POSITION; float3 normal:TEXCOORD0; float3 pos:TEXCOORD1;
                float3 local:TEXCOORD2; float2 guante:TEXCOORD3; };
            V vert(float4 p:POSITION,float3 n:NORMAL,float2 uv:TEXCOORD0){
                V o;o.local=p.xyz;o.guante=uv;
                if(_Tipo==2){
                    float t=saturate((p.z-.014)*12);
                    float f=t*_FlexionBG*1.32;
                    float2x2 girar=float2x2(cos(f),-sin(f),sin(f),cos(f));
                    float2 centro=float2(.012,.012);
                    p.yz=mul(girar,p.yz-centro)+centro;
                    n.yz=mul(girar,n.yz);
                }
                if(_Tipo==2 && p.z<-.094){
                    float enManga=smoothstep(.094,.14,-p.z);
                    float surco=sin(p.z*141+p.x*28)+.45*sin(p.z*253+p.y*56);
                    p.xyz+=n*surco*.0016*enManga;
                }
                if(_Tipo==5){
                    
                    float a=_Funda.w*.43;
                    float2x2 rot=float2x2(cos(a),sin(a),-sin(a),cos(a));
                    p.yz=mul(rot,p.yz-float2(.747,.14))+float2(.747,.14);
                    n.yz=mul(rot,n.yz);
                }
                p.xyz+=_Funda.xyz;
                p.z-=_AjusteFunda*(1-_VistaBG);
                o.pos=TransformObjectToWorld(p.xyz);
                o.clip=TransformWorldToHClip(o.pos);
                o.normal=TransformObjectToWorldNormal(n);
                return o;
            }
            float grano(float3 q){
                q=frac(q*.1031);q+=dot(q,q.yzx+33.33);
                return frac((q.x+q.y)*q.z);
            }
            half4 frag(V i):SV_Target {
                if(_VistaBG>.5 && _Manga>.5 && i.local.z<-.108)discard;
                float3 n=normalize(i.normal);
                float3 v=normalize(GetWorldSpaceViewDir(i.pos));
                float3 luz=normalize(float3(-.44,1,.28));
                float3 c=_BaseColor.rgb;
                #if defined(UNITY_COLORSPACE_GAMMA)
                c=SRGBToLinear(c);
                #endif
                float metal=_Metallic;
                float3 q=i.local*1000;
                if(_Tipo==3)q=float3(i.guante*float2(53,92),1);
                float3 tex=q*float3(1,.79,.91);
                float lod=saturate(1.45-length(fwidth(tex))*.53);
                float grain=(grano(floor(tex*1.32))-.5)*lod;
                float tejido=sin((tex.x+tex.y+tex.z)*3.3)*sin((tex.x-tex.y+tex.z)*2.65)*lod;
                float detalle=(grain*.29+tejido*.10)*(1-metal);
                float tela=(_Tipo==2||_Tipo==1)?smoothstep(.114,.155,-i.local.z):0;
                float pliegues=sin(q.z*.141+q.x*.028)+.45*sin(q.z*.253+q.y*.056);
                detalle+=tela*(.044*pliegues+.032*sin(q.z*.27+q.x*.065));
                float dif=saturate(dot(n,luz)*.45+.55);
                float borde=pow(1-saturate(dot(n,v)),3);
                float brillo=pow(saturate(dot(n,normalize(luz+v))),exp2(4+5*_Smoothness));
                float3 r=reflect(-v,n);
                float tira=pow(saturate(r.y*.89+r.x*.44),14)+.54*pow(saturate(-r.x*.81+r.y*.56),26);
                float3 luzSuave=lerp(float3(.29,.265,.235),float3(1.25,1.14,.94),dif);
                float3 rgb=c*luzSuave*(1+detalle);
                float frente=saturate(dot(n,v));
                if(_Tipo==1||_Tipo==2||_Tipo==3||_Tipo==5){
                    rgb+=c*(.24+frente*.34)*(1+detalle);
                    rgb+=float3(.012,.014,.017)*pow(frente,4);
                    rgb*=.76+.24*frente;
                    if(_Tipo==2 && q.z>0)rgb*=.99+.17*smoothstep(.0,.8,frente);
                }
                rgb+=float3(.88,.9,.95)*(brillo*.049+tira*.011+borde*.021)*(1+detalle);
                if(_Tipo==3){
                    float pliegue=min(abs(i.guante.y-.34),abs(i.guante.y-.64));
                    float costura=1-smoothstep(.01,.033,abs(i.guante.x-.72));
                    rgb*=.86+.14*smoothstep(.0,.046,pliegue)-costura*.24;
                }
                if(metal>.1){
                    float3 cielo=lerp(float3(.065,.054,.041),float3(.53,.55,.57),smoothstep(-.2,.7,r.y));
                    float3 reflejo=c*(cielo+.38+2*tira)+float3(1,.9,.73)*(.13*tira+.29*brillo+.072*borde);
                    if(_Tipo==4 && q.z>52 && q.z<89)reflejo*=.59+.27*frente;
                    rgb=lerp(rgb,reflejo,metal);
                }
                if(_Tipo==5) {
                    float d=length(q.xz-float2(180,140));
                    float interior=(1-smoothstep(32,38,d))*(1-smoothstep(774,783,q.y));
                    rgb*=1-.88*interior;
                    rgb+=.028*pow(saturate(n.y),3);
                }
                if(_Tipo==4 && i.local.z<-.1109){
                    float radio=length(q.xy);
                    float anillo=1-smoothstep(.22,.6,abs(radio-16.5));
                    float ranura=1-smoothstep(.3,.55,abs(radio-13.6));
                    rgb=lerp(rgb,float3(.022,.025,.026)*(1+detalle+grain*.32),1-smoothstep(13.7,14.4,radio));
                    rgb=rgb*(1-.69*ranura)+float3(.09,.08,.07)*anillo;
                }
                #if defined(UNITY_COLORSPACE_GAMMA)
                rgb=LinearToSRGB(max(0,rgb));
                #endif
                return float4(rgb,1);
            }
            ENDHLSL
        }
    }
}