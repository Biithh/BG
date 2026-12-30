// Rayos y el CharacterController de Unity, sobre las cajas y mallas de colisión del nivel.
#pragma once
#include "Unidad.h"

class UPrimitiveComponent;
class UWorld;
class AActor;

namespace Fisica
{
    struct Golpe
    {
        U::V3 point, normal;
        float distance = 0;
        UPrimitiveComponent* comp = nullptr;
        // Nombre del objeto de Unity (etiqueta del componente).
        FString Nombre() const;
        // Identificador de Unity del objeto tocado (0 si no lo tiene).
        int32 Id() const;
    };

    // Como en Unity, lo que ya envuelve el punto de partida no cuenta.
    bool Raycast(const UWorld* mundo, const U::V3& origen, const U::V3& dir, float largo, Golpe& golpe, const AActor* menos = nullptr);
    bool SphereCast(const UWorld* mundo, const U::V3& origen, float radio, const U::V3& dir, Golpe& golpe, float largo, const AActor* menos = nullptr);
    bool Ocupado(const UWorld* mundo, const U::V3& a, const U::V3& b, float radio, const AActor* menos = nullptr);
}

// Cápsula que anda: se desliza por las paredes, sube escalones y se apoya en el suelo.
struct FControlador
{
    float radius = .29f, height = 1.8f, stepOffset = .32f, skin = .03f, slopeLimit = 50;
    U::V3 position;                 // los pies
    U::V3 velocity;
    bool isGrounded = false, enabled = true;
    const UWorld* mundo = nullptr;
    const AActor* propio = nullptr;

    void Move(const U::V3& desplazamiento, float dt);

private:
    bool Barrer(U::V3& pos, const U::V3& d, Fisica::Golpe& golpe) const;
    void Deslizar(U::V3& pos, U::V3 d) const;
    void Despenetrar();
};
