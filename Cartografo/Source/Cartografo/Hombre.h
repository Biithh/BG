// HombreBG: los 24 huesos del personaje en el espacio del jugador y su malla, deformada en la CPU.
#pragma once
#include "Unidad.h"
#include "UObject/WeakObjectPtr.h"

class FEquipo;
class AActor;
class UProceduralMeshComponent;
struct FTrepa;

class FHombre
{
public:
    static constexpr float ZancadaAgachado = 1.16f;
    void Crear(FEquipo* equipo, AActor* duenio);
    float MetrosPorVuelta(float carrera) const;
    float PesoMarcha = 0;            // cuánto manda la animación sobre la pose quieta
    float Retro = 0;                 // cuánto se retira el cuerpo de los ojos en primera persona
    bool Completo = false;           // visto desde fuera
    float Desfase = 0;               // lo que se ha subido el cuerpo respecto a la cápsula (escaleras)
    U::V3 Punto(int i) const { return pos[i] + modelo; }
    void ManoMarcha(int lado, U::V3& muneca, U::Q& giro) const;
    void ManoClip(const U::Q& q, int lado, U::Q& giro) const;
    void PosarCuerpo(float bajo, float suelo, float fase, float paso, float carrera, const U::V3& pieI, const U::V3& pieD,
                     float marcha, float rumbo, float giroCadera);
    void PosarBrazos(const U::T& manoD, const U::T& apoyoI, float libre, float carrera);
    void PosarClip(const FTrepa* t, const U::T& manoD, bool sujeta);
    void Seguir(int i, U::T& t, float peso) const;
    void Dibujar(const U::T& cuerpo);                 // al final del fotograma

private:
    FEquipo* equipo = nullptr;
    U::V3 basePos[24], pos[24], mPos[24], antes[24], modelo, cuello;
    U::Q hueso[24], mGiro[24];
    float atras = 0, sueloActual = 0, bajoActual = 0;
    float pSuelo = 0, pGira = 0, pAgarre = 0, pTrepa = 0;
    struct Clip
    {
        float metros = 1; int n = 0;
        TArray<U::V3> p; TArray<U::Q> q;
        void Leer(const uint8*& d, float cuelloZ);
    };
    Clip andar, correr, agachado;

    // la malla
    TWeakObjectPtr<UProceduralMeshComponent> malla;
    TWeakObjectPtr<class UMaterialInstanceDynamic> material;
    TArray<U::V3> vBase, nBase, tBase;
    TArray<int32> indices, hueso4;
    TArray<float> peso4;
    TArray<FVector> vertices, normales;
    TArray<FVector2D> uv0, uv1, uv2;
    bool creada = false;
    // La última pose que se llevó a la malla: deformar 100.000 vértices cuesta 9 ms y solo se hace si hace falta.
    U::V3 puestos[24];               // huesos, en el espacio del jugador
    TArray<float> firma;

    void Tomar(const Clip& c, float fase, float peso);
    void PrepararMarcha(float fase, float carrera, float bajo, float rumbo, float giroCadera);
    void Articular(int i, int siguiente, const U::Q& giro);
    void Doblar(int i, U::V3 fin, const U::V3& polo, float animacion = 0);
    U::V3 Rodar(int k, float u, float apoyo, float bajo, float& inclina, bool& apoyado) const;
    void Escalonar(float carrera);
};
