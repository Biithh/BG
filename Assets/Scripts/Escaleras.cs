using UnityEngine;

// Subir y bajar escaleras: la cadera sigue la rampa de la escalera (sin el escalón a escalón de la
// cápsula), el paso se acompasa con los peldaños para que cada pie caiga en el centro de una huella,
// y el pie de atrás levanta el talón sobre la puntera mientras el cuerpo sube.
public sealed class Escaleras
{
    public const float Vuelta = .6f;                  // metros por vuelta andando: dos peldaños de 30 cm
    const float Huella = .3f;
    public static bool Apagadas;                      // para comparar en vídeo (VideoMapa)
    public float Peso { get; private set; }           // cuánto mandan sobre la marcha normal
    public bool Sube { get; private set; } = true;
    public float Cuerpo { get; private set; }         // altura de la rampa bajo el jugador, en el mundo
    public float Cadera { get; private set; }         // la misma bajo las caderas del cuerpo
    public float Hundir { get; private set; }         // cuánto se flexionan las rodillas
    public float Fase { get; private set; }           // vuelta del paso, acompasada con los peldaños
    // Tobillo con el pie plano (sin su altura sobre la suela), giro sobre la puntera y si la
    // puntera está en el suelo: 0 izquierdo, 1 derecho.
    public readonly Vector3[] Pie = new Vector3[2];
    public readonly float[] Punta = new float[2];
    public readonly bool[] Apoyado = new bool[2];

    readonly Vector3[] desde = new Vector3[2], hasta = new Vector3[2];
    Vector3 rumbo = Vector3.forward;
    float velocidad, velocidadCadera, memoria;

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

    // La media del suelo a lo largo de una huella entera es la recta que pasa por el centro de los
    // peldaños: sube de forma continua aunque el suelo suba a saltos.
    float Rampa(Vector3 p)
    {
        if (!Suelo(p, p.y, out var centro)) return p.y;
        float suma = 0;
        const int n = 12;
        for (int i = 0; i < n; i++)
        {
            var q = p + rumbo * (((i + .5f) / n - .5f) * Huella);
            suma += Suelo(q, centro, out var y) && Mathf.Abs(y - centro) < .4f ? y : centro;
        }
        return suma / n;
    }

    // Lleva un punto al centro de la huella en la que cae, para que la suela no quede al aire.
    // peldano dice si de verdad es una huella y no un rellano.
    Vector3 Centrar(Vector3 p, float referencia, out bool peldano)
    {
        peldano = false;
        if (!Suelo(p, referencia, out var y)) return new Vector3(p.x, referencia, p.z);
        float atras = 0, delante = 0;
        while (atras < .4f && Suelo(p - rumbo * (atras + .02f), y, out var a) && Mathf.Abs(a - y) < .04f) atras += .02f;
        while (delante < .4f && Suelo(p + rumbo * (delante + .02f), y, out var b) && Mathf.Abs(b - y) < .04f) delante += .02f;
        if (atras + delante < .42f) { peldano = true; p += rumbo * ((delante - atras) * .5f); }
        p.y = y;
        return p;
    }

    public void Reiniciar(Transform jugador)
    {
        Peso = velocidad = velocidadCadera = memoria = 0;
        Cuerpo = Cadera = jugador.position.y;
    }

    static float Suave(float a, float b, float x) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(a, b, x));

    // ciclo es el de la marcha normal, para entrar en la escalera sin saltar de fase. retro es lo que
    // el cuerpo va por detrás de los ojos en primera persona: los pies se reparten alrededor de él.
    public void Avanzar(Transform jugador, Vector3 movimiento, float ciclo, bool permitido, bool corre, float retro, float dt)
    {
        var p = jugador.position;
        var cadera = p - jugador.forward * retro;
        movimiento.y = 0;
        float metros = movimiento.magnitude;
        bool anda = metros > 3e-4f;
        bool media = false;                              // se ha dado la vuelta: hay que recolocar los pies
        if (anda)
        {
            var nuevo = movimiento / metros;
            media = Vector3.Dot(nuevo, rumbo) < -.2f;
            rumbo = nuevo;
        }
        bool hay = false;
        if (permitido && !Apagadas && HayEscalera(p, out var pendiente))
        {
            hay = true;
            if (anda && Mathf.Abs(pendiente) > .1f) Sube = pendiente > 0;
        }
        memoria = hay ? .2f : memoria - dt;              // no parpadea en el último peldaño
        float antes = Peso;
        Peso = Mathf.MoveTowards(Peso, memoria > 0 ? 1 : 0, dt * 4.5f);

        float hundir = !anda ? .012f : Sube ? .04f : .07f;                 // parado se estira
        Hundir = antes <= 0 ? hundir : Mathf.MoveTowards(Hundir, hundir, dt * .15f);
        float cuerpo = p.y, caderas = p.y;
        if (Peso > 0) { cuerpo = Rampa(p) + .03f; caderas = retro > 0 ? Rampa(new Vector3(cadera.x, p.y, cadera.z)) + .03f : cuerpo; }
        if (!permitido || Mathf.Abs(p.y - Cuerpo) > .8f || antes <= 0) { Cuerpo = cuerpo; Cadera = caderas; velocidad = velocidadCadera = 0; }
        else
        {
            Cuerpo = Mathf.SmoothDamp(Cuerpo, cuerpo, ref velocidad, .07f, 10, dt);
            Cadera = Mathf.SmoothDamp(Cadera, caderas, ref velocidadCadera, .07f, 10, dt);
        }
        if (Peso <= 0) return;

        // Corriendo se suben los peldaños de dos en dos.
        int porPaso = corre ? 2 : 1;
        float zancada = porPaso * Huella * 2;            // metros por vuelta
        float apoyo = corre ? .44f : .56f;               // parte de la vuelta con el pie en el suelo
        float delante = Sube ? .18f : .11f;              // cuánto por delante de la cadera cae el pie

        // La vuelta avanza con la distancia y se corrige poco a poco hasta que cada apoyo coincide
        // con el centro de una huella.
        float fase = antes <= 0 ? ciclo : Fase + metros / zancada;
        var huella = Centrar(cadera, p.y, out bool peldano);
        if (peldano && (anda || antes <= 0))
        {
            float x = Vector3.Dot(cadera - huella, rumbo);
            float error = 1;
            for (int i = 0; i < porPaso; i++)
            {
                float objetivo = Mathf.Repeat((x + delante + i * Huella) / zancada, .5f);
                float e = Mathf.Repeat(objetivo - fase + .25f, .5f) - .25f;
                if (Mathf.Abs(e) < Mathf.Abs(error)) error = e;
            }
            fase += antes <= 0 ? error : Mathf.Clamp(error, -.35f * metros / zancada, .35f * metros / zancada);
        }
        Fase = Mathf.Repeat(fase, 1);

        var derecha = Vector3.Cross(Vector3.up, anda ? rumbo : jugador.forward);
        if (Vector3.Dot(derecha, jugador.right) < 0) derecha = -derecha;
        // El giro sobre la puntera solo tiene sentido andando hacia donde se mira.
        float deFrente = Mathf.Clamp01(Vector3.Dot(rumbo, jugador.forward));
        for (int lado = 0; lado < 2; lado++)
        {
            var lateral = derecha * (lado == 0 ? -.11f : .11f);
            float u = Mathf.Repeat(Fase + .5f * lado, 1);
            if (antes <= 0)
            {
                Pie[lado] = desde[lado] = hasta[lado] = Centrar(cadera + lateral, p.y, out _);
                Punta[lado] = 0;
            }
            Vector3 meta; float punta; bool suelo;
            if (!anda)
            {
                meta = hasta[lado]; punta = 0; suelo = (Pie[lado] - meta).sqrMagnitude < 1e-4f;
            }
            else if (u < apoyo)
            {
                if (media) hasta[lado] = Centrar(cadera + rumbo * (delante - u * zancada) + lateral, p.y, out _);
                meta = desde[lado] = hasta[lado]; suelo = true;
                // Subiendo se empuja con el talón en alto; bajando se posa primero la puntera.
                punta = Sube ? 40 * Suave(.18f, apoyo, u)
                             : 20 * (1 - Suave(0, .16f, u)) + 30 * Suave(.25f, apoyo, u);
            }
            else
            {
                float s = Mathf.Clamp01((u - apoyo) / (1 - apoyo));
                // Donde estará la cadera al posar el pie, y un poco más allá.
                var nuevo = Centrar(cadera + rumbo * ((1 - u) * zancada + delante) + lateral, p.y + (Sube ? .17f : -.17f) * porPaso, out _);
                hasta[lado] = s < .2f || media ? nuevo : Vector3.Lerp(hasta[lado], nuevo, 1 - Mathf.Exp(-18 * dt));
                // Subiendo el pie gana altura antes de avanzar; bajando avanza antes de caer.
                float avanza = Suave(Sube ? .08f : 0, Sube ? 1 : .88f, s);
                float alto = Suave(Sube ? 0 : .22f, Sube ? .72f : 1, s);
                meta = Vector3.Lerp(desde[lado], hasta[lado], avanza);
                meta.y = Mathf.Lerp(desde[lado].y, hasta[lado].y, alto) + Mathf.Sin(Mathf.PI * s) * (Sube ? .07f : .045f);
                punta = Sube ? Mathf.Lerp(40, 0, Suave(0, .8f, s)) : Mathf.Lerp(30, 20, Suave(0, .8f, s));
                suelo = false;
            }
            // Ningún cambio de rumbo ni parada teletransporta un pie.
            Pie[lado] = Vector3.MoveTowards(Pie[lado], meta, (anda ? 7 : 1.2f) * dt);
            Punta[lado] = Mathf.MoveTowards(Punta[lado], punta * deFrente, (anda ? 420 : 90) * dt);
            Apoyado[lado] = suelo;
        }
    }
}
