// Lo que en Unity era OnGUI: cajas, textos, botones y barras dibujados cada fotograma.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "Pantalla.generated.h"

UCLASS()
class APantalla : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;

    float Ancho() const;
    float Alto() const;
    void Caja(float x, float y, float w, float h, const FLinearColor& color);
    void Texto(float x, float y, const FString& texto, const FLinearColor& color = FLinearColor::White, float escala = 1);
    float AnchoTexto(const FString& texto, float escala = 1) const;
    // Caja oscura con el texto centrado.
    void Cartel(float x, float y, float w, float h, const FString& texto);
    bool Boton(float x, float y, float w, float h, const FString& texto, bool activo = false);
    bool Deslizador(float x, float y, float w, float& valor, float minimo, float maximo);
    bool Encima(float x, float y, float w, float h) const;
    bool Clic() const { return clic; }

private:
    FVector2D raton = FVector2D(-1, -1);
    bool clic = false, apretado = false;
    float* arrastrando = nullptr;
};
