#include "Puerta.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundWave.h"

namespace
{
    constexpr float Retraso = .13f, Ancho = 1.28f;
    FString NombreClip(const TSharedPtr<FJsonObject>& campos, const TCHAR* k)
    {
        TSharedPtr<FJsonObject> r = J::O(campos, k);
        return r ? r->GetStringField(TEXT("nombre")) : FString();
    }
}

bool FPuerta::Preparar(AJuego* j, const TSharedPtr<FJsonObject>& puerta, const TSharedPtr<FJsonObject>& herrajes)
{
    juego = j;
    id = int32(J::N(puerta, TEXT("id")));
    hoja = j->Por(id);
    if (!hoja.IsValid()) return false;
    U::T t = AJuego::Pose(hoja.Get());
    posicion = t.p;
    cerrada = giroActual = t.q;
    sentido = J::N(J::O(puerta, TEXT("campos")), TEXT("sentido"));
    if (!herrajes) return true;
    TSharedPtr<FJsonObject> c = J::O(herrajes, TEXT("campos"));
    segundosGiro = J::N(c, TEXT("segundosGiro"), .72f);
    pestillo = NombreClip(c, TEXT("pestillo"));
    bisagra = NombreClip(c, TEXT("bisagra"));
    cierre = NombreClip(c, TEXT("cierre"));
    manilla = j->Por(J::Ref(c, TEXT("manilla")));
    if (manilla.IsValid())
    {
        U::T m = AJuego::Pose(manilla.Get());
        manillaLocal = t.Inverso(m.p);
        manillaCerrada = U::Inverse(t.q) * m.q;
    }
    mecanismo = j->Fuente(manilla.IsValid() ? manilla.Get() : hoja.Get(), pestillo, 1, false, 1, 9);
    giro = j->Fuente(hoja.Get(), bisagra, 1, false, 1, 9);
    return true;
}

float FPuerta::Distancia(const U::V3& usuario) const
{
    U::V3 p = U::Inverse(giroActual) * (usuario - posicion);
    float x = p.x - U::Clamp(p.x, 0, Ancho);
    return FMath::Sqrt(x * x + p.z * p.z);
}

void FPuerta::Sonido(UAudioComponent* a, const FString& clip, float volumen, float tono)
{
    if (!a || !juego.IsValid()) return;
    if (USoundWave* s = juego->Clip(clip))
    {
        a->Stop();
        a->SetSound(s);
        a->SetVolumeMultiplier(volumen);
        a->SetPitchMultiplier(tono);
        a->Play();
    }
}

void FPuerta::Manilla(float grados)
{
    if (!manilla.IsValid() || !hoja.IsValid()) return;
    U::T h(posicion, giroActual);
    AJuego::Poner(manilla.Get(), h.Punto(manillaLocal), giroActual * manillaCerrada * U::Q::Euler(0, 0, grados));
}

void FPuerta::Accionar(const U::V3& usuario)
{
    // Frenada por el cuerpo sí se puede invertir: si no, en un cuarto estrecho te encierra.
    if (segundosGiro > 0 && EnMovimiento() && !bloqueada) return;
    inicio = angulo;
    objetivo = Abierta() ? 0.f : sentido != 0 ? sentido : (U::Dot(usuario - Centro(), Normal()) > 0 ? 90.f : -90.f);
    avance = 0;
    tiempo = 0;
    ReiniciarHerrajes();
    if (Abierta()) Sonido(mecanismo.Get(), pestillo, .85f, 1);
}

void FPuerta::Avanzar(float dt, const U::V3& usuario)
{
    if (!EnMovimiento() || !hoja.IsValid()) return;
    const bool abre = Abierta();
    float t = U::Clamp01((tiempo + dt - (abre ? Retraso : 0)) / segundosGiro);
    float a = !abre ? U::Lerp(inicio, objetivo, t * t * (2 - t)) : U::SmoothStep(inicio, objetivo, t);
    U::Q q = cerrada * U::Q::Euler(0, a, 0);
    U::V3 p = U::Inverse(q) * (usuario - posicion);
    float x = p.x - U::Clamp(p.x, 0, Ancho);
    // No barrer la cápsula al cerrar o si alguien se adelanta a la hoja.
    if (x * x + p.z * p.z < .33f * .33f)
    {
        U::V3 old = U::Inverse(giroActual) * (usuario - posicion);
        float dx = old.x - U::Clamp(old.x, 0, Ancho);
        if (x * x + p.z * p.z < dx * dx + old.z * old.z)
        {
            if (girando && !bloqueada) { if (giro.IsValid()) giro->SetPaused(true); bloqueada = true; }
            return;
        }
    }
    giroActual = q;
    AJuego::Poner(hoja.Get(), posicion, q);
    angulo = a;
    avance = t;
    tiempo += dt;

    float bajada = abre ? U::SmoothStep(0, 1, tiempo / Retraso) * (1 - U::SmoothStep(0, 1, (tiempo - .19f) / .17f)) : 0;
    Manilla(26 * bajada);
    if (bloqueada) { if (giro.IsValid()) giro->SetPaused(false); bloqueada = false; }
    if (!girando && t > 0 && t < 1 && giro.IsValid() && juego.IsValid())
    {
        girando = true;
        if (USoundWave* s = juego->Clip(bisagra)) Sonido(giro.Get(), bisagra, 1, s->Duration / segundosGiro * (abre ? 1.f : 1.04f));
    }
    if (t >= 1 && !abre) Sonido(mecanismo.Get(), cierre, 1, 1);
}

void FPuerta::ReiniciarHerrajes()
{
    if (mecanismo.IsValid()) mecanismo->Stop();
    if (giro.IsValid()) { giro->SetPaused(false); giro->Stop(); }
    girando = bloqueada = false;
    Manilla(0);
}

void FPuerta::Restablecer()
{
    ReiniciarHerrajes();
    tiempo = 0;
    avance = 1;
    angulo = inicio = objetivo = 0;
    giroActual = cerrada;
    if (hoja.IsValid()) AJuego::Poner(hoja.Get(), posicion, cerrada);
    Manilla(0);
}
