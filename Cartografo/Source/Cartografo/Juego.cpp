#include "Juego.h"
#include "Puerta.h"
#include "Explorador.h"
#include "Pantalla.h"
#include "Lamparas.h"
#include "Aparte.h"
#include "Infinito.h"
#include "Cientificos.h"
#include "SonidoNivel0.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/World.h"
#include "Camera/PlayerCameraManager.h"
#include "EngineUtils.h"
#include "Components/AudioComponent.h"
#include "Components/SceneComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

AJuego::AJuego()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
}

AJuego::~AJuego() = default;
AJuego::AJuego(FVTableHelper& Helper) : Super(Helper) {}

AJuego* AJuego::De(const UObject* contexto)
{
    UWorld* mundo = contexto->GetWorld();
    for (TActorIterator<AJuego> it(mundo); it; ++it) { it->Preparar(); return *it; }
    AJuego* j = mundo->SpawnActor<AJuego>();
    j->Preparar();
    return j;
}

void AJuego::Preparar()
{
    if (listo) return;
    listo = true;
    FString texto;
    if (!FFileHelper::LoadFileToString(texto, *(FPaths::ProjectContentDir() / TEXT("Datos/juego.json"))) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(texto), datos))
    {
        UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin Datos/juego.json"));
        datos = MakeShared<FJsonObject>();
    }
    for (TActorIterator<AActor> it(GetWorld()); it; ++it)
        for (const FName& t : it->Tags)
        {
            FString s = t.ToString();
            if (s.Len() > 1 && s[0] == 'u' && FCString::IsNumeric(*s.Mid(1))) porId.Add(FCString::Atoi(*s.Mid(1)), *it);
        }
    FParse::Value(FCommandLine::Get(), TEXT("prueba="), QuePrueba);
    prueba = !QuePrueba.IsEmpty();
    for (const TSharedPtr<FJsonObject>& c : Componentes(TEXT("Puerta15")))
    {
        TSharedPtr<FJsonObject> herrajes;
        for (const TSharedPtr<FJsonObject>& h : Componentes(TEXT("HerrajesNivel0")))
            if (int32(J::N(h, TEXT("id"))) == int32(J::N(c, TEXT("id")))) herrajes = h;
        TUniquePtr<FPuerta> p = MakeUnique<FPuerta>();
        if (p->Preparar(this, c, herrajes)) puertas.Add(MoveTemp(p));
    }
    // La niebla del mapa: apenas un tinte oscuro a partir de 45 m.
    if ((niebla = GetWorld()->SpawnActor<AExponentialHeightFog>()))
    {
        UExponentialHeightFogComponent* f = niebla->GetComponent();
        f->SetFogDensity(.09f);
        f->SetFogHeightFalloff(.001f);
        f->SetStartDistance(4500);
        f->SetFogInscatteringColor(FLinearColor(.010f, .008f, .004f));
    }
    GetWorld()->SpawnActor<ALamparas>();
    GetWorld()->SpawnActor<ASonidoNivel0>();
    GetWorld()->SpawnActor<AAparte>();
    GetWorld()->SpawnActor<AInfinito>();
    GetWorld()->SpawnActor<ACientificos>();
    UE_LOG(LogTemp, Display, TEXT("CARTOGRAFO actores %d puertas %d"), porId.Num(), puertas.Num());
}

float AJuego::LimiteCaida() const { return limiteCaida; }

void AJuego::Tick(float dt)
{
    Super::Tick(dt);
    // Desde la tienda se ve la calle hasta muy lejos: ahí la niebla oscura del Nivel 0 sobra.
    if (niebla)
        if (APlayerCameraManager* camara = UGameplayStatics::GetPlayerCameraManager(this, 0))
            niebla->GetComponent()->SetVisibility(camara->GetCameraLocation().Y > -15000);
}

TArray<TSharedPtr<FJsonObject>> AJuego::Componentes(const FString& tipo) const
{
    TArray<TSharedPtr<FJsonObject>> salida;
    const TArray<TSharedPtr<FJsonValue>>* a = nullptr;
    if (datos && datos->TryGetArrayField(tipo, a))
        for (const TSharedPtr<FJsonValue>& v : *a) salida.Add(v->AsObject());
    return salida;
}

AActor* AJuego::Por(int32 id) const
{
    const TObjectPtr<AActor>* a = porId.Find(id);
    return a ? a->Get() : nullptr;
}

U::T AJuego::Pose(const AActor* a)
{
    return U::T(U::De(a->GetActorLocation()), U::De(a->GetActorQuat()));
}

void AJuego::Poner(AActor* a, const U::V3& p, const U::Q& q)
{
    a->SetActorLocationAndRotation(U::A(p), U::A(q), false, nullptr, ETeleportType::TeleportPhysics);
}

void AJuego::Ver(AActor* a, bool visible)
{
    if (!a) return;
    TArray<UPrimitiveComponent*> comps;
    a->GetComponents(comps);
    for (UPrimitiveComponent* c : comps) c->SetVisibility(visible);
    TArray<AActor*> hijos;
    a->GetAttachedActors(hijos);
    for (AActor* h : hijos)
        if (h->Tags.Num() && !h->Tags[0].ToString().StartsWith(TEXT("c"))) Ver(h, visible);
}

USoundWave* AJuego::Clip(const FString& nombre)
{
    if (nombre.IsEmpty()) return nullptr;
    if (TObjectPtr<USoundWave>* ya = clips.Find(nombre)) return ya->Get();
    USoundWave* s = LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/BG/Audio/%s.%s"), *nombre, *nombre));
    if (!s) UE_LOG(LogTemp, Warning, TEXT("CARTOGRAFO sin sonido %s"), *nombre);
    if (s) s->VirtualizationMode = EVirtualizationMode::PlayWhenSilent;    // los bucles a volumen 0 no se cortan
    clips.Add(nombre, s);
    return s;
}

USoundAttenuation* AJuego::Atenuacion(float minimo, float maximo)
{
    FString clave = FString::Printf(TEXT("%.2f_%.2f"), minimo, maximo);
    if (TObjectPtr<USoundAttenuation>* ya = atenuaciones.Find(clave)) return ya->Get();
    USoundAttenuation* a = NewObject<USoundAttenuation>(this);
    FSoundAttenuationSettings& s = a->Attenuation;
    s.bAttenuate = true;
    s.bSpatialize = true;
    s.AttenuationShape = EAttenuationShape::Sphere;
    s.AttenuationShapeExtents = FVector(minimo * 100);
    s.FalloffDistance = FMath::Max(1.f, (maximo - minimo) * 100);
    s.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
    atenuaciones.Add(clave, a);
    return a;
}

UAudioComponent* AJuego::Fuente(AActor* en, const FString& clip, float volumen, bool bucle, float minimo, float maximo)
{
    AActor* duenio = en ? en : this;
    UAudioComponent* a = NewObject<UAudioComponent>(duenio);
    a->bAutoActivate = false;
    a->bAllowSpatialization = maximo > 0;
    a->bIsUISound = maximo <= 0;
    a->VolumeMultiplier = volumen;
    a->SetupAttachment(duenio->GetRootComponent());
    a->RegisterComponent();
    if (USoundWave* s = Clip(clip))
    {
        s->bLooping = s->bLooping || bucle;
        a->SetSound(s);
    }
    if (maximo > 0) a->AttenuationSettings = Atenuacion(minimo, maximo);
    return a;
}

void AJuego::Sonar(const FString& clip, float volumen, float tono)
{
    if (USoundWave* s = Clip(clip)) UGameplayStatics::PlaySound2D(this, s, volumen, tono);
}

void AJuego::SonarEn(const FString& clip, const U::V3& donde, float volumen, float minimo, float maximo, float tono)
{
    if (USoundWave* s = Clip(clip))
        UGameplayStatics::PlaySoundAtLocation(this, s, U::A(donde), volumen, tono, 0, Atenuacion(minimo, maximo));
}

static FString Ruta(const FString& nombre) { return FPaths::ProjectSavedDir() / TEXT("Partida") / nombre; }

bool AJuego::Guardar(const FString& nombre, const FString& texto)
{
    return FFileHelper::SaveStringToFile(texto, *Ruta(nombre), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

bool AJuego::Leer(const FString& nombre, FString& texto) { return FFileHelper::LoadFileToString(texto, *Ruta(nombre)); }

ACartografoModo::ACartografoModo()
{
    DefaultPawnClass = AExplorador::StaticClass();
    HUDClass = APantalla::StaticClass();
}

void ACartografoModo::StartPlay()
{
    AJuego::De(this);
    Super::StartPlay();
}
