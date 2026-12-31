// El escritorio del ordenador de la Sala 0: ventanas, programas y permisos de un sistema de oficina antiguo.
#include "Tienda.h"
#include "Explorador.h"
#include "Juego.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"

namespace
{
    constexpr float W = 1024, H = 768, ALTO_BARRA = 44;
    FLinearColor C(uint8 r, uint8 g, uint8 b, float a = 1) { FLinearColor c = FLinearColor::FromSRGBColor(FColor(r, g, b)); c.A = a; return c; }
    const FLinearColor Negro = C(0, 0, 0), Blanco = C(255, 255, 255), Gris = C(192, 192, 192), Sombra = C(128, 128, 128), Oscuro = C(40, 40, 40),
        Marino = C(0, 0, 128), Claro = C(223, 223, 223), Apagado = C(112, 112, 112), Rojo = C(176, 16, 16), Verde = C(0, 104, 48);

    struct FCarta { const TCHAR *de, *asunto, *fecha, *texto; };
    const FCarta Cartas[] = {
        { TEXT("Suministros"), TEXT("Nueva máquina de entrega"), TEXT("Lunes"),
          TEXT("Ya está en marcha la máquina de la Sala 0.|Haga el pedido desde este equipo, en el programa Suministros. Después acérquese a la máquina: la persiana se abre sola y se cierra cuando recoge el paquete.|Solo se admite un pedido a la vez.") },
        { TEXT("Administración"), TEXT("Créditos asignados"), TEXT("Martes"),
          TEXT("Se le han asignado 500 créditos para material.|El saldo aparece en la parte de abajo del programa Suministros.") },
        { TEXT("Mantenimiento"), TEXT("Persiana de la Sala 0"), TEXT("Jueves"),
          TEXT("No meta las manos en el carril aunque la persiana esté abierta.|Si oye el motor y no ha pedido nada, avise. No espere a ver qué sale.") },
        { TEXT("Sistemas"), TEXT("Uso de este equipo"), TEXT("Viernes"),
          TEXT("Su sesión tiene nivel de acceso 1.|Las cámaras, los informes y la configuración están reservados a otros niveles. No hace falta que lo vuelva a intentar: cada intento queda registrado.") },
    };
    const TCHAR* Normas = TEXT("NORMAS DE USO DEL EQUIPO||1. Este ordenador es propiedad de la empresa.|2. No lo apague.|3. No instale programas.|4. Los pedidos se recogen en la máquina, no en el pasillo.|5. Si la pantalla muestra algo que usted no ha abierto, levántese y espere.");
    const TCHAR* Leeme = TEXT("LÉEME||El programa Suministros sirve para pedir material.|Elija un artículo, pulse Comprar y confirme.|El paquete llega por el carril de la máquina que tiene a su izquierda.");
    const TCHAR* Secciones[] = { TEXT("Todo"), TEXT("Iluminación"), TEXT("Herramientas"), TEXT("Botiquín"), TEXT("Alimentos") };
    FString Creditos(int n) { return FString::Printf(TEXT("%d créditos"), n); }
}

// ---------------------------------------------------------------- piezas
void FTienda::Dibujo(const FString& nombre, float x, float y, float w, float h, float claro)
{
    TStrongObjectPtr<UTexture2D>* tx = dibujos.Find(nombre);
    if (!tx) tx = &dibujos.Add(nombre, TStrongObjectPtr<UTexture2D>(LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/BG/TexturasNuevas/%s.%s"), *nombre, *nombre))));
    if (!tx->IsValid() || !(*tx)->GetResource()) return;
    FCanvasTileItem item(FVector2D(x, y) + desplaz, (*tx)->GetResource(), FVector2D(w, h), FVector2D(0, 0), FVector2D(1, 1), FLinearColor(claro, claro, claro, 1));
    item.BlendMode = SE_BLEND_Translucent;
    lienzo->DrawItem(item);
}

void FTienda::Relieve(float x, float y, float w, float h, bool hundido, bool relleno)
{
    if (relleno) Caja(x, y, w, h, hundido ? Blanco : Gris);
    const FLinearColor a = hundido ? Sombra : Blanco, b = hundido ? Blanco : Oscuro, a2 = hundido ? Oscuro : Claro, b2 = hundido ? Claro : Sombra;
    Caja(x, y, w, 2, a);
    Caja(x, y, 2, h, a);
    Caja(x, y + h - 2, w, 2, b);
    Caja(x + w - 2, y, 2, h, b);
    Caja(x + 2, y + 2, w - 4, 1, a2);
    Caja(x + 2, y + 2, 1, h - 4, a2);
    Caja(x + 2, y + h - 3, w - 4, 1, b2);
    Caja(x + w - 3, y + 2, 1, h - 4, b2);
}

// Pulsación dentro de lo que ahora se puede tocar; apunta el sitio para las pruebas.
bool FTienda::Hace(const FString& nombre, float x, float y, float w, float h)
{
    if (visible) sitios.Add(nombre, FVector2D(x + w / 2, y + h / 2) + desplaz);
    return permitido && Pulsa(x, y, w, h);
}

bool FTienda::BotonW(const FString& nombre, float x, float y, float w, float h, const FString& texto, bool activo, int tam)
{
    const bool baja = activo && permitido && apretado && Sobre(x, y, w, h);
    Caja(x - 1, y - 1, w + 2, h + 2, Negro);
    Relieve(x, y, w, h);
    if (baja) { Caja(x, y, w, h, Gris); Marco(x, y, w, h, Sombra, 2); }
    const float d = baja ? 1.5f : 0;
    if (!activo) Txt(x + 1, y + 1, w, h, texto, tam, Blanco, false, 1);
    Txt(x + d, y + d, w, h, texto, tam, activo ? Negro : Sombra, false, 1);
    return activo && Hace(nombre, x, y, w, h);
}

// Icono con su letrero: el primer clic lo marca y el segundo lo abre, como antes. También vale un doble clic.
bool FTienda::Icono(const FString& nombre, const TCHAR* dibujo, float x, float y, const FLinearColor& letra)
{
    const int id = int(GetTypeHash(nombre) & 0x7fffffff);
    const float ancho = float(Medida(nombre, 19, false).X) + 10;
    const bool sel = marcado == id;
    Dibujo(dibujo, x + 38, y, 64, 64, sel ? .6f : 1);
    if (sel) Caja(x + 70 - ancho / 2, y + 68, ancho, 25, Marino);
    Txt(x, y + 68, 140, 25, nombre, 19, sel ? Blanco : letra, false, 1);
    if (!Hace(nombre, x + 14, y - 4, 112, 100)) return false;
    if (sel && ahora - marcadoEn < 6) { marcado = -1; return true; }
    marcado = id;
    marcadoEn = ahora;
    return false;
}

void FTienda::Avisar(const FString& titulo, const FString& texto, const TCHAR* icono, TFunction<void()> si)
{
    dialogo.titulo = titulo;
    dialogo.texto = texto;
    dialogo.icono = icono;
    dialogo.pregunta = bool(si);
    dialogo.si = MoveTemp(si);
}

void FTienda::Denegar(const FString& que)
{
    Sonar(TEXT("MaquinaAviso"));
    Avisar(que, TEXT("Acceso denegado. Su nivel de acceso es 1 y este elemento está reservado. El intento ha quedado registrado."), TEXT("T_Esc_Denegado"));
}

void FTienda::Abrir(EPrograma cual)
{
    static const TCHAR* titulos[] = { TEXT("Suministros"), TEXT("Correo interno"), TEXT("Archivos"), TEXT("Bloc de notas"), TEXT("Calculadora"), TEXT("Visor de texto"), TEXT("Este equipo") };
    static const FVector2D tam[] = { { 800, 610 }, { 760, 520 }, { 620, 430 }, { 600, 470 }, { 316, 420 }, { 640, 440 }, { 560, 360 } };
    static const FVector2D pos[] = { { 190, 44 }, { 200, 90 }, { 250, 120 }, { 290, 100 }, { 420, 150 }, { 270, 140 }, { 260, 170 } };
    const int i = ventanas.IndexOfByPredicate([&](const FVentana& v) { return v.cual == cual; });
    FVentana v;
    if (i != INDEX_NONE) { v = ventanas[i]; ventanas.RemoveAt(i); }
    else { v.cual = cual; v.titulo = titulos[cual]; v.tam = tam[cual]; v.pos = pos[cual]; }
    v.abajo = false;
    ventanas.Add(v);
    menu = false;
}

bool FTienda::Escribiendo() const
{
    return usando && !dialogo.Hay() && ventanas.Num() && ventanas.Last().cual == Notas && !ventanas.Last().abajo;
}

void FTienda::Calcular(TCHAR c)
{
    if (c == TEXT('C')) { cuenta = TEXT("0"); guardado = 0; operacion = 0; limpia = true; return; }
    if (FChar::IsDigit(c) || c == TEXT(','))
    {
        if (limpia) { cuenta = c == TEXT(',') ? TEXT("0") : TEXT(""); limpia = false; }
        if (c == TEXT(',') && cuenta.Contains(TEXT(","))) return;
        if (cuenta == TEXT("0") && c != TEXT(',')) cuenta.Reset();
        if (cuenta.Len() < 11) cuenta.AppendChar(c);
        return;
    }
    const double v = FCString::Atod(*cuenta.Replace(TEXT(","), TEXT(".")));
    double r = v;
    bool mal = false;
    if (operacion && !limpia)
    {
        if (operacion == TEXT('+')) r = guardado + v;
        else if (operacion == TEXT('-')) r = guardado - v;
        else if (operacion == TEXT('x')) r = guardado * v;
        else if (v == 0) mal = true;
        else r = guardado / v;
    }
    else if (operacion) r = guardado;
    limpia = true;
    operacion = c == TEXT('=') ? 0 : c;
    if (mal || FMath::Abs(r) > 99999999999.0) { cuenta = TEXT("Error"); guardado = 0; operacion = 0; return; }
    guardado = r;
    cuenta = FString::SanitizeFloat(FMath::RoundToDouble(r * 1e6) / 1e6, 0).Left(12).Replace(TEXT("."), TEXT(","));
}

void FTienda::Teclas(AExplorador& yo)
{
    apretado = yo.Tecla(EKeys::LeftMouseButton);
    const bool intro = yo.Pulsada(EKeys::Enter);
    if (dialogo.Hay())
    {
        if (intro) { TFunction<void()> si = MoveTemp(dialogo.si); dialogo = FDialogo(); if (si) si(); }
        return;
    }
    if (ventanas.Num() == 0 || ventanas.Last().abajo) return;
    const EPrograma cual = ventanas.Last().cual;
    if (cual == Suministros && intro) PedirCompra();
    if (cual == Notas)
    {
        static const FKey letras[] = { EKeys::A, EKeys::B, EKeys::C, EKeys::D, EKeys::E, EKeys::F, EKeys::G, EKeys::H, EKeys::I, EKeys::J, EKeys::K, EKeys::L, EKeys::M,
            EKeys::N, EKeys::O, EKeys::P, EKeys::Q, EKeys::R, EKeys::S, EKeys::T, EKeys::U, EKeys::V, EKeys::W, EKeys::X, EKeys::Y, EKeys::Z };
        const bool mayus = yo.Tecla(EKeys::LeftShift) || yo.Tecla(EKeys::RightShift);
        FString nuevo;
        for (int i = 0; i < 26; i++) if (yo.Pulsada(letras[i])) nuevo.AppendChar(TCHAR((mayus ? 'A' : 'a') + i));
        static const FKey cifras[] = { EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
        for (int i = 0; i < 10; i++) if (yo.Pulsada(cifras[i])) nuevo.AppendChar(TCHAR('0' + i));
        if (yo.Pulsada(EKeys::SpaceBar)) nuevo += TEXT(" ");
        if (yo.Pulsada(EKeys::Comma)) nuevo += mayus ? TEXT(";") : TEXT(",");
        if (yo.Pulsada(EKeys::Period)) nuevo += mayus ? TEXT(":") : TEXT(".");
        if (intro) nuevo += TEXT("\n");
        if (escrito.Len() < 420) escrito += nuevo;
        if (yo.Pulsada(EKeys::BackSpace) && escrito.Len()) escrito.LeftChopInline(1);
    }
    if (cual == Calculadora)
    {
        static const FKey cifras[] = { EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
        static const FKey bloque[] = { EKeys::NumPadZero, EKeys::NumPadOne, EKeys::NumPadTwo, EKeys::NumPadThree, EKeys::NumPadFour, EKeys::NumPadFive, EKeys::NumPadSix, EKeys::NumPadSeven, EKeys::NumPadEight, EKeys::NumPadNine };
        for (int i = 0; i < 10; i++) if (yo.Pulsada(cifras[i]) || yo.Pulsada(bloque[i])) Calcular(TCHAR('0' + i));
        if (yo.Pulsada(EKeys::Add)) Calcular(TEXT('+'));
        if (yo.Pulsada(EKeys::Subtract)) Calcular(TEXT('-'));
        if (yo.Pulsada(EKeys::Multiply)) Calcular(TEXT('x'));
        if (yo.Pulsada(EKeys::Divide)) Calcular(TEXT('/'));
        if (yo.Pulsada(EKeys::Comma) || yo.Pulsada(EKeys::Decimal)) Calcular(TEXT(','));
        if (intro) Calcular(TEXT('='));
    }
}

// ---------------------------------------------------------------- programas
void FTienda::PedirCompra()
{
    if (!articulos.IsValidIndex(elegido)) return;
    const FArticulo& a = articulos[elegido];
    if (estado != EEstado::Reposo) { Avisar(TEXT("Suministros"), TEXT("Ya hay un pedido en curso. Recójalo en la máquina antes de hacer otro."), TEXT("T_Esc_Aviso")); return; }
    if (saldo < a.precio) { Avisar(TEXT("Suministros"), TEXT("No tiene créditos suficientes para este artículo."), TEXT("T_Esc_Aviso")); return; }
    const int i = elegido;
    Avisar(TEXT("Confirmar pedido"), FString::Printf(TEXT("¿Quiere pedir 1 × %s por %s?"), *a.nombre, *Creditos(a.precio)), TEXT("T_Esc_Pregunta"), [this, i]()
    {
        if (Comprar(i)) Avisar(TEXT("Pedido aceptado"), TEXT("Levántese y acérquese a la máquina de su izquierda. El paquete llegará por el carril."), TEXT("T_Esc_Info"));
    });
}

void FTienda::PSuministros(float w, float h)
{
    // Secciones a la izquierda.
    Relieve(8, 8, 150, h - 58, true);
    for (int i = 0; i < 5; i++)
    {
        const float y = 14 + i * 34;
        if (seccion == i) Caja(12, y, 142, 32, Marino);
        Txt(22, y, 130, 32, Secciones[i], 19, seccion == i ? Blanco : Negro);
        if (Hace(Secciones[i], 12, y, 142, 32)) { seccion = i; elegido = 0; }
    }
    // Lista de artículos.
    const float x = 166, an = 268;
    Relieve(x, 8, an, h - 58, true);
    TArray<int> vis;
    if (seccion < 2) for (int i = 0; i < articulos.Num(); i++) vis.Add(i);
    for (int k = 0; k < vis.Num(); k++)
    {
        const int i = vis[k];
        const float y = 14 + k * 74;
        const bool sel = elegido == i;
        if (sel) Caja(x + 4, y, an - 8, 70, Marino);
        Dibujo(articulos[i].imagen, x + 10, y + 8, 72, 54);
        Marco(x + 10, y + 8, 72, 54, sel ? Blanco : Sombra);
        Txt(x + 92, y + 8, 170, 28, articulos[i].nombre, 21, sel ? Blanco : Negro, true);
        Txt(x + 92, y + 34, 170, 26, Creditos(articulos[i].precio), 18, sel ? Claro : Apagado);
        if (Hace(articulos[i].nombre, x + 4, y, an - 8, 70)) elegido = i;
    }
    if (seccion < 2) Parrafo(x + 14, 14 + vis.Num() * 74 + 10, an - 28, TEXT("Próximamente habrá más artículos."), 17, Apagado);
    else Parrafo(x + 14, 22, an - 28, TEXT("Sin existencias en esta sección."), 18, Apagado);

    // Ficha del elegido.
    const float fx = x + an + 10, fw = w - fx - 8;
    if (vis.Contains(elegido))
    {
        const FArticulo& a = articulos[elegido];
        Relieve(fx, 8, fw, 206, true);
        Dibujo(a.imagen, fx + (fw - 264) / 2, 12, 264, 198);
        Txt(fx, 222, fw, 34, a.nombre, 27, Negro, true);
        Txt(fx, 222, fw, 34, TEXT("Ref. ") + a.ref, 16, Apagado, false, 2);
        Caja(fx, 260, fw, 1, Sombra);
        Caja(fx, 261, fw, 1, Blanco);
        float y = 270 + Parrafo(fx, 270, fw, a.texto, 19, Negro) + 8;
        for (const FString& s : a.ficha) { Caja(fx + 4, y + 10, 6, 6, Marino); Txt(fx + 18, y, fw - 18, 25, s, 18, Negro); y += 25; }
        Txt(fx, h - 128, fw, 26, FString::Printf(TEXT("Tiene: %d"), tengo.FindRef(a.clave)), 18, Apagado);
        Txt(fx, h - 128, fw, 26, Creditos(a.precio), 22, Verde, true, 2);
        if (BotonW(TEXT("Comprar"), fx, h - 98, fw, 46, TEXT("Comprar"), estado == EEstado::Reposo && saldo >= a.precio, 23)) PedirCompra();
    }
    // Barra de estado.
    const TCHAR* linea = estado == EEstado::Reposo ? TEXT("Máquina de entrega: lista") : estado == EEstado::Cierra ? TEXT("Máquina de entrega: cerrando") : TEXT("Máquina de entrega: pedido en curso");
    Relieve(8, h - 42, w - 270, 34, true, false);
    Caja(18, h - 30, 11, 11, estado == EEstado::Reposo ? C(0, 160, 60) : C(220, 150, 0));
    Txt(38, h - 42, w - 310, 34, linea, 18, Negro);
    Relieve(w - 254, h - 42, 246, 34, true, false);
    Txt(w - 244, h - 42, 226, 34, TEXT("Saldo: ") + Creditos(saldo), 19, Negro, true, 1);
}

void FTienda::PCorreo(float w, float h)
{
    Relieve(8, 8, 250, h - 16, true);
    for (int i = 0; i < int(UE_ARRAY_COUNT(Cartas)); i++)
    {
        const float y = 12 + i * 62;
        const bool sel = carta == i;
        if (sel) Caja(12, y, 242, 60, Marino);
        Txt(20, y + 5, 150, 25, Cartas[i].de, 19, sel ? Blanco : Negro, true);
        Txt(20, y + 5, 226, 25, Cartas[i].fecha, 15, sel ? Claro : Apagado, false, 2);
        Txt(20, y + 30, 230, 24, Cartas[i].asunto, 17, sel ? Blanco : Oscuro);
        if (Hace(Cartas[i].asunto, 12, y, 242, 60)) carta = i;
    }
    Relieve(266, 8, w - 274, h - 74, true);
    const FCarta& c = Cartas[carta];
    Txt(280, 16, w - 300, 28, c.asunto, 22, Negro, true);
    Txt(280, 44, w - 300, 24, FString(TEXT("De: ")) + c.de, 17, Apagado);
    Caja(280, 74, w - 302, 1, Sombra);
    TArray<FString> ps;
    FString(c.texto).ParseIntoArray(ps, TEXT("|"));
    float y = 84;
    for (const FString& p : ps) y += Parrafo(280, y, w - 306, p, 19, Negro) + 12;
    if (BotonW(TEXT("Responder"), w - 148, h - 56, 140, 42, TEXT("Responder"))) Avisar(TEXT("Correo interno"), TEXT("Su cuenta solo puede recibir correo."), TEXT("T_Esc_Aviso"));
}

void FTienda::PArchivos(float w, float h)
{
    Relieve(8, 8, w - 16, h - 56, true);
    struct FCosa { const TCHAR *nombre, *dibujo, *texto; };
    static const FCosa cosas[] = { { TEXT("Informes"), TEXT("T_Esc_Cerrada"), nullptr }, { TEXT("Personal"), TEXT("T_Esc_Cerrada"), nullptr }, { TEXT("Planos"), TEXT("T_Esc_Cerrada"), nullptr },
        { TEXT("Normas.txt"), TEXT("T_Esc_Texto"), Normas }, { TEXT("Léeme.txt"), TEXT("T_Esc_Texto"), Leeme } };
    for (int i = 0; i < 5; i++)
        if (Icono(cosas[i].nombre, cosas[i].dibujo, 24 + (i % 4) * 142.f, 26 + (i / 4) * 118.f, Negro))
        {
            if (!cosas[i].texto) Denegar(cosas[i].nombre);
            else { leyendo = cosas[i].texto; Abrir(Lector); return; }
        }
    Txt(14, h - 42, w - 28, 34, TEXT("5 elementos, 3 reservados"), 18, Negro);
}

void FTienda::PNotas(float w, float h)
{
    Relieve(8, 8, w - 16, h - 72, true);
    TArray<FString> ps;
    escrito.ParseIntoArray(ps, TEXT("\n"), false);
    float y = 16;
    const float ancho = w - 44;
    FString ultima;
    for (const FString& p : ps)
    {
        // Se parte por letras: así no se pierden los espacios que se están escribiendo.
        FString l;
        for (const TCHAR c : p)
        {
            if (Medida(l + c, 20, false).X > ancho) { if (y < h - 96) Txt(20, y, ancho, 26, l, 20, Negro); y += 26; l.Reset(); }
            l.AppendChar(c);
        }
        if (y < h - 96) Txt(20, y, ancho, 26, l, 20, Negro);
        ultima = l;
        y += 26;
    }
    if (ps.Num() == 0) y += 26;
    if (Escribiendo() && FMath::Fmod(ahora, 1.f) < .55f && y - 26 < h - 96) Caja(21 + float(Medida(ultima, 20, false).X), y - 24, 2, 22, Negro);
    if (BotonW(TEXT("Guardar"), w - 148, h - 54, 140, 42, TEXT("Guardar"))) Avisar(TEXT("Bloc de notas"), TEXT("No tiene permiso para guardar archivos en este equipo."), TEXT("T_Esc_Denegado"));
    if (BotonW(TEXT("Borrar"), w - 298, h - 54, 140, 42, TEXT("Borrar"))) escrito.Reset();
}

void FTienda::PCalculadora(float w, float h)
{
    Relieve(12, 12, w - 24, 54, true);
    Txt(20, 12, w - 44, 54, cuenta, 32, Negro, false, 2);
    const TCHAR* teclas = TEXT("789/456x123-0,=+");
    const float a = (w - 24 - 3 * 8) / 4, al = 54;
    for (int i = 0; i < 16; i++)
    {
        const TCHAR c = teclas[i];
        if (BotonW(FString::Printf(TEXT("cal%c"), c), 12 + (i % 4) * (a + 8), 80 + (i / 4) * (al + 8), a, al, FString::Chr(c), true, 26)) Calcular(c);
    }
    if (BotonW(TEXT("calC"), 12, 80 + 4 * (al + 8), w - 24, 42, TEXT("C"), true, 22)) Calcular(TEXT('C'));
}

void FTienda::PLector(float w, float h)
{
    Relieve(8, 8, w - 16, h - 16, true);
    TArray<FString> ps;
    leyendo.ParseIntoArray(ps, TEXT("|"), false);
    float y = 20;
    for (int i = 0; i < ps.Num(); i++) y += ps[i].IsEmpty() ? 12 : Parrafo(24, y, w - 48, ps[i], i ? 20 : 23, Negro, i == 0) + 7;
}

void FTienda::PEquipo(float w, float h)
{
    Dibujo(TEXT("T_Esc_Equipo"), 24, 24, 96, 96);
    Txt(150, 24, w - 170, 34, TEXT("Umbral 286"), 27, Negro, true);
    const TCHAR* ls[] = { TEXT("Propiedad de IIEA, Sector Suministros"), TEXT("Puesto: Sala 0, terminal 01"), TEXT("Memoria: 640 KB"), TEXT("Nivel de acceso: 1 (restringido)"), TEXT("Red: conectada, solo lectura") };
    for (int i = 0; i < 5; i++) Txt(150, 68 + i * 30, w - 170, 28, ls[i], 19, i == 3 ? Rojo : Negro);
    if (BotonW(TEXT("AceptarEquipo"), w - 160, h - 60, 140, 42, TEXT("Aceptar"))) ventanas.RemoveAll([](const FVentana& v) { return v.cual == Equipo; });
}

// ---------------------------------------------------------------- ventanas, barra y avisos
void FTienda::Marco3D(FVentana& v, bool delante)
{
    const float x = float(v.pos.X), y = float(v.pos.Y), w = float(v.tam.X), h = float(v.tam.Y);
    static const TCHAR* iconos[] = { TEXT("T_Esc_Tienda"), TEXT("T_Esc_Correo"), TEXT("T_Esc_Carpeta"), TEXT("T_Esc_Bloc"), TEXT("T_Esc_Calculadora"), TEXT("T_Esc_Texto"), TEXT("T_Esc_Equipo") };
    Caja(x + 6, y + 6, w, h, FLinearColor(0, 0, 0, .28f));
    Relieve(x, y, w, h);
    Caja(x + 5, y + 5, w - 10, 34, delante ? Marino : Sombra);
    Dibujo(iconos[v.cual], x + 9, y + 7, 30, 30);
    Txt(x + 46, y + 5, w - 140, 34, v.titulo, 20, delante ? Blanco : Claro, true);
}

void FTienda::Barra()
{
    const float y = H - ALTO_BARRA;
    Relieve(0, y, W, ALTO_BARRA);
    const bool sobreInicio = menu;
    Relieve(24, y + 6, 104, ALTO_BARRA - 12, sobreInicio, !sobreInicio);      // separado de la esquina redonda del cristal
    Dibujo(TEXT("T_Esc_Marca"), 30, y + 9, 27, 27);
    Txt(62, y + 6, 64, ALTO_BARRA - 12, TEXT("Inicio"), 21, Negro, true);
    if (Hace(TEXT("Inicio"), 24, y + 6, 104, ALTO_BARRA - 12)) menu = !menu;
    float x = 138;
    // En orden fijo, para que no bailen al cambiar de ventana.
    for (int p = 0; p < NumProgramas; p++)
    {
        const int i = ventanas.IndexOfByPredicate([&](const FVentana& v) { return int(v.cual) == p; });
        if (i == INDEX_NONE) continue;
        const bool delante = i == ventanas.Num() - 1 && !ventanas[i].abajo;
        const float an = 128;
        if (x + an > W - 206) break;
        Relieve(x, y + 6, an, ALTO_BARRA - 12, delante, !delante);
        Txt(x + 8, y + 6, an - 14, ALTO_BARRA - 12, ventanas[i].titulo, 16, Negro, delante);
        if (Hace(TEXT("Barra ") + ventanas[i].titulo, x, y + 6, an, ALTO_BARRA - 12))
        {
            if (delante) { FVentana v = ventanas[i]; v.abajo = true; ventanas.RemoveAt(i); ventanas.Insert(v, 0); }
            else Abrir(EPrograma(p));
            return;
        }
        x += an + 5;
    }
    Relieve(W - 194, y + 6, 170, ALTO_BARRA - 12, true, false);
    Txt(W - 186, y + 6, 90, ALTO_BARRA - 12, TEXT("Nivel 1"), 17, Rojo, true);
    Txt(W - 108, y + 6, 74, ALTO_BARRA - 12, FDateTime::Now().ToString(TEXT("%H:%M")), 19, Negro, false, 2);
}

void FTienda::Cuadro()
{
    Caja(0, 0, W, H, FLinearColor(0, 0, 0, .22f));
    const float w = 540, alto = FMath::Max(64.f, Parrafo(0, 0, w - 140, dialogo.texto, 20, Negro, false, false)), h = 42 + 24 + alto + 24 + 44 + 18, x = (W - w) / 2, y = (H - ALTO_BARRA - h) / 2;
    Caja(x + 7, y + 7, w, h, FLinearColor(0, 0, 0, .3f));
    Relieve(x, y, w, h);
    Caja(x + 5, y + 5, w - 10, 34, Marino);
    Txt(x + 14, y + 5, w - 30, 34, dialogo.titulo, 20, Blanco, true);
    Dibujo(dialogo.icono, x + 24, y + 64, 64, 64);
    Parrafo(x + 112, y + 66, w - 140, dialogo.texto, 20, Negro);
    const float by = y + h - 60;
    if (dialogo.pregunta)
    {
        if (BotonW(TEXT("Si"), x + w / 2 - 158, by, 150, 42, TEXT("Sí, pedir"))) { TFunction<void()> si = MoveTemp(dialogo.si); dialogo = FDialogo(); if (si) si(); return; }
        if (BotonW(TEXT("No"), x + w / 2 + 8, by, 150, 42, TEXT("Cancelar"))) dialogo = FDialogo();
    }
    else if (BotonW(TEXT("Aceptar"), x + w / 2 - 75, by, 150, 42, TEXT("Aceptar"))) dialogo = FDialogo();
}

void FTienda::Interfaz()
{
    sitios.Reset();
    desplaz = FVector2D::ZeroVector;
    const bool modal = dialogo.Hay();
    // Solo responde lo que está encima de todo bajo el puntero.
    const FVector2D p = puntero;
    const float menuX = 6, menuW = 270, menuFila = 42, menuH = 9 * menuFila + 16, menuY = H - ALTO_BARRA - menuH;
    const bool enMenu = menu && p.X >= menuX && p.X <= menuX + menuW && p.Y >= menuY && p.Y <= H - ALTO_BARRA;
    int bajo = INDEX_NONE;
    if (!modal && !enMenu && p.Y < H - ALTO_BARRA)
        for (int i = ventanas.Num() - 1; i >= 0 && bajo == INDEX_NONE; i--)
            if (!ventanas[i].abajo && p.X >= ventanas[i].pos.X && p.X <= ventanas[i].pos.X + ventanas[i].tam.X && p.Y >= ventanas[i].pos.Y && p.Y <= ventanas[i].pos.Y + ventanas[i].tam.Y) bajo = i;
    if (!modal && clic && menu && !enMenu && p.Y < H - ALTO_BARRA) { menu = false; clic = false; }
    if (clic && bajo != INDEX_NONE && bajo != ventanas.Num() - 1)               // traer al frente
    {
        FVentana v = ventanas[bajo];
        ventanas.RemoveAt(bajo);
        ventanas.Add(v);
        bajo = ventanas.Num() - 1;
    }
    if (arrastra)
    {
        if (!apretado || ventanas.Num() == 0) arrastra = false;
        else if (p.X > -50)
        {
            FVentana& v = ventanas.Last();
            v.pos.X = FMath::RoundToFloat(FMath::Clamp(float(p.X - agarre.X), 0.f, float(W - v.tam.X)));
            v.pos.Y = FMath::RoundToFloat(FMath::Clamp(float(p.Y - agarre.Y), 0.f, float(H - ALTO_BARRA - v.tam.Y)));
        }
    }

    // Escritorio.
    const bool libre = !modal && !enMenu;
    visible = libre;
    permitido = libre && bajo == INDEX_NONE;
    Dibujo(TEXT("T_Esc_Fondo"), 0, 0, W, H);
    struct FAcceso { const TCHAR *nombre, *dibujo; int programa; };
    static const FAcceso accesos[] = { { TEXT("Suministros"), TEXT("T_Esc_Tienda"), Suministros }, { TEXT("Correo interno"), TEXT("T_Esc_Correo"), Correo }, { TEXT("Archivos"), TEXT("T_Esc_Carpeta"), Archivos },
        { TEXT("Bloc de notas"), TEXT("T_Esc_Bloc"), Notas }, { TEXT("Calculadora"), TEXT("T_Esc_Calculadora"), Calculadora }, { TEXT("Cámaras"), TEXT("T_Esc_Camara"), -1 },
        { TEXT("Panel de control"), TEXT("T_Esc_Panel"), -1 }, { TEXT("Papelera"), TEXT("T_Esc_Papelera"), -2 } };
    int abrir = INDEX_NONE;
    for (int i = 0; i < 6; i++) if (Icono(accesos[i].nombre, accesos[i].dibujo, 14, 20 + i * 114.f, Blanco)) abrir = i;
    if (Icono(accesos[7].nombre, accesos[7].dibujo, W - 154, H - ALTO_BARRA - 112, Blanco)) abrir = 7;

    // Ventanas, de atrás adelante. Los programas pueden abrir otras, así que se trabaja sobre una copia.
    const TArray<FVentana> copia = ventanas;
    for (int i = 0; i < copia.Num(); i++)
    {
        FVentana v = copia[i];
        if (v.abajo) continue;
        const bool delante = i == copia.Num() - 1;
        desplaz = FVector2D::ZeroVector;
        visible = libre && delante;
        permitido = visible && bajo == i;
        Marco3D(v, delante);
        const float x = float(v.pos.X), y = float(v.pos.Y), w = float(v.tam.X);
        // Dos botones: a la barra y cerrar.
        Relieve(x + w - 72, y + 9, 29, 26);
        Caja(x + w - 65, y + 26, 13, 3, Negro);
        Relieve(x + w - 39, y + 9, 29, 26);
        Txt(x + w - 39, y + 8, 29, 26, TEXT("X"), 18, Negro, true, 1);
        if (Hace(TEXT("Cerrar ") + v.titulo, x + w - 39, y + 9, 29, 26)) { ventanas.RemoveAll([&](const FVentana& o) { return o.cual == v.cual; }); continue; }
        if (Hace(TEXT("Bajar ") + v.titulo, x + w - 72, y + 9, 29, 26))
        {
            const int k = ventanas.IndexOfByPredicate([&](const FVentana& o) { return o.cual == v.cual; });
            if (k != INDEX_NONE) { FVentana o = ventanas[k]; o.abajo = true; ventanas.RemoveAt(k); ventanas.Insert(o, 0); }
            continue;
        }
        if (permitido && clic && Sobre(x, y, w, 42)) { clic = false; arrastra = true; apretado = true; agarre = p - v.pos; }
        desplaz = v.pos + FVector2D(4, 40);
        const float cw = w - 8, ch = float(v.tam.Y) - 44;
        switch (v.cual)
        {
        case Suministros: PSuministros(cw, ch); break;
        case Correo: PCorreo(cw, ch); break;
        case Archivos: PArchivos(cw, ch); break;
        case Notas: PNotas(cw, ch); break;
        case Calculadora: PCalculadora(cw, ch); break;
        case Lector: PLector(cw, ch); break;
        case Equipo: PEquipo(cw, ch); break;
        default: break;
        }
    }
    desplaz = FVector2D::ZeroVector;

    visible = permitido = !modal;
    if (menu)
    {
        Relieve(menuX, menuY, menuW, menuH);
        Caja(menuX + 5, menuY + 5, 34, menuH - 10, Marino);
        for (int i = 0; i < 9; i++)
        {
            const bool fin = i == 8, eq = i == 7;
            const float y = menuY + 8 + i * menuFila;
            const FString n = fin ? TEXT("Cerrar sesión") : eq ? TEXT("Este equipo") : accesos[i].nombre;
            const bool encima = Sobre(menuX + 42, y, menuW - 48, menuFila);
            if (encima && !modal) Caja(menuX + 42, y, menuW - 48, menuFila, Marino);
            Dibujo(fin ? TEXT("T_Esc_Denegado") : eq ? TEXT("T_Esc_Equipo") : accesos[i].dibujo, menuX + 48, y + 5, 32, 32);
            Txt(menuX + 90, y, menuW - 96, menuFila, n, 20, encima && !modal ? Blanco : Negro);
            if (Hace(TEXT("Menu ") + n, menuX + 42, y, menuW - 48, menuFila))
            {
                menu = false;
                if (fin) { Salir(*yo_); return; }
                if (eq) Abrir(Equipo);
                else abrir = i;
            }
        }
    }
    if (abrir != INDEX_NONE)
    {
        if (accesos[abrir].programa >= 0) Abrir(EPrograma(accesos[abrir].programa));
        else if (accesos[abrir].programa == -1) Denegar(accesos[abrir].nombre);
        else Avisar(TEXT("Papelera"), TEXT("La papelera está vacía. Se vacía sola todas las noches."), TEXT("T_Esc_Info"));
    }
    visible = permitido = !modal;
    Barra();
    if (modal) { sitios.Reset(); visible = permitido = true; Cuadro(); }
    if (clic && libre && bajo == INDEX_NONE) marcado = -1;
    for (float k = 0; k < H; k += 3) Caja(0, k, W, 1, FLinearColor(0, 0, 0, .10f));          // líneas del tubo
    if (usando && puntero.X > -50) Dibujo(TEXT("T_Esc_Puntero"), float(puntero.X) - 1, float(puntero.Y) - 1, 32, 32);
}
