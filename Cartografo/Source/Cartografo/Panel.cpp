#include "Panel.h"
#include "Explorador.h"
#include "Juego.h"
#include "Pantalla.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"

using U::V3;

namespace
{
    constexpr float Ancho = 380;
    struct FFila { int tipo; int lugar; FString texto, clave; float alto; };   // 0 nivel, 1 grupo, 2 lugar
}

void FPanel::Alternar(AExplorador& yo)
{
    if (abierto) { Cerrar(yo); return; }
    abierto = true;
    yo.mandosQuietos = true;
    yo.Pausa(false);
    if (APlayerController* pc = Cast<APlayerController>(yo.GetController()))
    {
        pc->bShowMouseCursor = true;
        FInputModeGameAndUI m;
        m.SetHideCursorDuringCapture(false);
        pc->SetInputMode(m);
    }
}

void FPanel::Cerrar(AExplorador& yo)
{
    abierto = false;
    yo.mandosQuietos = false;
    yo.Pausa(false);
}

void FPanel::Dibujar(AExplorador& yo, APantalla& p)
{
    TArray<TSharedPtr<FJsonObject>> datos = yo.juego->Componentes(TEXT("PanelTP"));
    if (datos.Num() == 0) return;
    const TArray<TSharedPtr<FJsonValue>>& lugares = J::O(datos[0], TEXT("campos"))->GetArrayField(TEXT("lugares"));
    auto Campo = [&](int i, const TCHAR* k) { return lugares[i]->AsObject()->GetStringField(k); };
    auto Nombre = [&](int i) { return Campo(i, TEXT("nivel")) + TEXT("  ·  ") + Campo(i, TEXT("grupo")) + TEXT("  ·  ") + Campo(i, TEXT("nombre")); };
    const double ahora = yo.GetWorld()->GetRealTimeSeconds();
    if (!abierto)
    {
        if (actual >= 0 && ahora < avisoHasta) p.Texto(16, 12, Nombre(actual), FLinearColor(1, .86f, .45f), 1.2f);
        return;
    }

    TArray<FFila> filas;
    TArray<FString> niveles;
    for (int i = 0; i < lugares.Num(); i++) niveles.AddUnique(Campo(i, TEXT("nivel")));
    for (const FString& n : niveles)
    {
        filas.Add({ 0, -1, n.ToUpper(), n, 30 });
        TArray<FString> grupos;
        for (int i = 0; i < lugares.Num(); i++) if (Campo(i, TEXT("nivel")) == n) grupos.AddUnique(Campo(i, TEXT("grupo")));
        for (const FString& g : grupos)
        {
            const FString clave = n + TEXT("/") + g;
            TArray<int> suyos;
            for (int i = 0; i < lugares.Num(); i++) if (Campo(i, TEXT("nivel")) == n && Campo(i, TEXT("grupo")) == g) suyos.Add(i);
            const bool visto = desplegados.Contains(clave);
            filas.Add({ 1, -1, FString::Printf(TEXT("%s  %s   (%d)"), visto ? TEXT("-") : TEXT("+"), *g, suyos.Num()), clave, 30 });
            if (visto) for (int i : suyos) filas.Add({ 2, i, Campo(i, TEXT("nombre")), clave, 25 });
        }
    }

    const float x = p.Ancho() - Ancho - 10, alto = p.Alto() - 20;
    p.Caja(x, 10, Ancho, alto, FLinearColor(0, 0, 0, .88f));
    p.Texto(x + 12, 18, TEXT("Ir a un lugar"), FLinearColor::White, 1.3f);
    p.Texto(x + 12, 40, TEXT("F9 o Esc cierran. La rueda desplaza la lista."));
    if (actual >= 0) p.Texto(x + 12, 56, TEXT("Último: ") + Campo(actual, TEXT("nombre")));

    if (p.Boton(x + 12, 76, Ancho - 24, 30, yo.Volando() ? TEXT("[x] Volar y atravesar paredes  (F10)") : TEXT("[  ] Volar y atravesar paredes  (F10)")))
    {
        yo.Volar(!yo.Volando());
        if (yo.Volando()) { Cerrar(yo); return; }
    }
    const float arriba = 114, abajo = 10 + alto - 8;
    float total = 0;
    for (const FFila& f : filas) total += f.alto;
    if (const APlayerController* pc = Cast<APlayerController>(yo.GetController()))
    {
        if (pc->WasInputKeyJustPressed(EKeys::MouseScrollDown)) rodado += 75;
        if (pc->WasInputKeyJustPressed(EKeys::MouseScrollUp)) rodado -= 75;
    }
    rodado = FMath::Clamp(rodado, 0.f, FMath::Max(0.f, total - (abajo - arriba)));
    float y = arriba - rodado;
    for (const FFila& f : filas)
    {
        const float fy = y;
        y += f.alto;
        if (fy < arriba - 1 || fy + f.alto > abajo) continue;
        if (f.tipo == 0) { p.Texto(x + 12, fy + 8, f.texto, FLinearColor(1, .86f, .45f), 1.1f); continue; }
        if (f.tipo == 1)
        {
            if (p.Boton(x + 12, fy + 1, Ancho - 24, 28, f.texto)) { if (!desplegados.Remove(f.clave)) desplegados.Add(f.clave); }
            continue;
        }
        if (p.Boton(x + 34, fy + 1, Ancho - 46, 23, f.texto))
        {
            TSharedPtr<FJsonObject> l = lugares[f.lugar]->AsObject();
            Cerrar(yo);
            yo.Trasladar(J::V(l, TEXT("pie")) + V3::up() * .05f, U::Q::Euler(0, J::N(l, TEXT("rumbo")), 0));
            yo.Cabecear(J::N(l, TEXT("cabeceo")));
            actual = f.lugar;
            avisoHasta = ahora + 4;
        }
    }
}
