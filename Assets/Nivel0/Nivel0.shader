// Superficies del laberinto del Nivel 0: la luz viene horneada desde Blender en tres canales
// (R fija, G parpadeo A, B parpadeo B), la moqueta lleva humedad y charcos que reflejan los
// paneles del techo, y la linterna se calcula aquí.
Shader "BG/Nivel0"
{
    Properties
    {
        _BaseMap ("Textura", 2D) = "white" {}
        _Tinte ("Tinte", Color) = (1,1,1,1)
        _Normal ("Normal", 2D) = "bump" {}
        _AO ("Oclusion", 2D) = "white" {}
        _Luz ("Mapa de luz", 2D) = "black" {}
        _Tipo ("0 moqueta, 1 pared, 2 techo, 3 liso, 4 otro suelo", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            float4 _Tinte;
            float _Tipo;
        CBUFFER_END
        struct Attributes { float4 pos : POSITION; float3 nor : NORMAL; float2 uv0 : TEXCOORD0; float2 uv1 : TEXCOORD1; float4 extra : TEXCOORD2; };
        struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float2 uv0 : TEXCOORD2; float2 uv1 : TEXCOORD3; float alto : TEXCOORD4; };
        Varyings Vertice(Attributes i)
        {
            Varyings o;
            o.ws = TransformObjectToWorld(i.pos.xyz);
            o.pos = TransformWorldToHClip(o.ws);
            o.n = TransformObjectToWorldNormal(i.nor);
            o.uv0 = i.uv0; o.uv1 = i.uv1; o.alto = i.extra.x;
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
            #include "Nivel0Comun.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_Normal); SAMPLER(sampler_Normal);
            TEXTURE2D(_AO); SAMPLER(sampler_AO);
            TEXTURE2D(_Luz); SAMPLER(sampler_Luz);
            TEXTURE2D(_N0Humedad); SAMPLER(sampler_N0Humedad);
            TEXTURE2D(_N0Ruido); SAMPLER(sampler_N0Ruido);
            TEXTURE2D(_N0Lamp);

            // ¿Hay algún muro del plano entre dos puntos? (para que el suelo mojado no refleje
            // lámparas de la sala de al lado)
            bool Tapado(float2 a, float2 b)
            {
                float2 c = floor(a / 2), fin = floor(b / 2), d = b - a;
                float2 paso = d >= 0 ? 1 : -1;
                float2 inv = 1 / max(abs(d), 1e-4);
                float2 siguiente = abs((c + (paso > 0 ? 1 : 0)) * 2 - a) * inv;
                [loop] for (int k = 0; k < 10; k++)
                {
                    if (all(c == fin)) return false;
                    bool enX = siguiente.x < siguiente.y;
                    float2 celda = enX ? float2(paso.x > 0 ? c.x : c.x - 1, c.y) : float2(c.x, paso.y > 0 ? c.y : c.y - 1);
                    int bits = (int)(SAMPLE_TEXTURE2D_LOD(_N0Lamp, sampler_PointRepeat, (celda + .5) / 75.0, 0).b * 3 + .5);
                    if (bits & (enX ? 1 : 2)) return true;
                    if (enX) { c.x += paso.x; siguiente.x += 2 * inv.x; }
                    else { c.y += paso.y; siguiente.y += 2 * inv.y; }
                }
                return true;
            }

            float Contraste(float x) { return saturate((x - .5) * 1.6 + .5); }

            half4 Fragmento(Varyings i) : SV_Target
            {
                float3 w = i.ws;
                float2 p = w.xz - _N0Origen.xy;                 // metros sobre el plano
                float3 n = normalize(i.n);
                float3 aCamara = _WorldSpaceCameraPos - w;
                float dist = length(aCamara);
                float3 V = aCamara / dist;

                float3 lm = SAMPLE_TEXTURE2D(_Luz, sampler_Luz, i.uv1).rgb;
                float cantidad = lm.r * _N0Parpadeo.x + lm.g * _N0Parpadeo.y + lm.b * _N0Parpadeo.z;
                float3 luz = CALIDO * cantidad + float3(.005, .0035, .0016);

                float3 albedo;
                float mojado = 0, charco = 0, rugoso = .9;
                float3 nr = n;
                int tipo = (int)(_Tipo + .5);

                if (tipo == 0 || tipo == 4)
                {
                    float4 h = SAMPLE_TEXTURE2D(_N0Humedad, sampler_N0Humedad, p / 150.0);
                    mojado = h.r; charco = h.g;
                    if (tipo == 0)
                    {
                        float2 uv = p / .85;
                        float3 dif = ALineal(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv).rgb);
                        float ao = SAMPLE_TEXTURE2D(_AO, sampler_AO, uv).r;
                        float t = smoothstep(.04, .34, dot(dif, float3(.2126, .7152, .0722)));
                        albedo = lerp(float3(.22, .18, .125), float3(.74, .66, .50), t);
                        albedo *= lerp(1, ao, .6);
                        albedo = lerp(albedo, float3(.29, .23, .14), h.a * .3);
                        float grano = SAMPLE_TEXTURE2D(_N0Ruido, sampler_N0Ruido, p / 1.5).b;
                        albedo *= lerp(float3(.83, .83, .83), float3(1.20, 1.19, 1.16), smoothstep(.30, .70, grano));
                        float3 nt = UnpackNormal(SAMPLE_TEXTURE2D(_Normal, sampler_Normal, uv));
                        float fuerza = (1 - charco) * 1.1;
                        n = normalize(float3(nt.x * fuerza, 1, nt.y * fuerza));
                        albedo *= 1 + (n.x * .35 + n.z * .25) * (1 - charco);     // relieve del pelo
                    }
                    else albedo = ALineal(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv0 * _BaseMap_ST.xy).rgb) * ALineal(_Tinte.rgb);
                    albedo = lerp(albedo, albedo * float3(.76, .71, .60), mojado);
                    albedo = lerp(albedo, float3(.16, .11, .05), h.b * .25);
                    albedo = lerp(albedo, float3(.10, .072, .030), charco * .5);
                    albedo = lerp(dot(albedo, float3(.2126, .7152, .0722)).xxx, albedo, .68);   // moqueta beige, no naranja
                    rugoso = (.93 - mojado * .66) * (1 - .94 * charco);
                    nr = normalize(lerp(n, float3(0, 1, 0), saturate(charco + .6)));
                }
                else if (tipo == 1)
                {
                    albedo = ALineal(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv0 * _BaseMap_ST.xy).rgb) * ALineal(_Tinte.rgb);
                    float2 a = float2(p.x + p.y, w.y);
                    float r1 = Contraste(SAMPLE_TEXTURE2D(_N0Ruido, sampler_N0Ruido, a * .45).r);
                    float humedad = lerp(.62, 0, smoothstep(-.36, .02, w.y - r1 * .6));   // sube desde el suelo
                    albedo = lerp(albedo, float3(.17, .11, .045), humedad);
                    float r2 = Contraste(SAMPLE_TEXTURE2D(_N0Ruido, sampler_N0Ruido, float2(p.x + p.y * .7, w.y + p.x * .3) * .11).a);
                    albedo = lerp(albedo, float3(.34, .26, .12), smoothstep(.62, .85, r2) * .3);
                }
                else if (tipo == 2)
                {
                    albedo = ALineal(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv0).rgb) * ALineal(_Tinte.rgb);
                    float r = Contraste(SAMPLE_TEXTURE2D(_N0Ruido, sampler_N0Ruido, p * .09).r);   // goteras
                    albedo = lerp(albedo, float3(.28, .17, .06), smoothstep(.74, .88, r) * .45) * .55;
                }
                else albedo = ALineal(_Tinte.rgb);

                float3 col = albedo * luz;

                // reflejo del techo en la moqueta empapada: se busca qué panel cae en la dirección reflejada
                float brillo = saturate(mojado * .55 + charco);
                if (brillo > .01)
                {
                    float3 R = reflect(-V, nr);
                    if (R.y > .03)
                    {
                        float t = (i.alto - w.y) / R.y;
                        float2 toca = p + R.xz * t;
                        float2 celda = floor(toca / 2.0);
                        float4 l = SAMPLE_TEXTURE2D_LOD(_N0Lamp, sampler_PointRepeat, (celda + .5) / 75.0, 0);
                        float2 d = abs(toca - (celda + .5) * 2.0);
                        float borroso = .03 + rugoso * rugoso * t * 1.4;
                        float panel = (1 - smoothstep(.6 - borroso, .6 + borroso, d.x)) * (1 - smoothstep(.6 - borroso, .6 + borroso, d.y));
                        // los cuatro tubos de cada panel
                        float tubo = abs(frac((toca.x - (celda.x + .5) * 2.0) / .3) - .5) * .3;
                        panel *= lerp(1 - smoothstep(.035, .075 + borroso, tubo), .5, saturate(borroso * 6));
                        if (panel * l.r > .001 && Tapado(p, toca)) panel = 0;
                        float3 reflejo = lerp(CALIDO * cantidad * .55, CALIDO * 3.5 * l.r * Destello(l.g * 2.0), panel * step(.001, l.r));
                        float F = .075 + .925 * pow(1 - saturate(dot(nr, V)), 4);
                        float lejos = saturate(1 - (t - 7) / 12);
                        col = col * (1 - F * brillo) + reflejo * F * brillo * lejos;
                    }
                }

                col += Linterna(w, n, V, albedo, rugoso, charco);
                return half4(Salida(Niebla(Virado(col) * _N0Parpadeo.w, dist)), 1);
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
