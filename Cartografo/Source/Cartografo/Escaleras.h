// Subir y bajar escaleras: la cadera sigue la rampa, el paso se acompasa con los peldaños y el pie de
// atrás levanta el talón sobre la puntera.
#pragma once
#include "Unidad.h"

struct FEscaleras
{
    static constexpr float Vuelta = 1.2f;       // metros por vuelta andando: cuatro peldaños de 30 cm
    float Peso = 0;                             // cuánto mandan sobre la marcha normal
    bool Sube = true;
    float Cuerpo = 0, Cadera = 0, Hundir = 0, Fase = 0;
    U::V3 Pie[2];
    float Punta[2] = { 0, 0 };
    bool Apoyado[2] = { false, false };

    void Reiniciar(float altura);
    void Desplazar(const U::V3& d);             // mover con el jugador lo que está en el mundo
    void Avanzar(const UWorld* mundo, const U::T& jugador, U::V3 movimiento, float ciclo, bool permitido, bool corre, float retro, float dt);

private:
    static constexpr float Huella = .3f;
    U::V3 desde[2], hasta[2], rumbo = U::V3(0, 0, 1);
    float velocidad = 0, velocidadCadera = 0, memoria = 0;
    const UWorld* w = nullptr;
    bool Suelo(const U::V3& p, float referencia, float& y) const;
    bool HayEscalera(const U::V3& pies, float& pendiente) const;
    float Rampa(const U::V3& p) const;
    U::V3 Centrar(U::V3 p, float referencia, bool& peldano) const;
};
