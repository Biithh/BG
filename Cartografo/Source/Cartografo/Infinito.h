// Lo que parece no tener fin: las copias de la escalera de caracol y de la Entrada al vacío, que se
// acompañan sin que se note en qué vuelta se está, y el límite de visión hacia arriba y hacia abajo.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Unidad.h"
#include "Infinito.generated.h"

class AExplorador;
class APantalla;
class UAudioComponent;
class UMaterialInstanceDynamic;

UCLASS()
class AInfinito : public AActor
{
    GENERATED_BODY()
public:
    AInfinito();
    virtual void BeginPlay() override;
    virtual void Tick(float dt) override;
    void Ajustar(AExplorador& yo);        // al empezar el fotograma, antes de mover al jugador
    void Saltar(AExplorador& yo, float altura);   // la imagen no cambia si `altura` es un número entero de vueltas
    void Dibujar(APantalla& g);
    // Por debajo de esta altura se considera que el jugador se ha salido del mapa.
    float Limite(const U::V3& p, float actual) const;

    float Periodo() const { return vacio.periodo; }
    int Vueltas = 0;                      // cuántas veces se ha pasado a la vuelta contigua
    int Despertares = 0;                  // caídas sin fondo que acaban en la entrada

private:
    // Una columna que se repite cada `periodo` metros de altura.
    struct FColumna
    {
        bool hay = false;
        U::V3 eje;
        float mitad = 0;                  // media anchura en planta
        float periodo = 1;                // lo que tarda en repetirse el dibujo completo
        float centro = 0;                 // media altura de la vuelta de verdad
        float fondo = -1e6f;              // por debajo ya es otro sitio
        bool Dentro(const U::V3& p) const { return hay && p.y > fondo && FMath::Abs(p.x - eje.x) < mitad && FMath::Abs(p.z - eje.z) < mitad; }
    };
    FColumna caracol, vacio;
    UPROPERTY() TArray<TObjectPtr<AActor>> tramos;
    UPROPERTY() TArray<TObjectPtr<AActor>> plantas;
    UPROPERTY() TArray<TObjectPtr<class ULightComponent>> luces;
    bool lucesPlantas = true;

    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> limite;
    UPROPERTY() TObjectPtr<UAudioComponent> viento;
    float peso = 0, inicio = 9, fin = 27;

    float golpe = 0, sueno = 0;
    bool durmiendo = false, cayendo = false;
    float desde = 0;
    int caidas = 0;

    void MontarCaracol();
    void MontarVacio();
    void Vista(AExplorador& yo, float dt);
    void Caida(AExplorador& yo, float dt);
};
