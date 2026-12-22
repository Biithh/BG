// Agua de las piscinas: refracta el fondo, lo tiñe con la profundidad, dibuja cáusticas y refleja la sala.
Shader "Cartografo/Agua20"
{
    Properties
    {
        _Absorcion("Absorcion por metro", Vector) = (.20,.045,.032,0)
        _Turbio("Color en profundidad", Color) = (.25,.72,.78,1)
        _Olas("Fuerza de las ondas", Float) = .02
        _Causticas("Causticas", Float) = .75
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent-10" }
        Pass
        {
            Name "Agua" Tags { "LightMode"="UniversalForward" }
            ZWrite Off Cull Off Blend One Zero
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _Absorcion; float4 _Turbio; float _Olas; float _Causticas;
            CBUFFER_END
            struct A { float4 p:POSITION; };
            struct V { float4 cs:SV_POSITION; float3 ws:TEXCOORD0; };
            V vert(A i){ V o; o.ws=TransformObjectToWorld(i.p.xyz); o.cs=TransformWorldToHClip(o.ws); return o; }
            float2 Ondas(float2 p, float t)
            {
                float2 g=0; float2 d=float2(1,0); float f=1.7, a=1;
                p+=.35*float2(sin(p.y*.61+t*.21),sin(p.x*.53-t*.17));
                for(int k=0;k<7;k++){ g+=a*d*cos(dot(d,p)*f+t*(.55+.33*f)); d=float2(d.x*-.737-d.y*.676,d.x*.676+d.y*-.737); f*=1.43; a*=.83; }
                return g;
            }
            // Celdas en movimiento: sus bordes forman la red de luz del fondo
            float2 Azar(float2 c){ float2 h=frac(sin(float2(dot(c,float2(127.1,311.7)),dot(c,float2(269.5,183.3))))*43758.5453); return h; }
            float Malla(float2 p, float t)
            {
                float2 c=floor(p), f=p-c; float a=8, b=8;
                for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ float2 o=float2(x,y); float2 r=o+.5+.42*sin(t+6.283*Azar(c+o))-f; float d=length(r); if(d<a){b=a;a=d;}else b=min(b,d); }
                return exp(-(b-a)*8.5);
            }
            float Red(float2 p, float t)
            {
                p+=.22*float2(sin(p.y*2.3+t),sin(p.x*2.7-t*.8));
                return .65*Malla(p*1.5,t*1.3)+.45*Malla(p*2.3+7.3,-t*1.1);
            }
            half4 frag(V i):SV_Target
            {
                float t=_Time.y; float2 uv=GetNormalizedScreenSpaceUV(i.cs);
                float3 aOjo=GetWorldSpaceViewDir(i.ws); float dist=length(aOjo); float3 v=aOjo/dist;
                float2 g=Ondas(i.ws.xz,t)*_Olas*lerp(1,.35,saturate(dist/30));
                float3 n=normalize(float3(-g.x,1,-g.y));
                float ojo=LinearEyeDepth(i.cs.z,_ZBufferParams);
                float d0=SampleSceneDepth(uv); float grosor=max(0,LinearEyeDepth(d0,_ZBufferParams)-ojo);
                float2 uv2=uv+n.xz*.55*saturate(grosor)/max(ojo*.35,1);
                float d1=SampleSceneDepth(uv2); if(LinearEyeDepth(d1,_ZBufferParams)<ojo){uv2=uv;d1=d0;}
                float3 fondo=ComputeWorldSpacePosition(uv2,d1,UNITY_MATRIX_I_VP);
                float hondo=max(0,i.ws.y-fondo.y), camino=distance(fondo,i.ws);
                float3 col=SampleSceneColor(uv2);
                float red=Red(fondo.xz+fondo.y*.6,t*.55);
                col*=1+_Causticas*(red-.3)*saturate(hondo*4)*exp(-dist*.035);
                float lum=dot(col,float3(.3,.5,.2));
                col=col*exp(-camino*_Absorcion.rgb)+_Turbio.rgb*lum*(1-exp(-camino*.10))*.45;
                float3 r=reflect(-v,n); r.y=abs(r.y);
                float3 refl=GlossyEnvironmentReflection(half3(r),i.ws,.03,1,uv);
                float fres=.02+.98*pow(1-saturate(dot(n,v)),5);
                return half4(lerp(col,refl,fres),1);
            }
            ENDHLSL
        }
    }
}
