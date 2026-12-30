#include "Tienda.h"
#include "Explorador.h"
#include "Juego.h"
#include "Pantalla.h"
#include "Fisica.h"
#include "EngineUtils.h"
#include "Engine/World.h"

using U::V3;
using U::Q;

namespace
{
    constexpr float Sube = 1.7f, Baja = 1.5f, Empuja = 1.3f, Respiro = .7f, Alcance = 2.3f;
    FLinearColor C(uint8 r, uint8 g, uint8 b, float a = 1) { FLinearColor c = FLinearColor::FromSRGBColor(FColor(r, g, b)); c.A = a; return c; }
    const FLinearColor Ambar = C(255, 176, 56), Tenue = C(196, 130, 42), Negro = C(14, 9, 3), Clara = C(255, 226, 170);
    // Créditos con su símbolo inventado.
    FString Precio(int n) { return FString::Printf(TEXT("%d cr"), n); }
}

bool FTienda::Preparar(AExplorador& yo)
{
    TArray<TSharedPtr<FJsonObject>> datos = yo.juego->Componentes(TEXT("Tienda"));
    if (datos.Num() == 0) return false;
    TSharedPtr<FJsonObject> c = J::O(datos[0], TEXT("campos"));
    AActor* pantalla = nullptr;
    for (TActorIterator<AActor> it(yo.GetWorld()); it; ++it)
        for (const FName& etiqueta : it->Tags)
        {
            const FString s = etiqueta.ToString();
            if (s == TEXT("terminal")) pantalla = *it;
            else if (s == TEXT("lama")) lamas.Add({ *it, U::De(it->GetActorLocation()) });
            else if (s == TEXT("paquete")) paquete = *it;
            else if (s.StartsWith(TEXT("piloto"))) { const int i = FCString::Atoi(*s.Mid(6)); if (i >= 0 && i < 3) pilotos[i] = *it; }
        }
    if (!pantalla || !paquete.IsValid() || lamas.Num() == 0) { UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin tienda")); return false; }
    dentro = J::V(c, TEXT("paqueteDentro"));
    fuera = J::V(c, TEXT("paqueteFuera"));
    maquina = J::V(c, TEXT("maquina"));
    codoY = float(c->GetArrayField(TEXT("codo"))[0]->AsNumber());
    codoR = float(c->GetArrayField(TEXT("codo"))[1]->AsNumber());
    saldo = int(J::N(c, TEXT("saldo")));
    for (const TSharedPtr<FJsonValue>& v : c->GetArrayField(TEXT("articulos")))
    {
        const TSharedPtr<FJsonObject> o = v->AsObject();
        articulos.Add({ o->GetStringField(TEXT("clave")), o->GetStringField(TEXT("nombre")), o->GetStringField(TEXT("texto")), int(J::N(o, TEXT("precio"))) });
    }
    anchoPx = 1024;
    altoPx = 768;
    cerca = .27f;
    fondo = Negro;
    tipo = TEXT("/Engine/EngineFonts/DroidSansMono.DroidSansMono");
    cristal = TEXT("/Game/BG/Materiales/M_Terminal.M_Terminal");
    Persiana();
    Luces();
    return Montar(yo, c, pantalla);
}

// ---------------------------------------------------------------- la compra
bool FTienda::Comprar(int i)
{
    if (!articulos.IsValidIndex(i)) return false;
    if (estado != EEstado::Reposo) { nota = TEXT("HAY UN PEDIDO PENDIENTE. RECÓJALO EN LA MÁQUINA."); return false; }
    if (saldo < articulos[i].precio) { nota = TEXT("SALDO INSUFICIENTE."); return false; }
    saldo -= articulos[i].precio;
    pedido = i;
    nota = TEXT("PEDIDO ACEPTADO. PULSE E Y RETÍRELO EN LA MÁQUINA.");
    Sonar(TEXT("ok"));
    Pasar(EEstado::Pedido);
    return true;
}

void FTienda::Pasar(EEstado a)
{
    estado = a;
    tiempo = 0;
    if (yo_)
    {
        if (a == EEstado::Abre || a == EEstado::Cierra) yo_->juego->SonarEn(TEXT("MaquinaPersiana"), maquina, .8f, 1.5f, 22, a == EEstado::Abre ? 1.f : 1.12f);
        else if (a == EEstado::Sale) yo_->juego->SonarEn(TEXT("MaquinaPaquete"), maquina, .75f, 1.5f, 18);
        else if (a == EEstado::Espera) yo_->juego->SonarEn(TEXT("MaquinaAviso"), maquina, .5f, 1.5f, 20);
        else if (a == EEstado::Reposo) yo_->juego->SonarEn(TEXT("MaquinaTope"), maquina, .8f, 1.5f, 22);
    }
    Luces();
}

bool FTienda::PaqueteALaVista() const { return paquete.IsValid() && !paquete->IsHidden(); }

// Rojo: cerrada. Ámbar: en marcha. Verde: se puede coger el pedido.
void FTienda::Luces()
{
    const int cual = estado == EEstado::Reposo ? 0 : estado == EEstado::Espera ? 2 : 1;
    for (int i = 0; i < 3; i++) if (pilotos[i].IsValid()) pilotos[i]->SetActorHiddenInGame(i != cual);
    if (paquete.IsValid()) paquete->SetActorHiddenInGame(estado == EEstado::Reposo || estado == EEstado::Cierra || estado == EEstado::Pedido);
}

// Cada lama sube por la guía y, al llegar arriba, dobla y se tumba bajo el techo de la máquina.
void FTienda::Persiana()
{
    float minimo = 1e9f, maximo = -1e9f;
    for (const FLama& l : lamas) { minimo = FMath::Min(minimo, l.sitio.y); maximo = FMath::Max(maximo, l.sitio.y); }
    const float recorrido = (maximo - minimo) * (1 + 1.f / FMath::Max(1, lamas.Num() - 1)) - .02f;
    for (const FLama& l : lamas)
    {
        if (!l.actor.IsValid()) continue;
        V3 p = l.sitio;
        p.y += recorrido * abierta;
        float giro = 0;
        const float pasa = p.y - codoY;
        if (pasa > 0)
        {
            giro = FMath::Min(pasa / codoR, PI / 2);
            p.y = codoY + codoR * FMath::Sin(giro);
            p.z -= codoR * (1 - FMath::Cos(giro)) + FMath::Max(0.f, pasa - codoR * PI / 2);
        }
        AJuego::Poner(l.actor.Get(), p, Q::Euler(-giro * U::Rad2Deg, 0, 0));
    }
}

void FTienda::Avanzar(AExplorador& yo, float dt)
{
    Actualizar(yo, dt);
    letrero = FMath::Max(0.f, letrero - dt);
    cogible = false;
    if (!Ocupado()) tiempo += dt;                             // no se pierde nada mientras se mira la pantalla
    switch (estado)
    {
    case EEstado::Pedido:
        if (!Ocupado() && tiempo > Respiro) Pasar(EEstado::Abre);
        break;
    case EEstado::Abre:
        fuerza = 0;
        abierta = U::SmoothStep(0, 1, tiempo / Sube);
        if (tiempo >= Sube) Pasar(EEstado::Sale);
        break;
    case EEstado::Sale:
        fuerza = U::SmoothStep(0, 1, tiempo / Empuja);
        if (tiempo >= Empuja) Pasar(EEstado::Espera);
        break;
    case EEstado::Espera:
    {
        const V3 ojos = yo.OjosMundo(), d = Paquete() - ojos, mira = yo.MiradaMundo() * V3::forward();
        const float lejos = U::Dot(d, mira);
        cogible = !Ocupado() && !yo.mandosQuietos && d.magnitude() < Alcance && lejos > 0 && (d - mira * lejos).magnitude() < .30f;
        if (cogible && yo.Pulsada(EKeys::E))
        {
            tengo.FindOrAdd(articulos[pedido].clave)++;
            cartel = TEXT("Has recibido:  ") + articulos[pedido].nombre;
            letrero = 4;
            pedido = -1;
            nota.Reset();
            cogible = false;
            yo.juego->Sonar(TEXT("Pisada_Roce1"), .6f);
            Pasar(EEstado::Cierra);
        }
        break;
    }
    case EEstado::Cierra:
        if (tiempo < .5f) break;                              // un respiro para apartar las manos
        abierta = 1 - U::SmoothStep(0, 1, (tiempo - .5f) / Baja);
        if (tiempo >= Baja + .5f) Pasar(EEstado::Reposo);
        break;
    default: break;
    }
    if (estado != EEstado::Reposo && estado != EEstado::Pedido) Persiana();
    if (paquete.IsValid() && (estado == EEstado::Abre || estado == EEstado::Sale || estado == EEstado::Espera)) AJuego::Poner(paquete.Get(), Paquete(), Q());
}

bool FTienda::Mirando(AExplorador& yo) const
{
    const V3 ojos = yo.OjosMundo(), mira = yo.MiradaMundo() * V3::forward();
    const float cae = U::Dot(mira, normal), frente = U::Dot(ojos - Centro(), normal);
    if (cae > -.15f || frente < .1f) return false;
    const float lejos = -frente / cae;
    if (lejos > Alcance) return false;
    const V3 p = ojos + mira * lejos - Centro();
    if (FMath::Abs(U::Dot(p, ejeU.normalized())) > .30f || p.y > .26f || p.y < -.50f) return false;      // monitor, caja y teclado
    Fisica::Golpe h;
    return !Fisica::Raycast(yo.GetWorld(), ojos, mira, lejos, h, &yo) || h.distance > lejos - .45f;
}

void FTienda::Dibujar(AExplorador& yo, APantalla& g)
{
    const float x = g.Ancho() * .5f, y = g.Alto() * .72f;
    if (cogible) g.Cartel(x - 85, y, 170, 26, TEXT("E   Coger el paquete"));
    else if (enfoque && !usando && t <= 0) g.Cartel(x - 90, y, 180, 26, TEXT("E   Usar el ordenador"));
    else if (usando && t >= 1)
    {
        const FString s = TEXT("Clic o Intro  comprar      Flechas  elegir      E / Esc  levantarse");
        g.Texto(x - g.AnchoTexto(s) / 2, g.Alto() - 34, s, FLinearColor(1, 1, 1, .55f));
    }
    if (letrero > 0) g.Cartel(x - 130, g.Alto() * .22f, 260, 32, cartel);
}

// ---------------------------------------------------------------- la pantalla
void FTienda::Teclas(AExplorador& yo)
{
    const int n = articulos.Num();
    if (n == 0) return;
    if (yo.Pulsada(EKeys::Down)) { elegido = (elegido + 1) % n; Sonar(TEXT("tic")); }
    if (yo.Pulsada(EKeys::Up)) { elegido = (elegido + n - 1) % n; Sonar(TEXT("tic")); }
    if (yo.Pulsada(EKeys::Enter)) Comprar(elegido);
}

void FTienda::Interfaz()
{
    const float W = anchoPx, H = altoPx, m = 44;
    // Cabecera en negativo, como los programas de texto de la época.
    Caja(m, 34, W - 2 * m, 52, Ambar);
    Txt(m + 16, 34, 700, 52, TEXT("TIENDA / SUMINISTROS"), 30, Negro);
    Txt(W - m - 336, 34, 320, 52, TEXT("TERMINAL 01"), 26, Negro, false, 2);
    Txt(m, 100, 560, 40, TEXT("PROYECTO UMBRAL"), 24, Tenue);
    Txt(W - m - 460, 100, 460, 40, TEXT("SALDO  ") + Precio(saldo), 28, Clara, false, 2);

    Txt(m + 16, 152, 400, 34, TEXT("ARTÍCULO"), 22, Tenue);
    Txt(560, 152, 170, 34, TEXT("TIENES"), 22, Tenue, false, 2);
    Txt(W - m - 216, 152, 200, 34, TEXT("PRECIO"), 22, Tenue, false, 2);
    Caja(m, 190, W - 2 * m, 2, Tenue);
    float y = 202;
    for (int i = 0; i < articulos.Num(); i++, y += 54)
    {
        const FArticulo& a = articulos[i];
        if (Sobre(m, y, W - 2 * m, 50) && clic) { clic = false; elegido = i; Sonar(TEXT("tic")); }
        const bool sel = i == elegido;
        if (sel) Caja(m, y, W - 2 * m, 50, Ambar);
        const FLinearColor c = sel ? Negro : Ambar;
        Txt(m + 16, y, 480, 50, (sel ? TEXT("> ") : TEXT("  ")) + a.nombre.ToUpper(), 28, c);
        Txt(560, y, 170, 50, FString::FromInt(tengo.FindRef(a.clave)), 28, c, false, 2);
        Txt(W - m - 216, y, 200, 50, Precio(a.precio), 28, c, false, 2);
    }
    Txt(m + 16, y + 4, 800, 44, TEXT("  -- próximamente más artículos --"), 24, Tenue);
    Marco(m, 192, W - 2 * m, 250, Tenue, 2);

    if (articulos.IsValidIndex(elegido))
    {
        const FArticulo& a = articulos[elegido];
        Parrafo(m + 16, 460, W - 2 * m - 340, a.texto, 24, Ambar);
        const float bx = W - m - 270;
        const bool puede = estado == EEstado::Reposo && saldo >= a.precio;
        const bool encima = Sobre(bx, 460, 270, 72);
        if (puede && encima) Caja(bx, 460, 270, 72, Ambar);
        Marco(bx, 460, 270, 72, puede ? Ambar : Tenue, 3);
        Txt(bx, 460, 270, 72, TEXT("COMPRAR"), 32, !puede ? Tenue : encima ? Negro : Ambar, false, 1);
        if (encima && clic) { clic = false; Comprar(elegido); }
    }
    Caja(m, 566, W - 2 * m, 2, Tenue);
    const TCHAR* linea = estado == EEstado::Reposo ? TEXT("MÁQUINA DE ENTREGA: LISTA") : TEXT("MÁQUINA DE ENTREGA: PEDIDO EN CURSO");
    Txt(m, 580, W - 2 * m, 36, linea, 24, Tenue);
    Txt(m, 620, W - 2 * m, 40, nota, 24, Clara);
    const FString orden = usando && articulos.IsValidIndex(elegido) ? TEXT("BUY ") + articulos[elegido].nombre.ToUpper() : TEXT("");
    Txt(m, 676, W - 2 * m, 50, TEXT("C:\\SHOP> ") + orden + (FMath::Fmod(ahora, 1.f) < .55f ? TEXT("_") : TEXT(" ")), 32, Clara);
    for (float k = 0; k < H; k += 4) Caja(0, k, W, 1.4f, FLinearColor(0, 0, 0, .28f));          // líneas del tubo
    if (usando && puntero.X > -50)
    {
        Caja(float(puntero.X) - 3, float(puntero.Y) - 16, 6, 32, Clara);
        Caja(float(puntero.X) - 16, float(puntero.Y) - 3, 32, 6, Clara);
    }
}
