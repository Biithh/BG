// Busca delante del jugador un borde al que subirse y comprueba que arriba hay sitio de verdad.
#pragma once
#include "Unidad.h"

class AJuego;

namespace Bordes
{
    struct Borde
    {
        int tipo = 0;               // FMovimientos::Escalon, Mesa o Alto
        float h = 0, distancia = 0; // altura del borde sobre el suelo y distancia del jugador a su cara
        float L = 0;                // dónde queda la cadera, desde la cara hacia dentro
        U::V3 cara, frente;         // punto de la cara a ras de suelo y dirección hacia el objeto
        bool agachado = false;      // arriba no se cabe de pie
    };

    // Dónde cae la cadera en la coreografía de cada movimiento, desde la cara del objeto.
    extern const float Aterrizaje[3];
    bool Buscar(const AJuego* juego, const U::V3& pies, const U::V3& mira, Borde& borde, FString& motivo);
}
