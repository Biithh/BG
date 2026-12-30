#include "SonidoNivel0.h"
#include "Juego.h"
#include "Explorador.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

using U::V3;

namespace
{
    constexpr float Fundido = 1.6f, Minimo = .0001f;
    // La música queda al nivel del zumbido grave del ambiente y tarda en entrar y salir.
    constexpr float VolumenMusica = .05f, FundidoMusica = 4;
    // El Nivel 0: el mapa principal y las escaleras sin destino. El Atrio, Las Fosas, El Puente,
    // Almacenes Lucero y la escalera infinita quedan fuera.
    bool EnNivel0(const U::V3& p)
    {
        const bool mapa = p.x > -58 && p.x < 161 && p.z > -93.4f && p.z < 106.6f;
        const bool sinDestino = p.x > -90 && p.x < 80 && p.z > 179;
        return mapa || sinDestino;
    }
    FString Nombre(const TSharedPtr<FJsonObject>& o) { return o ? o->GetStringField(TEXT("nombre")) : FString(); }
}

ASonidoNivel0::ASonidoNivel0()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
}

void ASonidoNivel0::BeginPlay()
{
    Super::BeginPlay();
    AJuego* juego = AJuego::De(this);
    TArray<TSharedPtr<FJsonObject>> datos = juego->Componentes(TEXT("Nivel0Sonido"));
    if (datos.Num() == 0) { SetActorTickEnabled(false); return; }
    TSharedPtr<FJsonObject> c = J::O(datos[0], TEXT("campos"));
    volumenPasos = J::N(c, TEXT("volumenPasos"), volumenPasos);
    volumenRespiracion = J::N(c, TEXT("volumenRespiracion"), volumenRespiracion);
    volumenSucesos = J::N(c, TEXT("volumenSucesos"), volumenSucesos);
    const TArray<TSharedPtr<FJsonValue>>& espera = c->GetArrayField(TEXT("esperaSucesos"));
    esperaMin = float(espera[0]->AsNumber());
    esperaMax = float(espera[1]->AsNumber());
    auto Preparar = [juego](FPisadas& g, const TCHAR* nombre, int cuantas)
    {
        for (int i = 0; i < cuantas; i++)
        {
            g.clips.Add(FString::Printf(TEXT("Pisada_%s%d"), nombre, i));
            juego->Clip(g.clips.Last());        // cargada ya: que el primer paso no dé un tirón
        }
    };
    Preparar(andar, TEXT("Andar"), 5);
    Preparar(correr, TEXT("Correr"), 5);
    Preparar(sigilo, TEXT("Sigilo"), 5);
    Preparar(roce, TEXT("Roce"), 4);
    Preparar(salto, TEXT("Salto"), 3);
    Preparar(caida, TEXT("Caida"), 3);
    for (const TSharedPtr<FJsonValue>& v : c->GetArrayField(TEXT("sucesosLejanos"))) lejanos.Add(Nombre(v->AsObject()));
    for (const TSharedPtr<FJsonValue>& v : c->GetArrayField(TEXT("sucesosCercanos"))) cercanos.Add(Nombre(v->AsObject()));

    const float ahora = GetWorld()->GetTimeSeconds();
    for (const TSharedPtr<FJsonValue>& v : c->GetArrayField(TEXT("ambiente")))
    {
        FCapa capa;
        capa.clip = Nombre(J::O(v->AsObject(), TEXT("clip")));
        capa.volumen = J::N(v->AsObject(), TEXT("volumen"), .1f);
        USoundWave* s = juego->Clip(capa.clip);
        if (!s) continue;
        capa.largo = s->Duration;
        for (int j = 0; j < 2; j++)
        {
            capa.fuentes[j] = juego->Fuente(this, capa.clip, Minimo, false);
            guardadas.Add(capa.fuentes[j]);
        }
        // Cada capa arranca en un punto distinto para que no coincidan los empalmes.
        const float desde = FMath::FRandRange(0.f, capa.largo * .6f);
        capa.fuentes[0]->Play(desde);
        capa.siguiente = ahora + capa.largo - desde - Fundido;
        capas.Add(capa);
    }
    musica = juego->Fuente(this, TEXT("Musica_Lobby"), Minimo, true);
    musica->Play();
    const FString resuello = Nombre(J::O(c, TEXT("respiracionAgotado")));
    aliento = juego->Fuente(this, resuello, Minimo, true);
    suceso = juego->Fuente(this, TEXT(""), 1, false);
    suceso->SetUsingAbsoluteLocation(true);
    suceso->bAllowSpatialization = true;
    suceso->bIsUISound = false;
    lejania = NewObject<USoundAttenuation>(this);
    FSoundAttenuationSettings& a = lejania->Attenuation;
    a.bAttenuate = a.bSpatialize = true;
    a.AttenuationShape = EAttenuationShape::Sphere;
    a.AttenuationShapeExtents = FVector(300);
    a.FalloffDistance = 4200;
    a.DistanceAlgorithm = EAttenuationDistanceModel::Inverse;
    suceso->AttenuationSettings = lejania;
    proximo = ahora + FMath::FRandRange(50.f, 110.f);
}

void ASonidoNivel0::Tick(float dt)
{
    Super::Tick(dt);
    AExplorador* yo = Cast<AExplorador>(UGameplayStatics::GetPlayerPawn(this, 0));
    AJuego* juego = AJuego::De(this);
    if (!yo) return;
    const float reloj = GetWorld()->GetTimeSeconds();
    const float nivel = U::Clamp(yo->NivelAmbiente(), 0, 4);
    // Ambiente: dos fuentes por capa que se relevan con un fundido cruzado.
    for (FCapa& c : capas)
    {
        if (reloj >= c.siguiente)
        {
            c.activo = 1 - c.activo;
            c.v[c.activo] = 0;
            c.fuentes[c.activo]->SetVolumeMultiplier(Minimo);
            c.fuentes[c.activo]->Play();
            c.siguiente = reloj + c.largo - Fundido;
        }
        const float objetivo = c.volumen * nivel, paso = dt / Fundido * FMath::Max(objetivo, .02f);
        const int a = c.activo, b = 1 - a;
        c.v[a] = U::MoveTowards(c.v[a], objetivo, paso);
        c.fuentes[a]->SetVolumeMultiplier(FMath::Max(Minimo, c.v[a]));
        if (c.fuentes[b]->IsPlaying())
        {
            c.v[b] = U::MoveTowards(c.v[b], 0, paso);
            if (c.v[b] <= 0) c.fuentes[b]->Stop();
            else c.fuentes[b]->SetVolumeMultiplier(c.v[b]);
        }
    }

    // Música: solo en el Nivel 0; sigue el mismo control de volumen que el ambiente.
    const bool dentro = EnNivel0(yo->body.position);
    if (dentro != enNivel0)
    {
        enNivel0 = dentro;
        UE_LOG(LogTemp, Display, TEXT("CARTOGRAFO musica %s en %.1f %.1f, sonando %d, volumen %.3f"), dentro ? TEXT("entra") : TEXT("sale"),
               yo->body.position.x, yo->body.position.z, int(musica->IsPlaying()), musicaVolumen);
    }
    musicaVolumen = U::MoveTowards(musicaVolumen, dentro ? VolumenMusica : 0, dt * VolumenMusica / FundidoMusica);
    musica->SetVolumeMultiplier(FMath::Max(Minimo, musicaVolumen * nivel));

    // Pasos: uno por zancada recorrida en el suelo. Los volúmenes dejan andar unos 20 dB por encima
    // del ambiente; correr y aterrizar suenan más, agachado y tumbado bastante menos.
    V3 d = yo->body.position - ultima;
    d.y = 0;
    ultima = yo->body.position;
    if (yo->body.isGrounded && !yo->EnPausa() && d.magnitude() < 1 && !yo->Volando())
    {
        if (pasoAnterior != yo->NumeroPaso)
        {
            pasoAnterior = yo->NumeroPaso;
            const int postura = yo->PosturaActual();
            const float azar = FMath::FRandRange(.95f, 1.05f);
            if (postura == 2) Pisar(roce, .25f, azar);
            else if (postura == 1) Pisar(sigilo, .36f, azar);
            else if (yo->Corriendo()) Pisar(correr, 1.23f, azar);
            else Pisar(andar, .83f, azar);
        }
    }
    else pasoAnterior = yo->NumeroPaso;
    // Saltar y trepar: el impulso al despegar y el peso al caer, más fuerte cuanto más alto.
    if (saltoAnterior != yo->NumeroSalto)
    {
        saltoAnterior = yo->NumeroSalto;
        Pisar(salto, .52f, FMath::FRandRange(.96f, 1.04f));
    }
    if (caidaAnterior != yo->NumeroCaida)
    {
        caidaAnterior = yo->NumeroCaida;
        Pisar(caida, 1.6f * U::Clamp(.9f + (yo->FuerzaCaida - 2.5f) * .1f, .85f, 1.25f), FMath::FRandRange(.96f, 1.04f));
    }

    // Respiración: entra al agotarse y se apaga al recuperar aire.
    if (yo->Cansado()) alientoObjetivo = volumenRespiracion;
    else if (yo->Estamina() > .6f) alientoObjetivo = 0;
    if (alientoObjetivo > 0 && !aliento->IsPlaying()) aliento->Play();
    alientoVolumen = U::MoveTowards(alientoVolumen, alientoObjetivo, dt * (alientoObjetivo > 0 ? .9f : .12f));
    aliento->SetVolumeMultiplier(FMath::Max(Minimo, alientoVolumen));
    if (alientoObjetivo <= 0 && alientoVolumen <= 0 && aliento->IsPlaying()) aliento->Stop();

    // Sucesos: el reloj se detiene en pausa y nunca se solapan.
    if (yo->EnPausa()) proximo += dt;
    else if (suceso->IsPlaying())
    {
        suceso->AddWorldOffset(U::A(deriva * dt));
        proximo = FMath::Max(proximo, reloj + esperaMin);
    }
    else if (reloj >= proximo) Suceso(*yo);
}

void ASonidoNivel0::Pisar(FPisadas& g, float volumen, float tono)
{
    int k = FMath::RandRange(0, g.clips.Num() - 1);
    while (k == g.ultima || k == g.anterior) k = (k + 1) % g.clips.Num();
    g.anterior = g.ultima;
    g.ultima = k;
    const float v = volumenPasos * volumen * FMath::FRandRange(.9f, 1.f);
    UE_LOG(LogTemp, Verbose, TEXT("CARTOGRAFO pisada %s volumen %.3f"), *g.clips[k], v);
    AJuego::De(this)->Sonar(g.clips[k], v, tono);
}

void ASonidoNivel0::Suceso(AExplorador& yo)
{
    proximo = GetWorld()->GetTimeSeconds() + FMath::FRandRange(esperaMin, esperaMax);
    const int total = lejanos.Num() + cercanos.Num();
    if (total == 0) return;
    int k = FMath::RandRange(0, total - 1);
    if (total > 1 && k == ultimoSuceso) k = (k + 1) % total;
    ultimoSuceso = k;
    const bool lejos = k < lejanos.Num();
    const FString clip = lejos ? lejanos[k] : cercanos[k - lejanos.Num()];
    USoundWave* s = AJuego::De(this)->Clip(clip);
    if (!s) return;
    s->bLooping = false;
    const float ang = FMath::FRandRange(0.f, 2 * PI);
    const V3 dir(FMath::Cos(ang), 0, FMath::Sin(ang));
    const float dist = lejos ? FMath::FRandRange(14.f, 26.f) : FMath::FRandRange(3.5f, 8.f);
    OrigenSuceso = yo.body.position + dir * dist + V3::up() * (lejos ? 1.2f : 2.6f);
    suceso->SetWorldLocation(U::A(OrigenSuceso));
    // Los pasos lejanos cruzan de lado, sin acercarse.
    deriva = lejos && clip.Contains(TEXT("footsteps")) ? U::Cross(V3::up(), dir) * (FMath::FRandRange(.9f, 1.4f) * (FMath::RandBool() ? -1 : 1)) : V3();
    suceso->SetSound(s);
    suceso->SetPitchMultiplier(FMath::FRandRange(.94f, 1.03f));
    suceso->SetVolumeMultiplier(volumenSucesos * (lejos ? 1 : .25f) * U::Clamp(yo.NivelAmbiente(), .3f, 2));
    suceso->Play();
    Sucesos++;
}
