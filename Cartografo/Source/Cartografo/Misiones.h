// Misiones: se eligen en el tablero de la Sala 0; una activa cada vez, con el progreso guardado en disco.
#pragma once
#include "CoreMinimal.h"
#include "Unidad.h"

class AExplorador;

struct FPaso
{
    FString tipo, texto;
    TArray<float> zona, punto;
    float alturaMin = -99, alturaMax = 99, radio = 2, distancia = 4, segundos = 0;
    bool quieto = false;
    int postura = -1, linterna = -1, cantidad = 1;
    TArray<TArray<float>> zonas;
};

struct FMision
{
    FString id, titulo, dificultad, tipo, briefing;
    bool sinCorrer = false, sinLinterna = false, volverAlInicio = false;
    TArray<FPaso> pasos;
};

class FMisiones
{
public:
    // `fichero` es el guardado; las pruebas usan otro para no tocar la partida.
    bool Cargar(AExplorador& yo, const FString& fichero);
    void Actualizar(AExplorador& yo, float dt);

    TArray<FMision> lista;
    int activa = -1, pasoActual = 0;
    TArray<FPaso> pasos;                       // los de la activa (con la vuelta a la entrada si la pide)
    bool Completada(int i) const { return completadas.Contains(lista[i].id); }
    int Completadas() const { return completadas.Num(); }
    void Aceptar(int i) { if (lista.IsValidIndex(i) && !Completada(i) && i != activa) Activar(i); }
    void Abandonar() { if (activa >= 0) Activar(-1); }
    void Reiniciar() { completadas.Reset(); Activar(-1); }

private:
    TArray<FString> completadas;
    FString fichero;
    TArray<float> zonaInicio;
    float tiempo = 0;
    U::V3 anterior;
    float velocidad = 0;
    TSet<int> visitadas, abiertas;
    int sucesoInicial = 0, sucesos = 0;

    void Activar(int i);
    void ReiniciarPaso();
    void Guardar() const;
    bool Cumple(AExplorador& yo, const FPaso& p, float dt);
    bool Condiciones(AExplorador& yo, const FPaso& p) const;
    bool Sostener(bool ok, float segundos, float dt);
};
