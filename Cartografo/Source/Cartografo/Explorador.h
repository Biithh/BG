// Jugador (Explorador15): mirar con el ratón, WASD, Mayús para correr, C y Z para agacharse y tumbarse,
// Espacio para saltar o subirse a algo, F para la linterna, R para volver y Esc para el menú.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "Unidad.h"
#include "Fisica.h"
#include "Escaleras.h"
#include "Movimientos.h"
#include "Bordes.h"
#include "Explorador.generated.h"

class UCameraComponent;
class USpotLightComponent;
class UAudioComponent;
class AJuego;
class FEquipo;
struct FPanel;
class FMisiones;
class FTablero;
class FTienda;
class APantalla;
class AAparte;
class AInfinito;
struct FPuerta;

UCLASS()
class AExplorador : public APawn
{
    GENERATED_BODY()
public:
    AExplorador();
    ~AExplorador();
    AExplorador(FVTableHelper& Helper);                        // con TUniquePtr de tipos sin definir aquí
    virtual void BeginPlay() override;
    virtual void Tick(float dt) override;
    void Dibujar(APantalla& p);

    // ------------------------------------------------ lo que leen los demás
    AJuego* juego = nullptr;
    FControlador body;                        // body.position son los pies
    U::Q rumbo;                               // hacia dónde mira el cuerpo
    U::V3 ojoPos;                             // los ojos, respecto al cuerpo
    U::Q ojoRot;
    U::T Cuerpo() const { return U::T(body.position, rumbo); }
    U::V3 OjosMundo() const { return body.position + rumbo * ojoPos; }
    U::Q MiradaMundo() const { return rumbo * ojoRot; }
    float Cabeceo() const;                    // grados hacia abajo
    float Guinada() const;                    // grados de la cabeza respecto al cuerpo
    int PosturaActual() const { return postura; }
    bool Corriendo() const { return corriendo; }
    bool Cansado() const { return cansado; }
    bool EnPausa() const { return paused; }
    float Estamina() const { return estamina; }
    bool Linterna() const { return encendida; }
    float NivelAmbiente() const { return volumenAire / .026f; }
    int NumeroPaso = 0;
    int NumeroSalto = 0, NumeroCaida = 0;      // impulsos y aterrizajes, para el sonido
    float FuerzaCaida = 0;                      // m/s al tocar el suelo en el último aterrizaje
    float Hundido() const;
    static constexpr float Cubre = 1.22f;
    bool Trepando() const;
    bool Volando() const { return volando; }
    void Volar(bool si);                       // F9 o F10: sin gravedad, sin cansancio y a través de todo
    FString Rechazo;
    FEscaleras escaleras;
    TUniquePtr<FEquipo> equipo;
    TUniquePtr<FPanel> panel;
    TUniquePtr<FMisiones> misiones;
    TUniquePtr<FTablero> tablero;
    TUniquePtr<FTienda> tienda;                // el ordenador de la Sala 0 y su máquina de entrega

    // ------------------------------------------------ control
    void Trasladar(const U::V3& pies, const U::Q& giro);      // recolocar sin caídas ni tirones
    void Desplazar(const U::V3& d);                            // llevar todo a otro sitio igual, sin perder el paso
    void Renacer();                                            // como R: vuelve a la entrada
    void Cabecear(float grados) { tilt = grados; ojoRot = U::Q::Euler(tilt, 0, 0); }
    // Con esto puesto, otro (la tableta, una prueba) lleva la cámara o los mandos.
    bool camaraAjena = false;
    bool mandosQuietos = false;
    bool suspendido = false;                                   // cayendo a un pozo: no se mueve solo
    TWeakObjectPtr<AAparte> aparte;
    TWeakObjectPtr<AInfinito> infinito;
    void Pausa(bool estado);
    void Caer(float& velocidad, float dt);
    void Saltar();

    // Mandos: el teclado y el ratón, o un guion de prueba.
    bool guion = false;
    TSet<FKey> abajo, ahora;
    FVector2D giroGuion = FVector2D::ZeroVector;
    bool Tecla(const FKey& k) const;
    bool Pulsada(const FKey& k) const;
    float EjeRatonX() const;
    float EjeRatonY() const;
    bool Puntero(FVector2D& p) const;

    UPROPERTY() TObjectPtr<UCameraComponent> camara;
    UPROPERTY() TObjectPtr<USpotLightComponent> linterna;
    UPROPERTY() TObjectPtr<UAudioComponent> aire;

private:
    FPuerta* enfocada = nullptr;
    float fuerza = 1, intensidad = 0, volumenAire = .026f;
    bool encendida = false;
    float estamina = 1, mostrar = 0;
    int postura = 0;
    bool corriendo = false, cansado = false, paused = false, bob = true;
    float ojos = 1.61f, tilt = 0, drop = 0, cycle = 0, sway = 0, sens = 1.8f, hombro = 0;
    U::V3 start;
    U::Q startRot;

    FMovimientos movimientos;
    TSharedPtr<FMovimientos::Movimiento> mov;
    FMovimientos::Pose pose, cero;
    float tMov = 0, tDesde = 0, finMov = 0, desvio = 0, giroExtra = 0, mirarExtra = 0, velocidadSalto = 0, cabeceoFinal = 0;
    U::V3 origen, inicio, destino, ultimaPos, ojoInicio;
    U::V3 asiento, asientoPuesto;       // lo que le queda a la cámara por recorrer al acabar de trepar
    float tAsiento = 0;
    U::Q rumboTrepa, rumboInicio, camInicio;
    bool enAire = false, despegado = false, agacharAlFinal = false, enSuelo = true;

    FPuerta* MirarPuerta();
    struct FCerrada { U::V3 centro, normal; };
    TArray<FCerrada> cerradas;                 // puertas que no se abren
    int cerrada = -1;
    float avisoCerrada = 0;
    bool volando = false;
    U::V3 antesDeVolar;
    void MirarCerrada();
    bool Cabe(const U::V3& pies) const;
    void Vuelo(float dt);
    bool CabeDePie(int nueva) const;
    bool Postura(int nueva);
    float Potencia() const;
    void Alternar();
    void Actualizar(float dt);
    void Despues(float dt);
    void AvanzarCiclo(float metros, bool atras);
    void ElevarMirada();
    void MirarAtras(bool mirar, float dt);
    bool Saltando() const;
    void Gastar(int tipo);
    void Trepar(const Bordes::Borde& b, float piso);
    void AvanzarTrepa(float dt);
    void Terminar();
    void SaltoCorto();
    void Amortiguar();
    void AvanzarSalto(float dt, float velocidad);
    void TrasMover();
    void CamaraSalto(float dt);
    void Asentar(float dt);
    void FlexionSalto();
    void CancelarTrepar();
    void Ajustes(bool guardar);
    void Prueba(float dt);
    float tPrueba = 0;
    int pasoPrueba = 0;
    TSharedPtr<struct FEstadoPrueba> estadoPrueba;
};
