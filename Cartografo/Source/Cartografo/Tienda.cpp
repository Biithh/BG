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
    constexpr float Sube = 1.7f, Baja = 1.5f, Empuja = 4.6f, Respiro = .7f, Alcance = 2.3f;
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
            else if (s == TEXT("luz_maquina")) bombilla = *it;
            else if (s.StartsWith(TEXT("piloto"))) { const int i = FCString::Atoi(*s.Mid(6)); if (i >= 0 && i < 3) pilotos[i] = *it; }
        }
    if (!pantalla || !paquete.IsValid() || lamas.Num() == 0) { UE_LOG(LogTemp, Error, TEXT("CARTOGRAFO sin tienda")); return false; }
    dentro = J::V(c, TEXT("paqueteDentro"));
    fuera = J::V(c, TEXT("paqueteFuera"));
    maquina = J::V(c, TEXT("maquina"));
    codoY = float(c->GetArrayField(TEXT("codo"))[0]->AsNumber());
    codoR = float(c->GetArrayField(TEXT("codo"))[1]->AsNumber());
    recorrido = float(J::N(c, TEXT("recorrido")));
    saldo = int(J::N(c, TEXT("saldo")));
    for (const TSharedPtr<FJsonValue>& v : c->GetArrayField(TEXT("secciones"))) secciones.Add(v->AsString());
    for (const TSharedPtr<FJsonValue>& v : c->GetArrayField(TEXT("articulos")))
    {
        const TSharedPtr<FJsonObject> o = v->AsObject();
        FArticulo& a = articulos.AddDefaulted_GetRef();
        a.clave = o->GetStringField(TEXT("clave"));
        a.nombre = o->GetStringField(TEXT("nombre"));
        a.seccion = o->GetStringField(TEXT("seccion"));
        a.texto = o->GetStringField(TEXT("texto"));
        a.ref = o->GetStringField(TEXT("ref"));
        a.imagen = o->GetStringField(TEXT("imagen"));
        a.precio = int(J::N(o, TEXT("precio")));
        for (const TSharedPtr<FJsonValue>& f : o->GetArrayField(TEXT("ficha"))) a.ficha.Add(f->AsString());
    }
    anchoPx = 1024;
    altoPx = 768;
    cerca = .19f;
    fondo = FLinearColor(0, .09f, .1f);
    brillo = 9.f;
    cristal = TEXT("/Game/BG/Materiales/M_Terminal.M_Terminal");
    if (!yo.juego->prueba && yo.juego->Leer(TEXT("notas.txt"), notas)) escrito = notas;
    Persiana();
    Luces();
    return Montar(yo, c, pantalla);
}

// ---------------------------------------------------------------- la compra
bool FTienda::Comprar(int i)
{
    if (!articulos.IsValidIndex(i) || estado != EEstado::Reposo || saldo < articulos[i].precio) return false;
    saldo -= articulos[i].precio;
    pedido = i;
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
    if (bombilla.IsValid()) bombilla->SetActorHiddenInGame(abierta < .004f);      // cerrada no se escapa luz por las rendijas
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
        {
            // Viene a velocidad de cinta y solo frena al llegar a la bandeja.
            const float k = FMath::Clamp(tiempo / Empuja, 0.f, 1.f);
            fuerza = k < .8f ? k / .9f : 1 - FMath::Square(1 - k) / .36f;
        }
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
            if (alRecibir) alRecibir(articulos[pedido].clave);
            pedido = -1;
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
        const FString s = Escribiendo() ? TEXT("Escribe con el teclado      Esc  levantarse") : TEXT("Clic  usar      E / Esc  levantarse");
        g.Texto(x - g.AnchoTexto(s) / 2, g.Alto() - 34, s, FLinearColor(1, 1, 1, .55f));
    }
    if (letrero > 0) g.Cartel(x - 130, g.Alto() * .22f, 260, 32, cartel);
}
