// Los que miran desde el otro lado del cristal de la Sala 0: solo mueven la cabeza, y siguen al jugador.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Cientificos.generated.h"

UCLASS()
class ACientificos : public AActor
{
    GENERATED_BODY()
public:
    ACientificos();
    virtual void BeginPlay() override;
    virtual void Tick(float dt) override;
    int Miran = 0;                        // cuántos tienen al jugador de frente ahora mismo
    int Hay() const { return cabezas.Num(); }

private:
    struct FCabeza
    {
        TWeakObjectPtr<AActor> actor;
        FVector2D giro = FVector2D::ZeroVector, meta = FVector2D::ZeroVector;     // giro y cabeceo, en grados
        float espera = 0;
        float viveza = 3;
    };
    TArray<FCabeza> cabezas;
};
