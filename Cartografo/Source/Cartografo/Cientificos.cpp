#include "Cientificos.h"
#include "Camera/PlayerCameraManager.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"

ACientificos::ACientificos()
{
    PrimaryActorTick.bCanEverTick = true;
}

void ACientificos::BeginPlay()
{
    Super::BeginPlay();
    for (TActorIterator<AActor> it(GetWorld()); it; ++it)
        if (it->ActorHasTag(TEXT("cabeza")))
        {
            FCabeza& c = cabezas.AddDefaulted_GetRef();
            c.actor = *it;
            c.viveza = 2.2f + .7f * (cabezas.Num() % 3);
        }
}

void ACientificos::Tick(float dt)
{
    Super::Tick(dt);
    APlayerCameraManager* camara = UGameplayStatics::GetPlayerCameraManager(this, 0);
    Miran = 0;
    if (!camara) return;
    const FVector ojos = camara->GetCameraLocation();
    for (FCabeza& c : cabezas)
    {
        AActor* a = c.actor.Get();
        if (!a) continue;
        const FVector d = ojos - (a->GetActorLocation() + FVector(8, 0, 20));     // de los ojos del científico a los del jugador
        const bool cerca = d.Size() < 2200;
        const FRotator r = d.Rotation();
        FVector2D quiere = FVector2D::ZeroVector;
        if (cerca) quiere = FVector2D(FMath::Clamp(FRotator::NormalizeAxis(r.Yaw), -62.f, 62.f), FMath::Clamp(r.Pitch, -24.f, 14.f));
        // No siguen cada paso: esperan un momento y entonces giran la cabeza.
        c.espera -= dt;
        if ((quiere - c.meta).Size() > 9 && c.espera <= 0)
        {
            c.meta = quiere;
            c.espera = FMath::FRandRange(.25f, .9f);
        }
        else if ((quiere - c.meta).Size() <= 9 && c.espera <= -1.2f)
        {
            c.meta = quiere;
            c.espera = .4f;
        }
        c.giro += (c.meta - c.giro) * (1 - FMath::Exp(-c.viveza * dt));
        if (cerca) a->SetActorRotation(FRotator(c.giro.Y, c.giro.X, 0));
        if (cerca && (quiere - c.giro).Size() < 12) ++Miran;
    }
}
