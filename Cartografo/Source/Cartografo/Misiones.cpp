#include "Misiones.h"
#include "Explorador.h"
#include "Juego.h"
#include "Puerta.h"
#include "Fisica.h"
#include "SonidoNivel0.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

using U::V3;

namespace
{
    constexpr float ConoObservar = .97f;                // unos 14° alrededor del centro de la vista

    TArray<float> Numeros(const TSharedPtr<FJsonObject>& o, const TCHAR* k)
    {
        TArray<float> r;
        const TArray<TSharedPtr<FJsonValue>>* a = nullptr;
        if (o->TryGetArrayField(k, a)) for (const TSharedPtr<FJsonValue>& v : *a) r.Add(float(v->AsNumber()));
        return r;
    }
    bool Booleano(const TSharedPtr<FJsonObject>& o, const TCHAR* k) { bool v = false; o->TryGetBoolField(k, v); return v; }
    // Los puntos del fichero son (x, z, altura).
    V3 Punto(const TArray<float>& p) { return V3(p[0], p.Num() > 2 ? p[2] : 0, p[1]); }
    bool Dentro(const TArray<float>& z, const V3& p) { return z.Num() < 4 || (p.x >= z[0] && p.x <= z[2] && p.z >= z[1] && p.z <= z[3]); }
}

bool FMisiones::Cargar(AExplorador& yo, const FString& donde)
{
    fichero = donde;
    FString texto;
    TSharedPtr<FJsonObject> raiz;
    if (!FFileHelper::LoadFileToString(texto, *(FPaths::ProjectContentDir() / TEXT("Datos/misiones.json"))) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(texto), raiz)) return false;
    zonaInicio = Numeros(raiz, TEXT("inicio"));
    for (const TSharedPtr<FJsonValue>& v : raiz->GetArrayField(TEXT("misiones")))
    {
        TSharedPtr<FJsonObject> o = v->AsObject();
        FMision m;
        o->TryGetStringField(TEXT("id"), m.id);
        o->TryGetStringField(TEXT("titulo"), m.titulo);
        o->TryGetStringField(TEXT("dificultad"), m.dificultad);
        o->TryGetStringField(TEXT("tipo"), m.tipo);
        o->TryGetStringField(TEXT("briefing"), m.briefing);
        m.sinCorrer = Booleano(o, TEXT("sinCorrer"));
        m.sinLinterna = Booleano(o, TEXT("sinLinterna"));
        m.volverAlInicio = Booleano(o, TEXT("volverAlInicio"));
        for (const TSharedPtr<FJsonValue>& vp : o->GetArrayField(TEXT("pasos")))
        {
            TSharedPtr<FJsonObject> q = vp->AsObject();
            FPaso p;
            q->TryGetStringField(TEXT("tipo"), p.tipo);
            q->TryGetStringField(TEXT("texto"), p.texto);
            p.zona = Numeros(q, TEXT("zona"));
            p.punto = Numeros(q, TEXT("punto"));
            p.alturaMin = J::N(q, TEXT("alturaMin"), -99);
            p.alturaMax = J::N(q, TEXT("alturaMax"), 99);
            p.radio = J::N(q, TEXT("radio"), 2);
            p.distancia = J::N(q, TEXT("distancia"), 4);
            p.segundos = J::N(q, TEXT("segundos"));
            p.quieto = Booleano(q, TEXT("quieto"));
            p.postura = int(J::N(q, TEXT("postura"), -1));
            p.linterna = int(J::N(q, TEXT("linterna"), -1));
            p.cantidad = int(J::N(q, TEXT("cantidad"), 1));
            const TArray<TSharedPtr<FJsonValue>>* zonas = nullptr;
            if (q->TryGetArrayField(TEXT("zonas"), zonas))
                for (const TSharedPtr<FJsonValue>& z : *zonas) p.zonas.Add(Numeros(z->AsObject(), TEXT("zona")));
            m.pasos.Add(p);
        }
        lista.Add(m);
    }
    // Un guardado roto o ausente empieza de cero.
    FString guardado, encargo;
    TSharedPtr<FJsonObject> g;
    if (AJuego::Leer(fichero, guardado) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(guardado), g) && g)
    {
        const TArray<TSharedPtr<FJsonValue>>* a = nullptr;
        if (g->TryGetArrayField(TEXT("completadas"), a)) for (const TSharedPtr<FJsonValue>& v : *a) completadas.Add(v->AsString());
        g->TryGetStringField(TEXT("activa"), encargo);
    }
    anterior = yo.body.position;
    Activar(lista.IndexOfByPredicate([&](const FMision& m) { return m.id == encargo && !completadas.Contains(m.id); }));
    return true;
}

void FMisiones::Activar(int i)
{
    activa = lista.IsValidIndex(i) ? i : -1;
    pasoActual = 0;
    pasos.Reset();
    if (activa >= 0)
    {
        pasos = lista[activa].pasos;
        if (lista[activa].volverAlInicio)
        {
            FPaso p;
            p.tipo = TEXT("Llegar");
            p.texto = TEXT("Volver a la entrada");
            p.zona = zonaInicio;
            pasos.Add(p);
        }
    }
    ReiniciarPaso();
    Guardar();
}

void FMisiones::ReiniciarPaso()
{
    tiempo = 0;
    visitadas.Reset();
    abiertas.Reset();
    sucesoInicial = sucesos;
}

void FMisiones::Guardar() const
{
    FString t;
    TSharedRef<TJsonWriter<>> w = TJsonWriterFactory<>::Create(&t);
    w->WriteObjectStart();
    w->WriteArrayStart(TEXT("completadas"));
    for (const FString& id : completadas) w->WriteValue(id);
    w->WriteArrayEnd();
    w->WriteValue(TEXT("activa"), activa >= 0 ? lista[activa].id : FString());
    w->WriteObjectEnd();
    w->Close();
    AJuego::Guardar(fichero, t);
}

void FMisiones::Actualizar(AExplorador& yo, float dt)
{
    if (yo.Pulsada(EKeys::F8)) Reiniciar();
    V3 d = yo.body.position - anterior;
    d.y = 0;
    anterior = yo.body.position;
    if (d.sqrMagnitude() > 25) d = V3();                   // un salto de sitio no es andar
    velocidad = dt > 0 ? d.magnitude() / dt : 0;
    for (TActorIterator<ASonidoNivel0> it(yo.GetWorld()); it; ++it) sucesos = it->Sucesos;
    if (activa < 0 || yo.EnPausa() || pasoActual >= pasos.Num()) return;

    const FMision& m = lista[activa];
    if ((m.sinCorrer && yo.Corriendo()) || (m.sinLinterna && yo.Linterna())) { ReiniciarPaso(); return; }
    if (!Cumple(yo, pasos[pasoActual], dt)) return;
    pasoActual++;
    ReiniciarPaso();
    if (pasoActual >= pasos.Num())
    {
        completadas.AddUnique(m.id);
        Activar(-1);
    }
    else Guardar();
}

bool FMisiones::Condiciones(AExplorador& yo, const FPaso& p) const
{
    const V3 donde = yo.body.position;
    if (!Dentro(p.zona, donde) || donde.y < p.alturaMin || donde.y > p.alturaMax) return false;
    if (p.postura >= 0 && yo.PosturaActual() != p.postura) return false;
    if (p.linterna == 1 && !yo.Linterna()) return false;
    if (p.linterna == 0 && yo.Linterna()) return false;
    return !p.quieto || velocidad <= .08f;
}

// Acumula tiempo mientras se cumple; si se rompe, vuelve a empezar.
bool FMisiones::Sostener(bool ok, float segundos, float dt)
{
    tiempo = ok ? tiempo + dt : 0;
    return ok && tiempo >= segundos;
}

bool FMisiones::Cumple(AExplorador& yo, const FPaso& p, float dt)
{
    if (p.tipo == TEXT("Llegar") || p.tipo == TEXT("Permanecer")) return Sostener(Condiciones(yo, p), p.segundos, dt);
    if (p.tipo == TEXT("Cerca") && p.punto.Num() >= 2)
    {
        V3 h = yo.body.position - Punto(p.punto);
        h.y = 0;
        return Sostener(Condiciones(yo, p) && h.magnitude() <= p.radio, p.segundos, dt);
    }
    if (p.tipo == TEXT("Observar") && p.punto.Num() >= 2)
    {
        bool mirando = false;
        if (Condiciones(yo, p))
        {
            const V3 ojos = yo.OjosMundo(), v = Punto(p.punto) - ojos;
            const float dist = v.magnitude();
            if (dist <= p.distancia && U::Dot(v / dist, yo.MiradaMundo() * V3::forward()) >= ConoObservar)
            {
                // Línea de visión: vale si lo primero que se toca está junto al objetivo.
                Fisica::Golpe hit;
                mirando = !Fisica::Raycast(yo.GetWorld(), ojos, v / dist, dist, hit, &yo) || hit.distance >= dist - .7f;
            }
        }
        return Sostener(mirando, p.segundos, dt);
    }
    if (p.tipo == TEXT("Puertas"))
    {
        for (const TUniquePtr<FPuerta>& q : yo.juego->puertas) if (q->Abierta()) abiertas.Add(q->id);
        return abiertas.Num() >= p.cantidad;
    }
    if (p.tipo == TEXT("Visitar"))
    {
        for (int i = 0; i < p.zonas.Num(); i++) if (Dentro(p.zonas[i], yo.body.position)) visitadas.Add(i);
        return visitadas.Num() >= p.zonas.Num();
    }
    if (p.tipo == TEXT("Suceso"))
    {
        if (sucesos == sucesoInicial) return false;
        for (TActorIterator<ASonidoNivel0> it(yo.GetWorld()); it; ++it)
        {
            V3 h = yo.body.position - it->OrigenSuceso;
            h.y = 0;
            return h.magnitude() <= p.radio;
        }
    }
    return false;
}
