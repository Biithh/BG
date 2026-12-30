// PanelTP: F9 abre a la derecha la lista de lugares; un clic lleva allí.
#pragma once
#include "CoreMinimal.h"

class AExplorador;
class APantalla;

struct FPanel
{
    bool abierto = false;
    void Alternar(AExplorador& yo);
    void Cerrar(AExplorador& yo);
    void Dibujar(AExplorador& yo, APantalla& p);

private:
    TSet<FString> desplegados;
    float rodado = 0;
    int actual = -1;
    double avisoHasta = 0;
};
