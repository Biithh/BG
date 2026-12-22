using UnityEngine;

// Subir y bajar escaleras: cada pie se apoya en un peldaño y se queda allí mientras el cuerpo pasa
// por encima; la cadera y la cámara suben de forma continua en vez de saltar con la cápsula.
public sealed class Escaleras
{
    public const float Vuelta = .6f;                  // metros por vuelta: dos peldaños de 30 cm
    const float Apoyo = .56f;                         // parte de la vuelta con el pie en el suelo
    public static bool Apagadas;                      // para comparar en vídeo (VideoMapa)
    public float Peso { get; private set; }           // cuánto mandan sobre la marcha normal
    public bool Sube { get; private set; } = true;
    public float Cuerpo { get; private set; }         // altura suavizada del jugador, en el mundo
    // Tobillo (sin su altura sobre la suela) e inclinación de cada pie: 0 izquierdo, 1 derecho.
    public readonly Vector3[] Pie = new Vector3[2];
    public readonly float[] Punta = new float[2];

    readonly Vector3[] desde = new Vector3[2], hasta = new Vector3[2];
    readonly bool[] plantado = new bool[2];
    Vector3 rumbo = Vector3.forward;
    float velocidad, memoria;

    static bool Suelo(Vector3 p, float referencia, out float y)
    {
        bool hay = Physics.Raycast(new Vector3(p.x, referencia + .75f, p.z), Vector3.down, out var h, 1.5f,
            Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore) && h.normal.y > .8f;
        y = hay ? h.point.y : referencia;
        return hay;
    }

    // Peldaños por delante o por detrás: al menos dos saltos de altura en la línea de marcha.
    bool HayEscalera(Vector3 pies, out float pendiente)
    {
        pendiente = 0;
        int saltos = 0; float antes = 0, primero = 0, ultimo = 0; bool alguno = false;
        for (float d = -.5f; d <= .75f; d += .125f)
        {
            if (!Suelo(pies + rumbo * d, pies.y + Mathf.Clamp(d, 0, 1) * (Sube ? .5f : -.5f), out var y)) continue;
            if (!alguno) { alguno = true; primero = antes = y; }
            float s = Mathf.Abs(y - antes);
            if (s > .07f && s < .26f) saltos++;
            antes = ultimo = y;
        }
        pendiente = ultimo - primero;
        return saltos >= 2;
    }

    // Lleva un punto al centro de la huella en la que cae, para que la suela no quede al aire.
    Vector3 Centrar(Vector3 p, float referencia)
    {
        if (!Suelo(p, referencia, out var y)) return new Vector3(p.x, referencia, p.z);
        float atras = 0, delante = 0;
        while (atras < .3f && Suelo(p - rumbo * (atras + .025f), y, out var a) && Mathf.Abs(a - y) < .04f) atras += .025f;
        while (delante < .3f && Suelo(p + rumbo * (delante + .025f), y, out var b) && Mathf.Abs(b - y) < .04f) delante += .025f;
        if (atras + delante < .5f) p += rumbo * Mathf.Clamp((delante - atras) * .5f, -.14f, .14f);
        p.y = y;
        return p;
    }

    public void Reiniciar(Transform jugador)
    {
        Peso = velocidad = memoria = 0;
        Cuerpo = jugador.position.y;
        plantado[0] = plantado[1] = false;
    }

    public void Avanzar(Transform jugador, Vector3 movimiento, float ciclo, bool permitido, float dt)
    {
        var p = jugador.position;
        movimiento.y = 0;
        bool anda = movimiento.sqrMagnitude > 1e-7f;
        if (anda) rumbo = movimiento.normalized;
        bool hay = false;
        if (permitido && !Apagadas && HayEscalera(p, out var pendiente))
        {
            hay = true;
            if (anda && Mathf.Abs(pendiente) > .1f) Sube = pendiente > 0;
        }
        memoria = hay ? .2f : memoria - dt;             // no parpadea en el último peldaño
        if (!permitido || Mathf.Abs(p.y - Cuerpo) > .8f) { Cuerpo = p.y; velocidad = 0; }
        else Cuerpo = Mathf.SmoothDamp(Cuerpo, p.y, ref velocidad, .13f, 10, dt);
        float antes = Peso;
        Peso = Mathf.MoveTowards(Peso, memoria > 0 ? 1 : 0, dt * 4.5f);
        if (Peso <= 0) { plantado[0] = plantado[1] = false; return; }

        var derecha = Vector3.Cross(Vector3.up, anda ? rumbo : jugador.forward);
        for (int lado = 0; lado < 2; lado++)
        {
            var lateral = derecha * (lado == 0 ? -.11f : .11f);
            float u = Mathf.Repeat(ciclo + .5f * lado, 1);
            if (antes <= 0)
            {
                hasta[lado] = desde[lado] = Centrar(p + lateral, p.y);
                plantado[lado] = true;
            }
            if (u < Apoyo || !anda)
            {
                if (!plantado[lado] && u < Apoyo) plantado[lado] = true;
                if (plantado[lado]) { Pie[lado] = hasta[lado]; Punta[lado] = Sube ? 0 : 14 * Mathf.InverseLerp(.4f, Apoyo, u); desde[lado] = hasta[lado]; continue; }
            }
            plantado[lado] = false;
            float s = Mathf.Clamp01((u - Apoyo) / (1 - Apoyo));
            // Donde estará el cuerpo al posar el talón, y un poco más allá.
            var meta = p + rumbo * ((1 - u) * Vuelta + Apoyo * Vuelta * .5f) + lateral;
            var nuevo = Centrar(meta, p.y + (Sube ? .17f : -.17f));
            hasta[lado] = s < .15f ? nuevo : Vector3.Lerp(hasta[lado], nuevo, 1 - Mathf.Exp(-18 * dt));
            // Subiendo el pie gana altura antes de avanzar; bajando avanza antes de caer.
            float avanza = Mathf.SmoothStep(0, 1, Sube ? Mathf.InverseLerp(.1f, 1, s) : Mathf.InverseLerp(0, .85f, s));
            float alto = Mathf.SmoothStep(0, 1, Sube ? Mathf.InverseLerp(0, .7f, s) : Mathf.InverseLerp(.3f, 1, s));
            var q = Vector3.Lerp(desde[lado], hasta[lado], avanza);
            q.y = Mathf.Lerp(desde[lado].y, hasta[lado].y, alto) + Mathf.Sin(Mathf.PI * s) * (Sube ? .075f : .05f);
            Pie[lado] = q;
            Punta[lado] = Sube ? Mathf.Sin(Mathf.PI * s) * 22 : 14 + 8 * Mathf.Sin(Mathf.PI * s);
        }
    }
}
