// Espacio: subirse a lo que haya delante (manos, impulso, rodilla arriba) o, si no hay nada, un salto
// corto. Al bajar de golpe, las rodillas amortiguan la caída.
#include "Explorador.h"
#include "Juego.h"
#include "Equipo.h"

using U::V3;
using U::Q;

namespace
{
    constexpr float Entrada = .22f, Salida = .3f;           // fundidos con la pose normal, en segundos
    constexpr float Despegue = .33f, GravedadSalto = 9.81f, AlturaSalto = .32f;
    const float Coste[] = { .08f, .16f, .24f, .07f };       // estamina
    const float Cuclillas[] = { 1.03f, 1.39f, 1.87f };      // donde se queda si no cabe de pie
    const float Alturas[] = { 1.8f, 1.15f, .6f }, Ojos[] = { 1.61f, .98f, .4f };
    float TiempoAire() { return 2 * FMath::Sqrt(2 * GravedadSalto * AlturaSalto) / GravedadSalto; }
}

bool AExplorador::Trepando() const { return mov.IsValid() && mov->Tipo != FMovimientos::Salto; }
bool AExplorador::Saltando() const { return mov.IsValid() && mov->Tipo == FMovimientos::Salto; }

void AExplorador::Saltar()
{
    if (mov.IsValid() || !body.isGrounded) return;
    // Desde el suelo, Espacio primero levanta.
    if (postura > 0) { if (!Postura(0)) Postura(1); return; }
    float piso = body.position.y;
    Fisica::Golpe suelo;
    if (Fisica::Raycast(GetWorld(), body.position + V3::up() * .25f, V3::down(), .6f, suelo)) piso = suelo.point.y;
    V3 pies(body.position.x, piso, body.position.z);
    Bordes::Borde b;
    FString motivo;
    bool hay = Bordes::Buscar(juego, pies, rumbo * V3::forward(), b, motivo);
    if (hay && b.tipo == FMovimientos::Alto && cansado) { hay = false; motivo = TEXT("sin estamina"); }
    Rechazo = motivo;
    if (hay) Trepar(b, piso);
    else SaltoCorto();
}

void AExplorador::Gastar(int tipo)
{
    estamina = FMath::Max(0.f, estamina - Coste[tipo]);
    if (estamina <= 0) cansado = true;
}

void AExplorador::Trepar(const Bordes::Borde& b, float piso)
{
    float dn = movimientos.DistanciaBase(b.tipo);
    // La cámara de la coreografía va unos 19 cm por delante del punto de partida.
    float d = U::Clamp(b.distancia + .19f, dn - .02f, dn + .08f);
    mov = movimientos.Crear(b.tipo, b.h, d);
    NumeroSalto++;
    origen = b.cara - b.frente * d;
    origen.y = piso;
    rumboTrepa = U::LookRotation(b.frente);
    desvio = b.L - Bordes::Aterrizaje[b.tipo];
    agacharAlFinal = b.agachado;
    finMov = agacharAlFinal ? Cuclillas[b.tipo] + Salida : mov->Fin;
    inicio = ultimaPos = body.position;
    rumboInicio = rumbo;
    destino = origen + b.frente * (d + b.L + .04f) + V3::up() * (b.h + .02f);
    ojoInicio = OjosMundo();
    camInicio = MiradaMundo();
    tMov = giroExtra = mirarExtra = 0;
    drop = -3;
    sway = 0;
    hombro = 0;
    asiento = asientoPuesto = V3();
    corriendo = false;
    body.enabled = false;
    Gastar(b.tipo);
}

void AExplorador::AvanzarTrepa(float dt)
{
    // Si algo recoloca al jugador lejos mientras trepa, todo se mueve con él.
    V3 salto = body.position - ultimaPos;
    if (salto.sqrMagnitude() > 25) { origen += salto; inicio += salto; destino += salto; ojoInicio += salto; }
    tMov += dt;
    giroExtra = U::Clamp(giroExtra + EjeRatonX() * sens, -100, 100);
    mirarExtra = U::Clamp(mirarExtra - EjeRatonY() * sens, -60, 60);
    float t = FMath::Min(tMov, agacharAlFinal ? Cuclillas[mov->Tipo] : mov->Fin);
    mov->Calcular(t, desvio, pose);

    float entra = U::Suave(0, Entrada, tMov), sale = 1 - U::Suave(finMov - Salida, finMov, tMov), peso = entra * sale;
    V3 raiz = U::Lerp(inicio, destino, U::Suave(0, finMov - Salida, tMov));
    raiz.y = U::Lerp(inicio.y, destino.y, U::Suave(finMov * .3f, finMov - Salida, tMov));
    Q rotRaiz = U::Slerp(rumboInicio, rumboTrepa, entra);
    body.position = raiz;
    rumbo = rotRaiz;
    ultimaPos = raiz;

    // Cámara: la de la coreografía, con el ratón sumado encima.
    V3 ojo = origen + rumboTrepa * pose.ojo;
    V3 cabeza = origen + rumboTrepa * pose.pos[17];
    V3 hacia = ojo - cabeza;
    Fisica::Golpe pared;
    if (Fisica::SphereCast(GetWorld(), cabeza, .08f, hacia.normalized(), pared, hacia.magnitude()))
        ojo = cabeza + hacia.normalized() * FMath::Max(0.f, pared.distance - .01f);
    cabeceoFinal = U::Clamp(pose.mirar + mirarExtra, -85, 85);
    Q giro = rumboTrepa * Q::Euler(cabeceoFinal, giroExtra, pose.roll * sale);
    int posturaFinal = agacharAlFinal ? 1 : 0;
    V3 ojoNormal = raiz + V3::up() * Ojos[posturaFinal];
    ojo = U::Lerp(ojoNormal, ojo, sale);
    ojo = U::Lerp(ojoInicio, ojo, entra);
    giro = U::Slerp(camInicio, giro, entra);
    Q inv = U::Inverse(rotRaiz);
    ojoPos = inv * (ojo - raiz);
    ojoRot = inv * giro;

    // Cuerpo y manos, en el espacio del jugador.
    FTrepa& capa = equipo->capa;
    for (int i = 0; i < 24; i++)
    {
        capa.pos[i] = inv * (origen + rumboTrepa * pose.pos[i] - raiz);
        capa.rot[i] = inv * rumboTrepa * pose.rot[i];
    }
    capa.peso = peso;
    capa.bajo = agacharAlFinal ? 1 - sale : 0;
    capa.apoyoI = 1 - pose.sueltaI;
    capa.apoyoD = 1 - pose.sueltaD;
    equipo->trepa = &capa;
    mostrar = U::MoveTowards(mostrar, 1, dt * 4);
    if (equipo->Actualizar(dt, cycle, V3(), encendida)) Alternar();
    if (tMov >= finMov) Terminar();
}

void AExplorador::Terminar()
{
    V3 ojoAntes = OjosMundo();
    postura = agacharAlFinal ? 1 : 0;
    body.height = Alturas[postura];
    body.stepOffset = FMath::Min(.32f, Alturas[postura] * .45f);
    body.position = destino;
    rumbo = rumboTrepa * Q::Euler(0, giroExtra, 0);
    body.enabled = true;
    body.Move(V3::down() * .06f, 0);
    tilt = cabeceoFinal;
    ojos = Ojos[postura];
    drop = -3;
    enSuelo = true;
    ojoPos = V3::up() * ojos;
    ojoRot = Q::Euler(tilt, 0, 0);
    // La cápsula puede recolocarse al apoyarse arriba: la cámara lo recorre poco a poco, sin tirón.
    asiento = ojoAntes - OjosMundo();
    tAsiento = 0;
    asientoPuesto = U::Inverse(rumbo) * asiento;
    ojoPos += asientoPuesto;
    equipo->trepa = nullptr;
    mov.Reset();
    NumeroPaso++;                                   // el golpe de los pies arriba
}

// ---------------------------------------------------------------- salto corto y aterrizaje
void AExplorador::SaltoCorto()
{
    mov = movimientos.Crear(FMovimientos::Salto, 0, 3);
    mov->Calcular(0, 0, cero);
    tMov = tDesde = 0;
    enAire = despegado = false;
    Gastar(FMovimientos::Salto);
}

// Al bajar de una altura se usa la última parte del salto.
void AExplorador::Amortiguar()
{
    mov = movimientos.Crear(FMovimientos::Salto, 0, 3);
    mov->Calcular(0, 0, cero);
    tMov = tDesde = Despegue + TiempoAire();
    enAire = false;
    despegado = true;
}

// Antes de mover: el reloj del salto y el impulso.
void AExplorador::AvanzarSalto(float dt, float velocidad)
{
    if (!Saltando()) return;
    tMov += dt;
    if (!despegado && tMov >= Despegue)
    {
        despegado = enAire = true;
        NumeroSalto++;
        drop = FMath::Sqrt(2 * GravedadSalto * AlturaSalto);
        velocidadSalto = velocidad;
    }
    // Si el suelo tarda en llegar, las piernas esperan.
    if (enAire) tMov = FMath::Min(tMov, Despegue + TiempoAire() - .02f);
}

// Después de mover: tocar suelo.
void AExplorador::TrasMover()
{
    bool suelo = body.isGrounded;
    if (enAire && drop < 0 && suelo)
    {
        enAire = false;
        FuerzaCaida = -drop;
        NumeroCaida++;
        drop = -3;
        tMov = FMath::Max(tMov, Despegue + TiempoAire());
    }
    else if (!mov.IsValid() && suelo && !enSuelo && drop < -4.8f) { FuerzaCaida = -drop; Amortiguar(); NumeroCaida++; }
    enSuelo = suelo;
}

void AExplorador::CamaraSalto(float dt)
{
    if (Saltando()) FlexionSalto();
    Asentar(dt);
}

void AExplorador::Asentar(float dt)
{
    asientoPuesto = V3();
    if (asiento.sqrMagnitude() == 0) return;
    tAsiento += dt;
    float queda = 1 - U::Suave(0, .35f, tAsiento);
    if (queda <= 0) { asiento = V3(); return; }
    asientoPuesto = U::Inverse(rumbo) * (asiento * queda);
    ojoPos += asientoPuesto;
}

// Sobre la cámara y el cuerpo normales: lo que se mueve la coreografía respecto a su pose inicial.
void AExplorador::FlexionSalto()
{
    float fin = mov->Fin, t = FMath::Min(tMov, fin);
    mov->Calcular(t, 0, pose);
    float aire_ = U::Clamp(t - Despegue, 0, TiempoAire());
    float sube = FMath::Sqrt(2 * GravedadSalto * AlturaSalto) * aire_ - GravedadSalto * aire_ * aire_ * .5f;
    float peso = U::Suave(tDesde, tDesde + .12f, t) * (1 - U::Suave(fin - .25f, fin, t));
    // La subida la lleva la cápsula; aquí queda la flexión.
    V3 delta = pose.ojo - cero.ojo;
    delta.y -= sube;
    ojoPos = V3(0, ojos, 0) + delta;
    ojoRot = Q::Euler(U::Clamp(tilt + (pose.mirar - cero.mirar) * .6f, -85, 85), 0, 0);
    V3 desfase(0, -sube, -.043f - equipo->Retro() - cero.pos[0].z);
    FTrepa& capa = equipo->capa;
    for (int i = 0; i < 24; i++) { capa.pos[i] = pose.pos[i] + desfase; capa.rot[i] = pose.rot[i]; }
    capa.peso = peso;
    capa.bajo = 0;
    capa.apoyoI = capa.apoyoD = 0;
    equipo->trepa = &capa;
    if (tMov >= fin) { mov.Reset(); equipo->trepa = nullptr; }
}

void AExplorador::CancelarTrepar()
{
    mov.Reset();
    enAire = false;
    enSuelo = true;
    ojoPos -= asientoPuesto;
    asiento = asientoPuesto = V3();
    if (equipo) equipo->trepa = nullptr;
    body.enabled = true;
}
