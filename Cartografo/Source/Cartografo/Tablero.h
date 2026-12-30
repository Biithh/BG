// Tablet de operaciones de la Sala 0: se mira de cerca, E la usa y el ratón mueve un puntero por la pantalla.
#pragma once
#include "CoreMinimal.h"
#include "UObject/StrongObjectPtr.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Unidad.h"

class AExplorador;
class APantalla;
class FCanvas;
class UTextureRenderTarget2D;
class UMaterialInstanceDynamic;
class UCanvas;

class FTablero
{
public:
    bool Preparar(AExplorador& yo);
    void Actualizar(AExplorador& yo, float dt);          // mandos, cámara y redibujo
    void Dibujar(AExplorador& yo, APantalla& p);         // los rótulos sobre la imagen del juego
    bool Ocupado() const { return usando || t > 0; }
    void Usar(AExplorador& yo) { Entrar(yo); }
    void Soltar(AExplorador& yo) { Salir(yo); }
    FVector2D puntero = FVector2D(-99, -99);
    bool clic = false;
    bool manual = false;                                  // una prueba lleva el puntero

private:
    U::V3 origen, ejeU, ejeV, normal, camPos;
    U::Q camRot;
    TStrongObjectPtr<UTextureRenderTarget2D> rt;
    bool usando = false, enfoque = false, confirmar = false, sucio = true;
    float t = 0, rueda = 0, scroll = 0, repintar = 0, avisoHasta = 0, ahora = 0;
    int pestana = 0, filtro = 0, seleccion = -1;
    FString aviso;
    FVector2D desplaz = FVector2D::ZeroVector;
    TArray<TWeakObjectPtr<class UPrimitiveComponent>> ocultos;
    UCanvas* lienzo = nullptr;
    AExplorador* yo_ = nullptr;

    U::V3 Centro() const { return origen + (ejeU + ejeV) * .5f; }
    void Entrar(AExplorador& yo);
    void Salir(AExplorador& yo);
    void Terminar(AExplorador& yo);
    void Sonar(const TCHAR* clip);
    void Pintar(AExplorador& yo);
    // dibujo sobre la pantalla de la tableta
    void Caja(float x, float y, float w, float h, const FLinearColor& c);
    void Marco(float x, float y, float w, float h, const FLinearColor& c, float borde = 1.5f);
    void Txt(float x, float y, float w, float h, const FString& s, int tam, const FLinearColor& c, bool negrita = false, int ajuste = 0);
    float Parrafo(float x, float y, float w, const FString& s, int tam, const FLinearColor& c, bool negrita = false, bool dibujar = true);
    bool Sobre(float x, float y, float w, float h) const;
    bool Pulsa(float x, float y, float w, float h);
    bool Boton(float x, float y, float w, float h, const FString& s, const FLinearColor& c, bool lleno = true, bool activo = true);
    void Pastilla(float x, float y, float w, float h, const FString& s, const FLinearColor& c);
    void Interfaz();
    void Encargos();
    void Detalle(int i);
    void Progreso();
};
