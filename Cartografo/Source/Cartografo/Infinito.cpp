#include "Infinito.h"
#include "Juego.h"
#include "Explorador.h"
#include "Pantalla.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

using U::V3;
using U::Q;

namespace
{
    constexpr float Subida = 1.6f;                    // lo que sube cada cuarto de vuelta de la escalera de caracol
    constexpr int TramosLado = 32, PlantasLado = 2;   // copias por encima y por debajo del jugador
    constexpr float FondoVacio = -45;                 // más abajo empieza la galería inferior del Pozo
    // El parpadeo: se oscurece, se acorta el camino con la pantalla en negro y vuelve en dos chispazos.
    constexpr float Negro0 = .05f, Negro1 = .12f, FinParpadeo = .34f;

    bool EnPozo(const V3& p) { return p.x > 36 && p.x < 104.2f && p.z > 189.8f && p.z < 258.2f; }
    bool EnVacio(const V3& p) { return p.y > -80 && ((FMath::Abs(p.x) <= 36 && FMath::Abs(p.z - 224) < 24.5f) || (FMath::Abs(p.x) < 2 && FMath::Abs(p.z - 224) < 30)); }
}

AInfinito::AInfinito()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostPhysics;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
}

void AInfinito::BeginPlay()
{
    Super::BeginPlay();
    if (UMaterialInterface* m = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/BG/Materiales/M_LimiteVista.M_LimiteVista")))
        limite = UMaterialInstanceDynamic::Create(m, this);
    else UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO falta M_LimiteVista: ejecutar Herramientas/arreglos.py"));
    viento = AJuego::De(this)->Fuente(this, TEXT("VientoCaida"), .01f, true);
    MontarCaracol();
    MontarVacio();
}

// ---------------------------------------------------------------- la escalera de caracol
void AInfinito::MontarCaracol()
{
    AJuego* juego = AJuego::De(this);
    TArray<TSharedPtr<FJsonObject>> datos = juego->Componentes(TEXT("EscaleraInfinita"));
    if (datos.Num() == 0) return;
    AActor* tramo = juego->Por(J::Ref(J::O(datos[0], TEXT("campos")), TEXT("tramo")));
    if (!tramo) { UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin tramo de la escalera sin fin")); return; }
    caracol.hay = true;
    caracol.eje = J::V(datos[0], TEXT("p"));
    caracol.mitad = 3.41f;
    caracol.periodo = Subida * 4;
    caracol.lejos = caracol.periodo * 2;

    TArray<AActor*> piezas;
    piezas.Add(tramo);
    for (int i = 0; i < piezas.Num(); i++)
    {
        TArray<AActor*> hijos;
        piezas[i]->GetAttachedActors(hijos);
        piezas.Append(hijos);
    }
    const FTransform base = tramo->GetActorTransform();
    for (int n = 0; n < TramosLado * 2 + 1; n++)
    {
        AActor* copia = GetWorld()->SpawnActor<AActor>();
        USceneComponent* raiz = NewObject<USceneComponent>(copia);
        raiz->SetMobility(EComponentMobility::Movable);
        copia->SetRootComponent(raiz);
        raiz->RegisterComponent();
        for (AActor* a : piezas)
        {
            AStaticMeshActor* origen = Cast<AStaticMeshActor>(a);
            UStaticMeshComponent* s = origen ? origen->GetStaticMeshComponent() : nullptr;
            if (!s || !s->GetStaticMesh()) continue;
            UStaticMeshComponent* c = NewObject<UStaticMeshComponent>(copia);
            c->SetMobility(EComponentMobility::Movable);
            c->SetStaticMesh(s->GetStaticMesh());
            for (int m = 0; m < s->GetNumMaterials(); m++) c->SetMaterial(m, s->GetMaterial(m));
            c->SetCollisionObjectType(s->GetCollisionObjectType());
            c->SetCollisionResponseToChannels(s->GetCollisionResponseToChannels());
            c->SetCollisionEnabled(s->GetCollisionEnabled());
            c->SetVisibility(s->IsVisible());
            c->SetHiddenInGame(s->bHiddenInGame || origen->IsHidden());
            c->SetCastShadow(s->CastShadow);
            c->ComponentTags = s->ComponentTags;
            c->SetupAttachment(raiz);
            c->SetRelativeTransform(origen->GetActorTransform().GetRelativeTransform(base));
            c->RegisterComponent();
        }
        FCopia f;
        f.actor = copia;
        tramos.Add(f);
    }
    Recolocar(tramos, centroTramos, 0, true);
    UE_LOG(LogTemp, Display, TEXT("CARTOGRAFO escalera sin fin: %d piezas, %d copias"), piezas.Num(), tramos.Num());
}

// ---------------------------------------------------------------- la Entrada al vacío
void AInfinito::MontarVacio()
{
    FString texto;
    TSharedPtr<FJsonObject> d;
    if (!FFileHelper::LoadFileToString(texto, *(FPaths::ProjectContentDir() / TEXT("Datos/vacio.json"))) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(texto), d) || !d)
    {
        UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin Datos/vacio.json"));
        return;
    }
    vacio.hay = true;
    vacio.eje = V3(J::N(d, TEXT("x")), 0, J::N(d, TEXT("z")));
    vacio.mitad = 24;
    vacio.periodo = J::N(d, TEXT("periodo"));
    vacio.lejos = 24;
    UStaticMesh* cubo = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
    TArray<UMaterialInterface*> mats;
    for (const TSharedPtr<FJsonValue>& v : d->GetArrayField(TEXT("materiales")))
    {
        UMaterialInterface* m = LoadObject<UMaterialInterface>(nullptr, *v->AsString());
        if (!m) UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin material %s"), *v->AsString());
        mats.Add(m);
    }
    auto Actor = [this]()
    {
        AActor* a = GetWorld()->SpawnActor<AActor>();
        USceneComponent* raiz = NewObject<USceneComponent>(a);
        raiz->SetMobility(EComponentMobility::Movable);
        a->SetRootComponent(raiz);
        raiz->RegisterComponent();
        return a;
    };
    auto Instancias = [](AActor* a, UStaticMesh* malla, UMaterialInterface* m, bool solida, int datos)
    {
        UInstancedStaticMeshComponent* c = NewObject<UInstancedStaticMeshComponent>(a);
        c->SetMobility(EComponentMobility::Movable);
        c->SetStaticMesh(malla);
        if (m) c->SetMaterial(0, m);
        c->NumCustomDataFloats = datos;
        if (solida)
        {
            c->SetCollisionProfileName(TEXT("BlockAll"));
            c->SetCollisionObjectType(ECC_WorldStatic);
            c->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        }
        else { c->SetCollisionEnabled(ECollisionEnabled::NoCollision); c->SetCastShadow(false); }
        c->SetupAttachment(a->GetRootComponent());
        c->RegisterComponent();
        return c;
    };
    // [material, x, z, cara superior, ancho en x, fondo en z, alto], en metros.
    auto Cajas = [&](AActor* a, const TCHAR* cual)
    {
        TArray<TArray<FTransform>> t;
        t.SetNum(mats.Num());
        for (const TSharedPtr<FJsonValue>& v : d->GetArrayField(cual))
        {
            const TArray<TSharedPtr<FJsonValue>>& b = v->AsArray();
            auto N = [&b](int i) { return b[i]->AsNumber(); };
            t[int(N(0))].Add(FTransform(FQuat::Identity, FVector(N(2), N(1), N(3) - N(6) / 2) * 100, FVector(N(5), N(4), N(6))));
        }
        for (int i = 0; i < mats.Num(); i++)
            if (t[i].Num()) Instancias(a, cubo, mats[i], true, 0)->AddInstances(t[i], false, false);
    };
    Cajas(Actor(), TEXT("cero"));

    auto Malla = [](const TCHAR* n) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/BG/Luminaria/luminaria/StaticMeshes/%s.%s"), n, n)); };
    auto Mat = [](const TCHAR* n) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/BG/Materiales/%s.%s"), n, n)); };
    UStaticMesh* mTubo = Malla(TEXT("SM_LumTubo"));
    const bool largoEnX = !mTubo || mTubo->GetBounds().BoxExtent.X > mTubo->GetBounds().BoxExtent.Y;
    for (int n = 0; n < PlantasLado * 2 + 1; n++)
    {
        FCopia f;
        AActor* a = Actor();
        AActor* ciegas = Actor();
        Cajas(a, TEXT("periodicas"));
        Cajas(ciegas, TEXT("ciegas"));
        TArray<FTransform> tCaja, tTubo;
        const FQuat giro(0, 0, -.7071068, .7071067);
        const FVector escala(1, 1, .55);
        for (const TSharedPtr<FJsonValue>& v : d->GetArrayField(TEXT("lamparas")))
        {
            const TArray<TSharedPtr<FJsonValue>>& l = v->AsArray();   // x, z, techo, lúmenes, alcance
            const FVector p = FVector(l[1]->AsNumber(), l[0]->AsNumber(), l[2]->AsNumber()) * 100;
            tCaja.Add(FTransform(giro, p, escala));
            for (int i = 0; i < 4; i++)
            {
                const double lado = -45. + 30. * i;
                tTubo.Add(FTransform(giro, p + giro.RotateVector(largoEnX ? FVector(0, lado, 0) : FVector(lado, 0, 0)), escala));
            }
            URectLightComponent* r = NewObject<URectLightComponent>(a);
            r->SetMobility(EComponentMobility::Movable);
            r->IntensityUnits = ELightUnits::Lumens;
            r->Intensity = l[3]->AsNumber();
            r->AttenuationRadius = l[4]->AsNumber() * 100;
            r->SourceWidth = r->SourceHeight = 112;
            r->BarnDoorAngle = 88;
            r->LightColor = FLinearColor(1.f, .87f, .60f).ToFColor(true);
            r->SetupAttachment(a->GetRootComponent());
            r->SetRelativeLocationAndRotation(p - FVector(0, 0, 9), FRotator(-90, 0, 0));
            r->RegisterComponent();
            f.luces.Add(r);
        }
        Instancias(a, Malla(TEXT("SM_LumCaja")), Mat(TEXT("MI_LumCaja")), false, 0)->AddInstances(tCaja, false, false);
        Instancias(a, Malla(TEXT("SM_LumReflector")), Mat(TEXT("MI_LumReflector")), false, 0)->AddInstances(tCaja, false, false);
        UInstancedStaticMeshComponent* tubos = Instancias(a, mTubo, Mat(TEXT("M_Tubo")), false, 2);
        tubos->AddInstances(tTubo, false, false);
        for (int i = 0; i < tTubo.Num(); i++) tubos->SetCustomDataValue(i, 0, 1, false);
        tubos->MarkRenderStateDirty();
        f.actor = a;
        f.ciegas = ciegas;
        plantas.Add(f);
    }
    Recolocar(plantas, centroPlantas, 0, false);
    UE_LOG(LogTemp, Display, TEXT("CARTOGRAFO entrada al vacío: %d cajas por vuelta, %d copias"), d->GetArrayField(TEXT("periodicas")).Num(), plantas.Num());
}

// Reparte las copias alrededor del jugador. Solo se mueve la que ha quedado en el extremo contrario.
void AInfinito::Recolocar(TArray<FCopia>& copias, int& actual, int centro, bool esCaracol)
{
    if (copias.Num() == 0 || actual == centro) return;
    actual = centro;
    const int lado = copias.Num() / 2;
    TSet<int> faltan;
    for (int k = centro - lado; k <= centro + lado; k++) faltan.Add(k);
    TArray<FCopia*> libres;
    for (FCopia& c : copias) if (!faltan.Remove(c.k)) libres.Add(&c);
    int i = 0;
    for (int k : faltan)
    {
        FCopia& c = *libres[i++];
        c.k = k;
        if (!c.actor.IsValid()) continue;
        // En la planta de la puerta ya están las piezas del mapa.
        const bool real = esCaracol && (k == 0 || k == -1);
        const V3 p = esCaracol ? caracol.eje + V3::up() * (k * Subida) : V3::up() * (k * vacio.periodo);
        const Q giro = esCaracol ? Q::Euler(0, -90.f * (((k % 4) + 4) % 4), 0) : Q();
        c.actor->SetActorHiddenInGame(real);
        c.actor->SetActorEnableCollision(!real);
        AJuego::Poner(c.actor.Get(), p, giro);
        if (c.ciegas.IsValid())
        {
            c.ciegas->SetActorHiddenInGame(k == 0);
            c.ciegas->SetActorEnableCollision(k != 0);
            AJuego::Poner(c.ciegas.Get(), p, giro);
        }
    }
}

// Alejarse no tiene truco. Al dar la vuelta desde muy lejos, el camino se acorta un número entero de
// vueltas durante un parpadeo de la luz, para no tener que desandarlo todo.
void AInfinito::Regresar(AExplorador& yo, FColumna& c, float suelo)
{
    const V3 p = yo.body.position;
    if (!c.Dentro(p)) { c.extremo = 0; return; }
    const float y = p.y - c.eje.y, lejos = FMath::Abs(y);
    if (y * c.extremo < 0 || lejos > FMath::Abs(c.extremo)) c.extremo = y;
    if (reloj >= 0 || cayendo || durmiendo || yo.Trepando() || !yo.body.isGrounded) return;
    if (y < suelo) desplaza = c.periodo;
    else if (lejos > c.lejos + c.periodo && FMath::Abs(c.extremo) - lejos > 1.2f)
        desplaza = -FMath::Sign(y) * c.periodo * FMath::FloorToFloat((lejos - c.lejos) / c.periodo);
    else return;
    reloj = 0;
    AJuego::De(this)->Sonar(TEXT("Cebador20"), .16f);
}

// ---------------------------------------------------------------- el límite de visión
void AInfinito::Vista(AExplorador& yo, float dt)
{
    const V3 p = yo.body.position;
    const bool pozo = EnPozo(p), dentro = pozo || EnVacio(p);
    if (dentro)
    {
        // Se ve algo menos de siete plantas; más allá, negro.
        inicio = U::MoveTowards(inicio, pozo ? 8.f : 9.f, dt * 4);
        fin = U::MoveTowards(fin, pozo ? 26.f : 29.f, dt * 4);
    }
    peso = U::MoveTowards(peso, dentro ? 1.f : 0.f, dt * 1.4f);
    if (!limite) return;
    limite->SetScalarParameterValue(TEXT("Inicio"), inicio * 100);
    limite->SetScalarParameterValue(TEXT("Fin"), fin * 100);
    yo.camara->PostProcessBlendWeight = 1;
    limite->SetScalarParameterValue(TEXT("Peso"), peso);
    yo.camara->AddOrUpdateBlendable(limite, peso > 0 ? 1.f : 0.f);
}

// ---------------------------------------------------------------- caer
void AInfinito::Caida(AExplorador& yo, float dt)
{
    const V3 p = yo.body.position;
    const bool zona = EnPozo(p) || EnVacio(p);
    const float baja = -yo.body.velocity.y;
    const bool aire = zona && !yo.suspendido && !yo.body.isGrounded && baja > 5;
    if (aire && !cayendo) { desde = p.y; viento->SetVolumeMultiplier(.01f); viento->Play(); }
    cayendo = aire;
    if (cayendo)
    {
        const float caido = desde - p.y;
        viento->SetVolumeMultiplier(FMath::Max(.01f, U::Clamp01((baja - 6) / 12) * .8f));
        viento->SetPitchMultiplier(.8f + FMath::Min(baja, 26.f) / 40);
        // En el vacío no hay fondo: tras caer un buen rato, todo se apaga y se despierta en la entrada.
        if (EnVacio(p) && !durmiendo && (caido > 54 || (caido > 12 && p.y < FondoVacio + 5))) durmiendo = true;
    }
    else if (viento->IsPlaying()) viento->Stop();
    if (caidas != yo.NumeroCaida)
    {
        caidas = yo.NumeroCaida;
        if (zona && yo.FuerzaCaida > 12.5f)
        {
            AJuego::De(this)->Sonar(TEXT("GolpeCaida"), U::Lerp(.45f, 1, (yo.FuerzaCaida - 12.5f) / 5));
            golpe = 1;
        }
    }
    golpe = U::MoveTowards(golpe, 0, dt / 1.1f);
    if (durmiendo)
    {
        sueno = U::MoveTowards(sueno, 1, dt / .6f);
        if (sueno < 1) return;
        durmiendo = false;
        Despertares++;
        yo.Trasladar(V3(vacio.eje.x, .05f, vacio.eje.z - 22), Q());
        if (viento->IsPlaying()) viento->Stop();
    }
    else sueno = U::MoveTowards(sueno, 0, dt / 1.6f);
}

float AInfinito::Limite(const V3& p, float actual) const
{
    return caracol.Dentro(p) || vacio.Dentro(p) ? -1e6f : actual;
}

void AInfinito::Tick(float dt)
{
    Super::Tick(dt);
    AExplorador* yo = Cast<AExplorador>(UGameplayStatics::GetPlayerPawn(this, 0));
    if (!yo) return;
    yo->infinito = this;
    if (reloj >= 0)
    {
        const float antes = reloj;
        reloj += FMath::Min(dt, .05f);
        if (antes < Negro0 && reloj >= Negro0)
        {
            yo->Desplazar(V3::up() * desplaza);
            caracol.extremo = yo->body.position.y - caracol.eje.y;
            vacio.extremo = yo->body.position.y;
            Vueltas++;
            if (APlayerController* pc = Cast<APlayerController>(yo->GetController()))
                if (pc->PlayerCameraManager) pc->PlayerCameraManager->SetGameCameraCutThisFrame();
        }
        if (reloj > FinParpadeo) reloj = -1;
    }
    else if (!yo->EnPausa())
    {
        Regresar(*yo, caracol, -1e6f);
        Regresar(*yo, vacio, FondoVacio);
    }
    Caida(*yo, dt);
    const V3 p = yo->body.position;
    Recolocar(tramos, centroTramos, caracol.Dentro(p) ? FMath::RoundToInt((p.y - caracol.eje.y) / Subida) : 0, true);
    // La galería inferior del Pozo pasa por debajo: desde allí la sala está en su sitio.
    Recolocar(plantas, centroPlantas, vacio.Dentro(p) && p.y > -80 ? FMath::RoundToInt((p.y - 3) / vacio.periodo) : 0, false);
    const bool cerca = FMath::Abs(p.x - vacio.eje.x) < 110 && FMath::Abs(p.z - vacio.eje.z) < 70 && p.y > -80;
    if (cerca != lucesPlantas)
    {
        lucesPlantas = cerca;
        for (FCopia& c : plantas) for (ULightComponent* l : c.luces) l->SetVisibility(cerca);
    }
    Vista(*yo, dt);
}

void AInfinito::Dibujar(APantalla& g)
{
    float n = FMath::Max(golpe > 0 ? U::SmoothStep(0, 1, golpe) * .92f : 0.f, sueno);
    if (reloj >= 0)
    {
        const float a = reloj < Negro0 ? reloj / Negro0 : reloj < Negro1 ? 1.f
                      : reloj < .17f ? .35f : reloj < .23f ? .8f : 1 - U::Clamp01((reloj - .23f) / (FinParpadeo - .23f));
        n = FMath::Max(n, a);
    }
    if (n > 0) g.Caja(0, 0, g.Ancho(), g.Alto(), FLinearColor(0, 0, 0, n));
}
