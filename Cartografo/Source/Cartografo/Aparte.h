// Lo que está aparte del mapa: Verticalidad (Las Fosas, El Atrio y Almacenes Lucero: pasos, fundido,
// vista al otro lado, caída a los pozos) y la escalera sin fin.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Unidad.h"
#include "Aparte.generated.h"

class AExplorador;
class APantalla;
class UAudioComponent;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;
class UMaterialInstanceDynamic;

UCLASS()
class AAparte : public AActor
{
    GENERATED_BODY()
public:
    AAparte();
    virtual void BeginPlay() override;
    virtual void Tick(float dt) override;
    void Dibujar(APantalla& g);
    bool Cayendo() const { return cayendo; }
    int Cruces = 0;

private:
    struct FPasoSala
    {
        FString nombre;
        U::V3 centro, tam, destino, muro, normal;
        float rumbo = 0;
        bool atraviesa = false;
        TWeakObjectPtr<AActor> velo;
        UMaterialInstanceDynamic* material = nullptr;
    };
    TArray<FPasoSala> pasos;
    TArray<TPair<U::V3, U::V3>> pozos, pozosPuente;      // mínimo y máximo
    TArray<U::V3> lamparas;
    UPROPERTY() TArray<TObjectPtr<UAudioComponent>> zumbidos;
    UPROPERTY() TObjectPtr<UAudioComponent> viento;
    UPROPERTY() TObjectPtr<USceneCaptureComponent2D> vista;
    UPROPERTY() TObjectPtr<UTextureRenderTarget2D> imagen;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> materiales;

    float negro = 0, proxima = 0, limite = -9, progreso = 0;
    bool cerrando = false;
    U::V3 destino, anterior;
    float rumbo = 0;
    int activo = -1;
    // la caída
    bool cayendo = false, muerto = false;
    float tCaida = 0, tMuerto = 0, rapidez = 0, fondo = -64;
    U::V3 empuje;
    U::Q miradaInicial, miradaLocal;
    // la escalera sin fin
    bool hayInfinita = false;
    U::V3 infinita;

    void Alumbrar(const U::V3& p);
    bool Delante(const AExplorador& yo, const FPasoSala& paso) const;
    void CerrarVista();
    void ActualizarPaso(AExplorador& yo, int i);
    void Caer(AExplorador& yo, float hasta);
    void Cayendose(AExplorador& yo, float dt);
    void MontarInfinita();
};
