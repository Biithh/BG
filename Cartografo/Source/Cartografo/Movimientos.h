// Coreografía de saltar y trepar aprobada en Blender (Datos/Trepar.json). El cálculo se hace en sus ejes
// (x izquierda, y atrás, z arriba); la pose sale en los de Unity, relativa al punto y rumbo de partida.
#pragma once
#include "Unidad.h"

class FMovimientos
{
public:
    static constexpr int Escalon = 0, Mesa = 1, Alto = 2, Salto = 3;
    struct Pose
    {
        U::V3 pos[24];
        U::Q rot[24];
        U::V3 ojo;
        float mirar = 0, roll = 0, sueltaI = 0, sueltaD = 0;
    };
    struct Canal { int dim = 0; TArray<float> claves; };
    struct Clip { FString nombre; float h = 0, d = 0, fin = 0; TArray<float> vueloI, vueloD; TMap<FString, Canal> canales; };

    // Hermite monótona: pasa por las claves sin rebasarlas.
    struct Curva
    {
        TArray<float> t, v, m;
        int dim = 1;
        void Preparar(const Canal& c, float h, float d);
        float En(float x, int i = 0) const;
        U::V3 V(float x) const { return U::V3(En(x, 0), En(x, 1), En(x, 2)); }
    };

    // Un movimiento concreto: el clip ajustado a la altura del objeto y a la distancia a su cara.
    struct Movimiento
    {
        int Tipo = 0;
        float H = 0, D = 0, Fin = 0;
        // desvio: cuánto más (o menos) adelante que en Blender se aterriza arriba.
        void Calcular(float t, float desvio, Pose& s) const;
        const FMovimientos* m = nullptr;
        Curva c[23];
    };

    FMovimientos();
    TSharedPtr<Movimiento> Crear(int tipo, float h, float d) const;
    float DistanciaBase(int tipo) const { return clips[tipo].d; }

private:
    TArray<Clip> clips;
    U::V3 R[24];                                  // reposo del esqueleto, en ejes de Blender
    void Calcular(const Curva* c, float h, float t, float avanceCadera, float avanceI, float avanceD, Pose& s) const;
    void Bisagra(int i, const U::V3& base, const U::V3& medio, const U::V3& fin, const U::V3& polo, const U::V3& poloReposo,
                 U::Q& q0, U::Q& q1) const;
};
