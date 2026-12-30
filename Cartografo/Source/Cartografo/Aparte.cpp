#include "Aparte.h"
#include "Juego.h"
#include "Explorador.h"
#include "Equipo.h"
#include "Pantalla.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"

using U::V3;
using U::Q;

namespace
{
    constexpr float Fundido = .2f, InicioVista = .52f, FinVista = .34f, AlturaVuelta = 6.4f;
    bool Contiene(const V3& centro, const V3& tam, const V3& p)
    {
        return FMath::Abs(p.x - centro.x) <= tam.x / 2 && FMath::Abs(p.y - centro.y) <= tam.y / 2 && FMath::Abs(p.z - centro.z) <= tam.z / 2;
    }
    bool EnPlanta(const TPair<V3, V3>& b, const V3& p) { return p.x > b.Key.x && p.x < b.Value.x && p.z > b.Key.z && p.z < b.Value.z; }
}

AAparte::AAparte()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostPhysics;              // después de que el jugador se haya movido
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
}

void AAparte::BeginPlay()
{
    Super::BeginPlay();
    AJuego* juego = AJuego::De(this);
    limite = juego->LimiteCaida();
    UMaterialInterface* portal = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/BG/Materiales/M_Portal.M_Portal"));
    for (const TSharedPtr<FJsonObject>& g : juego->Componentes(TEXT("Verticalidad")))
    {
        TSharedPtr<FJsonObject> c = J::O(g, TEXT("campos"));
        auto Caja = [&](const TCHAR* k, TArray<TPair<V3, V3>>& a)
        {
            TSharedPtr<FJsonObject> b = J::O(c, k);
            if (!b) return;
            const V3 centro = J::V(b, TEXT("centro")), tam = J::V(b, TEXT("tam"));
            if (tam.x > 0) a.Add({ centro - tam * .5f, centro + tam * .5f });
        };
        Caja(TEXT("pozos"), pozos);
        Caja(TEXT("pozoPuente"), pozosPuente);
        for (const TSharedPtr<FJsonValue>& v : c->GetArrayField(TEXT("lamparas"))) lamparas.Add(J::V(v->AsArray()));
        for (const TSharedPtr<FJsonValue>& v : c->GetArrayField(TEXT("pasos")))
        {
            TSharedPtr<FJsonObject> o = v->AsObject(), caja = J::O(o, TEXT("caja"));
            FPasoSala p;
            p.nombre = o->GetStringField(TEXT("nombre"));
            p.centro = J::V(caja, TEXT("centro"));
            p.tam = J::V(caja, TEXT("tam"));
            p.destino = J::V(o, TEXT("destino"));
            p.rumbo = J::N(o, TEXT("rumbo"));
            o->TryGetBoolField(TEXT("atraviesa"), p.atraviesa);
            p.muro = J::V(o, TEXT("muro"));
            p.normal = J::V(o, TEXT("normal"));
            if (AActor* velo = juego->Por(J::Ref(o, TEXT("velo"))))
            {
                p.velo = velo;
                AJuego::Ver(velo, false);
                if (portal)
                {
                    p.material = UMaterialInstanceDynamic::Create(portal, this);
                    materiales.Add(p.material);
                    TArray<UStaticMeshComponent*> mallas;
                    velo->GetComponents(mallas);
                    for (UStaticMeshComponent* m : mallas)
                        for (int i = 0; i < m->GetNumMaterials(); i++) m->SetMaterial(i, p.material);
                }
            }
            pasos.Add(p);
        }
    }
    for (int k = 0; k < 3; k++)
    {
        UAudioComponent* z = juego->Fuente(this, TEXT("Reactancia20"), 0, true, 1, 11);
        z->SetUsingAbsoluteLocation(true);
        zumbidos.Add(z);
    }
    viento = juego->Fuente(this, TEXT("VientoCaida"), .01f, true);
    MontarInfinita();
}

// Los tramos de más de la escalera sin fin: la misma pieza girada en cada piso.
void AAparte::MontarInfinita()
{
    AJuego* juego = AJuego::De(this);
    TArray<TSharedPtr<FJsonObject>> datos = juego->Componentes(TEXT("EscaleraInfinita"));
    if (datos.Num() == 0) return;
    AActor* tramo = juego->Por(J::Ref(J::O(datos[0], TEXT("campos")), TEXT("tramo")));
    if (!tramo) { UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin tramo de la escalera sin fin")); return; }
    hayInfinita = true;
    infinita = J::V(datos[0], TEXT("p"));
    TArray<AActor*> piezas;
    piezas.Add(tramo);
    for (int i = 0; i < piezas.Num(); i++)
    {
        TArray<AActor*> hijos;
        piezas[i]->GetAttachedActors(hijos);
        piezas.Append(hijos);
    }
    const FTransform base = tramo->GetActorTransform();
    int copias = 0;
    for (int k = -32; k <= 32; k++)
    {
        if (k == 0 || k == -1) continue;
        const FTransform destinoTramo(U::A(Q::Euler(0, -90.f * k, 0)), U::A(infinita + V3::up() * (k * 1.6f)));
        for (AActor* a : piezas)
        {
            AStaticMeshActor* origen = Cast<AStaticMeshActor>(a);
            if (!origen || !origen->GetStaticMeshComponent()->GetStaticMesh()) continue;
            UStaticMeshComponent* s = origen->GetStaticMeshComponent();
            const bool sinColision = FMath::Abs(k) > 7;
            if (sinColision && (!s->IsVisible() || s->bHiddenInGame || origen->IsHidden())) continue;
            const FTransform donde = origen->GetActorTransform().GetRelativeTransform(base) * destinoTramo;
            AStaticMeshActor* n = GetWorld()->SpawnActor<AStaticMeshActor>();
            UStaticMeshComponent* c = n->GetStaticMeshComponent();
            c->SetMobility(EComponentMobility::Movable);
            c->SetStaticMesh(s->GetStaticMesh());
            for (int m = 0; m < s->GetNumMaterials(); m++) c->SetMaterial(m, s->GetMaterial(m));
            c->SetCollisionObjectType(s->GetCollisionObjectType());
            c->SetCollisionResponseToChannels(s->GetCollisionResponseToChannels());
            c->SetCollisionEnabled(sinColision ? ECollisionEnabled::NoCollision : s->GetCollisionEnabled());
            c->SetVisibility(s->IsVisible());
            c->SetHiddenInGame(s->bHiddenInGame);
            c->SetCastShadow(s->CastShadow);
            c->ComponentTags = s->ComponentTags;
            n->Tags = origen->Tags;
            n->SetActorHiddenInGame(origen->IsHidden());
            n->SetActorTransform(donde);
            copias++;
        }
    }
    UE_LOG(LogTemp, Display, TEXT("CARTOGRAFO escalera sin fin: %d piezas, %d copias"), piezas.Num(), copias);
}

void AAparte::Alumbrar(const V3& p)
{
    TArray<TPair<float, int>> cerca;
    for (int k = 0; k < lamparas.Num(); k++)
    {
        V3 d = lamparas[k] - p;
        d.y = FMath::Max(0.f, FMath::Abs(d.y - 2) - 1.5f) * 3;
        if (d.sqrMagnitude() < 144) cerca.Add({ d.sqrMagnitude(), k });
    }
    cerca.Sort([](const TPair<float, int>& a, const TPair<float, int>& b) { return a.Key < b.Key; });
    for (int k = 0; k < zumbidos.Num(); k++)
    {
        UAudioComponent* s = zumbidos[k];
        if (k >= cerca.Num()) { if (s->IsPlaying()) s->Stop(); continue; }
        s->SetWorldLocation(U::A(lamparas[cerca[k].Value]));
        s->SetVolumeMultiplier(.1f);
        if (!s->IsPlaying()) s->Play(FMath::FRandRange(0.f, 3.f));
    }
}

bool AAparte::Delante(const AExplorador& yo, const FPasoSala& paso) const
{
    const V3 d = yo.body.position - paso.muro;
    const float hondo = U::Dot(d, paso.normal), lado = U::Dot(d, U::Cross(V3::up(), paso.normal));
    return !yo.Trepando() && hondo > -.1f && hondo < InicioVista && FMath::Abs(lado) < .45f && FMath::Abs(d.y) < .5f &&
           U::Dot(yo.rumbo * V3::forward(), -paso.normal) > .35f;
}

void AAparte::CerrarVista()
{
    if (activo >= 0 && pasos[activo].velo.IsValid()) AJuego::Ver(pasos[activo].velo.Get(), false);
    if (vista) vista->bCaptureEveryFrame = false;
    activo = -1;
    progreso = 0;
}

// El propio controlador mueve al jugador. La distancia al muro determina la imagen incluso si se detiene
// o vuelve atrás durante el cruce.
void AAparte::ActualizarPaso(AExplorador& yo, int i)
{
    const FPasoSala& paso = pasos[i];
    APlayerController* pc = Cast<APlayerController>(yo.GetController());
    int32 ancho = 1600, alto = 900;
    if (pc) pc->GetViewportSize(ancho, alto);
    if (!vista)
    {
        vista = NewObject<USceneCaptureComponent2D>(this);
        vista->CaptureSource = ESceneCaptureSource::SCS_SceneColorHDR;
        vista->bCaptureOnMovement = false;
        vista->bCaptureEveryFrame = false;
        vista->bAlwaysPersistRenderingState = true;
        vista->SetupAttachment(RootComponent);
        vista->RegisterComponent();
    }
    if (!imagen || imagen->SizeX != ancho || imagen->SizeY != alto)
    {
        imagen = UKismetRenderingLibrary::CreateRenderTarget2D(this, FMath::Max(64, ancho), FMath::Max(64, alto), RTF_RGBA16f);
        vista->TextureTarget = imagen;
    }
    if (activo != i)
    {
        activo = i;
        if (paso.velo.IsValid()) AJuego::Ver(paso.velo.Get(), true);
        if (paso.material) paso.material->SetTextureParameterValue(TEXT("Vista"), imagen);
        proxima = 0;
    }
    const V3 p = yo.body.position;
    const Q entrada = U::LookRotation(-paso.normal), salida = Q::Euler(0, paso.rumbo, 0), giro = salida * U::Inverse(entrada);
    const float hondo = U::Dot(p - paso.muro, paso.normal);
    progreso = U::InverseLerp(InicioVista, FinVista, hondo);
    const float lateral = U::Dot(p - paso.muro, entrada * V3(1, 0, 0));
    V3 pies = paso.destino + salida * V3(1, 0, 0) * lateral;
    pies.y += FMath::Max(0.f, p.y - paso.muro.y - .05f);
    const V3 llegada = pies - salida * V3::forward() * ((InicioVista - FinVista) * (1 - progreso));
    vista->FOVAngle = yo.camara->FieldOfView;
    vista->SetWorldLocationAndRotation(U::A(llegada + giro * (yo.OjosMundo() - p)), U::A(giro * yo.MiradaMundo()));
    vista->bCaptureEveryFrame = true;
    if (paso.material)
    {
        paso.material->SetScalarParameterValue(TEXT("Fuerza"), progreso);
        paso.material->SetScalarParameterValue(TEXT("Opacity"), 1);
    }
    if (hondo > FinVista || yo.EnPausa() || U::Dot(anterior - p, paso.normal) <= .000001f) return;
    const float angulo = U::DeltaAngle(FMath::Atan2((entrada * V3::forward()).x, (entrada * V3::forward()).z) * U::Rad2Deg,
                                       FMath::Atan2((yo.rumbo * V3::forward()).x, (yo.rumbo * V3::forward()).z) * U::Rad2Deg);
    const float hacia = paso.rumbo + angulo;
    CerrarVista();
    yo.Trasladar(pies, Q::Euler(0, hacia, 0));
    proxima = 0;
    Cruces++;
}

// Caída sin vuelta: los mandos se sueltan, la vista se va hacia abajo y al final, el golpe.
void AAparte::Caer(AExplorador& yo, float hasta)
{
    cayendo = true;
    muerto = false;
    fondo = hasta;
    tCaida = 0;
    empuje = yo.body.velocity;
    empuje.y = 0;
    rapidez = FMath::Max(4.f, -yo.body.velocity.y);
    miradaInicial = yo.ojoRot;
    yo.mandosQuietos = true;
    yo.camaraAjena = true;
    yo.suspendido = true;
    viento->SetVolumeMultiplier(.01f);
    viento->Play();
}

void AAparte::Cayendose(AExplorador& yo, float delta)
{
    const float dt = FMath::Min(delta, .05f);
    if (!muerto)
    {
        tCaida += dt;
        rapidez = FMath::Min(rapidez + 14 * dt, 26.f);
        empuje = U::MoveTowards(empuje, V3(), 2.5f * dt);
        yo.body.Move((empuje + V3::down() * rapidez) * dt, dt);
        const float s = U::SmoothStep(0, 1, tCaida / 1.8f);
        miradaLocal = U::Slerp(miradaInicial, Q::Euler(74, 0, FMath::Sin(tCaida * 2.4f) * 11), s);
        yo.camara->SetWorldLocationAndRotation(U::A(yo.OjosMundo()), U::A(yo.rumbo * miradaLocal));
        yo.equipo->Colocar();
        viento->SetVolumeMultiplier(FMath::Max(.01f, U::Clamp01(tCaida / 1.6f) * .85f));
        viento->SetPitchMultiplier(.8f + rapidez / 40);
        if (yo.body.position.y > fondo && tCaida < 8) return;
        viento->Stop();
        AJuego::De(this)->Sonar(TEXT("GolpeCaida"));
        muerto = true;
        tMuerto = 0;
        negro = 1;
        return;
    }
    tMuerto += delta;
    if (tMuerto < 3.5f) return;
    yo.suspendido = false;
    yo.mandosQuietos = false;
    yo.camaraAjena = false;
    yo.Renacer();
    muerto = cayendo = false;
}

void AAparte::Tick(float dt)
{
    Super::Tick(dt);
    AExplorador* yo = Cast<AExplorador>(UGameplayStatics::GetPlayerPawn(this, 0));
    if (!yo) return;
    yo->aparte = this;
    AJuego* juego = AJuego::De(this);
    V3 p = yo->body.position;
    int candidato = -1;
    if (cayendo) Cayendose(*yo, dt);
    else if (cerrando)
    {
        negro = U::MoveTowards(negro, 1, dt / Fundido);
        if (negro >= 1)
        {
            yo->Trasladar(destino, Q::Euler(0, rumbo, 0));
            p = destino;
            cerrando = false;
            proxima = 0;
        }
    }
    else
    {
        negro = U::MoveTowards(negro, 0, dt / (Fundido * 2.5f));
        const V3 cuerpo = p + V3::up() * .9f;
        for (int i = 0; i < pasos.Num(); i++)
        {
            const FPasoSala& s = pasos[i];
            if (!s.atraviesa)
            {
                if (Contiene(s.centro, s.tam, cuerpo)) { destino = s.destino; rumbo = s.rumbo; cerrando = true; break; }
            }
            else if (Delante(*yo, s)) { candidato = i; break; }
        }
        if (!cerrando && !yo->Trepando() && p.y < -2.2f)
        {
            bool cae = false;
            for (const TPair<V3, V3>& b : pozos) if (EnPlanta(b, p)) { Caer(*yo, -64); cae = true; break; }
            for (int i = 0; !cae && i < pozosPuente.Num(); i++)
                if (EnPlanta(pozosPuente[i], p) && p.y > pozosPuente[i].Key.y && p.y < pozosPuente[i].Value.y) { Caer(*yo, -33.85f); cae = true; }
        }
    }

    if (activo != candidato) CerrarVista();
    if (candidato >= 0) ActualizarPaso(*yo, candidato);
    p = anterior = yo->body.position;

    // Los pozos bajan mucho más que el límite de caída del mapa, y la escalera sin fin, algo más.
    float hasta = limite;
    for (const TPair<V3, V3>& b : pozos)
        if (p.x > b.Key.x - 30 && p.x < b.Value.x + 30 && p.z > b.Key.z - 30 && p.z < b.Value.z + 30) hasta = -500;
    for (const TPair<V3, V3>& b : pozosPuente) if (EnPlanta(b, p)) hasta = -500;
    if (hayInfinita)
    {
        const V3 local = p - infinita;
        if (FMath::Abs(local.x) < 3.41f && FMath::Abs(local.z) < 3.41f)
        {
            hasta = -12;
            // Margen para no alternar al pararse en la frontera entre dos vueltas.
            if (FMath::Abs(local.y) > AlturaVuelta - .10f && !cayendo)
            {
                const float sentido = local.y > 0 ? 1.f : -1.f;
                yo->Trasladar(yo->body.position - V3::up() * (sentido * AlturaVuelta), yo->rumbo);
            }
        }
    }
    juego->CambiarLimiteCaida(hasta);
    const float reloj = GetWorld()->GetTimeSeconds();
    if (reloj >= proxima) { proxima = reloj + .25f; Alumbrar(yo->body.position); }
}

void AAparte::Dibujar(APantalla& g)
{
    if (negro <= 0) return;
    g.Caja(0, 0, g.Ancho(), g.Alto(), FLinearColor(0, 0, 0, negro));
    if (muerto && tMuerto > .9f)
    {
        const FString s = TEXT("Has muerto");
        const float escala = g.Alto() / 16 / 12.f;
        g.Texto(g.Ancho() / 2 - g.AnchoTexto(s, escala) / 2, g.Alto() / 2 - 8 * escala, s,
                FLinearColor(.35f, .007f, .004f, U::Clamp01((tMuerto - .9f) / .8f)), escala);
    }
}
