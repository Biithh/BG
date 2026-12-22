Shader "BG/Equipo15"
{
    Properties {
        _BaseColor("Color", Color)=(1,1,1,1)
        _Metallic("Metal",Range(0,1))=0
        _Smoothness("Brillo",Range(0,1))=0
        _Manga("Manga",Float)=0
        _Panel("Corte",Float)=0
        _Libre("Postura",Float)=0
        _Tipo("Acabado",Float)=0
        _SinManga("Solo el puño",Float)=0
    }
    SubShader {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass {
            Tags { "LightMode"="SRPDefaultUnlit" }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _BaseColor;
            float _Metallic, _Smoothness, _Manga, _Tipo, _Panel, _Libre, _SinManga;
            float4 _Funda;float _AjusteFunda;
            CBUFFER_END
            float _VistaBG, _FlexionBG;
            struct V { float4 clip:SV_POSITION; float3 normal:TEXCOORD0; float3 pos:TEXCOORD1;
                float3 local:TEXCOORD2; float2 guante:TEXCOORD3; float2 dedo:TEXCOORD4; };
            float2 eje(float z){
                float d=max(0,-z-62);
                return float2(42,-4)+float2(.37*d+6*smoothstep(0,59,d),-.65*d-5*smoothstep(0,52,d));
            }
            float pliegue(float3 p){
                float2 r=p.xy-eje(p.z);
                float fase=p.z*.122+1.3*sin(p.z*.037+r.x*.036)+r.y*.053;
                return (sin(fase)+.38*sin(fase*2.08+.05*r.x)+.25*sin(p.z*.304-r.x*.07))
                       *(.67+.33*sin(.042*r.y+.018*p.z));
            }
            V vert(float4 p:POSITION,float3 n:NORMAL,float2 uv:TEXCOORD0,float2 id:TEXCOORD1){
                V o;o.local=p.xyz;o.guante=uv;o.dedo=id;
                if(_Tipo==1){
                    float3 q=p.xyz*1000;
                    float2 r=q.xy-eje(q.z);
                    float d=max(0,-q.z-62);
                    float2 centro=float2(42,-4)+float2(.35,.27)*d;
                    float2 radio=r*float2(lerp(.72,.925,smoothstep(55,160,-q.z)),.99);
                    if(_Panel==4){
                        float f=pliegue(q)*smoothstep(122,156,-q.z);
                        p.xy+=normalize(r+.001)*(.0055*f-.007*smoothstep(170,340,-q.z));
                    }
                    p.xy+=(centro+radio-q.xy)*.001*_Libre;
                    n.z+=_Libre*(.80*n.y+.06*n.x);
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
            float ruido(float3 p){
                float3 u=frac(p),b=floor(p);
                u=u*u*(3-2*u);
                float3 x=float3(1,0,0),y=x.zxy,z=x.yzx;
                return lerp(lerp(lerp(grano(b),grano(b+x),u.x),lerp(grano(b+y),grano(b+x+y),u.x),u.y),
                            lerp(lerp(grano(b+z),grano(b+x+z),u.x),lerp(grano(b+y+z),grano(b+1),u.x),u.y),u.z);
            }
            float franja(float d,float radio,float aa){
                return 1-smoothstep(max(0,radio-aa),radio+aa,abs(d));
            }
            // La altura en milímetros se convierte en una normal en el espacio de la cámara.
            float3 relieve(float3 n,float3 pos,float h){
                float3 u=ddx(pos)*1000,v=ddy(pos)*1000;
                float3 b=cross(v,n),t=cross(n,u);
                float det=dot(u,b);
                float3 grad=(ddx(h)*b+ddy(h)*t)*sign(det)/max(abs(det),.00001);
                return normalize(n-grad*min(1,.75/max(length(grad),.001)));
            }
            float3 textil(V i,float3 n,float3 v){
                float3 q=i.local*1000;
                bool dedo=_Tipo==3;
                bool manga=!dedo&&_Panel==4;
                bool cinta=!dedo&&_Panel==0&&q.z<-94;
                float2 r=q.xy-eje(q.z);
                float ang=atan2(r.y,r.x+.001);
                float3 p=dedo?float3(normalize(i.guante)*11,i.dedo.y*88):float3(r,q.z);
                float aa=clamp(.65*length(fwidth(p)),.22,4);
                float detalle=1-smoothstep(.55,2.1,aa);
                float2 uv=float2(p.y+p.x*.47,p.z+.22*p.x);
                float trama=sin((uv.x+uv.y)*4.55)*sin((uv.x-uv.y)*3.76);
                float pelusa=grano(floor(p*1.94))-.5;
                float moteado=ruido(p*.44)-.5;
                float desgaste=ruido(p*.083)-.5;
                float fibras=(pelusa+.46*trama)*detalle;
                float altura=.11*fibras+.21*moteado;
                float ao=1,brillo=.024,exponente=27, hilo=0;
                float3 color=manga?float3(.065,.085,.066):float3(.068,.073,.072);
                if(dedo){
                    float u=i.dedo.y;
                    bool pulgar=i.dedo.x>3.5;
                    float lado=i.guante.y;
                    float costura=franja(lado*11+1.6,.59,aa);
                    float borde=(u-(pulgar?.742:.806))*88+1.9*i.guante.x;
                    float parche=smoothstep(-1,1,borde);
                    float surco=franja(borde,.68,aa);
                    float junta=min(abs(u-.294),abs(u-.589))*88;
                    float arruga=franja(junta,1.35,aa)+.45*franja(junta-3,.6,aa);
                    float puntada=franja(borde-2,.43,aa)*smoothstep(-.4,.15,cos(atan2(i.guante.y,i.guante.x)*19));
                    hilo=puntada+.6*franja(lado*11+3.1,.35,aa)*smoothstep(-.3,.3,sin(p.z*1.76));
                    float cuero=saturate(parche+.78*smoothstep(-.45,.42,lado));
                    color=lerp(color,float3(.037,.042,.044),cuero);
                    altura+=.5*parche-.65*surco-.77*arruga-.52*costura+.38*hilo;
                    ao=(1-.43*costura-.44*surco)*(1-.32*arruga);
                    ao*=.53+.47*smoothstep(.02,.40,abs(i.guante.y)+smoothstep(.85,1,u));
                    ao*=.78+.22*smoothstep(19,31,length(q.xy));
                    brillo=.022+.029*cuero;exponente=30+36*cuero;
                }else if(manga){
                    // Costura francesa, canal de doble pespunte y trama antidesgarro.
                    float d=(ang-.18)*61;
                    float surco=franja(d,1.4,aa);
                    hilo=franja(abs(d)-3.4,.52,aa)*smoothstep(-.6,.12,sin(q.z*1.41));
                    float canal=franja(d,6,aa);
                    float2 rejilla=abs(frac(uv/6)-.5)*6;
                    float nervio=franja(min(rejilla.x,rejilla.y),.27,aa)*detalle;
                    float f=pliegue(q)*smoothstep(122,157,-q.z);
                    float arrugas=sin(q.z*.184+r.x*.061+2.9*sin(r.y*.046+q.z*.052));
                    float doblez=pow(saturate(.5+.5*arrugas),4)*(.6+.4*sin(r.y*.038+q.z*.027));
                    altura-=3.9*doblez;
                    altura+=2.6*f+.74*canal-1.6*surco+.22*nervio+.65*hilo;
                    color*=1+.09*nervio+.10*canal+.16*desgaste;
                    ao=(1-.51*surco)*(1+.22*f-.33*doblez)*lerp(.47,1,smoothstep(127,149,-q.z));
                    brillo=.016;
                }else if(cinta||_Panel==1||_Panel==2){
                    color=cinta?float3(.061,.056,.046):float3(.019,.022,.021);
                    if(_Panel==2)color=float3(.24,.194,.126);
                    float raya=sin(ang*138);
                    altura+=.19*raya*detalle;
                    ao=.84+.14*raya*detalle;
                    brillo=.014;
                }else{
                    // Refuerzos curvos sobre metacarpos y costura perimetral.
                    float2 xy=float2(r.y,q.z+36);
                    float2 box=abs(xy)-float2(22-.13*abs(xy.y),19-2.8*cos(.106*xy.x));
                    float d=length(max(box,0))+min(0,max(box.x,box.y))-7;
                    float parche=1-smoothstep(-.9,.9,d);
                    float surco=franja(d,1.1,aa);
                    float ranuras=franja(abs(xy.x)-10,1.1,aa)*smoothstep(-7,9,xy.y);
                    float estria=franja(abs(xy.x)-17,1,aa)*smoothstep(-14,4,xy.y);
                    float acanalado=franja(abs(xy.y+7)-3,.84,aa)*parche;
                    altura+=1.02*cos(.35*xy.x)*parche-.97*estria-.79*acanalado;
                    hilo=franja(d+3,.54,aa)*smoothstep(-.5,.15,sin((xy.x+xy.y)*1.62));
                    color=lerp(color,float3(.026,.030,.029),parche);
                    altura+=1.35*parche-.94*surco-1.2*ranuras*parche+.4*hilo;
                    ao=1-.55*surco-.35*ranuras*parche-.32*estria*parche-.27*acanalado;
                }
                n=relieve(n,i.pos,altura);
                color=color*(1+.37*fibras+.39*moteado+.21*desgaste)+float3(.092,.077,.061)*hilo;
                float ndv=saturate(dot(n,v));
                float3 l=normalize(float3(-.44,1,.28));
                float3 base=float3(.46,.48,.51)+float3(.74,.665,.535)*saturate(dot(n,l)*.66+.34);
                float3 especular=brillo*pow(saturate(dot(n,normalize(l+v))),exponente);
                #if defined(_ADDITIONAL_LIGHTS)
                InputData inputData=(InputData)0;
                inputData.positionWS=i.pos;
                inputData.normalizedScreenSpaceUV=GetNormalizedScreenSpaceUV(i.clip);
                float3 iluminacion=0,destello=0;
                uint num=GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(num)
                    Light lamp=GetAdditionalLight(lightIndex,i.pos);
                    float3 energia=lamp.color*lamp.distanceAttenuation;
                    iluminacion+=energia*saturate(dot(n,lamp.direction)*.85+.15);
                    destello+=energia*pow(saturate(dot(n,normalize(lamp.direction+v))),exponente);
                LIGHT_LOOP_END
                base+=1.15*iluminacion/(1.6+iluminacion);
                especular+=brillo*1.7*destello/(1+destello);
                #endif
                float felpa=pow(1-ndv,3)*.043;
                float cenital=saturate(dot(n,normalize(float3(.21,.98,-.31))));
                especular+=float3(.030,.027,.022)*cenital*cenital*(1+.4*moteado);
                if(dedo)especular+=.011*ndv;
                return (color*base+especular+felpa)*ao;
            }
            half4 frag(V i):SV_Target {
                if((_VistaBG>.5||_SinManga>.5) && _Manga>.5 && i.local.z<(_SinManga>.5?-.084:-.108))discard;
                float3 n=normalize(i.normal);
                float3 v=normalize(GetWorldSpaceViewDir(i.pos));
                if(_Tipo==1||_Tipo==3){
                    float3 telaFinal=textil(i,n,v);
                    #if defined(UNITY_COLORSPACE_GAMMA)
                    telaFinal=LinearToSRGB(max(0,telaFinal));
                    #endif
                    return float4(telaFinal,1);
                }
                float3 luz=normalize(float3(-.44,1,.28));
                float3 c=_BaseColor.rgb;
                #if defined(UNITY_COLORSPACE_GAMMA)
                c=SRGBToLinear(c);
                #endif
                float metal=_Metallic;
                float3 q=i.local*1000;

                float3 tex=q*float3(1,.79,.91);
                float lod=saturate(1.45-length(fwidth(tex))*.53);
                float grain=(grano(floor(tex*1.32))-.5)*lod;
                float tejido=sin((tex.x+tex.y+tex.z)*3.3)*sin((tex.x-tex.y+tex.z)*2.65)*lod;
                float detalle=(grain*.29+tejido*.10)*(1-metal);
                float dif=saturate(dot(n,luz)*.45+.55);
                float borde=pow(1-saturate(dot(n,v)),3);
                float brillo=pow(saturate(dot(n,normalize(luz+v))),exp2(4+5*_Smoothness));
                float3 r=reflect(-v,n);
                float tira=pow(saturate(r.y*.89+r.x*.44),14)+.54*pow(saturate(-r.x*.81+r.y*.56),26);
                float3 luzSuave=lerp(float3(.29,.265,.235),float3(1.25,1.14,.94),dif);
                float3 rgb=c*luzSuave*(1+detalle);
                float frente=saturate(dot(n,v));
                if(_Tipo==5){
                    rgb+=c*(.24+frente*.34)*(1+detalle);
                    rgb+=float3(.012,.014,.017)*pow(frente,4);
                    rgb*=.76+.24*frente;
                }
                rgb+=float3(.88,.9,.95)*(brillo*.049+tira*.011+borde*.021)*(1+detalle);
                if(_Tipo==4){
                    float contacto=smoothstep(-85,-46,q.z)*(1-smoothstep(1,27,q.z));
                    rgb*=1-.41*contacto;
                }
                if(metal>.1){
                    float3 cielo=lerp(float3(.065,.054,.041),float3(.53,.55,.57),smoothstep(-.2,.7,r.y));
                    float3 reflejo=c*(cielo+.24+2.35*tira)+float3(1,.9,.73)*(.13*tira+.29*brillo+.072*borde);
                    if(_Tipo==4 && q.z>52 && q.z<89)reflejo*=.59+.27*frente;
                    if(_Tipo==4){
                        float ranuras=1-smoothstep(.025,.16,abs(frac(q.z/4.515+.28)-.5));
                        float radio=length(q.xy);
                        float aro=1-smoothstep(.13,.5,abs(q.z-96.9));
                        reflejo*=1-.25*ranuras*step(55,q.z)*step(q.z,82);
                        reflejo+=aro*float3(.21,.135,.051);
                        reflejo*=1-.30*smoothstep(-92,-48,q.z)*(1-smoothstep(2,22,q.z));
                    }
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