// El nivel en marcha: los datos exportados de Unity, los actores por su identificador y el sonido.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "Dom/JsonObject.h"
#include "Unidad.h"
#include "Juego.generated.h"

class UAudioComponent;
class USoundBase;
class USoundWave;
class USoundAttenuation;
struct FPuerta;

UCLASS()
class AJuego : public AActor
{
    GENERATED_BODY()
public:
    AJuego();
    ~AJuego();
    AJuego(FVTableHelper& Helper);
    static AJuego* De(const UObject* contexto);
    // Se llama una vez antes de que nadie use el nivel.
    void Preparar();
    virtual void Tick(float dt) override;

    TSharedPtr<FJsonObject> datos;
    // Los componentes exportados de un tipo (Puerta15, Verticalidad...).
    TArray<TSharedPtr<FJsonObject>> Componentes(const FString& tipo) const;
    AActor* Por(int32 id) const;
    static U::T Pose(const AActor* a);
    static void Poner(AActor* a, const U::V3& p, const U::Q& q);
    static void Ver(AActor* a, bool visible);

    TArray<TUniquePtr<FPuerta>> puertas;

    // ------------------------------------------------ sonido
    USoundWave* Clip(const FString& nombre);
    UAudioComponent* Fuente(AActor* en, const FString& clip, float volumen, bool bucle, float minimo = 0, float maximo = 0);
    void Sonar(const FString& clip, float volumen = 1, float tono = 1);
    void SonarEn(const FString& clip, const U::V3& donde, float volumen, float minimo, float maximo, float tono = 1);

    float LimiteCaida() const;                             // por debajo de esto se ha caído del mapa
    void CambiarLimiteCaida(float y) { limiteCaida = y; }
    bool prueba = false;                                   // hay una prueba automática en marcha
    FString QuePrueba;
    static bool Guardar(const FString& nombre, const FString& texto);
    static bool Leer(const FString& nombre, FString& texto);

private:
    TMap<int32, TObjectPtr<AActor>> porId;
    UPROPERTY() TObjectPtr<class AExponentialHeightFog> niebla;
    UPROPERTY() TMap<FString, TObjectPtr<USoundWave>> clips;
    UPROPERTY() TMap<FString, TObjectPtr<USoundAttenuation>> atenuaciones;
    USoundAttenuation* Atenuacion(float minimo, float maximo);
    bool listo = false;
    float limiteCaida = -9;
};

namespace J
{
    inline U::V3 V(const TArray<TSharedPtr<FJsonValue>>& a) { return U::V3(float(a[0]->AsNumber()), float(a[1]->AsNumber()), float(a[2]->AsNumber())); }
    inline U::Q Q(const TArray<TSharedPtr<FJsonValue>>& a) { return U::Q(float(a[0]->AsNumber()), float(a[1]->AsNumber()), float(a[2]->AsNumber()), float(a[3]->AsNumber())); }
    inline U::V3 V(const TSharedPtr<FJsonObject>& o, const TCHAR* k) { return V(o->GetArrayField(k)); }
    inline float N(const TSharedPtr<FJsonObject>& o, const TCHAR* k, float def = 0) { double v; return o->TryGetNumberField(k, v) ? float(v) : def; }
    inline TSharedPtr<FJsonObject> O(const TSharedPtr<FJsonObject>& o, const TCHAR* k)
    {
        const TSharedPtr<FJsonObject>* p = nullptr;
        return o->TryGetObjectField(k, p) ? *p : nullptr;
    }
    // Identificador de una referencia {"objeto": n}; 0 si es nula.
    inline int32 Ref(const TSharedPtr<FJsonObject>& o, const TCHAR* k)
    {
        TSharedPtr<FJsonObject> r = O(o, k);
        return r ? int32(N(r, TEXT("objeto"))) : 0;
    }
}

UCLASS()
class ACartografoModo : public AGameModeBase
{
    GENERATED_BODY()
public:
    ACartografoModo();
    virtual void StartPlay() override;
};
