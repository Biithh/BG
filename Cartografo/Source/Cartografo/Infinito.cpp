#include "Infinito.h"
#include "Juego.h"
#include "Explorador.h"
#include "Pantalla.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Rendering/MotionVectorSimulation.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

using U::V3;
using U::Q;

namespace
{
    constexpr float Subida = 1.6f;                    // lo que sube cada cuarto de vuelta de la escalera de caracol
    constexpr int TramosLado = 18, PlantasLado = 2;   // copias por encima y por debajo de la planta de verdad
    constexpr int32 IdDescansillo = 75152;            // el del mapa, con la puerta al Nivel 0
    constexpr float Holgura = .5f;                    // para no ir y venir en la frontera entre dos vueltas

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
    caracol.centro = 0;

    auto Con = [](AActor* a)
    {
        TArray<AActor*> r;
        r.Add(a);
        for (int i = 0; i < r.Num(); i++)
        {
            TArray<AActor*> hijos;
            r[i]->GetAttachedActors(hijos);
            r.Append(hijos);
        }
        return r;
    };
    // El descansillo de la puerta es la misma pieza, girada un cuarto y con el hueco abierto.
    AActor* puerta = juego->Por(IdDescansillo);
    if (!puerta) UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin descansillo de la escalera sin fin"));
    const TArray<AActor*> lisas = Con(tramo), conPuerta = puerta ? Con(puerta) : lisas;
    const FTransform base(U::A(Q()), U::A(caracol.eje));
    UStaticMesh* cubo = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
    UMaterialInterface* papel = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/BG/Materiales/M_PapelNivel0.M_PapelNivel0"));
    UMaterialInterface* suelo = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Nivel0/Materiales/MI_Moqueta.MI_Moqueta"));
    for (int k = -TramosLado; k <= TramosLado; k++)
    {
        if (k == 0 || k == -1) continue;              // ahí están las piezas del mapa
        const bool abre = puerta && ((k % 4) + 4) % 4 == 3;
        AActor* copia = GetWorld()->SpawnActor<AActor>();
        USceneComponent* raiz = NewObject<USceneComponent>(copia);
        raiz->SetMobility(EComponentMobility::Movable);
        copia->SetRootComponent(raiz);
        raiz->RegisterComponent();
        auto Copiar = [&](UStaticMesh* malla, UStaticMeshComponent* s, const FTransform& t)
        {
            UStaticMeshComponent* c = NewObject<UStaticMeshComponent>(copia);
            c->SetMobility(EComponentMobility::Movable);
            c->SetStaticMesh(malla);
            if (s)
            {
                for (int m = 0; m < s->GetNumMaterials(); m++) c->SetMaterial(m, s->GetMaterial(m));
                c->SetCollisionObjectType(s->GetCollisionObjectType());
                c->SetCollisionResponseToChannels(s->GetCollisionResponseToChannels());
                c->SetCollisionEnabled(s->GetCollisionEnabled());
                c->SetVisibility(s->IsVisible());
                c->SetHiddenInGame(s->bHiddenInGame || s->GetOwner()->IsHidden());
                c->SetCastShadow(s->CastShadow);
                c->ComponentTags = s->ComponentTags;
            }
            c->SetupAttachment(raiz);
            c->SetRelativeTransform(t);
            c->RegisterComponent();
            return c;
        };
        for (AActor* a : abre ? conPuerta : lisas)
        {
            AStaticMeshActor* origen = Cast<AStaticMeshActor>(a);
            UStaticMeshComponent* s = origen ? origen->GetStaticMeshComponent() : nullptr;
            if (s && s->GetStaticMesh()) Copiar(s->GetStaticMesh(), s, origen->GetActorTransform().GetRelativeTransform(base));
        }
        if (abre)
        {
            // Tras la puerta de los otros pisos se ve el arranque del mismo pasillo. No se llega a pisar:
            // antes de alcanzarla ya se está en la vuelta de verdad.
            auto Caja = [&](V3 c, V3 t, UMaterialInterface* m)
            {
                c = c - caracol.eje;
                Copiar(cubo, nullptr, FTransform(FQuat::Identity, U::A(c), FVector(t.z, t.x, t.y)))->SetMaterial(0, m);
            };
            Caja(V3(154.8f, 1.5f, 43.2f), V3(.2f, 3, 5), papel);
            Caja(V3(158.2f, 1.5f, 40.8f), V3(6.6f, 3, .2f), papel);
            Caja(V3(158.2f, 1.5f, 45.6f), V3(6.6f, 3, .2f), papel);
            Caja(V3(158.2f, -.1f, 43.2f), V3(6.6f, .2f, 5), suelo);
            Caja(V3(158.2f, 3.1f, 43.2f), V3(6.6f, .2f, 5), papel);
            if (FMath::Abs(k + 1) <= 8)
            {
                UPointLightComponent* l = NewObject<UPointLightComponent>(copia);
                l->SetMobility(EComponentMobility::Movable);
                l->IntensityUnits = ELightUnits::Lumens;
                l->Intensity = 3200;
                l->AttenuationRadius = 500;
                l->SetCastShadows(true);
                l->LightColor = FLinearColor(1.f, .93f, .74f).ToFColor(true);
                l->SetupAttachment(raiz);
                l->SetRelativeLocation(U::A(V3(158.2f, 2.7f, 43.2f) - caracol.eje));
                l->RegisterComponent();
            }
        }
        // La pieza con puerta ya viene en su sitio, un tramo por debajo; las lisas giran con su cuarto.
        if (abre) AJuego::Poner(copia, caracol.eje + V3::up() * ((k + 1) * Subida), Q());
        else AJuego::Poner(copia, caracol.eje + V3::up() * (k * Subida), Q::Euler(0, -90.f * (((k % 4) + 4) % 4), 0));
        tramos.Add(copia);
    }
    UE_LOG(LogTemp, Display, TEXT("CARTOGRAFO escalera sin fin: %d piezas, %d copias"), lisas.Num(), tramos.Num());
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
    vacio.centro = J::N(d, TEXT("base")) + vacio.periodo / 2;
    vacio.fondo = -80;                                // la galería inferior del Pozo pasa por debajo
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
    for (int k = -PlantasLado; k <= PlantasLado; k++)
    {
        AActor* a = Actor();
        Cajas(a, TEXT("periodicas"));
        if (k != 0) Cajas(a, TEXT("ciegas"));
        TArray<FTransform> tCaja, tTubo;
        const FQuat giro(0, 0, -.7071068, .7071067);
        const FVector escala(1, 1, .55);
        auto Lampara = [&](const TSharedPtr<FJsonValue>& v)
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
            r->LightColor = FLinearColor(1.f, .93f, .74f).ToFColor(true);
            r->SetupAttachment(a->GetRootComponent());
            r->SetRelativeLocationAndRotation(p - FVector(0, 0, 9), FRotator(-90, 0, 0));
            r->RegisterComponent();
            luces.Add(r);
        };
        for (const TSharedPtr<FJsonValue>& v : d->GetArrayField(TEXT("lamparas"))) Lampara(v);
        // Los pasillos de las otras plantas también tienen su luz; los de verdad la traen del mapa.
        if (k != 0) for (const TSharedPtr<FJsonValue>& v : d->GetArrayField(TEXT("lamparas_ciegas"))) Lampara(v);
        Instancias(a, Malla(TEXT("SM_LumCaja")), Mat(TEXT("MI_LumCaja")), false, 0)->AddInstances(tCaja, false, false);
        Instancias(a, Malla(TEXT("SM_LumReflector")), Mat(TEXT("MI_LumReflector")), false, 0)->AddInstances(tCaja, false, false);
        UInstancedStaticMeshComponent* tubos = Instancias(a, mTubo, Mat(TEXT("M_Tubo")), false, 2);
        tubos->AddInstances(tTubo, false, false);
        for (int i = 0; i < tTubo.Num(); i++) tubos->SetCustomDataValue(i, 0, 1, false);
        tubos->MarkRenderStateDirty();
        AJuego::Poner(a, V3::up() * (k * vacio.periodo), Q());
        plantas.Add(a);
    }
    UE_LOG(LogTemp, Display, TEXT("CARTOGRAFO entrada al vacío: %d cajas por vuelta, %d copias"), d->GetArrayField(TEXT("periodicas")).Num(), plantas.Num());
}

// Todas las vueltas son iguales, así que basta con no salir nunca de la de verdad: al cruzar su frontera, el
// jugador pasa al mismo punto de la vuelta contigua. Se hace antes de mover nada en el fotograma y se le dice
// al motor que la cámara anterior también estaba allí; la imagen sigue siendo la misma, sin corte ni parpadeo.
void AInfinito::Ajustar(AExplorador& yo)
{
    if (durmiendo || yo.Trepando() || yo.Volando()) return;
    for (const FColumna* c : { &caracol, &vacio })
    {
        const V3 p = yo.body.position;
        if (!c->Dentro(p)) continue;
        const float y = p.y - c->eje.y - c->centro, borde = c->periodo / 2 + Holgura;
        if (FMath::Abs(y) <= borde) continue;
        Saltar(yo, -c->periodo * FMath::RoundToFloat(y / c->periodo));
        return;
    }
}

void AInfinito::Saltar(AExplorador& yo, float altura)
{
    const V3 d = V3::up() * altura;
    const FVector salto = U::A(d);
    TInlineComponentArray<USceneComponent*> partes;
    yo.GetComponents(partes);
    for (USceneComponent* s : partes)
    {
        FTransform antes = s->GetComponentTransform();
        antes.AddToTranslation(salto);
        FMotionVectorSimulation::Get().SetPreviousTransform(s, antes);
    }
    yo.Desplazar(d);
    desde += altura;
    Vueltas++;
}

// ---------------------------------------------------------------- el límite de visión
void AInfinito::Vista(AExplorador& yo, float dt)
{
    const V3 p = yo.body.position;
    const bool pozo = EnPozo(p), dentro = pozo || EnVacio(p);
    if (dentro)
    {
        // Se apaga poco a poco. En el Pozo se alcanza a ver algo más de la mitad: desde arriba, el techo y no
        // el fondo; desde abajo, el fondo y no el techo.
        inicio = U::MoveTowards(inicio, pozo ? 6.f : 8.f, dt * 8);
        fin = U::MoveTowards(fin, pozo ? 88.f : 35.f, dt * 40);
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
    const bool aire = zona && !yo.suspendido && !yo.Volando() && !yo.body.isGrounded && baja > 5;
    if (aire && !cayendo) { desde = p.y; viento->SetVolumeMultiplier(.01f); viento->Play(); }
    cayendo = aire;
    if (cayendo)
    {
        const float caido = desde - p.y;
        viento->SetVolumeMultiplier(FMath::Max(.01f, U::Clamp01((baja - 6) / 12) * .8f));
        viento->SetPitchMultiplier(.8f + FMath::Min(baja, 26.f) / 40);
        // En el vacío no hay fondo: tras caer un buen rato, todo se apaga y se despierta en la entrada.
        if (EnVacio(p) && !durmiendo && caido > 54) durmiendo = true;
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
    Caida(*yo, dt);
    const V3 p = yo->body.position;
    const bool cerca = FMath::Abs(p.x - vacio.eje.x) < 110 && FMath::Abs(p.z - vacio.eje.z) < 70 && p.y > -80;
    if (cerca != lucesPlantas)
    {
        lucesPlantas = cerca;
        for (ULightComponent* l : luces) l->SetVisibility(cerca);
    }
    Vista(*yo, dt);
}

void AInfinito::Dibujar(APantalla& g)
{
    const float n = FMath::Max(golpe > 0 ? U::SmoothStep(0, 1, golpe) * .92f : 0.f, sueno);
    if (n > 0) g.Caja(0, 0, g.Ancho(), g.Alto(), FLinearColor(0, 0, 0, n));
}
