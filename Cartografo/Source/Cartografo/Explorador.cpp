#include "Explorador.h"
#include "Juego.h"
#include "Puerta.h"
#include "Equipo.h"
#include "Pantalla.h"
#include "Panel.h"
#include "Misiones.h"
#include "Tablero.h"
#include "Tienda.h"
#include "Aparte.h"
#include "Infinito.h"
#include "Camera/CameraComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/AudioComponent.h"
#include "Components/SceneComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Engine/World.h"

using U::V3;
using U::Q;

namespace
{
    // Estamina: correr dura ~18 s seguidos y se recupera en ~8 s al andar (~5 s parado).
    // Si se vacía, hay que recuperar el 25 % para volver a correr.
    constexpr float DrenajeCorrer = 1.f / 18, RecuperaAndando = 1.f / 8, RecuperaParado = 1.f / 5, UmbralCansado = .25f;
    constexpr float CercaPuerta = 1.2f, GravedadSalto = 9.81f;
    // Posturas: 0 de pie, 1 agachado (C), 2 tumbado (Z). Altura de la cápsula, ojos y velocidad.
    const float Alturas[] = { 1.8f, 1.15f, .6f }, Ojos[] = { 1.61f, .98f, .4f }, Velocidades[] = { 1.9f, 1.1f, .65f };
    constexpr float CandelasPorUnidad = 60;
    float Horizontal(float vertical) { return 2 * FMath::Atan(FMath::Tan(vertical * U::Deg2Rad * .5f) * 16.f / 9) * U::Rad2Deg; }
}

AExplorador::AExplorador()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
    camara = CreateDefaultSubobject<UCameraComponent>(TEXT("Ojos"));
    camara->SetupAttachment(RootComponent);
    camara->FieldOfView = Horizontal(69);
    camara->AspectRatio = 16.f / 9;
    linterna = CreateDefaultSubobject<USpotLightComponent>(TEXT("Linterna"));
    linterna->SetupAttachment(RootComponent);
    linterna->SetMobility(EComponentMobility::Movable);
    linterna->IntensityUnits = ELightUnits::Candelas;
    linterna->AttenuationRadius = 2700;
    linterna->OuterConeAngle = 34;
    linterna->InnerConeAngle = 10.5f;
    linterna->LightColor = FColor(255, 246, 227);
    linterna->bUseInverseSquaredFalloff = true;
    linterna->SetVisibility(false);
}

AExplorador::~AExplorador() = default;
AExplorador::AExplorador(FVTableHelper& Helper) : Super(Helper) {}

void AExplorador::BeginPlay()
{
    Super::BeginPlay();
    juego = AJuego::De(this);
    U::V3 pies(36, .05f, -35.3f);
    TSharedPtr<FJsonObject> ini = J::O(juego->datos, TEXT("_inicio"));
    if (ini) { pies = J::V(ini, TEXT("p")); rumbo = J::Q(ini->GetArrayField(TEXT("q"))); }
    start = pies;
    startRot = rumbo;
    SetActorLocation(FVector::ZeroVector);
    SetActorRotation(FRotator::ZeroRotator);
    body.mundo = GetWorld();
    body.propio = this;
    body.position = pies;
    ojoPos = V3(0, Ojos[0], 0);
    Ajustes(false);
    aire = juego->Fuente(this, TEXT("Aire"), volumenAire, true);
    aire->Play();
    equipo = MakeUnique<FEquipo>(*this);
    panel = MakeUnique<FPanel>();
    // Las pruebas guardan aparte para no tocar la partida.
    misiones = MakeUnique<FMisiones>();
    if (!misiones->Cargar(*this, juego->prueba ? TEXT("misiones_prueba.json") : TEXT("misiones_Nivel0.json"))) misiones.Reset();
    tablero = MakeUnique<FTablero>();
    if (!tablero->Preparar(*this)) tablero.Reset();
    tienda = MakeUnique<FTienda>();
    if (!tienda->Preparar(*this)) tienda.Reset();
    for (const TSharedPtr<FJsonObject>& g : juego->Componentes(TEXT("PuertasCerradas")))
        for (const TSharedPtr<FJsonValue>& v : J::O(g, TEXT("campos"))->GetArrayField(TEXT("puertas")))
            cerradas.Add({ J::V(v->AsObject(), TEXT("centro")), J::V(v->AsObject(), TEXT("normal")) });
    escaleras.Reiniciar(body.position.y);
    Pausa(false);
    Despues(0);
}

// ---------------------------------------------------------------- mandos
bool AExplorador::Tecla(const FKey& k) const
{
    if (guion) return abajo.Contains(k);
    const APlayerController* pc = Cast<APlayerController>(GetController());
    return pc && pc->IsInputKeyDown(k);
}

bool AExplorador::Pulsada(const FKey& k) const
{
    if (guion) return ahora.Contains(k);
    const APlayerController* pc = Cast<APlayerController>(GetController());
    return pc && pc->WasInputKeyJustPressed(k);
}

float AExplorador::EjeRatonX() const
{
    if (guion) return float(giroGuion.X);
    float x = 0, y = 0;
    if (const APlayerController* pc = Cast<APlayerController>(GetController())) pc->GetInputMouseDelta(x, y);
    return x;
}

float AExplorador::EjeRatonY() const
{
    if (guion) return float(giroGuion.Y);
    float x = 0, y = 0;
    if (const APlayerController* pc = Cast<APlayerController>(GetController())) pc->GetInputMouseDelta(x, y);
    return y;
}

bool AExplorador::Puntero(FVector2D& p) const
{
    float x = 0, y = 0;
    const APlayerController* pc = Cast<APlayerController>(GetController());
    if (!pc || !pc->GetMousePosition(x, y)) return false;
    p = FVector2D(x, y);
    return true;
}

void AExplorador::Pausa(bool estado)
{
    paused = estado;
    APlayerController* pc = Cast<APlayerController>(GetController());
    if (!pc) return;
    pc->bShowMouseCursor = estado;
    if (estado)
    {
        FInputModeGameAndUI m;
        m.SetHideCursorDuringCapture(false);
        pc->SetInputMode(m);
    }
    else pc->SetInputMode(FInputModeGameOnly());
}

void AExplorador::Ajustes(bool guardar)
{
    if (guardar)
    {
        AJuego::Guardar(TEXT("ajustes.txt"), FString::Printf(TEXT("%f %f %f %d"), fuerza, sens, volumenAire, bob ? 1 : 0));
        return;
    }
    FString t;
    TArray<FString> v;
    if (AJuego::Leer(TEXT("ajustes.txt"), t)) t.ParseIntoArrayWS(v);
    if (v.Num() < 4) return;
    fuerza = U::Clamp(FCString::Atof(*v[0]), .6f, 1.65f);
    sens = U::Clamp(FCString::Atof(*v[1]), .4f, 5);
    volumenAire = U::Clamp(FCString::Atof(*v[2]), 0, .1f);
    bob = v[3] == TEXT("1");
}

// ---------------------------------------------------------------- puertas, posturas, agua
FPuerta* AExplorador::MirarPuerta()
{
    V3 t = OjosMundo(), delante = MiradaMundo() * V3::forward();
    Fisica::Golpe hit;
    if (Fisica::Raycast(GetWorld(), t, delante, 2.52f, hit))
    {
        int32 id = hit.Id();
        for (const TUniquePtr<FPuerta>& p : juego->puertas)
            if (p->id == id && p->Distancia(t) <= CercaPuerta) return p.Get();
    }
    // Al cruzar, permitir cerrar mirando al hueco aunque la hoja quede de canto.
    for (const TUniquePtr<FPuerta>& p : juego->puertas)
    {
        if (!p->Abierta()) continue;
        V3 delta = p->Centro() + V3::up() * .39f - t;
        if (FVector2D(delta.x, delta.z).Size() > CercaPuerta || U::Dot(delta.normalized(), delante) < .78f) continue;
        Fisica::Golpe block;
        if (!Fisica::Raycast(GetWorld(), t, delta, delta.magnitude(), block) || block.Id() == p->id) return p.Get();
    }
    return nullptr;
}

// Las que están cerradas con llave: la manilla cede un poco y nada más.
void AExplorador::MirarCerrada()
{
    cerrada = -1;
    if (enfocada || Trepando() || mandosQuietos) return;
    const V3 t = OjosMundo(), delante = MiradaMundo() * V3::forward();
    for (int i = 0; i < cerradas.Num(); i++)
    {
        const V3 d = cerradas[i].centro - t;
        const float frente = U::Dot(d, cerradas[i].normal);
        if (d.sqrMagnitude() > 9 || frente > -.05f || frente < -1.6f) continue;
        const float k = U::Dot(delante, cerradas[i].normal);
        if (k > -.2f) continue;
        const V3 toca = delante * (frente / k) - d;           // dónde cae la mirada en el plano de la hoja
        if (FMath::Abs(toca.y) < 1.1f && FVector2D(toca.x, toca.z).Size() < .62f) { cerrada = i; break; }
    }
    if (cerrada < 0 || !Pulsada(EKeys::E)) return;
    avisoCerrada = 1.6f;
    juego->SonarEn(TEXT("Pestillo"), cerradas[cerrada].centro, .7f, 1, 9, FMath::FRandRange(.82f, .9f));
}

// ---------------------------------------------------------------- volar
bool AExplorador::Cabe(const V3& pies) const
{
    FCollisionObjectQueryParams que;
    que.AddObjectTypesToQuery(ECC_WorldStatic);
    que.AddObjectTypesToQuery(ECC_WorldDynamic);
    FCollisionQueryParams sin;
    sin.AddIgnoredActor(this);
    return !GetWorld()->OverlapAnyTestByObjectType(U::A(pies + V3::up() * 1.0f), FQuat::Identity, que, FCollisionShape::MakeCapsule(30, 85), sin);
}

void AExplorador::Volar(bool si)
{
    if (si == volando || suspendido) return;
    if (si)
    {
        CancelarTrepar();
        Postura(0);
        antesDeVolar = body.position;
        volando = true;
        return;
    }
    volando = false;
    // Se vuelve a pisar en el suelo que haya debajo, o en el hueco libre más cercano; si no hay, donde se empezó.
    V3 pies = antesDeVolar;
    bool hay = false;
    for (int r = 0; r <= 10 && !hay; r++)
        for (int k = 0; k < (r ? 12 : 1) && !hay; k++)
        {
            const V3 p = body.position + Q::Euler(0, 30.f * k, 0) * V3::forward() * (.6f * r);
            Fisica::Golpe suelo;
            if (!Fisica::Raycast(GetWorld(), p + V3::up() * .6f, V3::down(), 130, suelo, this)) continue;
            const V3 q(p.x, suelo.point.y + .04f, p.z);
            if (Cabe(q)) { pies = q; hay = true; }
        }
    Trasladar(pies, rumbo);
}

void AExplorador::Vuelo(float dt)
{
    V3 d;
    if (!mandosQuietos)
    {
        const Q mira = rumbo * Q::Euler(tilt, 0, 0);
        d = mira * V3::forward() * ((Tecla(EKeys::W) ? 1.f : 0.f) - (Tecla(EKeys::S) ? 1.f : 0.f)) +
            rumbo * V3(1, 0, 0) * ((Tecla(EKeys::D) ? 1.f : 0.f) - (Tecla(EKeys::A) ? 1.f : 0.f)) +
            V3::up() * ((Tecla(EKeys::SpaceBar) ? 1.f : 0.f) - (Tecla(EKeys::C) || Tecla(EKeys::LeftControl) ? 1.f : 0.f));
    }
    if (d.sqrMagnitude() > 0) body.position += d.normalized() * ((Tecla(EKeys::LeftShift) ? 30.f : 10.f) * dt);
    body.velocity = V3();
    body.isGrounded = false;
    corriendo = cansado = enAire = false;
    drop = 0;
    estamina = 1;
    mostrar = U::MoveTowards(mostrar, 0, dt * 4);
    enfocada = nullptr;
    cerrada = -1;
    escaleras.Reiniciar(body.position.y);
    ojos = Ojos[0];
    ojoPos = V3(0, ojos, 0);
    ojoRot = Q::Euler(tilt, 0, 0);
    if (equipo->Actualizar(FMath::Min(dt, .05f), cycle, V3(), encendida)) Alternar();
}

// Metros de cuerpo bajo la superficie en el punto actual.
float AExplorador::Hundido() const
{
    V3 p = body.position;
    float h = 0;
    TSharedPtr<FJsonObject> c;
    static TArray<TPair<V3, V3>> aguas;
    static const AJuego* de = nullptr;
    if (de != juego)
    {
        de = juego;
        aguas.Reset();
        for (const TSharedPtr<FJsonObject>& g : juego->Componentes(TEXT("Explorador15")))
            for (const TSharedPtr<FJsonValue>& a : J::O(g, TEXT("campos"))->GetArrayField(TEXT("aguas")))
            {
                V3 centro = J::V(a->AsObject(), TEXT("centro")), tam = J::V(a->AsObject(), TEXT("tam"));
                aguas.Add({ centro - tam * .5f, centro + tam * .5f });
            }
    }
    for (const TPair<V3, V3>& a : aguas)
        if (p.x > a.Key.x && p.x < a.Value.x && p.z > a.Key.z && p.z < a.Value.z && p.y > a.Key.y - .3f && p.y < a.Value.y)
            h = FMath::Max(h, a.Value.y - p.y);
    return h;
}

// Agua: frena al vadear y, donde cubre, se flota con la cabeza fuera.
void AExplorador::Caer(float& velocidad, float dt)
{
    float h = Hundido();
    if (h > Cubre)
    {
        velocidad *= .55f;
        float meta = U::Clamp((h - 1.3f + .035f * FMath::Sin(GetWorld()->GetTimeSeconds() * 1.7f)) * 3, -1.5f, 1.7f);
        drop = U::MoveTowards(drop, meta, (drop < meta ? 26 : 14) * dt);
        enAire = false;
    }
    else
    {
        if (h > .1f) velocidad *= U::Lerp(.86f, .55f, h / Cubre);
        drop = enAire ? drop - GravedadSalto * dt : body.isGrounded ? -3 : FMath::Max(-16.f, drop - 22 * dt);
    }
}

bool AExplorador::CabeDePie(int nueva) const
{
    float subir = Alturas[nueva] - body.height;
    if (subir <= 0) return true;
    float r = body.radius * .94f;
    Fisica::Golpe h;
    return !Fisica::SphereCast(GetWorld(), body.position + V3::up() * (body.height - body.radius), r, V3::up(), h, subir + .02f);
}

bool AExplorador::Postura(int nueva)
{
    if (nueva == postura) return true;
    if (!CabeDePie(nueva)) return false;
    postura = nueva;
    body.height = Alturas[nueva];
    body.stepOffset = FMath::Min(.32f, Alturas[nueva] * .45f);
    return true;
}

// Exposición del haz a la distancia de enfoque. La atenuación rápida impide que una pared o la cara de
// un objeto tapen el detalle al acercarse.
float AExplorador::Potencia() const
{
    U::T t = equipo->Foco();
    V3 delante = t.q * V3::forward();
    Fisica::Golpe hit, borde;
    float distancia = Fisica::SphereCast(GetWorld(), t.p, .061f, delante, hit, 7) ? hit.distance + .061f : 7;
    // El centro del haz puede pasar de largo junto a una jamba cercana.
    if (Fisica::SphereCast(GetWorld(), t.p, .24f, delante, borde, 3.8f))
        distancia = FMath::Min(distancia, (borde.distance + .24f) * 1.24f);
    return fuerza * U::Clamp(.12f + .73f * distancia * distancia, .16f, 13.4f);
}

void AExplorador::Alternar()
{
    encendida = !encendida;
    linterna->SetVisibility(encendida);
    if (encendida) intensidad = Potencia();
}

void AExplorador::Trasladar(const V3& pies, const Q& giro)
{
    CancelarTrepar();
    body.position = pies;
    body.velocity = V3();
    rumbo = giro;
    drop = -3;
    enAire = false;
    enSuelo = true;
    escaleras.Reiniciar(pies.y);
}

void AExplorador::Desplazar(const V3& d)
{
    body.position += d;
    ultimaPos += d;
    escaleras.Desplazar(d);
}

void AExplorador::Renacer()
{
    volando = false;
    CancelarTrepar();
    escaleras.Reiniciar(start.y);
    body.position = start;
    rumbo = startRot;
    for (const TUniquePtr<FPuerta>& p : juego->puertas) p->Restablecer();
    equipo->Reiniciar();
    encendida = false;
    linterna->SetVisibility(false);
    enfocada = nullptr;
    hombro = tilt = drop = cycle = sway = 0;
    estamina = 1;
    cansado = false;
    postura = 0;
    body.height = Alturas[0];
    body.stepOffset = .32f;
    ojos = Ojos[0];
    ojoPos = V3(0, ojos, 0);
    ojoRot = Q();
    Pausa(false);
}

// Media vuelta es un paso. De pie y agachado, la longitud es la de la animación.
void AExplorador::AvanzarCiclo(float metros, bool atras)
{
    float largo = postura == 0 ? equipo->MetrosPorVuelta() * .5f : postura == 1 ? FEquipo::ZancadaAgachado * .5f : .62f;
    largo = U::Lerp(largo, FEscaleras::Vuelta * (corriendo ? .75f : .5f), escaleras.Peso);
    float siguiente = cycle + (atras ? -metros : metros) / (2 * largo);
    // En las escaleras los brazos, el cabeceo y los pasos suenan al compás de los peldaños.
    if (!atras) siguiente += (U::Repeat(escaleras.Fase - siguiente + .5f, 1) - .5f) * escaleras.Peso;
    if (FMath::FloorToInt(2 * siguiente) != FMath::FloorToInt(2 * cycle)) NumeroPaso++;
    cycle = U::Repeat(siguiente, 1);
}

void AExplorador::ElevarMirada()
{
    if (hombro <= 0) return;
    float alto = .132f * U::SmoothStep(0, 1, hombro);
    Fisica::Golpe techo;
    if (Fisica::SphereCast(GetWorld(), OjosMundo(), .065f, rumbo * V3::up(), techo, alto))
        alto = FMath::Max(0.f, techo.distance - .01f);
    ojoPos += V3::up() * alto;
}

void AExplorador::MirarAtras(bool mirar, float dt)
{
    hombro = U::MoveTowards(hombro, mirar ? 1.f : 0.f, dt * 2.7f);
    float f = U::SmoothStep(0, 1, hombro);
    V3 pos = ojoPos;
    pos.x = 0;
    float lado = .286f * f;
    Fisica::Golpe pared;
    if (lado > 0 && Fisica::SphereCast(GetWorld(), Cuerpo().Punto(pos), .08f, rumbo * V3(-1, 0, 0), pared, lado))
        lado = FMath::Max(0.f, pared.distance - .025f);
    pos.x = -lado;
    ojoPos = pos;
    ojoRot = Q::Euler(U::Lerp(tilt, 20, f), -186 * f, 0);
}

float AExplorador::Cabeceo() const
{
    V3 f = ojoRot * V3::forward();
    return FMath::Asin(U::Clamp(-f.y, -1, 1)) * U::Rad2Deg;
}

float AExplorador::Guinada() const
{
    V3 f = ojoRot * V3::forward();
    return FMath::Atan2(f.x, f.z) * U::Rad2Deg;
}

// ---------------------------------------------------------------- fotograma
void AExplorador::Tick(float dt)
{
    Super::Tick(dt);
    if (juego->prueba) Prueba(dt);
    else if (!suspendido) Actualizar(dt);
    if (!suspendido) Despues(dt);
}

void AExplorador::Actualizar(float deltaTime)
{
    if (Pulsada(EKeys::F9) && (!mandosQuietos || panel->abierto)) panel->Alternar(*this);
    else if (panel->abierto && Pulsada(EKeys::Escape)) panel->Cerrar(*this);
    else if (!mandosQuietos && Pulsada(EKeys::Escape)) Pausa(!paused);
    if (paused) return;
    const float dtTablero = FMath::Min(deltaTime, .05f);
    if (misiones) misiones->Actualizar(*this, dtTablero);
    if (tablero) tablero->Actualizar(*this, dtTablero);
    if (tienda) tienda->Avanzar(*this, dtTablero);
    if (!mandosQuietos && Pulsada(EKeys::F) && !Trepando()) equipo->Alternar();
    // Consultar la posicion actual tambien al saltar de planta desde F9.
    const V3& piePozo = body.position;
    const bool enPozo = piePozo.x >= 36 && piePozo.x <= 104 && piePozo.z >= 190 && piePozo.z <= 258;
    const bool enGaleria = piePozo.x >= -76.2f && piePozo.x < 36 && piePozo.z >= 212 && piePozo.z <= 236;
    if ((!mandosQuietos && Pulsada(EKeys::R)) || (!volando && body.position.y < ((enPozo || enGaleria) ? -98.f : juego->LimiteCaida()))) Renacer();
    if (infinito.IsValid()) infinito->Ajustar(*this);
    if (!Trepando() && !mandosQuietos)
    {
        rumbo = rumbo * Q::Euler(0, EjeRatonX() * sens, 0);
        tilt = U::Clamp(tilt - EjeRatonY() * sens, -85, 85);
        MirarAtras(postura == 2 && Tecla(EKeys::LeftAlt), deltaTime);
    }
    if (Pulsada(EKeys::F10)) Volar(!volando);
    if (volando)
    {
        for (const TUniquePtr<FPuerta>& p : juego->puertas)
            if (p->EnMovimiento()) p->Avanzar(FMath::Min(deltaTime, .045f), body.position);
        Vuelo(deltaTime);
        return;
    }
    enfocada = Trepando() || mandosQuietos ? nullptr : MirarPuerta();
    MirarCerrada();
    avisoCerrada = FMath::Max(0.f, avisoCerrada - deltaTime);
    if (enfocada && Pulsada(EKeys::E)) enfocada->Accionar(body.position);
    for (const TUniquePtr<FPuerta>& p : juego->puertas)
        if (p->EnMovimiento()) p->Avanzar(FMath::Min(deltaTime, .045f), body.position);
    V3 dir;
    if (!mandosQuietos)
        dir = V3((Tecla(EKeys::D) ? 1.f : 0.f) - (Tecla(EKeys::A) ? 1.f : 0.f), 0, (Tecla(EKeys::W) ? 1.f : 0.f) - (Tecla(EKeys::S) ? 1.f : 0.f));
    float dt = FMath::Min(deltaTime, .05f);
    bool mueve = dir.sqrMagnitude() > 0;
    if (!mandosQuietos && Pulsada(EKeys::SpaceBar)) Saltar();
    if (Trepando()) { AvanzarTrepa(dt); return; }
    // C alterna agacharse; Z alterna tumbarse. Al levantarse, si hay techo encima, se queda en la
    // postura más alta que quepa. Correr desde el suelo intenta levantarse.
    if (!Saltando() && !mandosQuietos)
    {
        if (Pulsada(EKeys::C)) Postura(postura == 1 ? 0 : 1);
        if (Pulsada(EKeys::Z)) { if (postura == 2) { if (!Postura(0)) Postura(1); } else Postura(2); }
        if (postura > 0 && Pulsada(EKeys::LeftShift) && mueve) { if (!Postura(0)) Postura(1); }
    }
    if (cansado && estamina >= UmbralCansado) cansado = false;
    bool corre = corriendo = postura == 0 && Tecla(EKeys::LeftShift) && mueve && !cansado && body.isGrounded;
    if (corre) { estamina = FMath::Max(0.f, estamina - DrenajeCorrer * dt); if (estamina <= 0) cansado = true; }
    else estamina = FMath::Min(1.f, estamina + (mueve ? RecuperaAndando : RecuperaParado) * dt);
    // Al acercarse al agotamiento la carrera pierde fuerza poco a poco.
    float speed = corre ? U::Lerp(Velocidades[0], 4.5f, U::Clamp01(estamina / .15f)) : Velocidades[postura];
    mostrar = U::MoveTowards(mostrar, (estamina < .999f || corre) ? 1.f : 0.f, dt * (estamina < .999f || corre ? 4 : .8f));
    V3 old = body.position;
    // Se baja al mismo paso que se anda y se sube casi igual; corriendo, algo menos que en llano.
    if (!enAire) speed = U::Lerp(speed, FMath::Min(speed, corre ? 3.3f : escaleras.Sube ? 1.6f : Velocidades[0]), escaleras.Peso);
    AvanzarSalto(dt, mueve ? speed : 0);
    // En el aire se conserva el impulso del despegue.
    if (enAire) speed = FMath::Max(speed, velocidadSalto);
    if (postura > 0 && Hundido() > .75f) Postura(0);                // con el agua al pecho no se gatea
    Caer(speed, dt);
    body.Move((rumbo * dir.normalized() * speed + V3::up() * drop) * dt, dt);
    TrasMover();
    V3 d = body.position - old;
    d.y = 0;
    V3 rumboLocal = U::Inverse(rumbo) * d;
    escaleras.Avanzar(GetWorld(), Cuerpo(), d, cycle, postura == 0 && !enAire && Hundido() < .3f, corre, equipo->Retro(), dt);
    AvanzarCiclo(d.magnitude(), postura < 2 && rumboLocal.z < -.3f * rumboLocal.magnitude());
    sway = U::Lerp(sway, bob && d.sqrMagnitude() > 1e-6f ? (postura == 2 ? .008f : .018f) : 0, dt * 10);
    // Bajar o subir los ojos de forma suave al cambiar de postura.
    ojos = U::MoveTowards(ojos, Ojos[postura], dt * 3.2f);
    ojoPos -= asientoPuesto;
    V3 p = ojoPos;
    p.z = 0;
    if (hombro > 0) p.y = ojos;
    p.y = U::MoveTowards(p.y + old.y - body.position.y, ojos + sway * FMath::Sin(cycle * 4 * PI - .65f), dt * 1.9f);
    p.y = U::Clamp(p.y, ojos - .19f, ojos + .15f);
    ojoPos = p;
    if (escaleras.Peso > 0)
    {
        // Los ojos suben con la cadera, sin el tirón de cada peldaño, y cabecean al empujar.
        float empuje = bob && d.sqrMagnitude() > 1e-6f ? .014f * FMath::Sin(cycle * 4 * PI - .9f) : 0;
        ojoPos.y = U::Lerp(ojoPos.y, ojos + escaleras.Cuerpo - body.position.y + empuje, escaleras.Peso);
    }
    ElevarMirada();
    CamaraSalto(dt);
    if (equipo->Actualizar(dt, cycle, U::Inverse(rumbo) * d, encendida)) Alternar();
}

// Lo que en Unity iba en LateUpdate: la cámara en el mundo y la potencia del haz.
void AExplorador::Despues(float dt)
{
    const bool tercera = !paused && !mandosQuietos && Tecla(EKeys::V);
    U::T vista(OjosMundo(), MiradaMundo());
    float fov = 69;
    if (tercera) { vista = equipo->VistaTercera(ojos); fov = 47; }
    else equipo->VistaPropia();
    if (!camaraAjena)
    {
        camara->SetWorldLocationAndRotation(U::A(vista.p), U::A(vista.q));
        camara->SetFieldOfView(Horizontal(fov));
    }
    equipo->Colocar();
    if (!encendida || paused) return;
    float potencia = Potencia();
    intensidad = U::Lerp(intensidad, potencia, 1 - FMath::Exp(-dt * (potencia < intensidad ? 30 : 8)));
    U::T f = equipo->Foco();
    linterna->SetWorldLocationAndRotation(U::A(f.p), FRotationMatrix::MakeFromX(U::Dir(f.q * V3::forward())).Rotator());
    linterna->SetIntensity(intensidad * CandelasPorUnidad);
}

// ---------------------------------------------------------------- en pantalla
void AExplorador::Dibujar(APantalla& g)
{
    if (juego->prueba && juego->QuePrueba != TEXT("interfaz")) return;   // esa prueba fotografía el panel
    if (infinito.IsValid()) infinito->Dibujar(g);
    if (aparte.IsValid()) aparte->Dibujar(g);
    if (suspendido) return;                                    // muriendo no hay atajos
    panel->Dibujar(*this, g);
    if (panel->abierto) return;
    if (tablero) { tablero->Dibujar(*this, g); if (tablero->Ocupado()) return; }
    if (tienda) { tienda->Dibujar(*this, g); if (tienda->Ocupado()) return; }
    const float ancho = g.Ancho(), alto = g.Alto();
    if (!paused)
    {
        if (mostrar > .01f)
        {
            float w = 110, x = ancho * .5f - w * .5f, y = alto - 34;
            g.Caja(x - 1, y - 1, w + 2, 6, FLinearColor(0, 0, 0, .45f * mostrar));
            g.Caja(x, y, w * estamina, 4, cansado ? FLinearColor(.79f, .17f, .07f, .8f * mostrar) : FLinearColor(.83f, .79f, .61f, .7f * mostrar));
        }
        if (enfocada) g.Cartel(ancho * .5f - 72, alto * .72f, 144, 26, enfocada->Abierta() ? TEXT("E   Cerrar puerta") : TEXT("E   Abrir puerta"));
        else if (cerrada >= 0) g.Cartel(ancho * .5f - 82, alto * .72f, 164, 26, avisoCerrada > 0 ? TEXT("Está cerrada con llave") : TEXT("E   Abrir puerta"));
        if (volando) g.Texto(16, alto - 28, TEXT("Volando:  WASD  ·  Espacio sube  ·  C baja  ·  Mayús más rápido  ·  F10 para volver a andar"), FLinearColor(1, .86f, .45f));
        return;
    }
    float x = ancho / 2 - 173, y = alto / 2 - 216;
    g.Caja(x, y, 346, 432, FLinearColor(0, 0, 0, .82f));
    x += 10;
    y += 14;
    auto Linea = [&](const FString& t) { g.Texto(x, y, t); y += 19; };
    Linea(TEXT("CARTÓGRAFO    /    Backrooms"));
    y += 6;
    Linea(TEXT("Alt izquierdo   Mirar por encima del hombro (tumbado)"));
    Linea(TEXT("WASD   Andar     Mayús   Correr     R   Volver"));
    Linea(TEXT("C   Agacharse        Z   Tumbarse"));
    Linea(TEXT("Espacio   Saltar o subirse a lo que hay delante"));
    Linea(TEXT("E   Abrir o cerrar puerta"));
    Linea(FString::Printf(TEXT("F   Linterna    %d %%       V   Ver personaje"), FMath::RoundToInt(fuerza * 100)));
    bool cambia = g.Deslizador(x, y, 326, fuerza, .6f, 1.65f); y += 20;
    Linea(TEXT("Sensibilidad del ratón"));
    cambia |= g.Deslizador(x, y, 326, sens, .4f, 5); y += 20;
    if (g.Boton(x, y, 326, 22, bob ? TEXT("[x] Movimiento de cámara al andar") : TEXT("[  ] Movimiento de cámara al andar"))) { bob = !bob; cambia = true; }
    y += 28;
    Linea(FString::Printf(TEXT("Ambiente   %d %%"), FMath::RoundToInt(volumenAire * 1000)));
    if (g.Deslizador(x, y, 326, volumenAire, 0, .1f)) { cambia = true; aire->SetVolumeMultiplier(volumenAire); }
    y += 26;
    if (cambia) Ajustes(true);
    if (g.Boton(x, y, 326, 30, TEXT("Continuar"))) Pausa(false);
    y += 34;
    if (g.Boton(x, y, 326, 30, TEXT("Volver a la entrada"))) Renacer();
    y += 34;
    if (g.Boton(x, y, 326, 30, TEXT("Salir")))
        UKismetSystemLibrary::QuitGame(this, Cast<APlayerController>(GetController()), EQuitPreference::Quit, false);
}
