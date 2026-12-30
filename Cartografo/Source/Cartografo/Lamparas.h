// Las luminarias del Nivel 0 (Mapa22): sus piezas, su luz, el zumbido y el apagado tubo a tubo.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Unidad.h"
#include "Lamparas.generated.h"

class UInstancedStaticMeshComponent;
class URectLightComponent;
class UAudioComponent;

UCLASS()
class ALamparas : public AActor
{
    GENERATED_BODY()
public:
    ALamparas();
    virtual void BeginPlay() override;
    virtual void Tick(float dt) override;

    // Estado de un tubo (0..3) a `t` segundos del inicio del fallo: luz, resplandor del fósforo y cátodos.
    static void Estado(int tubo, float t, float& arco, float& resto, float& catodo);
    static float Instante(int grupo, float reloj);
    float Adelanto = 0;                   // para fotografiar un momento concreto
    int Numero() const { return lamparas.Num(); }

private:
    struct FLampara
    {
        U::V3 p;                          // en metros, ejes de Unity
        int tubo[4] = { -1, -1, -1, -1 };
        float base[4] = { 0, 0, 0, 0 };   // lo que rinde cada tubo sano (0, el apagado o el que falta)
        float zona = 1, potencia = 1;
        int grupo = 0;
        float nominal = 0, espera = 0, fase = 0;
        URectLightComponent* luz = nullptr;
        bool vista = true;
    };
    TArray<FLampara> lamparas;
    TArray<int> conGrupo, cercanas, intermitentes, profundas;
    FRandomStream azarLuces{142799};
    UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> tubos;
    UPROPERTY() TArray<TObjectPtr<UAudioComponent>> zumbidos;
    UPROPERTY() TArray<TObjectPtr<UAudioComponent>> chispas;
    int sonando[5] = { -1, -1, -1, -1, -1 };
    float proxima = 0, factor[2] = { 1, 1 };
    bool dabaLuz[2][4] = { { true, true, true, true }, { true, true, true, true } };
    U::V3 salaCentro, salaMedio;

    void Apartar(const U::V3& ojo);
    void Elegir(const U::V3& ojo);
};
