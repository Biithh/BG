// Lo que parece no tener fin: las copias de la escalera de caracol y de la Entrada al vacío, que se
// recolocan lejos de la vista mientras se anda, y el límite de visión hacia arriba y hacia abajo.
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
    void Dibujar(APantalla& g);
    // Por debajo de esta altura se considera que el jugador se ha salido del mapa.
    float Limite(const U::V3& p, float actual) const;

    float Periodo() const { return vacio.periodo; }
    int Vueltas = 0;                      // cuántas veces se ha acortado el camino de regreso
    int Despertares = 0;                  // caídas sin fondo que acaban en la entrada

private:
    // Una columna que se repite: el jugador nunca salta mientras se aleja; son las copias las que se mueven.
    struct FColumna
    {
        bool hay = false;
        U::V3 eje;
        float mitad = 0;                  // media anchura en planta
        float periodo = 1;                // lo que tarda en repetirse el dibujo completo
        float lejos = 0;                  // a esta distancia la puerta ya no se distingue
        float extremo = 0;
        bool Dentro(const U::V3& p) const { return hay && FMath::Abs(p.x - eje.x) < mitad && FMath::Abs(p.z - eje.z) < mitad; }
    };
    struct FCopia
    {
        TWeakObjectPtr<AActor> actor, ciegas;
        TArray<class ULightComponent*> luces;
        int k = MAX_int32;
    };
    FColumna caracol, vacio;
    TArray<FCopia> tramos, plantas;
    int centroTramos = MAX_int32, centroPlantas = MAX_int32;
    bool lucesPlantas = true;

    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> limite;
    UPROPERTY() TObjectPtr<UAudioComponent> viento;
    float peso = 0, inicio = 9, fin = 27;

    float reloj = -1, desplaza = 0;       // el parpadeo de la luz que tapa el atajo de vuelta
    float golpe = 0, sueno = 0;
    bool durmiendo = false, cayendo = false;
    float desde = 0;
    int caidas = 0;

    void MontarCaracol();
    void MontarVacio();
    void Recolocar(TArray<FCopia>& copias, int& actual, int centro, bool esCaracol);
    void Regresar(AExplorador& yo, FColumna& c, float suelo);
    void Vista(AExplorador& yo, float dt);
    void Caida(AExplorador& yo, float dt);
};
