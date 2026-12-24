using UnityEngine;

// Cómo fallan las lámparas de los dos grupos: casi todo el rato encendidas, con algún tirón, y cada
// cierto tiempo se apagan tubo a tubo, se quedan con el resplandor del fósforo y los cátodos en
// naranja, y vuelven a arrancar. Es la animación aprobada en Blender (Blender/Luminarias/apagado.py).
public partial class Mapa22
{
    public float adelanto;                  // para fotografiar un momento concreto

    struct Tramo { public float a, b, v; public Tramo(float a_, float b_, float v_) { a = a_; b = b_; v = v_; } }

    const float Siempre = 1000, Fallo = 10, Vuelve = 7.6f;
    static readonly float[] Periodo = { 24, 31 }, Desfase = { 0, 13 };

    // Por tubo, en segundos desde que empieza el fallo (negativo: antes).
    static readonly Tramo[][] Tubo =
    {
        Ciclo(.35f, new Tramo(-Siempre, 2.40f, 1)),
        Ciclo(.70f, new Tramo(-Siempre, 4.10f, 1), new Tramo(4.16f, 4.24f, .5f), new Tramo(4.50f, 4.53f, .8f), new Tramo(4.70f, 4.80f, .45f)),
        Ciclo(0f, new Tramo(-Siempre, 0, 1), new Tramo(.07f, .13f, .8f), new Tramo(.30f, .33f, .5f), new Tramo(.50f, .70f, .9f), new Tramo(.73f, .77f, .4f),
              new Tramo(1.15f, 1.18f, .7f), new Tramo(1.22f, 1.30f, .35f), new Tramo(1.60f, 1.70f, .6f)),
        Ciclo(.15f, new Tramo(-Siempre, 3.10f, 1), new Tramo(3.17f, 3.25f, .7f), new Tramo(3.32f, 3.35f, .3f)),
    };

    // Al volver, cada tubo da dos chispazos y se queda encendido.
    static Tramo[] Ciclo(float retraso, params Tramo[] fallo)
    {
        var t = new System.Collections.Generic.List<Tramo>(fallo);
        float r = Vuelve + retraso;
        t.Add(new Tramo(r, r + .05f, .5f)); t.Add(new Tramo(r + .18f, r + .22f, .8f)); t.Add(new Tramo(r + .45f, Siempre, 1));
        return t.ToArray();
    }

    readonly Vector4[] arco = new Vector4[2], resto = new Vector4[2], catodo = new Vector4[2];

    static float Instante(int grupo, float t)
    {
        float P = Periodo[grupo];
        return Mathf.Repeat(t + Desfase[grupo], P) - (P - Fallo);
    }

    static void Estado(int tubo, float t, out float a, out float r, out float c)
    {
        var tramos = Tubo[tubo];
        Tramo ultimo = tramos[0]; bool hay = false;
        foreach (var x in tramos)
        {
            if (t >= x.a && t < x.b)
            {
                bool fallando = x.a > -Siempre && x.b < Siempre;
                a = x.v * (fallando ? 1 + .05f * Mathf.Sin(t * 251 + tubo) : 1); r = 0; c = fallando ? .5f : 0;
                return;
            }
            if (x.b <= t && (!hay || x.b > ultimo.b)) { ultimo = x; hay = true; }
        }
        a = r = c = 0;
        if (!hay) return;
        float dt = t - ultimo.b;
        a = .35f * ultimo.v * Mathf.Exp(-dt / .045f);
        r = (.72f * Mathf.Exp(-dt / .30f) + .28f * Mathf.Exp(-dt / 1.7f)) * (.45f + .55f * ultimo.v);
        float final = tramos[tramos.Length - 4].b;              // el último intento antes de rendirse
        c = t < final ? .75f + .25f * Mathf.Sin(t * 43 + tubo * 2) * Mathf.Sin(t * 17) : Mathf.Exp(-(t - final) / .8f);
    }

    // Calcula los dos grupos, los pasa al sombreador y devuelve cuánta luz da cada uno.
    void Apagado(float t, out float fa, out float fb)
    {
        t += adelanto;
        for (int g = 0; g < 2; g++)
        {
            float fase = Instante(g, t);
            for (int i = 0; i < 4; i++)
            {
                Estado(i, fase, out float a, out float r, out float c);
                // encendidas, algún tirón suelto en un tubo
                if (i == 2 && fase < -1 && Mathf.PerlinNoise(t * .45f, 1.3f + g * 16.5f) < .30f)
                {
                    float x = Mathf.PerlinNoise(t * 19f, 8.3f + g * 16.5f);
                    a = x < .40f ? .05f : x < .52f ? .45f : 1;
                }
                arco[g][i] = a; resto[g][i] = r; catodo[g][i] = c;
            }
        }
        Shader.SetGlobalVector("_LumArcoA", arco[0]); Shader.SetGlobalVector("_LumArcoB", arco[1]);
        Shader.SetGlobalVector("_LumRestoA", resto[0]); Shader.SetGlobalVector("_LumRestoB", resto[1]);
        Shader.SetGlobalVector("_LumCatodoA", catodo[0]); Shader.SetGlobalVector("_LumCatodoB", catodo[1]);
        fa = (arco[0].x + arco[0].y + arco[0].z + arco[0].w) / 4;
        fb = (arco[1].x + arco[1].y + arco[1].z + arco[1].w) / 4;
    }

    // Sonido: el chispazo cuando un tubo vuelve a intentarlo y el «clac» con sus tics cuando se rinde.
    readonly bool[,] dabaLuz = { { true, true, true, true }, { true, true, true, true } };

    void SonidoApagado(AudioClip clac, float t)
    {
        t += adelanto;
        for (int g = 0; g < 2; g++)
        {
            int canal = -1;
            for (int k = 0; k < NumZumbidos && canal < 0; k++)
                if (lamparaSonido[k] >= 0 && grupos[lamparaSonido[k]] == g + 1) canal = k;
            float fase = Instante(g, t);
            for (int i = 0; i < 4; i++)
            {
                bool da = arco[g][i] > .2f;
                if (da == dabaLuz[g, i]) continue;
                dabaLuz[g, i] = da;
                if (canal < 0 || jugador.EnPausa || fase < -1) continue;       // los tirones sueltos, abajo
                var s = chispas[canal];
                s.transform.position = Posicion(lamparaSonido[canal]);
                if (da) { s.pitch = Random.Range(.9f, 1.1f); s.PlayOneShot(s.clip, .7f); }
                else if (fase >= Tubo[i][Tubo[i].Length - 4].b && clac) { s.pitch = Random.Range(.95f, 1.05f); s.PlayOneShot(clac, .8f); }
            }
        }
    }
}
