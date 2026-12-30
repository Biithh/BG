#include "Pantalla.h"
#include "Explorador.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "GameFramework/PlayerController.h"
#include "CanvasItem.h"

void APantalla::DrawHUD()
{
    Super::DrawHUD();
    if (!Canvas || !PlayerOwner) return;
    float x = 0, y = 0;
    raton = PlayerOwner->GetMousePosition(x, y) ? FVector2D(x, y) : FVector2D(-1, -1);
    bool ahora = PlayerOwner->IsInputKeyDown(EKeys::LeftMouseButton);
    clic = PlayerOwner->bShowMouseCursor && ahora && !apretado;
    apretado = ahora;
    if (!ahora) arrastrando = nullptr;
    if (AExplorador* e = Cast<AExplorador>(PlayerOwner->GetPawn())) e->Dibujar(*this);
}

float APantalla::Ancho() const { return Canvas ? Canvas->ClipX : 1600; }
float APantalla::Alto() const { return Canvas ? Canvas->ClipY : 900; }

void APantalla::Caja(float x, float y, float w, float h, const FLinearColor& color)
{
    FCanvasTileItem t(FVector2D(x, y), FVector2D(w, h), color);
    t.BlendMode = SE_BLEND_Translucent;
    Canvas->DrawItem(t);
}

void APantalla::Texto(float x, float y, const FString& texto, const FLinearColor& color, float escala)
{
    FCanvasTextItem t(FVector2D(x, y), FText::FromString(texto), GEngine->GetSmallFont(), color);
    t.Scale = FVector2D(escala, escala);
    Canvas->DrawItem(t);
}

float APantalla::AnchoTexto(const FString& texto, float escala) const
{
    float w = 0, h = 0;
    if (Canvas) Canvas->TextSize(GEngine->GetSmallFont(), texto, w, h, escala, escala);
    return w;
}

void APantalla::Cartel(float x, float y, float w, float h, const FString& texto)
{
    float ancho = FMath::Max(w, AnchoTexto(texto) + 20);
    x -= (ancho - w) / 2;
    Caja(x, y, ancho, h, FLinearColor(0, 0, 0, .65f));
    Texto(x + (ancho - AnchoTexto(texto)) / 2, y + h / 2 - 8, texto);
}

bool APantalla::Encima(float x, float y, float w, float h) const
{
    return raton.X >= x && raton.X <= x + w && raton.Y >= y && raton.Y <= y + h;
}

bool APantalla::Boton(float x, float y, float w, float h, const FString& texto, bool activo)
{
    bool sobre = Encima(x, y, w, h);
    Caja(x, y, w, h, activo ? FLinearColor(.25f, .2f, .09f, .95f) : sobre ? FLinearColor(.16f, .16f, .15f, .95f) : FLinearColor(.06f, .06f, .06f, .95f));
    Texto(x + (w - AnchoTexto(texto)) / 2, y + h / 2 - 8, texto);
    return sobre && clic;
}

bool APantalla::Deslizador(float x, float y, float w, float& valor, float minimo, float maximo)
{
    if (clic && Encima(x, y - 4, w, 20)) arrastrando = &valor;
    bool cambia = false;
    if (arrastrando == &valor && apretado)
    {
        float nuevo = minimo + (maximo - minimo) * FMath::Clamp(float(raton.X - x) / w, 0.f, 1.f);
        cambia = nuevo != valor;
        valor = nuevo;
    }
    Caja(x, y + 4, w, 4, FLinearColor(.15f, .15f, .15f, 1));
    float p = (valor - minimo) / (maximo - minimo);
    Caja(x + p * (w - 10), y, 10, 12, FLinearColor(.75f, .72f, .6f, 1));
    return cambia;
}
