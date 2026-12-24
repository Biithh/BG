// Placas sueltas del techo y lo que asoma por su hueco. No tienen luz propia: toman la que Blender
// horneó en el techo que las rodea (el mapa de luz, proyectado desde arriba), así se apagan, parpadean
// y se nublan igual que él. Lo que queda por encima del techo se hunde en la sombra.
Shader "BG/Placa"
{
    Properties
    {
        _BaseMap ("Textura del techo", 2D) = "white" {}
        _Luz ("Mapa de luz", 2D) = "black" {}
        _LuzColor ("Mapa de luz de color", 2D) = "black" {}
        _Tinte ("Color (lineal)", Vector) = (1,1,1,1)
        _LuzU ("u del mapa de luz según x, z", Vector) = (0,0,0,0)
        _LuzV ("v del mapa de luz según x, z", Vector) = (0,0,0,0)
        _Casilla ("Centro de la casilla y alto del techo", Vector) = (0,2.7,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _Tinte, _LuzU, _LuzV, _Casilla;
        CBUFFER_END
        struct Attributes { float4 pos : POSITION; float3 nor : NORMAL; float2 uv : TEXCOORD0; float4 color : COLOR; };
        struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; float4 color : TEXCOORD3; };
        Varyings Vertice(Attributes i)
        {
            Varyings o;
            o.ws = TransformObjectToWorld(i.pos.xyz);
            o.pos = TransformWorldToHClip(o.ws);
            o.n = TransformObjectToWorldNormal(i.nor);
            o.uv = i.uv; o.color = i.color;
            return o;
        }
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Fragmento
            #pragma target 3.5
            #include "Assets/Mapa/Mapa22Comun.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_Luz); SAMPLER(sampler_Luz);
            TEXTURE2D(_LuzColor); SAMPLER(sampler_LuzColor);

            float Grumo(float2 p)
            {
                float2 c = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                #define AZ(q) frac(sin(dot(c + q, float2(127.1, 311.7))) * 43758.5453)
                return lerp(lerp(AZ(float2(0, 0)), AZ(float2(1, 0)), f.x), lerp(AZ(float2(0, 1)), AZ(float2(1, 1)), f.x), f.y);
                #undef AZ
            }

            half4 Fragmento(Varyings i, bool cara : SV_IsFrontFace) : SV_Target
            {
                float3 w = i.ws;
                float3 n = normalize(i.n) * (cara ? 1 : -1);
                float3 aCamara = _WorldSpaceCameraPos - w;
                float dist = length(aCamara);
                float3 V = aCamara / dist;

                float3 albedo = i.color.a > .5 ? ALineal(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb) * _Tinte.rgb
                                               : i.color.rgb;
                if (i.color.a > .5 && i.color.a < .9)          // empapada: cerco oscuro y centro pardo
                {
                    float m = Grumo(w.xz * 6) * .65 + Grumo(w.xz * 17) * .35;
                    float r = length(w.xz - _Casilla.xz) / .25;
                    float charco = smoothstep(.0, .06, (1 - r) * .75 + m - .55);
                    float borde = charco * (1 - smoothstep(.06, .22, (1 - r) * .75 + m - .55));
                    albedo *= lerp(float3(1, 1, 1), float3(.66, .50, .30), charco);
                    albedo *= lerp(float3(1, 1, 1), float3(.55, .45, .32), borde);
                }
                // la luz del techo justo encima (o debajo) de este punto, sin salirse de su casilla
                float2 q = clamp(w.xz, _Casilla.xz - .24, _Casilla.xz + .24);
                float2 uvLuz = float2(dot(float3(q, 1), _LuzU.xyz), dot(float3(q, 1), _LuzV.xyz));
                float3 lm = ALineal(SAMPLE_TEXTURE2D(_Luz, sampler_Luz, uvLuz).rgb);
                float3 color = ALineal(SAMPLE_TEXTURE2D(_LuzColor, sampler_LuzColor, uvLuz).rgb);
                float cantidad = lm.r * _N0Parpadeo.x + lm.g * _N0Parpadeo.y + lm.b * _N0Parpadeo.z;
                float3 luz = color + float3(1, .955, .86) * cantidad + float3(.003, .0031, .0033);

                float sobre = w.y - _Casilla.y;                                 // metros por encima del techo
                float abajo = saturate(-n.y);
                // lo que mira de lado o se ladea recibe menos: así se lee la forma de cada placa
                float sombra = .42 + .58 * abajo * abajo + .16 * dot(n, float3(.8, 0, .6)) * (1 - abajo);
                // por encima del techo la luz se pierde
                sombra *= lerp(1, .42, smoothstep(.006, .06, sobre)) * lerp(1, .16, saturate((sobre - .06) / .26));
                float3 col = albedo * luz * sombra;
                col *= AmbienteZona(float3(w.x, _Casilla.y - .14, w.z));
                col += Linterna(w, n, V, albedo, .9, 0);
                return half4(Salida(Niebla(Grado(col) * _N0Parpadeo.w, dist)), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Prof
            half4 Prof(Varyings i) : SV_Target { return i.pos.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            ZWrite On
            HLSLPROGRAM
            #pragma vertex Vertice
            #pragma fragment Norm
            half4 Norm(Varyings i) : SV_Target { return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }
}
