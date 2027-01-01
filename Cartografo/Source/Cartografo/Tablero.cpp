#include "Tablero.h"
#include "Explorador.h"
#include "Juego.h"
#include "Misiones.h"
#include "Pantalla.h"
#include "Fisica.h"
#include "Camera/CameraComponent.h"
#include "CanvasItem.h"
#include "Components/PrimitiveComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"

using U::V3;
using U::Q;

namespace
{
    constexpr int ANCHO = 1024, ALTO = 640;
    constexpr float Alcance = 2.4f, Duracion = .38f;
    // Colores como en la interfaz original (sRGB).
    FLinearColor S(float r, float g, float b, float a = 1) { FLinearColor c = FLinearColor::FromSRGBColor(FColor(uint8(r * 255), uint8(g * 255), uint8(b * 255))); c.A = a; return c; }
    const FLinearColor Fondo = S(.035f, .06f, .1f), Barra = S(.055f, .1f, .16f), Panel = S(.05f, .09f, .145f),
        Texto1 = S(.9f, .93f, .97f), Texto2 = S(.62f, .7f, .8f), Texto3 = S(.42f, .5f, .6f),
        Azul = S(.24f, .48f, .82f), Verde = S(.43f, .78f, .59f), Ambar = S(.9f, .74f, .35f), Rojo = S(.88f, .43f, .37f);
    FLinearColor A(const FLinearColor& c, float a) { FLinearColor r = c; r.A = a; return r; }

    FString Dif(const FString& d) { return d == TEXT("Facil") ? TEXT("Fácil") : d == TEXT("Dificil") ? TEXT("Difícil") : *d; }
    FLinearColor ColorDif(const FString& d) { return d == TEXT("Facil") ? Verde : d == TEXT("Media") ? Ambar : Rojo; }
    const TCHAR* Filtros[] = { TEXT("Todas"), TEXT("Facil"), TEXT("Media"), TEXT("Dificil") };

}

// El lienzo solo pinta letras que vengan de un UFont: las de la interfaz de Slate las descarta sin avisar.
FSlateFontInfo FTablero::Letra(int px, bool negrita) const
{
    static TMap<FString, TWeakObjectPtr<const UObject>> letras;
    TWeakObjectPtr<const UObject>& f = letras.FindOrAdd(tipo);
    if (!f.IsValid()) f = LoadObject<UObject>(nullptr, tipo);
    return FSlateFontInfo(f.Get(), FMath::Max(1, FMath::RoundToInt(px * .75f)), negrita ? TEXT("Bold") : TEXT("Regular"));
}

FVector2D FTablero::Medida(const FString& s, int px, bool negrita) const
{
    return FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(s, Letra(px, negrita)));
}

bool FTablero::Preparar(AExplorador& yo)
{
    TArray<TSharedPtr<FJsonObject>> datos = yo.juego->Componentes(TEXT("Tablero"));
    if (datos.Num() == 0) return false;
    fondo = Fondo;
    return Montar(yo, J::O(datos[0], TEXT("campos")), yo.juego->Por(int32(J::N(datos[0], TEXT("id")))));
}

bool FTablero::Montar(AExplorador& yo, const TSharedPtr<FJsonObject>& c, AActor* a)
{
    origen = J::V(c, TEXT("origen"));
    ejeU = J::V(c, TEXT("ejeU"));
    ejeV = J::V(c, TEXT("ejeV"));
    normal = J::V(c, TEXT("normal"));
    yo_ = &yo;
    UMaterialInterface* base = LoadObject<UMaterialInterface>(nullptr, cristal);
    if (!a || !base) { UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin tableta")); return false; }
    rt = TStrongObjectPtr<UTextureRenderTarget2D>(UKismetRenderingLibrary::CreateRenderTarget2D(&yo, anchoPx, altoPx, RTF_RGBA8_SRGB));
    UMaterialInstanceDynamic* m = UMaterialInstanceDynamic::Create(base, &yo);
    m->SetTextureParameterValue(TEXT("Tex"), rt.Get());
    if (brillo >= 0) m->SetScalarParameterValue(TEXT("Brillo"), brillo);
    TArray<UStaticMeshComponent*> mallas;
    a->GetComponents(mallas);
    for (UStaticMeshComponent* s : mallas)
        for (int i = 0; i < s->GetNumMaterials(); i++) s->SetMaterial(i, m);

    // Encima va la misma imagen en una pasada posterior al suavizado temporal, que mezcla fotogramas
    // y deja estelas en todo lo que cambia dentro de la pantalla. Solo se ve con la cámara delante.
    if (UMaterialInterface* clara = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/BG/Materiales/M_PantallaNitida.M_PantallaNitida")))
    {
        float luz = brillo;
        if (luz < 0) base->GetScalarParameterValue(FName(TEXT("Brillo")), luz);
        nitida = UMaterialInstanceDynamic::Create(clara, &yo);
        nitida->SetTextureParameterValue(TEXT("Tex"), rt.Get());
        nitida->SetScalarParameterValue(TEXT("Brillo"), luz);
        for (UStaticMeshComponent* s : mallas)
        {
            UStaticMeshComponent* k = NewObject<UStaticMeshComponent>(a);
            k->SetMobility(s->Mobility);
            k->SetForceDisableNanite(true);
            k->SetStaticMesh(s->GetStaticMesh());
            k->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            k->SetCastShadow(false);
            for (int i = 0; i < k->GetNumMaterials(); i++) k->SetMaterial(i, nitida);
            k->SetupAttachment(s);
            k->SetVisibility(false);
            k->RegisterComponent();
            capas.Add(k);
        }
    }
    else UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin material de pantalla nítida"));
    return true;
}

void FTablero::Sonar(const TCHAR* clip)
{
    if (yo_ && yo_->juego) yo_->juego->SonarEn(clip, Centro(), .32f, 1.5f, 20);
}

void FTablero::Actualizar(AExplorador& yo, float dt)
{
    if (!rt) return;
    ahora = yo.GetWorld()->GetRealTimeSeconds();
    if (!usando && t <= 0)
    {
        enfoque = false;
        if (!yo.mandosQuietos && !yo.EnPausa())
        {
            enfoque = Mirando(yo);
        }
        if (enfoque && yo.Pulsada(EKeys::E)) Entrar(yo);
    }
    else
    {
        t = U::MoveTowards(t, usando ? 1.f : 0.f, dt / Duracion);
        const float s = U::SmoothStep(0, 1, t);
        const V3 de = camPos, a = Centro() + normal * cerca;
        const V3 pos = U::Lerp(de, a, s);
        const Q giro = U::Slerp(camRot, U::LookRotation(-normal, ejeV.normalized()), s);
        yo.camara->SetWorldLocationAndRotation(U::A(pos), U::A(giro));
        Aclarar(U::Clamp01((t - .8f) / .2f));
        if (!usando && t <= 0) { Terminar(yo); return; }
        if (usando && !manual)
        {
            if ((yo.Pulsada(EKeys::E) && !Escribiendo()) || yo.Pulsada(EKeys::Escape) || yo.Pulsada(EKeys::RightMouseButton)) { Salir(yo); return; }
            puntero = FVector2D(-99, -99);
            APlayerController* pc = Cast<APlayerController>(yo.GetController());
            FVector desde, dir;
            float x = 0, y = 0;
            if (t > .85f && pc && pc->GetMousePosition(x, y) && pc->DeprojectScreenPositionToWorld(x, y, desde, dir))
            {
                const V3 o = U::De(desde), d = U::Inverse(Q()) * V3(float(dir.Y), float(dir.Z), float(dir.X));
                const float den = U::Dot(d, normal);
                if (den < -1e-4f)
                {
                    const V3 p = o + d * (U::Dot(origen - o, normal) / den) - origen;
                    puntero = FVector2D(U::Dot(p, ejeU) / ejeU.sqrMagnitude() * anchoPx, (1 - U::Dot(p, ejeV) / ejeV.sqrMagnitude()) * altoPx);
                }
            }
            if (yo.Pulsada(EKeys::LeftMouseButton)) clic = true;
            if (yo.Pulsada(EKeys::MouseScrollUp)) rueda += 1;
            if (yo.Pulsada(EKeys::MouseScrollDown)) rueda -= 1;
            Teclas(yo);
        }
        if (usando) sucio = true;
    }
    if (sucio || ahora >= repintar)
    {
        repintar = ahora + .5f;
        sucio = false;
        Pintar(yo);
        clic = false;
        rueda = 0;
    }
}

bool FTablero::Mirando(AExplorador& yo) const
{
    const V3 ojos = yo.OjosMundo();
    Fisica::Golpe h;
    return Fisica::Raycast(yo.GetWorld(), ojos, yo.MiradaMundo() * V3::forward(), Alcance, h, &yo) &&
        h.Nombre().StartsWith(TEXT("Tablero")) && U::Dot(ojos - Centro(), normal) > 0;
}

void FTablero::Entrar(AExplorador& yo)
{
    usando = true;
    confirmar = false;
    camPos = U::De(yo.camara->GetComponentLocation());
    camRot = yo.MiradaMundo();
    yo.camaraAjena = true;
    yo.mandosQuietos = true;
    ocultos.Reset();
    TArray<UPrimitiveComponent*> mios;
    yo.GetComponents(mios);
    for (UPrimitiveComponent* c : mios) if (c->IsVisible()) { c->SetVisibility(false); ocultos.Add(c); }
    if (APlayerController* pc = Cast<APlayerController>(yo.GetController()))
    {
        pc->bShowMouseCursor = true;
        FInputModeGameAndUI m;
        m.SetHideCursorDuringCapture(true);
        pc->SetInputMode(m);
        pc->CurrentMouseCursor = EMouseCursor::None;
    }
    if (seleccion < 0 && yo.misiones && yo.misiones->activa >= 0) seleccion = yo.misiones->activa;
    Sonar(TEXT("tic"));
}

void FTablero::Salir(AExplorador& yo)
{
    usando = false;
    camPos = yo.OjosMundo();
    camRot = yo.MiradaMundo();
    puntero = FVector2D(-99, -99);
}

void FTablero::Aclarar(float cuanto)
{
    if (!nitida) return;
    nitida->SetScalarParameterValue(TEXT("Tapa"), cuanto);
    for (TWeakObjectPtr<UPrimitiveComponent>& c : capas) if (c.IsValid() && c->IsVisible() != (cuanto > 0)) c->SetVisibility(cuanto > 0);
    // Esa pasada va a la resolución interna, que suele ser menor que la de la ventana.
    IConsoleVariable* v = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));
    if (v && entera != (cuanto > 0))
    {
        entera = cuanto > 0;
        if (entera) v->Set(100.f, ECVF_SetByCode); else v->Unset(ECVF_SetByCode);
    }
}

void FTablero::Terminar(AExplorador& yo)
{
    Aclarar(0);
    for (TWeakObjectPtr<UPrimitiveComponent>& c : ocultos) if (c.IsValid()) c->SetVisibility(true);
    ocultos.Reset();
    yo.camaraAjena = false;
    yo.mandosQuietos = false;
    if (APlayerController* pc = Cast<APlayerController>(yo.GetController())) pc->CurrentMouseCursor = EMouseCursor::Default;
    yo.Pausa(false);
    sucio = true;
}

void FTablero::Dibujar(AExplorador& yo, APantalla& g)
{
    if (enfoque && !usando && t <= 0) g.Cartel(g.Ancho() * .5f - 80, g.Alto() * .72f, 160, 26, TEXT("E   Usar tablero"));
    else if (usando && t >= 1)
    {
        const FString s = TEXT("Clic  seleccionar      Rueda  desplazar      E / Esc  salir");
        g.Texto(g.Ancho() * .5f - g.AnchoTexto(s) / 2, g.Alto() - 34, s, FLinearColor(1, 1, 1, .55f));
    }
}

// ---------------------------------------------------------------- dibujo
void FTablero::Pintar(AExplorador& yo)
{
    UKismetRenderingLibrary::ClearRenderTarget2D(&yo, rt.Get(), fondo);
    FVector2D medida;
    FDrawToRenderTargetContext contexto;
    UKismetRenderingLibrary::BeginDrawCanvasToRenderTarget(&yo, rt.Get(), lienzo, medida, contexto);
    if (lienzo) Interfaz();
    UKismetRenderingLibrary::EndDrawCanvasToRenderTarget(&yo, contexto);
    lienzo = nullptr;
}

void FTablero::Caja(float x, float y, float w, float h, const FLinearColor& c)
{
    FCanvasTileItem item(FVector2D(x + desplaz.X, y + desplaz.Y), FVector2D(w, h), c);
    item.BlendMode = SE_BLEND_Translucent;
    lienzo->DrawItem(item);
}

void FTablero::Marco(float x, float y, float w, float h, const FLinearColor& c, float borde)
{
    Caja(x, y, w, borde, c);
    Caja(x, y + h - borde, w, borde, c);
    Caja(x, y, borde, h, c);
    Caja(x + w - borde, y, borde, h, c);
}

// ajuste: 0 izquierda, 1 centrado, 2 derecha; siempre centrado en vertical.
void FTablero::Txt(float x, float y, float w, float h, const FString& s, int tam, const FLinearColor& c, bool negrita, int ajuste)
{
    const FVector2D m = Medida(s, tam, negrita);
    const float px = ajuste == 0 ? x : ajuste == 1 ? x + (w - float(m.X)) / 2 : x + w - float(m.X);
    FCanvasTextItem item(FVector2D(px + desplaz.X, y + (h - m.Y) / 2 + desplaz.Y), FText::FromString(s), Letra(tam, negrita), c);
    item.BlendMode = SE_BLEND_Translucent;
    lienzo->DrawItem(item);
}

// Texto en varias líneas; devuelve el alto que ocupa.
float FTablero::Parrafo(float x, float y, float w, const FString& s, int tam, const FLinearColor& c, bool negrita, bool dibujar)
{
    TArray<FString> palabras, lineas;
    s.ParseIntoArray(palabras, TEXT(" "));
    FString linea;
    for (const FString& p : palabras)
    {
        const FString prueba = linea.IsEmpty() ? p : linea + TEXT(" ") + p;
        if (!linea.IsEmpty() && Medida(prueba, tam, negrita).X > w) { lineas.Add(linea); linea = p; }
        else linea = prueba;
    }
    if (!linea.IsEmpty()) lineas.Add(linea);
    const float alto = tam * 1.3f;
    if (dibujar) for (int i = 0; i < lineas.Num(); i++) Txt(x, y + i * alto, w, alto, lineas[i], tam, c, negrita);
    return lineas.Num() * alto;
}

bool FTablero::Sobre(float x, float y, float w, float h) const
{
    const FVector2D p = puntero - desplaz;
    return usando && p.X >= x && p.X <= x + w && p.Y >= y && p.Y <= y + h;
}

bool FTablero::Pulsa(float x, float y, float w, float h)
{
    if (!Sobre(x, y, w, h) || !clic) return false;
    clic = false;
    Sonar(TEXT("tic"));
    return true;
}

bool FTablero::Boton(float x, float y, float w, float h, const FString& s, const FLinearColor& c, bool lleno, bool activo)
{
    const bool encima = activo && Sobre(x, y, w, h);
    if (lleno) Caja(x, y, w, h, activo ? FMath::Lerp(c, FLinearColor::White, encima ? .14f : 0.f) : A(c, .25f));
    else { Caja(x, y, w, h, A(c, encima ? .16f : .06f)); Marco(x, y, w, h, c); }
    Txt(x, y, w, h, s, 15, lleno ? FLinearColor::White : c, true, 1);
    return activo && Pulsa(x, y, w, h);
}

void FTablero::Pastilla(float x, float y, float w, float h, const FString& s, const FLinearColor& c)
{
    Marco(x, y, w, h, c);
    Txt(x, y, w, h, s, 13, c, false, 1);
}

void FTablero::Interfaz()
{
    AExplorador& yo = *yo_;
    Caja(0, 0, ANCHO, 52, Barra);
    Caja(0, 52, ANCHO, 1, S(.2f, .32f, .48f, .6f));
    Txt(24, 0, 360, 52, TEXT("CARTÓGRAFO · OPERACIONES"), 19, S(.6f, .76f, .94f), true);
    const TCHAR* pes[] = { TEXT("ENCARGOS"), TEXT("PROGRESO") };
    for (int i = 0; i < 2; i++)
    {
        const float x = 430 + i * 140.f;
        const bool encima = Sobre(x, 8, 130, 36);
        if (encima && pestana != i) Caja(x, 8, 130, 36, FLinearColor(1, 1, 1, .05f));
        Txt(x, 8, 130, 36, pes[i], 15, pestana == i ? Texto1 : encima ? Texto2 : Texto3, true, 1);
        if (pestana == i) Caja(x + 20, 49, 90, 3, Azul);
        if (Pulsa(x, 8, 130, 36)) { pestana = i; confirmar = false; }
    }
    Txt(ANCHO - 224, 0, 200, 52, TEXT("NIVEL 0  ·  ") + FDateTime::Now().ToString(TEXT("%H:%M")), 15, Verde, false, 2);

    if (!yo.misiones || yo.misiones->lista.Num() == 0) Txt(0, 52, ANCHO, 560, TEXT("Conectando…"), 22, Texto2, false, 1);
    else if (pestana == 0) Encargos();
    else Progreso();

    Txt(24, ALTO - 30, ANCHO - 48, 24, usando ? TEXT("Toca un encargo para ver el detalle") : TEXT("Acércate y pulsa E para usar el tablero"), 13, Texto3);
    if (!aviso.IsEmpty() && ahora < avisoHasta)
    {
        const float x = ANCHO * .5f - 170, y = ALTO - 82;
        Caja(x, y, 340, 40, S(.08f, .16f, .25f, .96f));
        Marco(x, y, 340, 40, Verde);
        Txt(x, y, 340, 40, aviso, 16, Texto1, true, 1);
    }
    if (usando && puntero.X > -50)
    {
        Caja(float(puntero.X) - 9, float(puntero.Y) - 9, 18, 18, FLinearColor(0, 0, 0, .35f));
        Marco(float(puntero.X) - 7, float(puntero.Y) - 7, 14, 14, FLinearColor(1, 1, 1, .9f), 2.5f);
    }
}

void FTablero::Encargos()
{
    FMisiones& mis = *yo_->misiones;
    const TArray<FMision>& lista = mis.lista;
    for (int i = 0; i < 4; i++)
    {
        const float x = 24 + i * 98.f;
        const bool sel = filtro == i;
        const FLinearColor c = i == 0 ? Texto2 : ColorDif(Filtros[i]);
        if (sel) Caja(x, 66, 90, 28, A(c, .18f));
        Marco(x, 66, 90, 28, sel ? c : A(c, Sobre(x, 66, 90, 28) ? .8f : .4f));
        Txt(x, 66, 90, 28, i == 0 ? FString(TEXT("Todas")) : Dif(Filtros[i]), 13, sel ? Texto1 : c, sel, 1);
        if (Pulsa(x, 66, 90, 28)) { filtro = i; scroll = 0; }
    }
    Txt(420, 66, 180, 28, FString::Printf(TEXT("%d / %d completados"), mis.Completadas(), lista.Num()), 14, Texto2, false, 2);

    TArray<int> vis;
    for (int i = 0; i < lista.Num(); i++) if (filtro == 0 || lista[i].dificultad == Filtros[filtro]) vis.Add(i);
    if (seleccion < 0) seleccion = mis.activa >= 0 ? mis.activa : vis.Num() ? vis[0] : -1;
    constexpr float ax = 24, ay = 104, aw = 580, ah = 470, alto = 54, hueco = 6;
    const float total = vis.Num() * (alto + hueco) - hueco, maximo = FMath::Max(0.f, total - ah);
    if (rueda != 0 && Sobre(ax, ay, aw, ah)) scroll -= rueda * 42;
    scroll = FMath::Clamp(scroll, 0.f, maximo);
    for (int k = 0; k < vis.Num(); k++)
    {
        const int i = vis[k];
        const FMision& m = lista[i];
        const float y = ay + k * (alto + hueco) - scroll, x = ax, w = aw - 12;
        if (y < ay - 1 || y + alto > ay + ah + 1) continue;              // sin recorte: solo las filas enteras
        const bool sel = i == seleccion, encima = Sobre(x, y, w, alto), hecha = mis.Completada(i), activa = mis.activa == i;
        Caja(x, y, w, alto, sel ? S(.11f, .19f, .3f) : encima ? S(.08f, .14f, .22f) : S(.06f, .105f, .165f));
        if (sel) Marco(x, y, w, alto, S(.35f, .56f, .85f));
        if (hecha || activa) Caja(x + 6, y + 10, 4, alto - 20, hecha ? Verde : Ambar);
        Txt(x + 20, y + 5, 200, 18, m.id, 12, Texto3);
        Txt(x + 20, y + 22, 360, 26, m.titulo, 17, hecha ? Texto2 : Texto1, sel);
        if (hecha) Txt(x + w - 230, y, 120, alto, TEXT("COMPLETADO"), 11, Verde, true, 2);
        else if (activa) Txt(x + w - 230, y, 120, alto, TEXT("EN CURSO"), 11, Ambar, true, 2);
        Pastilla(x + w - 98, y + 15, 84, 24, Dif(m.dificultad), ColorDif(m.dificultad));
        if (encima && clic) { clic = false; seleccion = i; confirmar = false; Sonar(TEXT("tic")); }
    }
    if (maximo > 0)
    {
        const float bh = ah * ah / total;
        Caja(ax + aw - 5, ay, 4, ah, FLinearColor(1, 1, 1, .05f));
        Caja(ax + aw - 5, ay + (ah - bh) * scroll / maximo, 4, bh, S(.5f, .65f, .85f, .6f));
    }
    if (lista.IsValidIndex(seleccion)) Detalle(seleccion);
}

void FTablero::Detalle(int i)
{
    FMisiones& mis = *yo_->misiones;
    const FMision& m = mis.lista[i];
    constexpr float px = 624, py = 66, pw = 376, ph = 508;
    Caja(px, py, pw, ph, Panel);
    const float x = px + 20, w = pw - 40;
    float y = py + 16;
    Txt(x, y, w, 18, TEXT("DETALLE DEL ENCARGO"), 12, Texto3, true);
    y += 24;
    y += Parrafo(x, y, w, m.titulo, 22, Texto1, true) + 8;
    Pastilla(x, y, 84, 24, Dif(m.dificultad), ColorDif(m.dificultad));
    Txt(x + 96, y, 200, 24, m.tipo, 14, Texto2);
    y += 36;
    y += Parrafo(x, y, w, m.briefing, 15, S(.76f, .82f, .9f)) + 14;
    if (m.sinCorrer || m.sinLinterna)
    {
        float qx = x;
        if (m.sinCorrer) { Pastilla(qx, y, 110, 24, TEXT("Sin correr"), Rojo); qx += 118; }
        if (m.sinLinterna) Pastilla(qx, y, 120, 24, TEXT("Sin linterna"), Rojo);
        y += 36;
    }
    const bool hecha = mis.Completada(i), activa = mis.activa == i;
    if (activa)
    {
        Txt(x, y, w, 18, TEXT("SEGUIMIENTO"), 12, Texto3, true);
        y += 24;
        for (int k = 0; k <= FMath::Min(mis.pasoActual, mis.pasos.Num() - 1) && y < py + ph - 110; k++)
        {
            const bool hecho = k < mis.pasoActual;
            if (hecho) Caja(x + 2, y + 6, 10, 10, Verde); else Marco(x + 2, y + 6, 10, 10, Ambar, 2);
            y += Parrafo(x + 22, y, w - 24, mis.pasos[k].texto, 14, hecho ? Texto3 : Texto1, !hecho) + 8;
        }
        const int resto = mis.pasos.Num() - mis.pasoActual - 1;
        if (resto > 0) Txt(x + 22, y, w - 24, 20, resto == 1 ? FString(TEXT("Queda 1 paso más")) : FString::Printf(TEXT("Quedan %d pasos más"), resto), 13, Texto3);
    }
    const float by = py + ph - 62;
    if (hecha) Boton(x, by, w, 44, TEXT("ENCARGO COMPLETADO"), Verde, false, false);
    else if (activa)
    {
        if (!confirmar) { if (Boton(x, by, w, 44, TEXT("ABANDONAR ENCARGO"), Rojo, false)) confirmar = true; }
        else
        {
            Txt(x, by - 26, w, 22, TEXT("¿Abandonar? Se pierde el avance de este encargo."), 13, Rojo);
            if (Boton(x, by, w * .48f, 44, TEXT("SÍ, ABANDONAR"), Rojo)) { mis.Abandonar(); confirmar = false; aviso = TEXT("Encargo abandonado"); avisoHasta = ahora + 2.2f; }
            if (Boton(x + w * .52f, by, w * .48f, 44, TEXT("CANCELAR"), Texto2, false)) confirmar = false;
        }
    }
    else if (Boton(x, by, w, 44, mis.activa >= 0 ? TEXT("CAMBIAR A ESTE ENCARGO") : TEXT("ACEPTAR ENCARGO"), Azul))
    {
        mis.Aceptar(i);
        Sonar(TEXT("ok"));
        aviso = TEXT("Encargo aceptado: ") + m.id;
        avisoHasta = ahora + 2.2f;
    }
}

void FTablero::Progreso()
{
    FMisiones& mis = *yo_->misiones;
    const TArray<FMision>& lista = mis.lista;
    const int n = mis.Completadas();
    Caja(24, 66, 976, 508, Panel);
    Txt(56, 92, 300, 90, FString::Printf(TEXT("%d / %d"), n, lista.Num()), 64, Texto1, true);
    Txt(60, 176, 300, 22, TEXT("encargos completados en el Nivel 0"), 15, Texto2);
    Caja(60, 214, 420, 10, FLinearColor(1, 1, 1, .07f));
    if (n > 0) Caja(60, 214, 420.f * n / lista.Num(), 10, Verde);
    float y = 258;
    for (const TCHAR* d : { TEXT("Facil"), TEXT("Media"), TEXT("Dificil") })
    {
        int tot = 0, hech = 0;
        for (int i = 0; i < lista.Num(); i++) if (lista[i].dificultad == d) { tot++; if (mis.Completada(i)) hech++; }
        Txt(60, y, 100, 24, Dif(d), 16, ColorDif(d), true);
        Caja(170, y + 8, 250, 8, FLinearColor(1, 1, 1, .07f));
        if (hech > 0) Caja(170, y + 8, 250.f * hech / tot, 8, ColorDif(d));
        Txt(430, y, 60, 24, FString::Printf(TEXT("%d/%d"), hech, tot), 15, Texto2, false, 2);
        y += 40;
    }
    constexpr float ax = 540, ay = 92, aw = 430;
    Txt(ax, ay, aw, 20, TEXT("ENCARGO EN CURSO"), 12, Texto3, true);
    if (mis.activa < 0)
    {
        Parrafo(ax, ay + 30, aw, TEXT("Ninguno. Elige uno en la pestaña Encargos."), 17, Texto2);
        if (Boton(ax, ay + 96, 200, 40, TEXT("VER ENCARGOS"), Azul)) pestana = 0;
    }
    else
    {
        const FMision& m = lista[mis.activa];
        Txt(ax, ay + 26, aw, 30, m.id + TEXT("  ·  ") + m.titulo, 20, Texto1, true);
        Pastilla(ax, ay + 64, 84, 24, Dif(m.dificultad), ColorDif(m.dificultad));
        if (mis.pasoActual < mis.pasos.Num())
        {
            Txt(ax, ay + 104, aw, 20, FString::Printf(TEXT("Paso %d de %d"), mis.pasoActual + 1, mis.pasos.Num()), 13, Texto3);
            Parrafo(ax, ay + 126, aw, mis.pasos[mis.pasoActual].texto, 16, Texto1);
        }
        if (Boton(ax, ay + 214, 200, 40, TEXT("VER DETALLE"), Azul)) { pestana = 0; seleccion = mis.activa; filtro = 0; }
    }
    const float by = 66 + 508 - 64.f;
    if (!confirmar) { if (Boton(60, by, 260, 42, TEXT("BORRAR PROGRESO"), Texto3, false)) confirmar = true; }
    else
    {
        Txt(340, by, 330, 42, TEXT("¿Seguro? Se borran todos los encargos hechos."), 14, Rojo);
        if (Boton(680, by, 140, 42, TEXT("BORRAR"), Rojo)) { mis.Reiniciar(); confirmar = false; aviso = TEXT("Progreso borrado"); avisoHasta = ahora + 2.2f; }
        if (Boton(830, by, 140, 42, TEXT("CANCELAR"), Texto2, false)) confirmar = false;
    }
}
