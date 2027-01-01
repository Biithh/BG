// Pruebas automáticas: -prueba=lugares|andar|puertas|mapa|tienda|aparte|trepar|interfaz|apagado|fps|vistas. Deja un informe y capturas en Saved/pruebas y sale.
#include "Explorador.h"
#include "Juego.h"
#include "Puerta.h"
#include "Equipo.h"
#include "Fisica.h"
#include "Misc/FileHelper.h"
#include "Algo/Reverse.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "UnrealClient.h"
#include "RenderTimer.h"
#include "RHI.h"
#include "DynamicRHI.h"
#include "Aparte.h"
#include "Infinito.h"
#include "Cientificos.h"
#include "EngineUtils.h"
#include "Lamparas.h"
#include "EngineUtils.h"
#include "Misiones.h"
#include "Tienda.h"
#include "Panel.h"
#include "Movimientos.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Engine/StaticMeshActor.h"

using U::V3;
using U::Q;

struct FEstadoPrueba
{
    TArray<TFunction<bool(float, float)>> pasos;       // (tiempo en el paso, dt) → terminado
    FString informe;
    int fallos = 0, capturas = 0, listas = 0;
};

namespace
{
    struct FLugar { FString grupo, nombre; V3 pie; float rumbo = 0, cabeceo = 0; };

    TArray<FLugar> Lugares(const AJuego* juego)
    {
        TArray<FLugar> r;
        for (const TSharedPtr<FJsonObject>& c : juego->Componentes(TEXT("PanelTP")))
            for (const TSharedPtr<FJsonValue>& v : J::O(c, TEXT("campos"))->GetArrayField(TEXT("lugares")))
            {
                TSharedPtr<FJsonObject> o = v->AsObject();
                FLugar l;
                l.grupo = o->GetStringField(TEXT("nivel")) + TEXT(" / ") + o->GetStringField(TEXT("grupo"));
                l.nombre = o->GetStringField(TEXT("nombre"));
                l.pie = J::V(o, TEXT("pie"));
                l.rumbo = J::N(o, TEXT("rumbo"));
                l.cabeceo = J::N(o, TEXT("cabeceo"));
                r.Add(l);
            }
        return r;
    }
}

static bool HaySuelo(const AActor* yo, const V3& pie)
{
    Fisica::Golpe suelo;
    return Fisica::Raycast(yo->GetWorld(), pie + V3::up() * .5f, V3::down(), 1.5f, suelo, yo);
}

// Dentro de la caja de uno de los pasos de fundido a otra zona (con el cuerpo de 30 cm de radio).
static bool EnUnPaso(const AJuego* juego, const V3& pie)
{
    for (const TSharedPtr<FJsonObject>& g : juego->Componentes(TEXT("Verticalidad")))
        for (const TSharedPtr<FJsonValue>& v : J::O(g, TEXT("campos"))->GetArrayField(TEXT("pasos")))
        {
            TSharedPtr<FJsonObject> caja = J::O(v->AsObject(), TEXT("caja"));
            const V3 c = J::V(caja, TEXT("centro")), t = J::V(caja, TEXT("tam"));
            if (t.x > 0 && FMath::Abs(pie.x - c.x) <= t.x / 2 + .3f && FMath::Abs(pie.z - c.z) <= t.z / 2 + .3f && FMath::Abs(pie.y - c.y) < 2) return true;
        }
    return false;
}

void AExplorador::Prueba(float dt)
{
    FEstadoPrueba* e = estadoPrueba.Get();
    if (!e)
    {
        estadoPrueba = MakeShared<FEstadoPrueba>();
        e = estadoPrueba.Get();
        guion = true;
        const FString que = juego->QuePrueba;
        auto Apunta = [e](bool bien, const FString& texto)
        {
            if (!bien) e->fallos++;
            e->informe += (bien ? TEXT("ok    ") : TEXT("FALLO ")) + texto + LINE_TERMINATOR;
        };
        auto Nota = [e](const FString& texto) { e->informe += TEXT("      ") + texto + LINE_TERMINATOR; };
        auto Esperar = [e](float s) { e->pasos.Add([s](float t, float) { return t >= s; }); };
        auto Hacer = [e](TFunction<void()> f) { e->pasos.Add([f](float, float) { f(); return true; }); };
        auto Foto = [this, e, que, Hacer, Esperar](const FString& nombre, float espera)
        {
            Esperar(espera);
            Hacer([e, que, nombre]()
            {
                const FString f = FPaths::ProjectSavedDir() / TEXT("pruebas") / FString::Printf(TEXT("%s_%02d_%s.png"), *que, e->capturas++, *nombre);
                FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(f), false, false);
            });
            Esperar(.15f);
        };
        auto Mantener = [this, e](float s, TArray<FKey> teclas, TArray<FKey> pulsar = {})
        {
            e->pasos.Add([this, s, teclas, pulsar](float t, float)
            {
                for (const FKey& k : teclas) abajo.Add(k);
                if (t == 0) for (const FKey& k : pulsar) ahora.Add(k);
                return t >= s;
            });
        };
        auto Ir = [this](const V3& pie, float giro, float cabeceo)
        {
            Trasladar(pie + V3::up() * .05f, Q::Euler(0, giro, 0));
            Cabecear(cabeceo);
        };

        if (que == TEXT("lugares"))
        {
            // Soltar un cuerpo en cada lugar del panel: ni se cae del mapa ni queda encajado.
            Esperar(1);
            Hacer([this, Apunta, Nota]()
            {
                int bien = 0, total = 0;
                for (const FLugar& l : Lugares(juego))
                {
                    FControlador c;
                    c.mundo = GetWorld();
                    c.propio = this;
                    c.position = l.pie + V3::up() * .1f;
                    for (int i = 0; i < 150; i++) c.Move(V3::down() * (3.f / 60), 1.f / 60);
                    const float caida = l.pie.y - c.position.y;
                    float libre = 0;
                    for (int d = 0; d < 4; d++)
                    {
                        FControlador p = c;
                        for (int i = 0; i < 30; i++) p.Move((Q::Euler(0, 90.f * d, 0) * V3::forward() * 1.9f + V3::down() * 3) * (1.f / 60), 1.f / 60);
                        libre = FMath::Max(libre, float(FVector2D(p.position.x - c.position.x, p.position.z - c.position.z).Size()));
                    }
                    total++;
                    if (c.isGrounded && caida < .6f && caida > -.6f && libre > .3f) { bien++; continue; }
                    Apunta(false, FString::Printf(TEXT("%s / %s: suelo %d, cae %.2f m, se mueve %.2f m"), *l.grupo, *l.nombre, c.isGrounded ? 1 : 0, caida, libre));
                }
                Apunta(true, FString::Printf(TEXT("%d de %d lugares con suelo y sitio para moverse"), bien, total));
            });
            // Y en los de las escaleras, quedarse un rato: nada debe llevarse al jugador a otra parte.
            for (const FLugar& l : Lugares(juego))
            {
                if (!l.grupo.EndsWith(TEXT("Escaleras sin destino"))) continue;
                const FLugar lugar = l;
                Hacer([Ir, lugar]() { Ir(lugar.pie, lugar.rumbo, lugar.cabeceo); });
                Foto(lugar.nombre.Replace(TEXT(" "), TEXT("_")), 4);
                Hacer([this, Apunta, lugar]()
                {
                    const float d = (body.position - lugar.pie).magnitude();
                    Apunta(d < .3f && body.isGrounded, FString::Printf(TEXT("%s: cuatro segundos después, a %.2f m"), *lugar.nombre, d));
                });
            }
            Hacer([Ir]() { Ir(V3(34, -92, 224), -90, 0); });
            Mantener(9, { EKeys::W, EKeys::LeftShift });
            Hacer([this, Apunta]() { Apunta(body.position.x < 12 && FMath::Abs(body.position.y + 92) < .3f, FString::Printf(TEXT("galería de abajo andando: x %.1f, altura %.1f"), body.position.x, body.position.y)); });
        }
        else if (que == TEXT("andar"))
        {
            TSharedRef<V3> antes = MakeShared<V3>();
            auto Marca = [this, Hacer, antes]() { Hacer([this, antes]() { *antes = body.position; }); };
            auto Avance = [this, Hacer, Apunta, antes](const FString& nombre, float minimo)
            {
                Hacer([this, Apunta, antes, nombre, minimo]()
                {
                    V3 d = body.position - *antes;
                    Apunta(FVector2D(d.x, d.z).Size() >= minimo && body.position.y > juego->LimiteCaida(),
                           FString::Printf(TEXT("%s: %.2f m en horizontal, altura %.2f"), *nombre, float(FVector2D(d.x, d.z).Size()), body.position.y));
                });
            };
            Foto(TEXT("inicio"), 4);
            Marca(); Mantener(2, { EKeys::W }); Avance(TEXT("andar"), 1.5f); Foto(TEXT("andando"), 0);
            Marca(); Mantener(1, { EKeys::S }); Avance(TEXT("retroceder"), .5f);
            Marca(); Mantener(1, { EKeys::W, EKeys::LeftShift }); Avance(TEXT("correr"), .8f);
            Mantener(.1f, {}, { EKeys::F }); Foto(TEXT("linterna"), 2);
            Hacer([this, Apunta]() { Apunta(encendida, TEXT("la linterna se enciende")); });
            Mantener(.1f, {}, { EKeys::C }); Esperar(1.2f);
            Hacer([this, Apunta]() { Apunta(postura == 1 && ojos < 1.05f, FString::Printf(TEXT("agacharse (ojos a %.2f)"), ojos)); Cabecear(70); });
            Foto(TEXT("agachado_abajo"), 1);
            Hacer([this]() { Cabecear(0); });
            Mantener(.1f, {}, { EKeys::Z }); Esperar(1.2f);
            Hacer([this, Apunta]() { Apunta(postura == 2, FString::Printf(TEXT("tumbarse (ojos a %.2f)"), ojos)); });
            Marca(); Mantener(1.5f, { EKeys::W }); Avance(TEXT("arrastrarse"), .4f); Foto(TEXT("tumbado"), .3f);
            Mantener(.1f, {}, { EKeys::Z }); Esperar(1.5f);
            Hacer([this]() { Cabecear(55); });
            Foto(TEXT("de_pie_abajo"), 1);
            Hacer([this]() { Cabecear(0); });
            Mantener(2, { EKeys::V });
            e->pasos.Add([this](float t, float) { abajo.Add(EKeys::V); return t >= .5f; });
            Hacer([this, e, que]()
            {
                abajo.Add(EKeys::V);      // la foto se toma con la tecla aún pulsada
                const FString f = FPaths::ProjectSavedDir() / TEXT("pruebas") / FString::Printf(TEXT("%s_%02d_tercera.png"), *que, e->capturas++);
                FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(f), false, false);
            });
            Mantener(.3f, { EKeys::V });
            Marca(); Mantener(.1f, {}, { EKeys::SpaceBar });
            TSharedRef<float> alto = MakeShared<float>(0);
            e->pasos.Add([this, antes, alto](float t, float) { *alto = FMath::Max(*alto, body.position.y - antes->y); return t >= 1.5f; });
            Hacer([Apunta, alto]() { Apunta(*alto > .15f, FString::Printf(TEXT("saltar: sube %.2f m"), *alto)); });
        }
        else if (que == TEXT("puertas"))
        {
            Esperar(1);
            int n = 0;
            for (int i = 0; i < juego->puertas.Num(); i++)
                for (float lado : { 1.f, -1.f })
                {
                    FPuerta* p = juego->puertas[i].Get();
                    const FString nombre = FString::Printf(TEXT("puerta %d (id %d) lado %+.0f"), i, p->id, lado);
                    // Lo que no se puede probar tal cual: un lado sin suelo (la puerta da a una pared) o ya metido en un paso.
                    TSharedRef<bool> fuera = MakeShared<bool>(false);
                    Hacer([this, p, lado, Ir, Nota, nombre, fuera]()
                    {
                        for (const TUniquePtr<FPuerta>& q : juego->puertas) q->Restablecer();
                        V3 centro = p->Centro(), normal = p->Normal() * lado;
                        V3 pie(centro.x + normal.x * .85f, centro.y - 1.08f, centro.z + normal.z * .85f);
                        V3 hacia = -normal;
                        Fisica::Golpe suelo;
                        *fuera = !Fisica::Raycast(GetWorld(), pie + V3::up() * .5f, V3::down(), 1.5f, suelo, this) || EnUnPaso(juego, pie);
                        if (*fuera) Nota(nombre + TEXT(": a ese lado no se puede estar, no se prueba"));
                        else Ir(pie, FMath::Atan2(hacia.x, hacia.z) * U::Rad2Deg, 8);
                    });
                    Esperar(.3f);
                    Mantener(0, {}, { EKeys::E });
                    Esperar(1.3f);
                    // Si se abre hacia el jugador, el cuerpo la frena: apartarse, cerrarla y volver a abrir.
                    TSharedRef<bool> frenada = MakeShared<bool>(false);
                    Hacer([p, frenada, fuera]() { *frenada = !*fuera && p->Frenada(); });
                    e->pasos.Add([this, frenada](float t, float) { if (*frenada) abajo.Add(EKeys::S); return !*frenada || t >= .35f; });
                    e->pasos.Add([this, frenada](float t, float) { if (*frenada && t == 0) ahora.Add(EKeys::E); return !*frenada || t >= 1.3f; });
                    e->pasos.Add([this, frenada](float t, float) { if (*frenada && t == 0) ahora.Add(EKeys::E); return !*frenada || t >= 1.3f; });
                    Hacer([this, p, Apunta, nombre, fuera]()
                    {
                        if (!*fuera) Apunta(p->Abierta() && !p->Frenada(), FString::Printf(TEXT("%s: abre (abierta %d, frenada %d)"), *nombre, p->Abierta() ? 1 : 0, p->Frenada() ? 1 : 0));
                    });
                    if (n++ % 6 == 0) Foto(FString::Printf(TEXT("puerta%d"), i), .5f);
                    Mantener(1.6f, { EKeys::W });
                    Hacer([this, p, lado, Apunta, Nota, nombre, fuera]()
                    {
                        if (*fuera) return;
                        V3 d = body.position - p->Centro();
                        float cruce = U::Dot(d, p->Normal() * lado);
                        if (d.magnitude() > 8 && EnUnPaso(juego, V3(p->Centro().x, 0, p->Centro().z) - p->Normal() * lado * .6f))
                            Nota(nombre + TEXT(": al cruzar entra en el paso a otra zona"));
                        else if (!HaySuelo(this, V3(p->Centro().x, p->Centro().y - 1.08f, p->Centro().z) - p->Normal() * lado * .85f))
                            Nota(nombre + TEXT(": detrás no hay sitio, basta con que abra"));
                        else
                            Apunta(cruce < -.15f && body.position.y > juego->LimiteCaida(), FString::Printf(TEXT("%s: cruza (queda a %.2f m del plano)"), *nombre, cruce));
                    });
                }
        }
        else if (que == TEXT("trepar"))
        {
            // Los mismos casos que la prueba de Unity: bloques de distinta altura delante, en un claro junto a la entrada.
            TSharedRef<V3> campo = MakeShared<V3>(body.position);
            Esperar(2);
            Hacer([this, campo, Nota]()
            {
                const V3 inicio = body.position;
                for (int r = 0; r < 400; r++)
                {
                    const V3 p = inicio + V3((r % 20 - 10) * 2.f, 0, (r / 20 - 10) * 2.f);
                    Fisica::Golpe suelo;
                    if (!Fisica::Raycast(GetWorld(), p + V3::up(), V3::down(), 1.5f, suelo, this) || suelo.point.y > inicio.y + .1f) continue;
                    FCollisionObjectQueryParams que_;
                    que_.AddObjectTypesToQuery(ECC_WorldStatic);
                    que_.AddObjectTypesToQuery(ECC_WorldDynamic);
                    if (GetWorld()->OverlapAnyTestByObjectType(U::A(p + V3(0, 1.4f, .9f)), FQuat::Identity, que_,
                                                               FCollisionShape::MakeBox(FVector(190, 140, 110)))) continue;
                    *campo = V3(p.x, suelo.point.y, p.z);
                    break;
                }
                Nota(FString::Printf(TEXT("campo en %.2f, %.2f, %.2f"), campo->x, campo->y, campo->z));
            });

            TSharedRef<TArray<TWeakObjectPtr<AActor>>> puestos = MakeShared<TArray<TWeakObjectPtr<AActor>>>();
            TSharedRef<float> subida = MakeShared<float>(0);
            TSharedRef<int> tipo = MakeShared<int>(-1);
            UStaticMesh* cubo = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
            auto Bloque = [this, puestos, cubo](const V3& centro, float ancho, float alto, float fondo)
            {
                AStaticMeshActor* a = GetWorld()->SpawnActor<AStaticMeshActor>();
                UStaticMeshComponent* m = a->GetStaticMeshComponent();
                m->SetMobility(EComponentMobility::Movable);
                m->SetStaticMesh(cubo);
                m->SetCollisionProfileName(TEXT("BlockAll"));
                a->SetActorLocation(U::A(centro));
                a->SetActorScale3D(FVector(fondo, ancho, alto));
                puestos->Add(a);
            };
            // Recoge lo anterior, se coloca y pone el bloque (h = 0: nada delante).
            auto Caso = [this, Hacer, Esperar, campo, puestos, Bloque](float h, float lejos, float ancho, float fondo, bool balda)
            {
                Hacer([this, campo, puestos, Bloque, h, lejos, ancho, fondo, balda]()
                {
                    for (TWeakObjectPtr<AActor>& a : *puestos) if (a.IsValid()) a->Destroy();
                    puestos->Reset();
                    Postura(0);
                    estamina = 1;
                    cansado = false;
                    Trasladar(*campo + V3::up() * .05f, Q());
                    Cabecear(8);
                    if (h > 0) Bloque(*campo + V3(0, h * .5f, lejos + fondo * .5f), ancho, h, fondo);
                    if (balda) Bloque(*campo + V3(0, h + 1.45f + .05f, lejos + .6f), 1.4f, .1f, .8f);
                });
                Esperar(.5f);
            };
            // Espacio y seguir el movimiento hasta que acaba (y un poco más, para que se asiente).
            auto Espacio = [this, e, que, Hacer, Mantener, subida, tipo](const FString& foto)
            {
                TSharedRef<float> base = MakeShared<float>(0);
                Hacer([this, subida, tipo, base]() { *subida = 0; *tipo = -1; *base = body.position.y; });
                Mantener(.1f, {}, { EKeys::SpaceBar });
                TSharedRef<bool> hecha = MakeShared<bool>(false);
                e->pasos.Add([this, e, que, subida, tipo, base, hecha, foto](float t, float)
                {
                    if (mov) *tipo = mov->Tipo;
                    *subida = FMath::Max(*subida, OjosMundo().y - *base);
                    if (!foto.IsEmpty() && t > .45f && !*hecha)
                    {
                        *hecha = true;
                        abajo.Add(EKeys::V);
                        const FString f = FPaths::ProjectSavedDir() / TEXT("pruebas") / FString::Printf(TEXT("%s_%02d_%s.png"), *que, e->capturas++, *foto);
                        FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(f), false, false);
                    }
                    return (!mov && t > 1.2f) || t > 6;
                });
            };

            const TCHAR* Nombres[] = { TEXT("escalon045"), TEXT("mesa080"), TEXT("alto120"), TEXT("bajo033"), TEXT("limite062"), TEXT("limite130") };
            const float Altos[] = { .45f, .80f, 1.20f, .34f, .62f, 1.30f }, Lejos[] = { .45f, .45f, .45f, .55f, .33f, .70f };
            for (int i = 0; i < 6; i++)
            {
                const float h = Altos[i], lejos = Lejos[i];
                const FString nombre = Nombres[i];
                Caso(h, lejos, 1.3f, .9f, false);
                Espacio(i < 3 ? nombre : FString());
                Hacer([this, campo, Apunta, nombre, h, lejos, tipo]()
                {
                    const float alto = body.position.y - campo->y, dentro = body.position.z - (campo->z + lejos);
                    Apunta(FMath::Abs(alto - h) < .08f && dentro > .05f && body.isGrounded && postura == 0 && Rechazo.IsEmpty(),
                           FString::Printf(TEXT("%s: movimiento %d, altura %.2f de %.2f, %.2f m dentro, rechazo '%s'"), *nombre, *tipo, alto, h, dentro, *Rechazo));
                });
            }
            const TCHAR* No[] = { TEXT("demasiado_alto"), TEXT("canto_fino"), TEXT("poste") };
            const float NoAlto[] = { 1.55f, .80f, .80f }, NoAncho[] = { 1.3f, 1.3f, .2f }, NoFondo[] = { .9f, .14f, .9f };
            for (int i = 0; i < 3; i++)
            {
                const FString nombre = No[i];
                Caso(NoAlto[i], .45f, NoAncho[i], NoFondo[i], false);
                Espacio(FString());
                Hacer([this, campo, Apunta, nombre]()
                {
                    Apunta(FMath::Abs(body.position.y - campo->y) < .08f && !Rechazo.IsEmpty() && body.position.z < campo->z + .3f,
                           FString::Printf(TEXT("%s: no sube (rechazo '%s', altura %.2f)"), *nombre, *Rechazo, body.position.y - campo->y));
                });
            }
            Caso(.8f, .45f, 1.3f, .9f, true);
            Espacio(FString());
            Hacer([this, campo, Apunta]()
            {
                Apunta(FMath::Abs(body.position.y - campo->y - .8f) < .1f && postura == 1, FString::Printf(TEXT("balda: arriba agachado (postura %d, altura %.2f)"), postura, body.position.y - campo->y));
            });
            Caso(0, 0, 1, 1, false);
            Espacio(TEXT("salto"));
            Hacer([this, campo, Apunta, subida, tipo]()
            {
                Apunta(*tipo == FMovimientos::Salto && *subida > 1.75f && FMath::Abs(body.position.y - campo->y) < .08f && body.isGrounded,
                       FString::Printf(TEXT("salto quieto: movimiento %d, la cámara llega a %.2f m"), *tipo, *subida));
            });
        }
        else if (que == TEXT("aparte"))
        {
            Hacer([this, Apunta]()
            {
                FControlador c;
                c.mundo = GetWorld();
                c.propio = this;
                c.position = V3(42,24.04f,250);
                auto caminar = [&c](float x, float z)
                {
                    for (int i=0; i<300; ++i)
                    {
                        V3 d(x-c.position.x,0,z-c.position.z);
                        c.Move((d.magnitude()>.03f ? d.normalized()*.03f : d) + V3::down()*.05f,1.f/60);
                        if (d.magnitude()<.01f && c.isGrounded) break;
                    }
                };
                c.position = V3(49,-91.96f,224);
                for (int i=1;i<=26;++i) caminar(49-4.5f*i,224);
                Apunta((c.position-V3(-68,-92,224)).magnitude()<.12f, TEXT("pasillo desde el fondo"));
                for (int i=1;i<=23;++i)
                {
                    caminar(-68,222.5f);
                    caminar(-74.75f,222.5f);
                    caminar(-74.75f,225.5f);
                    caminar(-68,225.5f);
                    if ((c.position-V3(-68,-92+4*i,225.5f)).magnitude()>.12f)
                    {
                        Apunta(false,FString::Printf(TEXT("retorno %d: %.2f %.2f %.2f"),i,c.position.x,c.position.y,c.position.z));
                        break;
                    }
                }
                caminar(-68,224);
                caminar(-63,224);
                Apunta((c.position-V3(-63,0,224)).magnitude()<.12f,TEXT("salida a columnas"));
                c.position = V3(42,24.04f,250);
                for (int dir : {-1,1})
                {
                    float inicio = dir<0 ? 42.f : 39.f;
                    float vuelta = 81.f-inicio;
                    for (int i=1;i<=29;++i)
                    {
                        caminar(inicio,250);
                        caminar(inicio,256.75f);
                        caminar(vuelta,256.75f);
                        caminar(vuelta,250);
                        float y=(dir<0 ? 24.f : -92.f)+dir*i*4.f;
                        bool bien=c.isGrounded && (c.position-V3(vuelta,y,250)).magnitude()<.12f;
                        Apunta(bien,FString::Printf(TEXT("Pozo %d planta %.0f: %.2f %.2f %.2f"),dir,y,c.position.x,c.position.y,c.position.z));
                        if (!bien) return;
                    }
                }
            });
            // Recorrer los dos enlaces al nivel del suelo, ida y vuelta.
            Hacer([this, Apunta]()
            {
                for (int lado : {-1, 1})
                {
                    FControlador c;
                    c.mundo = GetWorld();
                    c.propio = this;
                    c.position = V3(25.f * lado, .05f, 224);
                    bool libre = true;
                    for (int sentido : {1, -1})
                    {
                        for (int i = 0; i < 600; ++i)
                        {
                            c.Move(V3(2.f * lado * sentido, -3, 0) * (1.f / 60), 1.f / 60);
                            libre &= FMath::Abs(c.position.y) < .1f;
                        }
                        libre &= c.isGrounded && FMath::Abs(c.position.x - lado * (sentido == 1 ? 45.f : 25.f)) < .15f;
                    }
                    Apunta(libre, lado == 1 ? TEXT("camino al Pozo y vuelta") : TEXT("camino a columnas y vuelta"));
                }
            });
            // Las salas aparte: pasos con fundido, tienda, pozos y escalera sin fin.
            TSharedRef<V3> entrada = MakeShared<V3>(body.position);
            Esperar(2);
            Hacer([this, entrada]() { *entrada = body.position; });
            for (const TSharedPtr<FJsonObject>& g : juego->Componentes(TEXT("Verticalidad")))
                for (const TSharedPtr<FJsonValue>& v : J::O(g, TEXT("campos"))->GetArrayField(TEXT("pasos")))
                {
                    TSharedPtr<FJsonObject> o = v->AsObject(), caja = J::O(o, TEXT("caja"));
                    const FString nombre = o->GetStringField(TEXT("nombre"));
                    const V3 llegada = J::V(o, TEXT("destino"));
                    bool atraviesa = false;
                    o->TryGetBoolField(TEXT("atraviesa"), atraviesa);
                    if (!atraviesa)
                    {
                        const V3 c = J::V(caja, TEXT("centro")), t = J::V(caja, TEXT("tam"));
                        Hacer([Ir, c, t]() { Ir(V3(c.x, c.y - t.y * .5f, c.z), 0, 0); });
                        Esperar(1.3f);
                        Hacer([this, Apunta, nombre, llegada]()
                        {
                            V3 d = body.position - llegada;
                            Apunta(d.magnitude() < .6f && body.isGrounded, FString::Printf(TEXT("paso %s: llega a %.2f m del destino, suelo %d"), *nombre, d.magnitude(), body.isGrounded ? 1 : 0));
                        });
                        continue;
                    }
                    const V3 muro = J::V(o, TEXT("muro")), normal = J::V(o, TEXT("normal"));
                    const float yaw = FMath::Atan2(-normal.x, -normal.z) * U::Rad2Deg;
                    TSharedRef<int> antes = MakeShared<int>(0);
                    Hacer([Ir, muro, normal, yaw]() { Ir(muro + normal * .46f, yaw, 0); });
                    Foto(nombre, 2);
                    Hacer([this, Ir, muro, normal, yaw, antes]() { *antes = aparte.IsValid() ? aparte->Cruces : -1; Ir(muro + normal * .9f, yaw, 0); });
                    Esperar(.4f);
                    Mantener(1.0f, { EKeys::W });
                    Esperar(.4f);
                    Hacer([this, Apunta, nombre, llegada, antes]()
                    {
                        V3 d = body.position - llegada;
                        d.y = 0;
                        const int cruces = aparte.IsValid() ? aparte->Cruces - *antes : 0;
                        Apunta(cruces == 1 && d.magnitude() < 3 && body.isGrounded, FString::Printf(TEXT("portal %s: %d cruces, a %.2f m del destino"), *nombre, cruces, d.magnitude()));
                    });
                    Foto(nombre + TEXT("_al_otro_lado"), .5f);
                }
            // Un punto sin suelo dentro de cada zona de pozos: hay que caer, morir y volver a la entrada.
            for (const TSharedPtr<FJsonObject>& g : juego->Componentes(TEXT("Verticalidad")))
            for (const TCHAR* cual : { TEXT("pozos"), TEXT("pozoPuente") })
            {
                TSharedPtr<FJsonObject> zona = J::O(J::O(g, TEXT("campos")), cual);
                if (!zona) continue;
                const V3 c = J::V(zona, TEXT("centro")), t = J::V(zona, TEXT("tam"));
                if (t.x <= 0) continue;
                const FString nombre = cual;
                TSharedRef<bool> cayo = MakeShared<bool>(false);
                Hacer([this, Ir, c, t, Apunta, nombre]()
                {
                    for (float x = -t.x / 2 + .5f; x < t.x / 2; x += .4f)
                        for (float z = -t.z / 2 + .5f; z < t.z / 2; z += .4f)
                        {
                            bool libre = true;
                            for (const V3& d : { V3(), V3(.4f, 0, 0), V3(-.4f, 0, 0), V3(0, 0, .4f), V3(0, 0, -.4f) })
                            {
                                Fisica::Golpe suelo;
                                libre &= !Fisica::Raycast(GetWorld(), V3(c.x + x, .5f, c.z + z) + d, V3::down(), 3, suelo, this);
                            }
                            if (!libre) continue;
                            Ir(V3(c.x + x, 0, c.z + z), 0, 20);
                            return;
                        }
                    Apunta(false, nombre + TEXT(": no se ha encontrado ningún hueco"));
                });
                e->pasos.Add([this, cayo](float time, float) { *cayo |= aparte.IsValid() && aparte->Cayendo(); return time >= 2.6f; });
                Foto(TEXT("cayendo_") + nombre, 0);
                e->pasos.Add([this](float time, float) { return time >= 10 || (aparte.IsValid() && !aparte->Cayendo()); });
                Esperar(.5f);
                Hacer([this, Apunta, cayo, entrada, nombre]()
                {
                    V3 d = body.position - *entrada;
                    Apunta(*cayo && d.magnitude() < 1, FString::Printf(TEXT("%s: cae %d y vuelve a la entrada (a %.2f m)"), *nombre, *cayo ? 1 : 0, d.magnitude()));
                });
            }
            // Escalera sin fin: desde cualquier piso se pasa al mismo punto de la vuelta de verdad.
            const TArray<FLugar> todos = Lugares(juego);
            const FLugar* descansillo = todos.FindByPredicate([](const FLugar& x) { return x.nombre == TEXT("Primer descansillo"); });
            if (!descansillo) Hacer([Apunta]() { Apunta(false, TEXT("escalera sin fin: no está el lugar")); });
            else
            {
                const V3 pie = descansillo->pie;
                const float yaw = descansillo->rumbo;
                const V3 eje = J::V(juego->Componentes(TEXT("EscaleraInfinita"))[0], TEXT("p"));
                for (int k : { 0, 1, 2, 3, -2, -3, 4, -4, 40, 41, -40, -41 })
                {
                    const V3 sitio = eje + Q::Euler(0, -90.f * k, 0) * (pie - eje) + V3::up() * (k * 1.6f);
                    const V3 queda = sitio - V3::up() * (6.4f * FMath::RoundToFloat(k == 2 || k == -2 ? 0 : k * .25f));
                    Hacer([Ir, sitio, yaw, k]() { Ir(sitio, yaw - 90.f * k, 25); });
                    Esperar(.8f);
                    Hacer([this, Apunta, k, queda]()
                    {
                        const V3 d = body.position - queda;
                        Apunta(d.magnitude() < .25f && body.isGrounded,
                               FString::Printf(TEXT("escalera sin fin, tramo %+d: a %.2f m de donde debe, suelo %d"), k, d.magnitude(), body.isGrounded ? 1 : 0));
                    });
                    if (k == 2 || k == 40) Foto(FString::Printf(TEXT("escalera_%d"), k), .5f);
                }
            }
            // La Entrada al vacío se repite: se puede estar en la misma repisa muchos pisos más arriba o más abajo.
            for (int k : { 0, 1, 5, -1, -2 })
            {
                TSharedRef<V3> sitio = MakeShared<V3>();
                Hacer([this, Ir, sitio, k]() { Ir(V3(0, k * infinito->Periodo(), 206), 0, 0); *sitio = V3(0, 0, 206); });
                Esperar(.8f);
                Hacer([this, Apunta, sitio, k]()
                {
                    const float d = (body.position - *sitio).magnitude();
                    Apunta(d < .25f && body.isGrounded && FMath::Abs(body.position.y) < .3f, FString::Printf(TEXT("vacío, repetición %+d: a %.2f m, suelo %d"), k, d, body.isGrounded ? 1 : 0));
                });
                if (k == 5) Foto(TEXT("vacio_arriba"), 6);
            }
            // La costura: el mismo sitio justo antes y justo después de pasar de una vuelta a otra.
            for (int v = 0; v < 2; v++)
            {
                const FString nombre = v ? TEXT("costura_vacio") : TEXT("costura_escalera");
                Hacer([Ir, v]() { if (v) Ir(V3(0, 12, 206), 20, 0); else Ir(V3(167.356f, 3.2f, 48.1f), 200, 20); });
                Foto(nombre + TEXT("_0"), 4);
                Hacer([this, e, que, nombre, v]()
                {
                    infinito->Saltar(*this, v ? -18.f : -6.4f);
                    const FString f = FPaths::ProjectSavedDir() / TEXT("pruebas") / FString::Printf(TEXT("%s_%02d_%s_1.png"), *que, e->capturas++, *nombre);
                    FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(f), false, false);
                });
                Foto(nombre + TEXT("_2"), .1f);
                Foto(nombre + TEXT("_3"), 3);
            }
            // Por las escaleras se va al paso de andar: seis metros en línea recta, primero hacia abajo.
            for (int sube = 0; sube < 2; sube++)
            {
                TSharedRef<V3> marca = MakeShared<V3>();
                Hacer([Ir, sube]() { if (sube) Ir(V3(0, 0, 206.2f), 0, 0); else Ir(V3(0, 3, 214.8f), 180, 10); });
                Esperar(.6f);
                Mantener(1.1f, { EKeys::W });
                Hacer([this, marca]() { *marca = body.position; });
                Mantener(1.5f, { EKeys::W });
                Hacer([this, Apunta, marca, sube]()
                {
                    const V3 d = body.position - *marca;
                    const float v = FMath::Abs(d.z) / 1.5f;
                    Apunta(v > (sube ? 1.45f : 1.75f) && FMath::Abs(d.y) > .8f, FString::Printf(TEXT("%s escaleras a %.2f m/s (%.2f m de desnivel)"), sube ? TEXT("subir") : TEXT("bajar"), v, d.y));
                });
            }
            // Tirarse al vacío: se cae sin fin y se despierta en la entrada.
            TSharedRef<int> antesVacio = MakeShared<int>(0);
            Hacer([this, antesVacio, Ir]()
            {
                *antesVacio = infinito->Despertares;
                Ir(V3(14.0f, 3, 229.0f), 0, 20);
            });
            Foto(TEXT("cayendo_vacio"), 1.5f);
            e->pasos.Add([this, antesVacio](float time, float) { return time >= 25 || infinito->Despertares > *antesVacio; });
            Esperar(4);
            Hacer([this, Apunta, antesVacio]()
            {
                const float d = (body.position - V3(0, 0, 202)).magnitude();
                Apunta(infinito->Despertares == *antesVacio + 1 && d < 1 && body.isGrounded, FString::Printf(TEXT("caída al vacío: %d despertares, a %.2f m de la entrada"), infinito->Despertares - *antesVacio, d));
            });
            // Tirarse al Pozo desde arriba: se llega al fondo y se sigue de pie.
            Hacer([Ir]() { Ir(V3(70, 22, 236), 180, 40); });
            Foto(TEXT("pozo_cayendo"), 2);
            e->pasos.Add([this](float time, float) { return time >= 14 || (time > .5f && body.isGrounded); });
            Foto(TEXT("pozo_impacto"), .15f);
            Esperar(2);
            Hacer([this, Apunta]() { Apunta(body.isGrounded && FMath::Abs(body.position.y + 92) < .3f, FString::Printf(TEXT("caída al Pozo: acaba a %.2f m"), body.position.y)); });
            Foto(TEXT("pozo_fondo"), .5f);
            // Las puertas de la tienda no se abren.
            Hacer([Ir]() { Ir(V3(-220, 0, 22), 180, 0); });
            Foto(TEXT("tienda_puerta"), 2);
            Mantener(2.5f, { EKeys::W });
            Hacer([this, Apunta]() { Apunta(body.position.z > 19.9f && body.position.z < 20.8f, FString::Printf(TEXT("puerta de la tienda cerrada: se para en z %.2f"), body.position.z)); });
            // Los científicos siguen al jugador con la cabeza.
            for (float x : { 33.f, 38.f })
            {
                Hacer([Ir, x]() { Ir(V3(x, 0, -36.6f), 180, -16); });
                Foto(FString::Printf(TEXT("cientificos_%.0f"), x), 5);
                Hacer([this, Apunta, x]()
                {
                    int hay = 0, miran = 0;
                    for (TActorIterator<ACientificos> it(GetWorld()); it; ++it) { hay = it->Hay(); miran = it->Miran; }
                    Apunta(hay == 3 && miran == 3, FString::Printf(TEXT("científicos desde x %.0f: miran %d de %d"), x, miran, hay));
                });
            }
        }
        else if (que == TEXT("mapa"))
        {
            // Los pasillos que sustituyen a los teletransportes: andando de punta a punta, ida y vuelta.
            Esperar(1);
            Hacer([this, Apunta]()
            {
                struct FRuta { FString Key; TArray<FVector2D> Value; };
                const TArray<FRuta> rutas = {
                    { TEXT("pasillo oeste al Nivel 0"), { { -1.6, 125.2 }, { -8.4, 125.2 }, { -8.4, 104.6 } } },
                    { TEXT("pasillo este al Nivel 0"), { { 22, 122 }, { 27.6, 122 }, { 27.6, 104.6 } } },
                    { TEXT("pasillo este hacia el norte"), { { 27.6, 122 }, { 27.6, 140 } } },
                    { TEXT("del zigzag al vacío"), { { 21.6, 134 }, { 21.6, 140 }, { 27.6, 140 }, { 27.6, 148.6 }, { 33, 148.6 }, { 33, 163.5 }, { 29.1, 165.5 }, { 29.1, 183.6 }, { 0, 183.6 }, { 0, 206 } } },
                    { TEXT("de Las Fosas al vestíbulo"), { { 9.9, 176.4 }, { 9.9, 183.6 }, { 0, 183.6 } } } };
                for (const FRuta& r : rutas)
                    for (int vuelta = 0; vuelta < 2; vuelta++)
                    {
                        TArray<FVector2D> p = r.Value;
                        if (vuelta) Algo::Reverse(p);
                        FControlador c;
                        c.mundo = GetWorld();
                        c.propio = this;
                        c.position = V3(p[0].X, .06f, p[0].Y);
                        bool bien = true;
                        for (int k = 1; k < p.Num() && bien; k++)
                        {
                            for (int i = 0; i < 1500; i++)
                            {
                                const V3 d(p[k].X - c.position.x, 0, p[k].Y - c.position.z);
                                c.Move((d.magnitude() > .05f ? d.normalized() * .05f : d) + V3::down() * .05f, 1.f / 60);
                                if (d.magnitude() < .02f) break;
                            }
                            bien = c.isGrounded && FMath::Abs(c.position.y) < .1f && FVector2D(c.position.x - p[k].X, c.position.z - p[k].Y).Size() < .1f;
                        }
                        Apunta(bien, FString::Printf(TEXT("%s%s: queda en %.2f %.2f %.2f"), *r.Key, vuelta ? TEXT(", de vuelta") : TEXT(""), c.position.x, c.position.y, c.position.z));
                    }
            });
            // La puerta de Las Fosas: se abre y se sigue andando.
            Hacer([this, Ir]()
            {
                Ir(V3(9.9f, 0, 139), 0, 0);
                for (const TUniquePtr<FPuerta>& p : juego->puertas) if ((p->Centro() - V3(9.9f, 1.1f, 141)).magnitude() < 1) p->Accionar(V3(9.9f, 1.6f, 139));
            });
            Esperar(1.6f);
            Mantener(2.2f, { EKeys::W });
            Hacer([this, Apunta]() { Apunta(body.position.z > 141.8f && body.position.z < 146 && FMath::Abs(body.position.x - 9.9f) < 1, FString::Printf(TEXT("cruzar la puerta de Las Fosas: %.2f %.2f %.2f"), body.position.x, body.position.y, body.position.z)); });
            Foto(TEXT("fosas"), 2);
            // Volar: sin cansarse, a través de la pared, y al volver a andar se pisa suelo.
            TSharedRef<V3> antes = MakeShared<V3>();
            Hacer([this, Ir, antes]() { Ir(V3(12, 0, 108), 90, 0); *antes = body.position; });
            Esperar(.5f);
            Mantener(0, {}, { EKeys::F10 });
            Mantener(1, { EKeys::W, EKeys::LeftShift });
            Hacer([this, Apunta, antes]() { Apunta(Volando() && body.position.x - antes->x > 25 && estamina > .999f, FString::Printf(TEXT("volar: %.1f m en un segundo a través de la pared, estamina %.2f"), body.position.x - antes->x, estamina)); });
            Mantener(1, { EKeys::SpaceBar });
            Hacer([this, Apunta]() { Apunta(body.position.y > 8, FString::Printf(TEXT("volar hacia arriba: %.1f m"), body.position.y)); });
            Mantener(0, {}, { EKeys::F10 });
            Esperar(1);
            Hacer([this, Apunta]() { Apunta(!Volando() && body.isGrounded, FString::Printf(TEXT("volver a andar: en %.1f %.1f %.1f, suelo %d"), body.position.x, body.position.y, body.position.z, body.isGrounded ? 1 : 0)); });
            // Las puertas cerradas: sale el aviso, se empuja y no se pasa.
            for (int i = 0; i < cerradas.Num(); i++)
            {
                const FCerrada p = cerradas[i];
                TSharedRef<bool> aviso = MakeShared<bool>(false);
                const float yaw = FMath::Atan2(-p.normal.x, -p.normal.z) * U::Rad2Deg;
                Hacer([Ir, p, yaw]() { Ir(p.centro + p.normal * .95f - V3::up() * 1.08f, yaw, 8); });
                Esperar(.4f);
                Hacer([this, aviso]() { *aviso = cerrada >= 0; });
                Mantener(0, {}, { EKeys::E });
                if (i % 5 == 0 || i == 19) Foto(FString::Printf(TEXT("cerrada_%02d"), i), .3f);
                Mantener(.9f, { EKeys::W });
                Hacer([this, Apunta, p, i, aviso]()
                {
                    const float d = U::Dot(body.position - p.centro, p.normal);
                    Apunta(*aviso && d > .1f && d < .7f && body.isGrounded, FString::Printf(TEXT("puerta cerrada %d (%.1f %.1f): aviso %d, se para a %.2f m"), i, p.centro.x, p.centro.z, *aviso ? 1 : 0, d));
                });
            }
        }
        else if (que == TEXT("interfaz"))
        {
            // Panel F9 y misiones: se abren, se cumplen, se guardan y sobreviven a un guardado roto.
            Esperar(2);
            Mantener(.1f, {}, { EKeys::F9 });
            Esperar(.6f);
            Hacer([this, e, que, Apunta]()
            {
                Apunta(panel->abierto, TEXT("F9 abre el panel"));
                const FString f = FPaths::ProjectSavedDir() / TEXT("pruebas") / FString::Printf(TEXT("%s_%02d_panel.png"), *que, e->capturas++);
                FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(f), true, false);
            });
            Esperar(.4f);
            Mantener(.1f, {}, { EKeys::F9 });
            Esperar(.3f);
            Hacer([this, Apunta]() { Apunta(!panel->abierto, TEXT("F9 lo cierra")); });
            Hacer([this, Apunta]()
            {
                if (!misiones) { Apunta(false, TEXT("no cargan las misiones")); return; }
                misiones->Reiniciar();
                misiones->Aceptar(0);
                Apunta(misiones->activa == 0 && misiones->pasos.Num() == 2, FString::Printf(TEXT("aceptar la primera: %d pasos"), misiones->pasos.Num()));
            });
            Hacer([Ir]() { Ir(V3(-4, 0, -35.9f), 0, 0); });
            Esperar(1);
            Hacer([this, Apunta]() { Apunta(misiones && misiones->pasoActual == 1, TEXT("llegar a la sala cumple el primer paso")); });
            TSharedRef<V3> vuelta = MakeShared<V3>(body.position);
            Hacer([this, Ir, vuelta]() { Ir(*vuelta, 0, 0); });
            Esperar(1);
            Hacer([this, Apunta]()
            {
                Apunta(misiones && misiones->Completada(0), TEXT("volver a la entrada la completa"));
                FMisiones otra;
                otra.Cargar(*this, TEXT("misiones_prueba.json"));
                Apunta(otra.Completada(0), TEXT("el guardado se recupera al volver a cargar"));
                AJuego::Guardar(TEXT("misiones_prueba.json"), TEXT("{roto"));
                FMisiones limpia;
                const bool carga = limpia.Cargar(*this, TEXT("misiones_prueba.json"));
                Apunta(carga && limpia.Completadas() == 0 && limpia.activa < 0, TEXT("con el guardado roto empieza de cero"));
            });
        }
        else if (que == TEXT("fps"))
        {
            // Sin -benchmark: el tiempo de cada fotograma en unos cuantos sitios variados.
            const TCHAR* Sitios[] = { TEXT("Donde empiezas"), TEXT("Los sofás"), TEXT("La gran sala"), TEXT("Piscinas"), TEXT("El aparcamiento, desde dentro"),
                                      TEXT("Electrónica"), TEXT("Vista del atrio"), TEXT("En el centro"), TEXT("Frente al puente"), TEXT("Los científicos"), TEXT("El Pozo"), TEXT("Entrada al vacio"), TEXT("Primer descansillo") };
            const TArray<FLugar> todos = Lugares(juego);
            Esperar(4);
            for (const TCHAR* q : Sitios)
            {
                const FLugar* l = todos.FindByPredicate([&](const FLugar& x) { return x.nombre == q; });
                if (!l) { Nota(FString(TEXT("no existe el lugar ")) + q); continue; }
                const FLugar lugar = *l;
                Hacer([Ir, lugar]() { Ir(lugar.pie, lugar.rumbo, lugar.cabeceo); });
                Esperar(2);
                TSharedRef<TArray<float>> ms = MakeShared<TArray<float>>();
                TSharedRef<FVector> hilos = MakeShared<FVector>(FVector::ZeroVector);   // juego, dibujo y tarjeta, sumados
                e->pasos.Add([ms, hilos](float t, float dt)
                {
                    ms->Add(dt * 1000);
                    *hilos += FVector(FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime),
                                      FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
                    return t >= 3;
                });
                Hacer([Nota, ms, hilos, lugar]()
                {
                    ms->Sort();
                    float suma = 0;
                    for (float m : *ms) suma += m;
                    const float media = suma / FMath::Max(1, ms->Num()), lento = (*ms)[FMath::Min(ms->Num() - 1, ms->Num() * 99 / 100)];
                    const FVector h = *hilos / FMath::Max(1, ms->Num());
                    Nota(FString::Printf(TEXT("%s: %.0f imágenes/s de media (%.1f ms), el 1%% peor a %.0f | juego %.1f, dibujo %.1f, tarjeta %.1f ms"),
                                         *lugar.nombre, 1000 / media, media, 1000 / lento, h.X, h.Y, h.Z));
                });
            }
        }
        else if (que == TEXT("apagado"))
        {
            // Una zona con apagón, mirando a sus luminarias: encendida, apagada y de vuelta.
            TSharedRef<bool> puesto = MakeShared<bool>(false);
            Esperar(3);
            Hacer([this, Ir, Apunta, puesto]()
            {
                FString texto;
                TArray<TSharedPtr<FJsonValue>> lista;
                FFileHelper::LoadFileToString(texto, *(FPaths::ProjectContentDir() / TEXT("Datos/luminarias.json")));
                FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(texto), lista);
                for (const TSharedPtr<FJsonValue>& v : lista)
                {
                    TSharedPtr<FJsonObject> o = v->AsObject();
                    if (int(J::N(o, TEXT("g"))) != 1) continue;
                    const V3 l = J::V(o->GetArrayField(TEXT("p")));          // Unreal: X, Y, Z en cm
                    const V3 lampara(l.y * .01f, l.z * .01f, l.x * .01f);
                    for (int yaw = 0; yaw < 360; yaw += 45)
                    {
                        const V3 atras = Q::Euler(0, float(yaw), 0) * V3::forward() * -3.f;
                        Fisica::Golpe suelo, pared;
                        if (!Fisica::Raycast(GetWorld(), lampara + atras - V3::up() * .3f, V3::down(), 6, suelo, this)) continue;
                        const V3 ojos = suelo.point + V3::up() * 1.6f, hacia = lampara - V3::up() * .1f - ojos;
                        if (Fisica::Raycast(GetWorld(), ojos, hacia.normalized(), hacia.magnitude() - .3f, pared, this)) continue;
                        Ir(suelo.point, float(yaw), -FMath::Atan2(hacia.y, 3.f) * U::Rad2Deg);
                        *puesto = true;
                        return;
                    }
                }
                Apunta(false, TEXT("no hay desde dónde mirar una luminaria con apagón"));
            });
            Esperar(1);
            const float Fase[] = { -4, 4, -4 };
            const TCHAR* Nombre[] = { TEXT("encendida"), TEXT("apagada"), TEXT("de_vuelta") };
            for (int i = 0; i < 3; i++)
            {
                const float fase = Fase[i];
                Hacer([this, fase]()
                {
                    // El grupo 1 falla cada 24 s y el fallo empieza en el segundo 14.
                    for (TActorIterator<ALamparas> it(GetWorld()); it; ++it)
                        it->Adelanto = fase + 14 - FMath::Fmod(GetWorld()->GetTimeSeconds(), 24.f);
                });
                Esperar(.8f);
                Foto(Nombre[i], .3f);
            }
        }
        else if (que == TEXT("tienda"))
        {
            // Comprar en el ordenador como lo haría el jugador, ver salir el paquete, cogerlo y que se cierre.
            using EE = FTienda::EEstado;
            if (!tienda) { Apunta(false, TEXT("no hay tienda")); return; }
            FTienda* v = tienda.Get();
            const V3 centro = v->Centro();
            auto Mirar = [this](const V3& a) { const V3 d = a - OjosMundo(); rumbo = Q::Euler(0, FMath::Atan2(d.x, d.z) * U::Rad2Deg, 0); Cabecear(-FMath::Atan2(d.y, FVector2D(d.x, d.z).Size()) * U::Rad2Deg); };
            auto Hasta = [e, v, Apunta](EE meta, float tope, const FString& que2)
            {
                e->pasos.Add([v, meta, tope, que2, Apunta](float t, float)
                {
                    if (v->Estado() == meta) { Apunta(true, FString::Printf(TEXT("%s a los %.1f s"), *que2, t)); return true; }
                    if (t < tope) return false;
                    Apunta(false, que2 + TEXT(": no llega"));
                    return true;
                });
            };
            Hacer([Ir]() { Ir(V3(37.9f, 0, -36.6f), 180, 6); });
            Foto(TEXT("conjunto"), 4);
            Hacer([Ir]() { Ir(V3(39.5f, 0, -37.35f), 180, 6); });
            Foto(TEXT("maquina"), 2);
            Hacer([this, Ir, Mirar, centro]() { Ir(V3(37.0f, 0, -37.65f), 180, 0); Mirar(centro); });
            Foto(TEXT("ordenador"), 2);
            Hacer([v, Apunta, this]() { Apunta(!v->Ocupado() && v->Saldo() == 500 && v->Tengo(TEXT("linterna")) == 0 && !v->PaqueteALaVista() && v->Abierta() == 0, TEXT("en reposo: 500 cr, sin paquete y persiana cerrada")); });
            Mantener(.05f, {}, { EKeys::E });
            Esperar(1);
            Hacer([v, Apunta]() { Apunta(v->Ocupado(), TEXT("E sienta al jugador en el ordenador")); v->manual = true; });
            // El puntero se lleva a cada botón por su nombre, tal como quedó dibujado.
            auto Clic = [&](const TCHAR* boton)
            {
                const FString b = boton;
                Hacer([v, Apunta, b]()
                {
                    const FVector2D s = v->Sitio(b);
                    if (s.X < 0) Apunta(false, TEXT("no está a la vista: ") + b);
                    v->puntero = s;
                    v->clic = s.X >= 0;
                });
                Esperar(.12f);
            };
            auto Doble = [&](const TCHAR* icono) { Clic(icono); Clic(icono); };
            Foto(TEXT("pantalla"), .6f);
            Doble(TEXT("Correo interno"));
            Hacer([v, Apunta]() { Apunta(v->Abierto(TEXT("Correo interno")), TEXT("doble clic abre el correo")); });
            Clic(TEXT("Persiana de la Sala 0"));
            Foto(TEXT("correo"), .3f);
            Clic(TEXT("Cerrar Correo interno"));
            Hacer([v, Apunta]() { Apunta(!v->Abierto(TEXT("Correo interno")), TEXT("la X cierra la ventana")); });
            Clic(TEXT("Inicio"));
            Foto(TEXT("menu"), .3f);
            Clic(TEXT("Menu Cámaras"));
            Hacer([v, Apunta]() { Apunta(v->Mensaje().Contains(TEXT("Acceso denegado")), TEXT("las cámaras están restringidas")); });
            Foto(TEXT("denegado"), .3f);
            Clic(TEXT("Aceptar"));
            Doble(TEXT("Calculadora"));
            for (const TCHAR* c : { TEXT("cal7"), TEXT("calx"), TEXT("cal8"), TEXT("cal=") }) Clic(c);
            Hacer([v, Apunta]() { Apunta(v->Calculo() == TEXT("56"), TEXT("calculadora: 7 x 8 = ") + v->Calculo()); });
            Foto(TEXT("calculadora"), .3f);
            Clic(TEXT("Cerrar Calculadora"));
            Doble(TEXT("Bloc de notas"));
            Hacer([v]() { v->manual = false; });
            Mantener(.05f, {}, { EKeys::H });
            Mantener(.05f, {}, { EKeys::E });
            Mantener(.05f, {}, { EKeys::Two });
            Esperar(.1f);
            Hacer([v, Apunta]() { Apunta(v->Ocupado() && v->Bloc() == TEXT("he2"), TEXT("en el bloc se escribe, y la E no levanta: ") + v->Bloc()); v->manual = true; });
            Foto(TEXT("bloc"), .3f);
            Clic(TEXT("Guardar"));
            Hacer([v, Apunta]() { Apunta(v->Guardado() == TEXT("he2"), TEXT("el bloc guarda las notas")); });
            Clic(TEXT("Aceptar"));
            Clic(TEXT("Cerrar Bloc de notas"));
            Doble(TEXT("Suministros"));
            Foto(TEXT("recien"), 0);
            Hacer([v, Apunta]()
            {
                TSet<FString> claves;
                for (const FArticulo& a : v->Articulos()) claves.Add(a.clave);
                Apunta(claves.Num() == 17, FString::Printf(TEXT("%d artículos con clave propia"), claves.Num()));
            });
            for (int i = 0; i < 7; i++) Clic(TEXT("Bajar lista"));
            Clic(TEXT("Tarjeta de acceso, nivel 1"));
            Hacer([v, Apunta]() { Apunta(v->Sitio(TEXT("Comprar")).X < 0, TEXT("la tarjeta de 5000 no se puede pagar con 500")); });
            Foto(TEXT("lista_abajo"), .3f);
            Clic(TEXT("Seccion Dispositivos"));
            Clic(TEXT("Dron explorador"));
            Hacer([v, Apunta]() { Apunta(v->Sitio(TEXT("Comprar")).X > 0 && v->Sitio(TEXT("Linterna")).X < 0, TEXT("la sección enseña solo lo suyo y el dron se puede comprar")); });
            Foto(TEXT("seccion"), .3f);
            Clic(TEXT("Seccion Todo"));
            Clic(TEXT("Linterna"));
            for (int giro = 0; giro < 2; giro++)
            {
                e->pasos.Add([v, giro](float t, float) { v->puntero = FVector2D(700 + 90 * FMath::Cos(t * 9), 440 + 90 * FMath::Sin(t * 9)); return t >= (giro ? .25f : 1.5f); });
                if (giro == 0) Hacer([e, que]()
                {
                    const FString f = FPaths::ProjectSavedDir() / TEXT("pruebas") / FString::Printf(TEXT("%s_%02d_moviendo.png"), *que, e->capturas++);
                    FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(f), false, false);
                });
            }
            Hacer([v]() { v->puntero = FVector2D(500, 400); });
            Foto(TEXT("tienda"), 1.5f);
            Clic(TEXT("Comprar"));
            Hacer([v, Apunta]() { Apunta(v->Saldo() == 500 && v->Mensaje().Contains(TEXT("Linterna")), TEXT("comprar pide confirmación antes de cobrar")); });
            Foto(TEXT("confirmar"), .3f);
            Clic(TEXT("No"));
            Hacer([v, Apunta]() { Apunta(v->Estado() == EE::Reposo && v->Saldo() == 500, TEXT("cancelar no cobra nada")); });
            Clic(TEXT("Comprar"));
            Clic(TEXT("Si"));
            Hacer([v, Apunta]() { Apunta(v->Estado() == EE::Pedido && v->Saldo() == 455, FString::Printf(TEXT("confirmar cobra 45: quedan %d"), v->Saldo())); });
            Foto(TEXT("comprado"), .3f);
            Clic(TEXT("Aceptar"));
            Hacer([v, Apunta]() { Apunta(v->Sitio(TEXT("Comprar")).X < 0, TEXT("con un pedido pendiente el botón queda apagado")); v->manual = false; });
            Esperar(2);
            Hacer([v, Apunta]() { Apunta(v->Estado() == EE::Pedido, TEXT("la máquina espera a que se levante")); });
            Mantener(.05f, {}, { EKeys::E });
            Esperar(.45f);
            Hacer([this, v, Ir, Mirar, Apunta]() { Apunta(!v->Ocupado() && !mandosQuietos && !camaraAjena, TEXT("E lo levanta y devuelve los mandos")); Ir(V3(39.75f, 0, -37.45f), 180, 0); Mirar(V3(40.05f, 1.3f, -38.7f)); });
            Hasta(EE::Abre, 3, TEXT("la persiana empieza a subir"));
            Foto(TEXT("subiendo"), .85f);
            Hasta(EE::Sale, 3, TEXT("persiana arriba"));
            Hacer([v, Apunta]() { Apunta(v->Abierta() > .99f && v->PaqueteALaVista(), TEXT("abierta del todo, con el paquete en camino")); });
            Foto(TEXT("fondo"), .1f);
            Foto(TEXT("viene"), 1.3f);
            Hasta(EE::Espera, 6, TEXT("el paquete llega a la bandeja"));
            Hacer([v, Mirar]() { Mirar(v->Paquete()); });
            Foto(TEXT("paquete"), .8f);
            Esperar(3);
            Hacer([v, Apunta]() { Apunta(v->Estado() == EE::Espera, TEXT("no se cierra mientras no se coja")); });
            Hacer([this]() { rumbo = Q::Euler(0, 0, 0); });
            Mantener(.05f, {}, { EKeys::E });
            Esperar(.2f);
            Hacer([v, Mirar, Apunta]() { Apunta(v->Estado() == EE::Espera && v->Tengo(TEXT("linterna")) == 0, TEXT("de espaldas no se coge")); Mirar(v->Paquete()); });
            Esperar(.2f);
            Mantener(.05f, {}, { EKeys::E });
            Esperar(.2f);
            Hacer([v, Apunta]() { Apunta(v->Tengo(TEXT("linterna")) == 1 && !v->PaqueteALaVista(), TEXT("se coge: una linterna y el paquete desaparece")); });
            Foto(TEXT("bajando"), .8f);
            Hasta(EE::Reposo, 4, TEXT("la persiana vuelve a cerrarse"));
            Hacer([v, Apunta]() { Apunta(v->Abierta() < .001f, TEXT("cerrada del todo")); });
            Foto(TEXT("cerrada"), .5f);
            Hacer([v, Apunta]()
            {
                int n = 0;
                while (n < 50 && v->Comprar(0)) { n++; break; }
                Apunta(n == 1 && v->Saldo() == 410, TEXT("se puede volver a comprar"));
            });
            // Se anda alrededor sin engancharse: entre la mesa y el sillón, y por delante de la máquina.
            Hacer([Ir]() { Ir(V3(35.9f, 0, -37.4f), 90, 0); });
            Mantener(3.2f, { EKeys::W });
            Hacer([this, Apunta]() { Apunta(body.position.x > 39.5f, FString::Printf(TEXT("se pasa por delante andando: x %.2f"), body.position.x)); });
        }
        else if (que == TEXT("vistas"))
        {
            FString pedir;
            FParse::Value(FCommandLine::Get(), TEXT("vistas="), pedir, false);
            TArray<FString> nombres;
            pedir.ParseIntoArray(nombres, TEXT("|"));
            TArray<FLugar> todos = Lugares(juego);
            Esperar(3);
            for (const FString& q : nombres)
            {
                // También un punto cualquiera: x,y,z,rumbo,cabeceo
                TArray<FString> n;
                if (q.ParseIntoArray(n, TEXT(",")) == 5)
                {
                    auto N = [n](int i) { return FCString::Atof(*n[i]); };
                    Hacer([Ir, N]() { Ir(V3(N(0), N(1), N(2)), N(3), N(4)); });
                    Foto(TEXT("punto_") + q, 3.5f);
                    continue;
                }
                const FLugar* l = todos.FindByPredicate([&](const FLugar& x) { return x.nombre.Replace(TEXT(" "), TEXT("_")) == q; });
                if (!l) { Nota(TEXT("no existe el lugar ") + q); continue; }
                const FLugar lugar = *l;
                Hacer([Ir, lugar]() { Ir(lugar.pie, lugar.rumbo, lugar.cabeceo); });
                Foto(q, 3.5f);
            }
        }
        if (e->pasos.Num() == 0) Apunta(false, TEXT("prueba desconocida: ") + que);
    }

    abajo.Reset();
    ahora.Reset();
    giroGuion = FVector2D::ZeroVector;
    bool fin = e->listas >= e->pasos.Num();
    if (!fin && e->pasos[e->listas](tPrueba, dt)) { e->listas++; tPrueba = 0; }
    else tPrueba += FMath::Max(dt, KINDA_SMALL_NUMBER);
    if (!suspendido) Actualizar(dt);
    if (e->listas >= e->pasos.Num() && pasoPrueba == 0)
    {
        pasoPrueba = 1;
        const FString texto = FString::Printf(TEXT("prueba %s: %d fallos%s"), *juego->QuePrueba, e->fallos, LINE_TERMINATOR) + e->informe;
        FFileHelper::SaveStringToFile(texto, *(FPaths::ProjectSavedDir() / TEXT("pruebas") / (juego->QuePrueba + TEXT(".txt"))),
                                      FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        FPlatformMisc::RequestExit(false);
    }
}
