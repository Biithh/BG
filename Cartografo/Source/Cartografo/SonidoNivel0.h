// Nivel0Sonido: música de fondo, capas de ambiente con fundido cruzado, pasos, respiración y sucesos lejanos poco frecuentes.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Unidad.h"
#include "SonidoNivel0.generated.h"

class UAudioComponent;
class USoundAttenuation;

UCLASS()
class ASonidoNivel0 : public AActor
{
    GENERATED_BODY()
public:
    ASonidoNivel0();
    virtual void BeginPlay() override;
    virtual void Tick(float dt) override;
    // Para las misiones: cuántos sucesos han sonado y dónde empezó el último.
    int Sucesos = 0;
    U::V3 OrigenSuceso;

private:
    struct FCapa { FString clip; float volumen = .1f, largo = 0, siguiente = 0, v[2] = { 0, 0 }; int activo = 0; UAudioComponent* fuentes[2] = { nullptr, nullptr }; };
    TArray<FCapa> capas;
    // Cada movimiento tiene sus pisadas; no se repite ninguna de las dos últimas.
    struct FPisadas { TArray<FString> clips; int ultima = -1, anterior = -1; };
    FPisadas andar, correr, sigilo, roce, salto, caida;
    TArray<FString> lejanos, cercanos;
    void Pisar(FPisadas& g, float volumen, float tono);
    UPROPERTY() TArray<TObjectPtr<UAudioComponent>> guardadas;
    UPROPERTY() TObjectPtr<UAudioComponent> aliento;
    UPROPERTY() TObjectPtr<UAudioComponent> suceso;
    UPROPERTY() TObjectPtr<USoundAttenuation> lejania;
    UPROPERTY() TObjectPtr<UAudioComponent> musica;
    float musicaVolumen = 0;
    bool enNivel0 = false;
    float volumenPasos = .32f, volumenRespiracion = .38f, volumenSucesos = .55f, esperaMin = 75, esperaMax = 210;
    float proximo = 0, alientoObjetivo = 0, alientoVolumen = 0;
    U::V3 ultima, deriva;
    int pasoAnterior = 0, saltoAnterior = 0, caidaAnterior = 0, ultimoSuceso = -1;
    void Suceso(class AExplorador& yo);
};
