#include "Bordes.h"
#include "Fisica.h"
#include "Puerta.h"
#include "Movimientos.h"
#include "Components/PrimitiveComponent.h"

using U::V3;

namespace
{
    constexpr float AlturaMin = .30f, AlturaMax = 1.32f, Alcance = .75f;
    const float Rayos[] = { .31f, .4f, .5f, .65f, .8f, .95f, 1.1f, 1.25f };
    const float Lados[] = { 0, .1f, -.1f, .2f, -.2f, .3f, -.3f };
    const float Fondos[] = { .30f, .22f, .16f, .11f };
    // Primero donde cabe el cuerpo entero (así no se recoloca al llegar) y, si no, más ajustado.
    const float Holguras[] = { .30f, .22f };

    // Objetos cuya forma no admite subirse: el cartel es de dos hojas y la papelera está abierta.
    bool Prohibido(const AJuego* j, const Fisica::Golpe& g)
    {
        FString n = g.Nombre();
        if (n == TEXT("Obj_cartel") || n == TEXT("Obj_papelera")) return true;
        for (const TUniquePtr<FPuerta>& p : j->puertas)
            if (p->id == g.Id()) return true;
        return false;
    }

    // ¿Hay superficie a la altura del borde en este punto?
    bool Pisa(const AJuego* j, V3 punto, float cima)
    {
        punto.y = cima + .3f;
        Fisica::Golpe h;
        return Fisica::Raycast(j->GetWorld(), punto, V3::down(), .6f, h) && FMath::Abs(h.point.y - cima) <= .05f && !Prohibido(j, h);
    }
}

const float Bordes::Aterrizaje[3] = { .26f, .36f, .36f };

bool Bordes::Buscar(const AJuego* j, const V3& pies, const V3& mira, Borde& borde, FString& motivo)
{
    const UWorld* w = j->GetWorld();
    borde = Borde();
    motivo = TEXT("nada delante");
    V3 derechaMira = U::Cross(V3::up(), mira);
    Fisica::Golpe cara, h;
    float cerca = Alcance;
    bool hay = false;
    for (float alto : Rayos)
        for (int k = -1; k <= 1; k++)
            if (Fisica::Raycast(w, pies + V3::up() * alto + derechaMira * (.12f * k), mira, cerca, h) && FMath::Abs(h.normal.y) < .35f)
            { cara = h; cerca = h.distance; hay = true; }
    if (!hay) return false;
    if (Prohibido(j, cara)) { motivo = TEXT("no se puede subir a ") + cara.Nombre(); return false; }
    // La silla, solo por delante: por los lados la pierna atravesaría el reposabrazos.
    if (cara.Nombre() == TEXT("Obj_silla") && cara.comp &&
        U::Dot(mira, U::De(cara.comp->GetComponentQuat()) * V3::forward()) < .7f)
    { motivo = TEXT("la silla solo por delante"); return false; }
    V3 n = V3(cara.normal.x, 0, cara.normal.z).normalized();
    V3 frente = -n;
    if (U::Dot(frente, mira) < .5f) { motivo = TEXT("cara muy de lado"); return false; }
    float distancia = U::Dot(pies - cara.point, n);
    if (distancia > Alcance) { motivo = TEXT("lejos"); return false; }
    V3 derecha = U::Cross(V3::up(), frente);
    V3 enCara = pies + frente * distancia;

    motivo = TEXT("no hay sitio");
    for (float lado : Lados)
    {
        V3 c = enCara + derecha * lado;
        c.y = pies.y;
        V3 sonda = c + frente * .06f;
        sonda.y = pies.y + 1.5f;
        if (Fisica::Ocupado(w, sonda, sonda, .01f)) { motivo = TEXT("demasiado alto"); continue; }
        Fisica::Golpe tapa;
        if (!Fisica::Raycast(w, sonda, V3::down(), 1.5f, tapa) || Prohibido(j, tapa)) continue;
        float cima = tapa.point.y, alto = cima - pies.y;
        if (alto < AlturaMin || alto > AlturaMax) { motivo = FString::Printf(TEXT("altura %.2f"), alto); continue; }
        int tipo = alto < .60f ? FMovimientos::Escalon : alto < 1.0f ? FMovimientos::Mesa : FMovimientos::Alto;
        if (tipo != FMovimientos::Escalon &&
            !(Pisa(j, c + frente * .09f - derecha * .26f, cima) && Pisa(j, c + frente * .09f + derecha * .26f, cima)))
        { motivo = TEXT("sin apoyo para las manos"); continue; }
        // Fondo mínimo: en un canto fino no se queda nadie de pie.
        if (!Pisa(j, c + frente * .18f, cima)) { motivo = TEXT("poco fondo"); continue; }
        // Nada en medio al pasar por encima del borde.
        V3 paso = c + frente * .02f;
        paso.y = cima;
        if (Fisica::Ocupado(w, paso + V3::up() * .5f, paso + V3::up() * .85f, .18f)) { motivo = TEXT("hay algo encima del borde"); continue; }
        if (alto + 1.15f > 1.75f && Fisica::Ocupado(w, pies + V3::up() * 1.7f, pies + V3::up() * (alto + 1.15f), .18f))
        { motivo = TEXT("techo bajo"); continue; }
        float nominal = Aterrizaje[tipo];
        for (float radio : Holguras)
            for (int i = -1; i < 4; i++)
            {
                float L = i < 0 ? nominal : Fondos[i];
                if (L > nominal) continue;
                bool apoyo = true;
                for (int p = -1; p <= 1 && apoyo; p += 2)
                    apoyo = Pisa(j, c + frente * (L - .08f) + derecha * (.15f * p), cima) &&
                            Pisa(j, c + frente * (L + .08f) + derecha * (.15f * p), cima);
                if (!apoyo) { motivo = TEXT("sin sitio para los pies"); continue; }
                V3 centro = c + frente * (L + .04f);
                centro.y = cima;
                V3 bajo = centro + V3::up() * (radio + .06f);
                bool dePie = !Fisica::Ocupado(w, bajo, centro + V3::up() * 1.55f, radio);
                if (!dePie && Fisica::Ocupado(w, bajo, centro + V3::up() * .93f, radio)) { motivo = TEXT("no cabe el cuerpo"); continue; }
                borde.tipo = tipo; borde.h = alto; borde.distancia = distancia; borde.L = L;
                borde.cara = c; borde.frente = frente; borde.agachado = !dePie;
                motivo = TEXT("");
                return true;
            }
    }
    return false;
}
