#include "Escaleras.h"
#include "Fisica.h"

using U::V3;

bool FEscaleras::Suelo(const V3& p, float referencia, float& y) const
{
    Fisica::Golpe h;
    bool hay = Fisica::Raycast(w, V3(p.x, referencia + .75f, p.z), V3::down(), 1.5f, h) && h.normal.y > .8f;
    y = hay ? h.point.y : referencia;
    return hay;
}

// Peldaños por delante o por detrás: al menos dos saltos de altura en la línea de marcha.
bool FEscaleras::HayEscalera(const V3& pies, float& pendiente) const
{
    pendiente = 0;
    int saltos = 0;
    float antes = 0, primero = 0, ultimo = 0, y = 0;
    bool alguno = false;
    for (float d = -.5f; d <= .75f; d += .125f)
    {
        if (!Suelo(pies + rumbo * d, pies.y + U::Clamp(d, 0, 1) * (Sube ? .5f : -.5f), y)) continue;
        if (!alguno) { alguno = true; primero = antes = y; }
        float s = FMath::Abs(y - antes);
        if (s > .07f && s < .26f) saltos++;
        antes = ultimo = y;
    }
    pendiente = ultimo - primero;
    return saltos >= 2;
}

// La media del suelo a lo largo de una huella entera es la recta que pasa por el centro de los peldaños.
float FEscaleras::Rampa(const V3& p) const
{
    float centro, y;
    if (!Suelo(p, p.y, centro)) return p.y;
    float suma = 0;
    const int n = 12;
    for (int i = 0; i < n; i++)
    {
        V3 q = p + rumbo * (((i + .5f) / n - .5f) * Huella);
        suma += Suelo(q, centro, y) && FMath::Abs(y - centro) < .4f ? y : centro;
    }
    return suma / n;
}

// Lleva un punto al centro de la huella en la que cae, para que la suela no quede al aire.
V3 FEscaleras::Centrar(V3 p, float referencia, bool& peldano) const
{
    peldano = false;
    float y, a, b;
    if (!Suelo(p, referencia, y)) return V3(p.x, referencia, p.z);
    float atras = 0, delante = 0;
    while (atras < .4f && Suelo(p - rumbo * (atras + .02f), y, a) && FMath::Abs(a - y) < .04f) atras += .02f;
    while (delante < .4f && Suelo(p + rumbo * (delante + .02f), y, b) && FMath::Abs(b - y) < .04f) delante += .02f;
    if (atras + delante < .42f) { peldano = true; p += rumbo * ((delante - atras) * .5f); }
    p.y = y;
    return p;
}

void FEscaleras::Reiniciar(float altura)
{
    Peso = velocidad = velocidadCadera = memoria = 0;
    Cuerpo = Cadera = altura;
}

void FEscaleras::Desplazar(const V3& d)
{
    Cuerpo += d.y;
    Cadera += d.y;
    for (int i = 0; i < 2; i++) { Pie[i] += d; desde[i] += d; hasta[i] += d; }
}

void FEscaleras::Avanzar(const UWorld* mundo, const U::T& jugador, V3 movimiento, float ciclo, bool permitido, bool corre, float retro, float dt)
{
    w = mundo;
    V3 p = jugador.p, frente = jugador.q * V3::forward(), derechaJ = jugador.q * V3::right();
    V3 cadera = p - frente * retro;
    movimiento.y = 0;
    float metros = movimiento.magnitude();
    bool anda = metros > 3e-4f;
    bool media = false;                                 // se ha dado la vuelta: hay que recolocar los pies
    if (anda)
    {
        V3 nuevo = movimiento / metros;
        media = U::Dot(nuevo, rumbo) < -.2f;
        rumbo = nuevo;
    }
    bool hay = false;
    float pendiente = 0;
    if (permitido && HayEscalera(p, pendiente))
    {
        hay = true;
        if (anda && FMath::Abs(pendiente) > .1f) Sube = pendiente > 0;
    }
    memoria = hay ? .2f : memoria - dt;                 // no parpadea en el último peldaño
    float antes = Peso;
    Peso = U::MoveTowards(Peso, memoria > 0 ? 1.f : 0.f, dt * 4.5f);

    float hundir = !anda ? .012f : Sube ? .04f : .07f;  // parado se estira
    Hundir = antes <= 0 ? hundir : U::MoveTowards(Hundir, hundir, dt * .15f);
    float cuerpo = p.y, caderas = p.y;
    if (Peso > 0) { cuerpo = Rampa(p) + .03f; caderas = retro > 0 ? Rampa(V3(cadera.x, p.y, cadera.z)) + .03f : cuerpo; }
    if (!permitido || FMath::Abs(p.y - Cuerpo) > .8f || antes <= 0) { Cuerpo = cuerpo; Cadera = caderas; velocidad = velocidadCadera = 0; }
    else
    {
        Cuerpo = U::SmoothDamp(Cuerpo, cuerpo, velocidad, .07f, 10, dt);
        Cadera = U::SmoothDamp(Cadera, caderas, velocidadCadera, .07f, 10, dt);
    }
    if (Peso <= 0) return;

    // De dos en dos andando y de tres en tres corriendo: a ese paso, pisarlos todos sería un pataleo.
    int porPaso = corre ? 3 : 2;
    float zancada = porPaso * Huella * 2;               // metros por vuelta
    float apoyo = corre ? .44f : .56f;                  // parte de la vuelta con el pie en el suelo
    float delante = Sube ? .18f : .11f;                 // cuánto por delante de la cadera cae el pie

    // La vuelta avanza con la distancia y se corrige poco a poco hasta que cada apoyo coincide
    // con el centro de una huella.
    float fase = antes <= 0 ? ciclo : Fase + metros / zancada;
    bool peldano = false, nada = false;
    V3 huella = Centrar(cadera, p.y, peldano);
    if (peldano && (anda || antes <= 0))
    {
        float x = U::Dot(cadera - huella, rumbo);
        float error = 1;
        for (int i = 0; i < porPaso; i++)
        {
            float objetivo = U::Repeat((x + delante + i * Huella) / zancada, .5f);
            float e = U::Repeat(objetivo - fase + .25f, .5f) - .25f;
            if (FMath::Abs(e) < FMath::Abs(error)) error = e;
        }
        fase += antes <= 0 ? error : U::Clamp(error, -.35f * metros / zancada, .35f * metros / zancada);
    }
    Fase = U::Repeat(fase, 1);

    V3 derecha = U::Cross(V3::up(), anda ? rumbo : frente);
    if (U::Dot(derecha, derechaJ) < 0) derecha = -derecha;
    // El giro sobre la puntera solo tiene sentido andando hacia donde se mira.
    float deFrente = U::Clamp01(U::Dot(rumbo, frente));
    for (int lado = 0; lado < 2; lado++)
    {
        V3 lateral = derecha * (lado == 0 ? -.11f : .11f);
        float u = U::Repeat(Fase + .5f * lado, 1);
        if (antes <= 0)
        {
            Pie[lado] = desde[lado] = hasta[lado] = Centrar(cadera + lateral, p.y, nada);
            Punta[lado] = 0;
        }
        V3 meta;
        float punta;
        bool suelo;
        if (!anda)
        {
            meta = hasta[lado]; punta = 0; suelo = (Pie[lado] - meta).sqrMagnitude() < 1e-4f;
        }
        else if (u < apoyo)
        {
            if (media) hasta[lado] = Centrar(cadera + rumbo * (delante - u * zancada) + lateral, p.y, nada);
            meta = desde[lado] = hasta[lado];
            suelo = true;
            // Subiendo se empuja con el talón en alto; bajando se posa primero la puntera.
            punta = Sube ? 40 * U::Suave(.18f, apoyo, u)
                         : 20 * (1 - U::Suave(0, .16f, u)) + 30 * U::Suave(.25f, apoyo, u);
        }
        else
        {
            float s = U::Clamp01((u - apoyo) / (1 - apoyo));
            // Donde estará la cadera al posar el pie, y un poco más allá.
            V3 nuevo = Centrar(cadera + rumbo * ((1 - u) * zancada + delante) + lateral, p.y + (Sube ? .17f : -.17f) * porPaso, nada);
            hasta[lado] = s < .2f || media ? nuevo : U::Lerp(hasta[lado], nuevo, 1 - FMath::Exp(-18 * dt));
            // Subiendo el pie gana altura antes de avanzar; bajando avanza antes de caer.
            float avanza = U::Suave(Sube ? .08f : 0, Sube ? 1 : .88f, s);
            float alto = U::Suave(Sube ? 0 : .22f, Sube ? .72f : 1, s);
            meta = U::Lerp(desde[lado], hasta[lado], avanza);
            meta.y = U::Lerp(desde[lado].y, hasta[lado].y, alto) + FMath::Sin(PI * s) * (Sube ? .07f : .045f);
            punta = Sube ? U::Lerp(40, 0, U::Suave(0, .8f, s)) : U::Lerp(30, 20, U::Suave(0, .8f, s));
            suelo = false;
        }
        // Ningún cambio de rumbo ni parada teletransporta un pie.
        Pie[lado] = U::MoveTowards(Pie[lado], meta, (anda ? 7 : 1.2f) * dt);
        Punta[lado] = U::MoveTowards(Punta[lado], punta * deFrente, (anda ? 420 : 90) * dt);
        Apoyado[lado] = suelo;
    }
}
