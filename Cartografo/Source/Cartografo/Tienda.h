// La tienda de la Sala 0: se compra en el ordenador y el pedido sale por la máquina de la persiana.
#pragma once
#include "CoreMinimal.h"
#include "Tablero.h"

class AActor;

struct FArticulo
{
    FString clave, nombre, texto;
    int precio = 0;
};

class FTienda : public FTablero
{
public:
    // Reposo: nada pedido. Pedido: pagado, a la espera de que el jugador se levante del ordenador.
    enum class EEstado : uint8 { Reposo, Pedido, Abre, Sale, Espera, Cierra };

    bool Preparar(AExplorador& yo);
    void Avanzar(AExplorador& yo, float dt);
    virtual void Dibujar(AExplorador& yo, APantalla& g) override;

    EEstado Estado() const { return estado; }
    int Saldo() const { return saldo; }
    int Tengo(const FString& clave) const { return tengo.FindRef(clave); }
    bool Comprar(int i);
    float Abierta() const { return abierta; }               // 0 cerrada, 1 abierta del todo
    U::V3 Paquete() const { return U::Lerp(dentro, fuera, fuerza); }
    bool PaqueteALaVista() const;

protected:
    virtual bool Mirando(AExplorador& yo) const override;
    virtual void Interfaz() override;
    virtual void Teclas(AExplorador& yo) override;

private:
    TArray<FArticulo> articulos;
    TMap<FString, int> tengo;
    int saldo = 0, elegido = 0, pedido = -1;
    EEstado estado = EEstado::Reposo;
    float tiempo = 0, abierta = 0, fuerza = 0, codoY = 0, codoR = .06f, letrero = 0;
    bool cogible = false;
    FString nota, cartel;
    U::V3 dentro, fuera, maquina;
    struct FLama { TWeakObjectPtr<AActor> actor; U::V3 sitio; };
    TArray<FLama> lamas;
    TWeakObjectPtr<AActor> paquete, pilotos[3];

    void Pasar(EEstado a);
    void Persiana();
    void Luces();
};
