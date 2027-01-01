// Tablet de operaciones de la Sala 0: se mira de cerca, E la usa y el ratón mueve un puntero por la pantalla.
#pragma once
#include "CoreMinimal.h"
#include "UObject/StrongObjectPtr.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Fonts/SlateFontInfo.h"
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
    virtual ~FTablero() { Aclarar(0); }
    bool Preparar(AExplorador& yo);
    void Actualizar(AExplorador& yo, float dt);          // mandos, cámara y redibujo
    virtual void Dibujar(AExplorador& yo, APantalla& p);         // los rótulos sobre la imagen del juego
    bool Ocupado() const { return usando || t > 0; }
    void Usar(AExplorador& yo) { Entrar(yo); }
    void Soltar(AExplorador& yo) { Salir(yo); }
    FVector2D puntero = FVector2D(-99, -99);
    bool clic = false;
    bool manual = false;                                  // una prueba lleva el puntero

    U::V3 Centro() const { return origen + (ejeU + ejeV) * .5f; }

protected:
    // Lo que cambia de una pantalla a otra (la terminal de la tienda hereda de esta).
    int anchoPx = 1024, altoPx = 640;
    float cerca = .72f;                                   // a qué distancia se pone la cámara
    FLinearColor fondo;
    bool Montar(AExplorador& yo, const TSharedPtr<class FJsonObject>& c, class AActor* a);
    virtual bool Mirando(AExplorador& yo) const;
    virtual void Interfaz();
    virtual void Teclas(AExplorador& yo) {}
    virtual bool Escribiendo() const { return false; }      // con esto la E es una letra, no salir
    float brillo = -1;                                    // el de la pantalla; negativo, el del material
    FSlateFontInfo Letra(int px, bool negrita) const;
    FVector2D Medida(const FString& s, int px, bool negrita) const;
    const TCHAR* cristal = TEXT("/Game/BG/Materiales/M_Pantalla.M_Pantalla");
    const TCHAR* tipo = TEXT("/Engine/EngineFonts/Roboto.Roboto");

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

    TObjectPtr<UMaterialInstanceDynamic> nitida;         // lo sujetan las capas
    TArray<TWeakObjectPtr<class UPrimitiveComponent>> capas;
    bool entera = false;
    void Aclarar(float cuanto);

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
    void Encargos();
    void Detalle(int i);
    void Progreso();
};
