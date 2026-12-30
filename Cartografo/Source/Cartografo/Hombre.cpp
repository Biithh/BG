#include "Hombre.h"
#include "Equipo.h"
#include "Explorador.h"
#include "Camera/CameraComponent.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Async/ParallelFor.h"
#include "Engine/World.h"

using U::V3;
using U::Q;

namespace
{
    // Andar y correr son las acciones walk y run del modelo; el andar agachado se construye a partir de walk.
    constexpr float CuelloZ = -.04f;          // donde queda el cuello del cuerpo parado, respecto al jugador
    constexpr float CuelloBajoZ = -.225f;     // lo mismo, agachado
    constexpr float ZancadaAndando = 1.65f;   // metros por vuelta al andar en el juego
    const int Padre[] = { -1, 0, 1, 2, 3, 0, 5, 6, 7, 0, 9, 10, 11, 12, 13, 14, 11, 16, 17, 17, 11, 20, 21, 22 };
    // Cuánto de lo que giran las caderas sigue cada hueso: la cabeza se queda mirando al frente.
    const float Reparto[] = { 1, 1, 1, 1, 1, 1, 1, 1, 1, .75f, .5f, .28f, .28f, .28f, .28f, .28f, .12f, 0, 0, 0, .28f, .28f, .28f, .28f };

    float Leer(const uint8*& d) { float f; FMemory::Memcpy(&f, d, 4); d += 4; return f; }
    V3 Leer3(const uint8*& d) { float x = Leer(d), y = Leer(d), z = Leer(d); return V3(x, y, z); }
    int32 Entero(const uint8*& d) { int32 i; FMemory::Memcpy(&i, d, 4); d += 4; return i; }
}

void FHombre::Clip::Leer(const uint8*& d, float cuelloZ)
{
    ::Leer(d);
    metros = ::Leer(d);
    n = Entero(d);
    p.SetNum(n * 24);
    q.SetNum(n * 24);
    for (int i = 0; i < n * 24; i++)
    {
        p[i] = Leer3(d);
        float x = ::Leer(d), y = ::Leer(d), z = ::Leer(d), w = ::Leer(d);
        q[i] = Q(x, y, z, w);
    }
    // Cadera sin desvío lateral y cuello sobre el del cuerpo parado.
    float x = 0, z = 0;
    for (int k = 0; k < n; k++) { x += p[k * 24].x; z += p[k * 24 + 16].z; }
    V3 desvio(x / n, 0, z / n - cuelloZ);
    for (V3& v : p) v -= desvio;
}

void FHombre::Crear(FEquipo* e, AActor* duenio)
{
    equipo = e;
    TArray<uint8> datos, marcha;
    FFileHelper::LoadFileToArray(datos, *(FPaths::ProjectContentDir() / TEXT("Datos/Hombre.bytes")));
    FFileHelper::LoadFileToArray(marcha, *(FPaths::ProjectContentDir() / TEXT("Datos/Marcha.bytes")));
    if (datos.Num() < 300 || marcha.Num() < 100) return;
    const uint8* d = datos.GetData();
    for (int i = 0; i < 24; i++) basePos[i] = Leer3(d);
    int n = Entero(d), ntri = Entero(d);
    vBase.SetNum(n); nBase.SetNum(n); uv0.SetNum(n); uv1.SetNum(n); uv2.SetNum(n);
    hueso4.SetNum(n * 4); peso4.SetNum(n * 4);
    vertices.SetNum(n); normales.SetNum(n);
    for (int i = 0; i < n; i++)
    {
        V3 v = Leer3(d);
        vBase[i] = v;
        nBase[i] = Leer3(d);
        float u = Leer(d), t = Leer(d);
        uv0[i] = FVector2D(u, 1 - t);
        for (int k = 0; k < 4; k++) hueso4[i * 4 + k] = *d++;
        for (int k = 0; k < 4; k++) peso4[i * 4 + k] = Leer(d);
        int j = hueso4[i * 4];
        uv1[i] = FVector2D(v.x, v.y);
        uv2[i] = FVector2D(v.z, ((j >= 13 && j <= 15) || j >= 21) ? 1 : 0);
    }
    indices.SetNum(ntri);
    FMemory::Memcpy(indices.GetData(), d, ntri * 4);
    // Tangentes a partir del despliegue de texturas.
    TArray<V3> acum;
    acum.SetNumZeroed(n);
    for (int i = 0; i + 2 < ntri; i += 3)
    {
        int a = indices[i], b = indices[i + 1], c = indices[i + 2];
        V3 e1 = vBase[b] - vBase[a], e2 = vBase[c] - vBase[a];
        FVector2D du1 = uv0[b] - uv0[a], du2 = uv0[c] - uv0[a];
        float det = float(du1.X * du2.Y - du2.X * du1.Y);
        if (FMath::Abs(det) < 1e-12f) continue;
        V3 t = (e1 * float(du2.Y) - e2 * float(du1.Y)) / det;
        acum[a] += t; acum[b] += t; acum[c] += t;
    }
    tBase.SetNum(n);
    for (int i = 0; i < n; i++) tBase[i] = U::ProjectOnPlane(acum[i], nBase[i]).normalized();

    const uint8* m = marcha.GetData();
    andar.Leer(m, CuelloZ);
    correr.Leer(m, CuelloZ);
    agachado.Leer(m, CuelloBajoZ);

    UProceduralMeshComponent* c = NewObject<UProceduralMeshComponent>(duenio, TEXT("Cuerpo"));
    c->SetupAttachment(duenio->GetRootComponent());
    c->SetUsingAbsoluteLocation(true);
    c->SetUsingAbsoluteRotation(true);
    c->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    c->SetCastShadow(false);
    c->bUseAsyncCooking = true;
    c->RegisterComponent();
    malla = c;
    if (UMaterialInterface* base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/BG/Materiales/M_Piel.M_Piel")))
    {
        material = UMaterialInstanceDynamic::Create(base, duenio);
        c->SetMaterial(0, material.Get());
    }
}

float FHombre::MetrosPorVuelta(float carrera) const { return U::Lerp(ZancadaAndando, correr.n ? correr.metros : ZancadaAndando, carrera); }

void FHombre::Tomar(const Clip& c, float fase, float peso)
{
    if (!c.n) return;
    float f = U::Repeat(fase, 1) * c.n;
    int k = int(f) % c.n, s = (k + 1) % c.n;
    float t = f - int(f);
    for (int i = 0; i < 24; i++)
    {
        V3 p = U::Lerp(c.p[k * 24 + i], c.p[s * 24 + i], t);
        Q q = U::Slerp(c.q[k * 24 + i], c.q[s * 24 + i], t);
        if (peso >= 1) { mPos[i] = p; mGiro[i] = q; continue; }
        mPos[i] = U::Lerp(mPos[i], p, peso);
        mGiro[i] = U::Slerp(mGiro[i], q, peso);
    }
}

// Pose de la acción en esta fase, con la zancada del juego. De lado o en diagonal las caderas giran
// hacia donde se va y el pecho y la cabeza miran al frente.
void FHombre::PrepararMarcha(float fase, float carrera, float bajo, float rumbo, float giroCadera)
{
    Tomar(andar, fase, 1);
    if (carrera > 0) Tomar(correr, fase, carrera);
    if (bajo > 0) Tomar(agachado, fase, bajo);
    float escala = U::Lerp(MetrosPorVuelta(carrera) / U::Lerp(andar.metros, correr.metros, carrera),
                           ZancadaAgachado / agachado.metros, bajo);
    for (int i = 0; i < 24; i++) antes[i] = mPos[i];
    for (int i = 0; i < 24; i++)
    {
        int j = Padre[i];
        if (j >= 0) mPos[i] = mPos[j] + Q::Euler(0, giroCadera * Reparto[j], 0) * (antes[i] - antes[j]);
        mGiro[i] = Q::Euler(0, giroCadera * Reparto[i], 0) * mGiro[i];
    }
    // Los pies avanzan hacia el rumbo aunque las caderas no lleguen a girar del todo.
    V3 frenteCadera = Q::Euler(0, giroCadera, 0) * V3::forward();
    V3 frente = Q::Euler(0, rumbo, 0) * V3::forward();
    V3 tobilloI, tobilloD;
    float bajar = 0;
    for (int lado = 0; lado < 2; lado++)
    {
        int k = lado == 0 ? 1 : 5;
        V3 d = mPos[k + 2] - mPos[0];
        d.y = 0;
        float aLoLargo = U::Dot(d, frenteCadera);
        V3 a = mPos[0] + (d - frenteCadera * aLoLargo) + frente * (aLoLargo * escala);
        a.y = mPos[k + 2].y;
        if (lado == 0) tobilloI = a; else tobilloD = a;
        // Con la zancada más larga la cadera baja lo justo para que la pierna llegue.
        float largo = ((basePos[k + 1] - basePos[k]).magnitude() + (basePos[k + 2] - basePos[k + 1]).magnitude()) * .99f;
        V3 cadera = mPos[k];
        float h = FVector2D(a.x - cadera.x, a.z - cadera.z).Size(), alto = cadera.y - a.y;
        if (h * h + alto * alto > largo * largo) bajar = FMath::Max(bajar, alto - FMath::Sqrt(FMath::Max(0.f, largo * largo - h * h)));
    }
    for (int i = 0; i < 24; i++) mPos[i].y -= bajar;
    for (int lado = 0; lado < 2; lado++)
    {
        int k = lado == 0 ? 1 : 5;
        V3 cadera = mPos[k], fin = lado == 0 ? tobilloI : tobilloD;
        V3 eje = fin - cadera;
        float largo = FMath::Max(.001f, eje.magnitude());
        float a = (basePos[k + 1] - basePos[k]).magnitude(), b = (basePos[k + 2] - basePos[k + 1]).magnitude();
        float tope = (a + b) * .995f;
        if (largo > tope) { eje *= tope / largo; largo = tope; fin = cadera + eje; }
        float x = (a * a - b * b + largo * largo) / (2 * largo), y = FMath::Sqrt(FMath::Max(0.f, a * a - x * x));
        // La rodilla apunta hacia donde apuntaba en la animación, ya girada con la cadera.
        V3 polo = mPos[k + 1] - cadera + frenteCadera * .02f;
        V3 rodilla = cadera + eje.normalized() * x + U::ProjectOnPlane(polo, eje).normalized() * y;
        mGiro[k] = U::FromToRotation(mGiro[k] * (basePos[k + 1] - basePos[k]), rodilla - cadera) * mGiro[k];
        mGiro[k + 1] = U::FromToRotation(mGiro[k + 1] * (basePos[k + 2] - basePos[k + 1]), fin - rodilla) * mGiro[k + 1];
        mPos[k + 1] = rodilla;
        mPos[k + 2] = fin;
        mPos[k + 3] = fin + mGiro[k + 2] * (basePos[k + 3] - basePos[k + 2]);
    }
}

// Muñeca y orientación de la mano en la animación, para colocar el guante.
void FHombre::ManoMarcha(int lado, V3& muneca, Q& giro) const
{
    int i = lado < 0 ? 15 : 23;
    muneca = mPos[i] + modelo;
    V3 dedos = (basePos[i] - basePos[i - 1]).normalized();
    V3 dorso = U::ProjectOnPlane(V3(float(lado), 0, 0), dedos).normalized();
    giro = U::LookRotation(mGiro[i] * dedos, mGiro[i] * dorso);
}

void FHombre::ManoClip(const Q& q, int lado, Q& giro) const
{
    int i = lado < 0 ? 15 : 23;
    V3 dedos = (basePos[i] - basePos[i - 1]).normalized();
    V3 dorso = U::ProjectOnPlane(V3(float(lado), 0, 0), dedos).normalized();
    giro = U::LookRotation(q * dedos, q * dorso);
}

void FHombre::Articular(int i, int siguiente, const Q& giro)
{
    V3 v = basePos[siguiente] - basePos[i];
    V3 objetivo = pos[siguiente] - pos[i];
    hueso[i] = U::FromToRotation(giro * v, objetivo) * giro;
}

// Cinemática inversa de dos huesos. Con animacion > 0 conserva la torsión de la acción.
void FHombre::Doblar(int i, V3 fin, const V3& polo, float animacion)
{
    V3 eje = fin - pos[i];
    float largo = FMath::Max(.001f, eje.magnitude());
    float a = (basePos[i + 1] - basePos[i]).magnitude();
    float b = (basePos[i + 2] - basePos[i + 1]).magnitude();
    // Nunca estirar la malla: si el objetivo no se alcanza, la extremidad se queda corta.
    float tope = (a + b) * .995f;
    if (largo > tope) { eje *= tope / largo; largo = tope; fin = pos[i] + eje; }
    float x = (a * a - b * b + largo * largo) / (2 * largo);
    float y = FMath::Sqrt(FMath::Max(0.f, a * a - x * x));
    pos[i + 1] = pos[i] + eje.normalized() * x + U::ProjectOnPlane(polo, eje).normalized() * y;
    pos[i + 2] = fin;
    Articular(i, i + 1, U::Slerp(Q(), mGiro[i], animacion));
    Articular(i + 1, i + 2, U::Slerp(Q(), mGiro[i + 1], animacion));
    hueso[i + 2] = U::Slerp(hueso[i + 1], mGiro[i + 2], animacion);
}

// Mueve una pieza rígida (la funda) cosida entre la pelvis y el muslo.
void FHombre::Seguir(int i, U::T& t, float peso) const
{
    Q giro = U::Slerp(hueso[0], hueso[i], peso);
    t.q = giro;
    t.p = pos[i] - giro * basePos[i] + modelo;
}

// Paso de talón a puntera. Devuelve cuánto se desplaza el tobillo, la inclinación del pie y si apoya.
V3 FHombre::Rodar(int k, float u, float apoyo, float bajo, float& inclina, bool& apoyado) const
{
    float punta = U::Lerp(34, 46, bajo), talon = U::Lerp(-18, -8, bajo);
    V3 dedos = basePos[k + 3] - basePos[k + 2];
    V3 tacon(0, dedos.y, -.055f);
    apoyado = u < apoyo;
    if (apoyado)
    {
        float q = u / apoyo;
        inclina = talon * (1 - U::Suave(0, .22f, q)) + punta * U::Suave(.55f, 1, q);
        V3 eje = inclina > 0 ? dedos : tacon;
        return eje - Q::Euler(inclina, 0, 0) * eje;
    }
    float t = U::Suave(0, .9f, (u - apoyo) / (1 - apoyo));
    inclina = U::Lerp(punta, talon, t);
    return U::Lerp(dedos - Q::Euler(punta, 0, 0) * dedos, tacon - Q::Euler(talon, 0, 0) * tacon, t);
}

// Tronco, cabeza y piernas. Los brazos van aparte porque dependen de las manos.
void FHombre::PosarCuerpo(float bajo, float suelo, float fase, float paso, float carrera, const V3& pieI, const V3& pieD,
                          float marcha, float rumbo, float giroCadera)
{
    AExplorador& yo = equipo->yo;
    PesoMarcha = marcha;
    float a = fase * 2 * PI;
    float giro = FMath::Cos(a) * paso;
    float quieto = 1 - U::Clamp01(paso * 1.6f);
    float enPie = (1 - bajo) * (1 - suelo);
    float anda = paso * (1 - suelo);
    sueloActual = suelo;
    bajoActual = bajo;
    // De pie se retira el cuerpo entero, así brazos y piernas conservan su longitud. Agachado, solo el tronco.
    Retro = Completo ? 0 : .26f * enPie;
    atras = Completo ? 0 : .15f * bajo * (1 - suelo);
    modelo = V3::back() * Retro;

    float respira = FMath::Sin(yo.GetWorld()->GetTimeSeconds() * 1.5f) * (1 - paso) * enPie;
    float altoAgachado = U::Lerp(.57f, .50f, quieto);
    V3 centro(-.022f * FMath::Sin(a) * anda * (1 + bajo) + .022f * quieto * enPie,
              U::Lerp(.962f, altoAgachado, bajo) - .024f * paso * (1 - bajo) - .017f * paso * FMath::Cos(2 * a) * (1 + .7f * bajo),
              -.043f - .15f * bajo);
    centro = U::Lerp(centro, V3(.021f * giro, .19f, -.45f), suelo) - V3::forward() * atras;

    // La cadera avanza con la pierna de delante y el pecho gira al revés.
    float inclina = U::Lerp(U::Lerp(2, 17, bajo), 73, suelo);
    float vaivenCadera = -3.5f * FMath::Sin(a) * anda + 2.8f * quieto * enPie;
    float adelante = (3 * paso + 4 * carrera) * (1 - suelo);
    Q cadera = Q::Euler(inclina + adelante * .3f, U::Lerp(6 * giro, 7 * giro, suelo), vaivenCadera);
    Q pecho = Q::Euler(inclina + adelante + .9f * respira, U::Lerp(-7 * giro, 7 * giro, suelo),
                       2 * FMath::Sin(a) * anda - 2.2f * quieto * enPie);
    pos[0] = centro;
    hueso[0] = cadera;
    for (int i = 1; i < 9; i++) { pos[i] = centro + cadera * (basePos[i] - basePos[0]); hueso[i] = cadera; }
    int anterior = 0;
    Q previo = cadera;
    for (int i = 9; i < 12; i++)
    {
        pos[i] = pos[anterior] + previo * (basePos[i] - basePos[anterior]);
        previo = U::Slerp(cadera, pecho, (i - 8) / 3.f);
        hueso[i] = previo;
        anterior = i;
    }
    for (int i = 12; i < 24; i++)
    {
        pos[i] = pos[11] + pecho * (basePos[i] - basePos[11]) + V3::up() * (.004f * respira);
        hueso[i] = pecho;
    }
    float tilt = U::Clamp(U::DeltaAngle(0, yo.Cabeceo()), -38, 42);
    Q cabeza = Q::Euler(tilt * .52f + suelo * 13, 0, 0);
    for (int i = 16; i < 20; i++) { pos[i] = pos[16] + cabeza * (basePos[i] - basePos[16]); hueso[i] = cabeza; }

    float apoyo = .5f - .105f * carrera;
    for (int lado = 0; lado < 2; lado++)
    {
        float signo = lado == 0 ? -1.f : 1.f;
        int k = lado == 0 ? 1 : 5;
        V3 offset = lado == 0 ? pieI : pieD;
        // Zancada algo más corta de pie para que la rodilla nunca quede bloqueada.
        offset.z *= U::Lerp(.84f, 1, bajo);
        offset.y *= 1 + .8f * bajo;
        float impulso = (.5f + .5f * signo * giro) * suelo;
        V3 tobillo = basePos[k + 2] + offset + V3(-signo * .028f, 0, -.076f - signo * .028f * quieto);
        // De pie y quieto el peso va en la derecha y la izquierda descansa, algo flexionada.
        if (lado == 0) tobillo += V3(-.018f, 0, .045f) * (quieto * enPie);
        float punta = 0;
        bool apoyado = false;
        V3 rueda = Rodar(k, U::Repeat(fase + .5f * lado, 1), apoyo, bajo, punta, apoyado);
        punta *= anda;
        tobillo += rueda * anda;
        // Agachado y quieto: pie izquierdo plantado delante, rodilla derecha abajo.
        float rodillaAbajo = lado == 1 ? bajo * quieto * (1 - suelo) : 0;
        V3 plantado = lado == 0 ? V3(-.19f, .151f, .07f) : V3(.17f, .205f, -.50f);
        tobillo = U::Lerp(tobillo, plantado, bajo * quieto);
        V3 tumbado(signo * (.19f + .15f * impulso), .13f, -1.29f + .24f * impulso);
        float abre = U::Lerp(.12f, U::Lerp(.42f, .6f, paso), bajo);
        V3 polo = U::Lerp(V3(signo * abre, 0, 1), V3(signo * .12f, -.75f, 1), rodillaAbajo);
        Doblar(k, U::Lerp(tobillo, tumbado, suelo), U::Lerp(polo, V3(signo, -.24f, 0), suelo));
        Q pie = Q::Euler(U::Lerp(55 * rodillaAbajo + punta, 44, suelo), signo * U::Lerp(8 + 6 * bajo, 38, suelo), 0);
        hueso[k + 2] = pie;
        // Al despegar el talón los dedos se doblan y siguen en el suelo.
        hueso[k + 3] = apoyado && punta > 0 ? pie * Q::Euler(-punta, 0, 0) : pie;
        pos[k + 3] = pos[k + 2] + pie * (basePos[k + 3] - basePos[k + 2]);
    }
    // Agachado, los hombros quedan fuera del encuadre al mirar abajo.
    V3 mas = Completo ? V3() : V3(0, -.03f, -.065f) * (bajo * (1 - suelo));
    for (int lado = 0; lado < 2; lado++) { pos[lado == 0 ? 12 : 20] += mas * .5f; pos[lado == 0 ? 13 : 21] += mas; }
    if (marcha > 0)
    {
        PrepararMarcha(fase, carrera, bajo, rumbo, giroCadera);
        // En la acción se desplaza el brazo entero, para que la mano siga al alcance del hombro.
        for (int h = 12; h < 24; h += 8) { mPos[h] += mas * .5f; for (int i = h + 1; i < h + 4; i++) mPos[i] += mas; }
        V3 cuelloAntes = pos[16];
        for (int i = 0; i < 24; i++)
        {
            if (i >= 16 && i < 20) continue;            // cabeza y cuello siguen a la cámara
            pos[i] = U::Lerp(pos[i], mPos[i], marcha);
            hueso[i] = U::Slerp(hueso[i], mGiro[i], marcha);
        }
        V3 avanceCuello = U::Lerp(cuelloAntes, mPos[16], marcha) - cuelloAntes;
        for (int i = 16; i < 20; i++) pos[i] += avanceCuello;
    }
    Escalonar(carrera);
    pSuelo = suelo;
    cuello = pos[16] + modelo;
    // Al mirar atrás tumbado se ve la mochila: se conserva entera.
    pGira = FMath::Abs(U::DeltaAngle(0, yo.Guinada())) > 60 ? 1.f : 0.f;
}

void FHombre::PosarBrazos(const U::T& manoD, const U::T& apoyoI, float libre, float carrera)
{
    // El brazo que sujeta la linterna adelanta el hombro para no quedar estirado.
    float hundido = Completo ? 0 : bajoActual * (1 - sueloActual);
    // Corriendo se adelanta menos: el torso gira y el hombro entraba en el encuadre.
    V3 avance = (V3::forward() * (Retro * (1 - .4f * PesoMarcha * carrera) + atras + .065f * hundido) + V3::up() * (.03f * hundido)) * (1 - libre);
    pos[21] += avance;
    for (int lado = 0; lado < 2; lado++)
    {
        float signo = lado == 0 ? -1.f : 1.f;
        int brazo = lado == 0 ? 13 : 21;
        V3 munecaD = U::Lerp(V3(.045f, -.024f, -.064f), V3(.042f, -.004f, -.084f), libre);
        V3 fin = (lado == 0 ? apoyoI.Punto(V3(0, .028f, -.056f)) : manoD.Punto(munecaD)) - modelo;
        V3 sujetando(signo * .55f, -1, -.92f);
        V3 relajado = U::Lerp(V3(signo * .45f, 0, -1), V3(signo * .75f, -1.4f, -.1f), sueloActual);
        V3 polo = lado == 0 ? relajado : U::Lerp(sujetando, relajado, libre);
        // El brazo libre lleva el codo de la animación; la muñeca la marca el guante.
        float animacion = PesoMarcha * (lado == 0 ? 1 : libre);
        if (animacion > 0) polo = U::Slerp(polo.normalized(), (mPos[brazo + 1] - mPos[brazo]).normalized(), animacion);
        Doblar(brazo, fin, polo, animacion);
    }
    pAgarre = libre < .5f ? 1.f : 0.f;
}

// Mezcla la pose de saltar o trepar sobre la que ya está puesta.
void FHombre::PosarClip(const FTrepa* t, const U::T& manoD, bool sujeta)
{
    pTrepa = t && t->peso > .5f ? 1.f : 0.f;
    if (!t || t->peso <= 0) return;
    for (int i = 0; i < 24; i++)
    {
        pos[i] = U::Lerp(pos[i], t->pos[i] - modelo, t->peso);
        hueso[i] = U::Slerp(hueso[i], t->rot[i], t->peso);
    }
    if (sujeta)
    {
        V3 fin = manoD.Punto(V3(.045f, -.024f, -.064f)) - modelo;
        Doblar(21, fin, V3(.95f, .05f, -.65f));
    }
    cuello = pos[16] + modelo;
    if (t->peso > .5f) pAgarre = 0;
}

// Cuerpo en las escaleras: cadera sobre la rampa, tronco inclinado y pies en sus peldaños.
void FHombre::Escalonar(float carrera)
{
    Desfase = 0;
    AExplorador& yo = equipo->yo;
    const FEscaleras& e = yo.escaleras;
    if (e.Peso <= 0) return;
    float w = e.Peso;
    U::T raiz = yo.Cuerpo();
    // La altura de la cadera no la pone el ciclo de andar, sino la escalera, con un leve vaivén.
    float vaiven = .012f * FMath::Cos(4 * PI * (e.Fase - .28f));
    float dy = (e.Cadera - raiz.p.y + basePos[0].y - pos[0].y - e.Hundir + vaiven) * w;
    V3 objetivo[2];
    for (int lado = 0; lado < 2; lado++)
    {
        int k = lado == 0 ? 1 : 5;
        V3 p = raiz.Inverso(e.Pie[lado]) - modelo;
        p.y += basePos[k + 2].y;
        p.z -= .04f;            // se centra la suela, no el tobillo: la puntera no se mete en la contrahuella
        // El talón se levanta girando sobre la puntera, que no se mueve.
        V3 dedos = basePos[k + 3] - basePos[k + 2];
        p += dedos - Q::Euler(e.Punta[lado], 0, 0) * dedos;
        objetivo[lado] = U::Lerp(pos[k + 2], p, w);
    }
    Desfase = dy;
    Q inclinar = Q::Euler((e.Sube ? 9 : 1) * w * (1 + carrera * .5f), 0, 0);
    V3 eje = pos[0];
    for (int i = 0; i < 24; i++)
    {
        if (i >= 9)
        {
            pos[i] = eje + inclinar * (pos[i] - eje);
            if (i < 16 || i > 19) hueso[i] = inclinar * hueso[i];
        }
        pos[i] += V3::up() * dy;
    }
    for (int lado = 0; lado < 2; lado++)
    {
        int k = lado == 0 ? 1 : 5;
        float signo = lado == 0 ? -1.f : 1.f;
        Q pieAntes = hueso[k + 2], dedosAntes = hueso[k + 3];
        Doblar(k, objetivo[lado], V3(signo * .1f, 0, 1), PesoMarcha * (1 - w));
        Q plano = Q::Euler(0, signo * 7, 0);
        Q pie = U::Slerp(pieAntes, plano * Q::Euler(e.Punta[lado], 0, 0), w);
        hueso[k + 2] = pie;
        // Con la puntera en el suelo los dedos siguen planos; en el aire van con el pie.
        hueso[k + 3] = U::Slerp(dedosAntes, e.Apoyado[lado] ? plano : pie, w);
        pos[k + 3] = pos[k + 2] + pie * (basePos[k + 3] - basePos[k + 2]);
    }
}

// Deforma la malla con la pose del fotograma (y aplica lo que en Unity hacía el vértice del sombreador).
void FHombre::Dibujar(const U::T& cuerpo)
{
    UProceduralMeshComponent* c = malla.Get();
    if (!c || vBase.Num() == 0) return;
    c->SetWorldLocationAndRotation(U::A(cuerpo.p), U::A(cuerpo.q));
    const bool cerrar = !Completo && pTrepa < .5f;
    const V3 cuelloLocal = cuello - modelo;
    V3 rot0[24], rot1[24], rot2[24];
    for (int i = 0; i < 24; i++)
    {
        rot0[i] = hueso[i] * V3(1, 0, 0);
        rot1[i] = hueso[i] * V3(0, 1, 0);
        rot2[i] = hueso[i] * V3(0, 0, 1);
    }

    TArray<float> pose;
    pose.Reserve(24 * 7 + 8);
    for (int i = 0; i < 24; i++) pose.Append({ pos[i].x, pos[i].y, pos[i].z, hueso[i].x, hueso[i].y, hueso[i].z, hueso[i].w });
    pose.Append({ modelo.x, modelo.y, modelo.z, cuello.x, cuello.y, cuello.z, pSuelo, cerrar ? 1.f : 0.f });
    bool hace = !creada;
    if (!hace && firma.Num() == pose.Num())
        for (int i = 0; i < pose.Num() && !hace; i++) hace = FMath::Abs(pose[i] - firma[i]) > 2e-4f;
    // En primera persona, mirando al frente, el cuerpo queda fuera de la pantalla: no se toca hasta que entre.
    const AExplorador* yo = Cast<AExplorador>(c->GetOwner());
    if (hace && creada && !Completo && yo)
    {
        const FTransform ojo = yo->camara->GetComponentTransform();
        auto SeVe = [&](const V3& hueso_)
        {
            const FVector p = ojo.InverseTransformPosition(U::A(cuerpo.p + cuerpo.q * hueso_));   // cm, X al frente
            return p.X > 12 && FMath::Abs(p.Y) < p.X * 1.7 + 30 && FMath::Abs(p.Z) < p.X * .9 + 30;
        };
        hace = false;
        for (int i = 0; i < 24 && !hace; i++) hace = SeVe(pos[i] + modelo) || SeVe(puestos[i]);
    }
    if (hace)
    {
        firma = MoveTemp(pose);
        for (int i = 0; i < 24; i++) puestos[i] = pos[i] + modelo;
        const int n = vBase.Num();
        TArray<FVector2D> vacio;
        TArray<FColor> colores;
        TArray<FProcMeshTangent> tang;
        tang.SetNumUninitialized(n);
        ParallelFor(n, [&](int32 i)
        {
            V3 p, no, ta;
            const V3 v = vBase[i], nn = nBase[i], tt = tBase[i];
            for (int k = 0; k < 4; k++)
            {
                float w = peso4[i * 4 + k];
                if (w <= 0) continue;
                int b = hueso4[i * 4 + k];
                V3 d = v - basePos[b];
                p += (pos[b] + rot0[b] * d.x + rot1[b] * d.y + rot2[b] * d.z) * w;
                no += (rot0[b] * nn.x + rot1[b] * nn.y + rot2[b] * nn.z) * w;
                ta += (rot0[b] * tt.x + rot1[b] * tt.y + rot2[b] * tt.z) * w;
            }
            if (cerrar)
            {
                const float brazo = float(uv2[i].Y);
                if (brazo < .49f)
                {
                    float dorsal = U::SmoothStep(0, 1, U::InverseLerp(.94f, 1.19f, v.y)) * pSuelo;
                    p.y -= dorsal * (FMath::Max(0.f, -v.z - .018f) + .12f * U::Suave(1.05f, 1.39f, v.y));
                    // De pie o agachado, cuello y cabeza se cierran en un punto sobre el pecho.
                    float radio = FMath::Sqrt(v.x * v.x + (v.z - .04f) * (v.z - .04f));
                    float borde = U::Lerp(.085f, .17f, U::Clamp01((v.y - 1.50f) / .05f));
                    float cuelloP = 1 - U::Suave(0, .025f, radio - borde);
                    float cierre = U::Clamp01((v.y - 1.40f) / .05f) * cuelloP * (pSuelo < .5f ? 1.f : 0.f);
                    p.x = U::Lerp(p.x, cuelloLocal.x, cierre);
                    p.z = U::Lerp(p.z, cuelloLocal.z, cierre);
                    p.y -= FMath::Max(0.f, v.y - 1.27f) * .96f * (1 - pSuelo);
                }
            }
            p += modelo;
            vertices[i] = U::A(p);
            normales[i] = U::Dir(no.normalized());
            tang[i] = FProcMeshTangent(U::Dir(ta.normalized()), false);
        });
        if (!creada)
        {
                    TArray<FColor> nada;
            c->CreateMeshSection(0, vertices, CarasDeUnreal(indices), normales, uv0, uv1, uv2, vacio, nada, tang, false);
            creada = true;
        }
        else c->UpdateMeshSection(0, vertices, normales, uv0, uv1, uv2, vacio, colores, tang);
    }
    if (material.IsValid())
    {
        material->SetScalarParameterValue(TEXT("Completo"), Completo ? 1 : 0);
        material->SetScalarParameterValue(TEXT("Agarre"), pAgarre);
        material->SetScalarParameterValue(TEXT("Suelo"), pSuelo);
        material->SetScalarParameterValue(TEXT("Gira"), pGira);
        material->SetScalarParameterValue(TEXT("Trepa"), pTrepa);
    }
}
