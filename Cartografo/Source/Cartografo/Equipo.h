// Equipo15: cinturón, funda, linterna, guantes con dedos y el cuerpo. Todo en el espacio del jugador.
#pragma once
#include "Unidad.h"
#include "UObject/WeakObjectPtr.h"
#include "Hombre.h"

class AExplorador;
class UProceduralMeshComponent;
class UAudioComponent;

// Pose de saltar o trepar, ya en el espacio del jugador.
struct FTrepa
{
    U::V3 pos[24];
    U::Q rot[24];
    float peso = 0, bajo = 0;           // cuánto manda sobre la pose normal, y si acaba agachado
    float apoyoI = 0, apoyoD = 0;       // 1 = la palma está sobre el borde
};

class FEquipo
{
public:
    static constexpr float ZancadaAgachado = FHombre::ZancadaAgachado;
    FEquipo(AExplorador& yo);
    AExplorador& yo;
    FHombre hombre;
    FTrepa capa;
    FTrepa* trepa = nullptr;

    void Alternar() { sacar = !sacar; }
    void Reiniciar();
    bool Actualizar(float dt, float ciclo, const U::V3& movimiento, bool luz);    // true: toca conmutar la luz
    float MetrosPorVuelta() const { return hombre.MetrosPorVuelta(carrera); }
    float Retro() const { return hombre.Retro; }
    U::T Foco() const;                              // la lente de la linterna, en el mundo
    U::T VistaTercera(float altura);
    void VistaPropia() { hombre.Completo = false; }
    void Colocar();                                 // pone las mallas donde toca

private:
    // Las piezas de un guante se estrechan al soltar la linterna y se cortan por el puño.
    struct FManga
    {
        TWeakObjectPtr<UProceduralMeshComponent> malla;
        TWeakObjectPtr<class UMaterialInstanceDynamic> material;
        TArray<U::V3> pos, nor;
        int panel = 0;
    };
    struct FPieza
    {
        TArray<TWeakObjectPtr<UProceduralMeshComponent>> mallas;
        TArray<FManga> mangas;
        float libre = -1;                           // con la postura que está puesta
    };
    struct FDedo
    {
        static constexpr int Lados = 16;
        TArray<U::V3> poses[5], puntos, normales, baseAnillo, extendido, descansado;
        TArray<U::Q> giroLibre, giroApoyo;
        TArray<int32> indices;
        TWeakObjectPtr<UProceduralMeshComponent> malla;
        float anterior = -1, anteriorLibre = -1, anteriorApoyo = -1;
        bool creada = false, pendiente = false;
        void Leer(const uint8*& d, int dedo);
        void PrepararArco(TArray<U::V3>& eje, TArray<U::Q>& giros, int dedo, bool plano) const;
        void Posar(float pose, float libre, float apoyo);
        void Subir();
    };
    struct FContacto { U::V3 punto; bool fijo = false; };

    FPieza cintura, tubo, manoD, manoI, boton;
    FDedo dedos[5], dedosI[5];
    U::T tCintura, tTubo, tMano, tApoyoI, tApoyoD, tManoI;
    U::V3 botonPos, avanceI, avanceD, rumbo = U::V3(0, 0, 1);
    float tiempo = 0, paso = 0, escala = 1, carrera = 0, andando = 0, giroCadera = 0, bajo = 0, suelo = 0;
    bool sacar = false, sinMangaD = false, sinMangaI = false;
    float libreD = 0;
    FContacto anclaI, anclaD;

    UProceduralMeshComponent* Componente(const TCHAR* nombre, class UMaterialInstanceDynamic* mat);
    void LeerPieza(const uint8*& d, const TCHAR* nombre, FPieza& pieza);
    float Articular();
    void Apoyar(U::T& brazo, FContacto& ancla, float lado, float ciclo, float intensidad, float vaiven);
    void Pierna(bool izquierda, float fase);
    void TreparMano(U::T& brazo, int hueso, int lado);
    void TreparLinterna();
    void Manga(FPieza& pieza, float libre, bool sinManga);
};
