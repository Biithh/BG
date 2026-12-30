// Puerta15 y HerrajesNivel0: la hoja gira sobre su bisagra, baja la manilla y no barre a quien está delante.
#pragma once
#include "Juego.h"

struct FPuerta
{
    int32 id = 0;
    float sentido = 0;                  // 0: se abre alejándose de quien la abre; ±90: siempre hacia ese lado
    float segundosGiro = .72f;

    bool Preparar(AJuego* juego, const TSharedPtr<FJsonObject>& puerta, const TSharedPtr<FJsonObject>& herrajes);
    bool Abierta() const { return objetivo != 0; }
    bool EnMovimiento() const { return avance < 1; }
    bool Frenada() const { return bloqueada; }
    U::V3 Centro() const { return posicion + cerrada * U::V3(.64f, 1.08f, 0); }
    U::V3 Normal() const { return cerrada * U::V3::forward(); }
    float Distancia(const U::V3& usuario) const;
    void Accionar(const U::V3& usuario);
    void Avanzar(float dt, const U::V3& usuario);
    void Restablecer();
    AActor* Hoja() const { return hoja.Get(); }

private:
    TWeakObjectPtr<AActor> hoja, manilla;
    TWeakObjectPtr<UAudioComponent> mecanismo, giro;
    TWeakObjectPtr<AJuego> juego;
    FString pestillo, bisagra, cierre;
    U::Q cerrada, giroActual, manillaCerrada;
    U::V3 posicion, manillaLocal;
    float tiempo = 0, angulo = 0, objetivo = 0, inicio = 0, avance = 1;
    bool girando = false, bloqueada = false;
    void Sonido(UAudioComponent* a, const FString& clip, float volumen, float tono);
    void ReiniciarHerrajes();
    void Manilla(float grados);
};
