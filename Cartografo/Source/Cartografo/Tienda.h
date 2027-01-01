// La tienda de la Sala 0: se compra en el ordenador y el pedido sale por la máquina de la persiana.
#pragma once
#include "CoreMinimal.h"
#include "Tablero.h"

class AActor;
class UTexture2D;

struct FArticulo
{
    FString clave, nombre, seccion, texto, ref, imagen;     // salen de Herramientas/articulos.py
    TArray<FString> ficha;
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
    // Aquí se enlazan los objetos del juego: se llama con la clave del artículo al coger el paquete.
    TFunction<void(const FString& clave)> alRecibir;
    const TArray<FArticulo>& Articulos() const { return articulos; }
    float Abierta() const { return abierta; }               // 0 cerrada, 1 abierta del todo
    U::V3 Paquete() const { return U::Lerp(dentro, fuera, fuerza); }
    bool PaqueteALaVista() const;
    // Para las pruebas: dónde quedó dibujado un botón y qué hay abierto.
    FVector2D Sitio(const FString& boton) const { const FVector2D* s = sitios.Find(boton); return s ? *s : FVector2D(-99, -99); }
    bool Abierto(const FString& titulo) const { return ventanas.ContainsByPredicate([&](const FVentana& v) { return v.titulo == titulo; }); }
    FString Mensaje() const { return dialogo.texto; }
    FString Bloc() const { return escrito; }
    FString Guardado() const { return notas; }
    FString Calculo() const { return cuenta; }
    void Escribir(const FString& s) { escrito += s; }

protected:
    virtual bool Mirando(AExplorador& yo) const override;
    virtual void Interfaz() override;
    virtual void Teclas(AExplorador& yo) override;
    virtual bool Escribiendo() const override;

private:
    TArray<FArticulo> articulos;
    TArray<FString> secciones;
    TMap<FString, int> tengo;
    int saldo = 0, elegido = 0, pedido = -1, seccion = 0, primera = 0;
    EEstado estado = EEstado::Reposo;
    float tiempo = 0, abierta = 0, fuerza = 0, codoY = 0, codoR = .06f, recorrido = .77f, letrero = 0;
    bool cogible = false;
    FString cartel;
    U::V3 dentro, fuera, maquina;
    struct FLama { TWeakObjectPtr<AActor> actor; U::V3 sitio; };
    TArray<FLama> lamas;
    TWeakObjectPtr<AActor> paquete, pilotos[3], bombilla;

    // El escritorio (Terminal.cpp).
    enum EPrograma { Suministros, Correo, Notas, Calculadora, NumProgramas };
    struct FVentana { EPrograma cual; FString titulo; FVector2D pos, tam; bool abajo = false; };
    struct FDialogo { FString titulo, texto, icono; bool pregunta = false; TFunction<void()> si; bool Hay() const { return !texto.IsEmpty(); } };
    TArray<FVentana> ventanas;                                // la última es la de delante
    FDialogo dialogo;
    TMap<FString, FVector2D> sitios;
    TMap<FString, TStrongObjectPtr<UTexture2D>> dibujos;
    bool menu = false, permitido = false, visible = false, arrastra = false, apretado = false, limpia = true;
    FVector2D agarre;
    int carta = 0, marcado = -1;
    float marcadoEn = 0;
    FString escrito, notas, cuenta = TEXT("0");
    double guardado = 0;
    TCHAR operacion = 0;

    void Abrir(EPrograma cual);
    void Denegar(const FString& que);
    void Avisar(const FString& titulo, const FString& texto, const TCHAR* icono, TFunction<void()> si = nullptr);
    void PedirCompra();
    void Dibujo(const FString& nombre, float x, float y, float w, float h, float claro = 1);
    void Relieve(float x, float y, float w, float h, bool hundido = false, bool relleno = true);
    bool Hace(const FString& nombre, float x, float y, float w, float h);
    bool BotonW(const FString& nombre, float x, float y, float w, float h, const FString& texto, bool activo = true, int tam = 20);
    bool Icono(const FString& nombre, const TCHAR* dibujo, float x, float y, const FLinearColor& letra);
    void Marco3D(FVentana& v, bool delante);
    void PSuministros(float w, float h);
    void PCorreo(float w, float h);
    void PNotas(float w, float h);
    void PCalculadora(float w, float h);
    void Barra();
    void Cuadro();
    void Calcular(TCHAR c);

    void Pasar(EEstado a);
    void Persiana();
    void Luces();
};
