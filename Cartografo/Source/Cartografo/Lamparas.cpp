#include "Lamparas.h"
#include "Juego.h"
#include "Explorador.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/RectLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

using U::V3;

namespace
{
    constexpr float Lumenes = 3600;                 // con los cuatro tubos sanos en una zona encendida
    constexpr float Fallo = 10, Vuelve = 7.6f, Siempre = 1000;
    const float Periodo[] = { 24, 31 }, Desfase[] = { 0, 13 };

    struct FTramo { float a, b, v; };

    // Por tubo, en segundos desde que empieza el fallo. Al volver, cada uno da dos chispazos.
    const TArray<FTramo>& Tramos(int tubo)
    {
        static TArray<FTramo> t[4];
        if (t[0].Num() == 0)
        {
            const float retraso[] = { .35f, .70f, 0, .15f };
            t[0] = { { -Siempre, 2.40f, 1 } };
            t[1] = { { -Siempre, 4.10f, 1 }, { 4.16f, 4.24f, .5f }, { 4.50f, 4.53f, .8f }, { 4.70f, 4.80f, .45f } };
            t[2] = { { -Siempre, 0, 1 }, { .07f, .13f, .8f }, { .30f, .33f, .5f }, { .50f, .70f, .9f }, { .73f, .77f, .4f },
                     { 1.15f, 1.18f, .7f }, { 1.22f, 1.30f, .35f }, { 1.60f, 1.70f, .6f } };
            t[3] = { { -Siempre, 3.10f, 1 }, { 3.17f, 3.25f, .7f }, { 3.32f, 3.35f, .3f } };
            for (int i = 0; i < 4; i++)
            {
                const float r = Vuelve + retraso[i];
                t[i].Append({ { r, r + .05f, .5f }, { r + .18f, r + .22f, .8f }, { r + .45f, Siempre, 1 } });
            }
        }
        return t[tubo];
    }
    float Ruido(float x, float y) { return .5f + .5f * FMath::PerlinNoise2D(FVector2D(x, y)); }
}

float ALamparas::Instante(int grupo, float reloj)
{
    const float P = Periodo[grupo];
    return U::Repeat(reloj + Desfase[grupo], P) - (P - Fallo);
}

void ALamparas::Estado(int tubo, float t, float& a, float& r, float& c)
{
    const TArray<FTramo>& tramos = Tramos(tubo);
    FTramo ultimo = tramos[0];
    bool hay = false;
    for (const FTramo& x : tramos)
    {
        if (t >= x.a && t < x.b)
        {
            const bool fallando = x.a > -Siempre && x.b < Siempre;
            a = x.v * (fallando ? 1 + .05f * FMath::Sin(t * 251 + tubo) : 1);
            r = 0;
            c = fallando ? .5f : 0;
            return;
        }
        if (x.b <= t && (!hay || x.b > ultimo.b)) { ultimo = x; hay = true; }
    }
    a = r = c = 0;
    if (!hay) return;
    const float d = t - ultimo.b;
    a = .35f * ultimo.v * FMath::Exp(-d / .045f);
    r = (.72f * FMath::Exp(-d / .30f) + .28f * FMath::Exp(-d / 1.7f)) * (.45f + .55f * ultimo.v);
    const float final = tramos[tramos.Num() - 4].b;            // el último intento antes de rendirse
    c = t < final ? .75f + .25f * FMath::Sin(t * 43 + tubo * 2) * FMath::Sin(t * 17) : FMath::Exp(-(t - final) / .8f);
}

ALamparas::ALamparas()
{
    PrimaryActorTick.bCanEverTick = true;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
}

void ALamparas::BeginPlay()
{
    Super::BeginPlay();
    AJuego* juego = AJuego::De(this);
    for (const TSharedPtr<FJsonObject>& c : juego->Componentes(TEXT("Mapa22")))
    {
        TSharedPtr<FJsonObject> sala = J::O(J::O(c, TEXT("campos")), TEXT("sala0"));
        if (sala && sala->HasField(TEXT("centro"))) { salaCentro = J::V(sala, TEXT("centro")); salaMedio = J::V(sala, TEXT("tam")) * .5f; }
    }

    FString texto;
    TArray<TSharedPtr<FJsonValue>> lista;
    FFileHelper::LoadFileToString(texto, *(FPaths::ProjectContentDir() / TEXT("Datos/luminarias.json")));
    FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(texto), lista);

    auto Malla = [](const TCHAR* nombre)
    {
        const FString ruta = FString::Printf(TEXT("/Game/BG/Luminaria/luminaria/StaticMeshes/%s.%s"), nombre, nombre);
        UStaticMesh* m = LoadObject<UStaticMesh>(nullptr, *ruta);
        if (!m) UE_LOG(LogTemp, Error, TEXT("Falta la malla %s"), *ruta);
        return m;
    };
    auto Grupo = [this](UStaticMesh* m, const TCHAR* material, int datos)
    {
        UInstancedStaticMeshComponent* c = NewObject<UInstancedStaticMeshComponent>(this);
        c->SetStaticMesh(m);
        if (UMaterialInterface* mat = LoadObject<UMaterialInterface>(nullptr, material)) c->SetMaterial(0, mat);
        c->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        c->SetCastShadow(false);                          // que no se tapen su propia luz
        c->NumCustomDataFloats = datos;
        c->SetMobility(EComponentMobility::Movable);
        c->SetupAttachment(RootComponent);
        c->RegisterComponent();
        return c;
    };
    UStaticMesh* mTubo = Malla(TEXT("SM_LumTubo"));
    UInstancedStaticMeshComponent* cajas = Grupo(Malla(TEXT("SM_LumCaja")), TEXT("/Game/BG/Materiales/MI_LumCaja.MI_LumCaja"), 0);
    UInstancedStaticMeshComponent* reflectores = Grupo(Malla(TEXT("SM_LumReflector")), TEXT("/Game/BG/Materiales/MI_LumReflector.MI_LumReflector"), 0);
    tubos = Grupo(mTubo, TEXT("/Game/BG/Materiales/M_Tubo.M_Tubo"), 2);
    // Los cuatro tubos se reparten a lo ancho, perpendiculares a su eje largo.
    const bool largoEnX = !mTubo || mTubo->GetBounds().BoxExtent.X > mTubo->GetBounds().BoxExtent.Y;

    TArray<FTransform> tCajas, tTubos;
    TArray<float> datos;
    for (const TSharedPtr<FJsonValue>& v : lista)
    {
        TSharedPtr<FJsonObject> o = v->AsObject();
        const TArray<TSharedPtr<FJsonValue>>& jp = o->GetArrayField(TEXT("p"));
        const TArray<TSharedPtr<FJsonValue>>& js = o->GetArrayField(TEXT("s"));
        const TArray<TSharedPtr<FJsonValue>>& je = o->GetArrayField(TEXT("e"));
        const FVector p(jp[0]->AsNumber(), jp[1]->AsNumber(), jp[2]->AsNumber());
        const U::Q q = J::Q(o->GetArrayField(TEXT("q")));
        const FQuat giro(q.x, q.y, q.z, q.w);                  // ya viene en ejes de Unreal
        const FVector escala(js[0]->AsNumber(), js[1]->AsNumber(), js[2]->AsNumber());
        tCajas.Add(FTransform(giro, p, escala));

        FLampara l;
        l.p = V3(float(p.Y), float(p.Z), float(p.X)) * .01f;
        l.zona = J::N(o, TEXT("zona"), 1);
        l.potencia = J::N(o, TEXT("potencia"), 1);
        l.grupo = int(J::N(o, TEXT("g")));
        const float k = FMath::Pow(FMath::Min(1.f, l.zona / .8f), .45f);      // las zonas apagadas siguen oscuras, pero se ven
        float rinde = 0;
        for (int i = 0; i < 4; i++)
        {
            const int e = int(je[i]->AsNumber());              // 0 sano, 1 gastado, 2 apagado, 3 no está
            if (e == 3) continue;
            const float d = -45.f + 30.f * i;
            const FVector desp = largoEnX ? FVector(0, d, 0) : FVector(d, 0, 0);
            l.tubo[i] = tTubos.Num();
            l.base[i] = k * (e == 0 ? 1.f : e == 1 ? .17f : 0.f);
            tTubos.Add(FTransform(giro, p + giro.RotateVector(desp), escala));
            datos.Add(l.base[i]);
            rinde += k * (e == 0 ? .25f : e == 1 ? .05f : 0.f);
        }
        if (J::N(o, TEXT("luz"), 1) > 0 && (Lumenes * rinde >= 40 || (l.grupo > 0 && rinde > 0)))
        {
            URectLightComponent* r = NewObject<URectLightComponent>(this);
            r->SetMobility(EComponentMobility::Movable);
            r->IntensityUnits = ELightUnits::Lumens;
            l.nominal = J::N(o, TEXT("lumenes"), Lumenes) * rinde;
            r->Intensity = l.nominal;
            const int fallo = int(J::N(o, TEXT("fallo")));
            if (fallo > 0 && !l.grupo)
            {
                l.espera = 1.7f + (fallo - 1)*1.41f;
                intermitentes.Add(lamparas.Num());
            }
            r->AttenuationRadius = J::N(o, TEXT("radio"), 1000);
            r->SourceWidth = 112;
            r->SourceHeight = 112;
            r->BarnDoorAngle = 88;
            const TArray<TSharedPtr<FJsonValue>>* tono = nullptr;
            FLinearColor color(1.f, .85f, .57f);
            if (o->TryGetArrayField(TEXT("color"), tono) && tono->Num() == 3)
                color = FLinearColor((*tono)[0]->AsNumber(), (*tono)[1]->AsNumber(), (*tono)[2]->AsNumber());
            r->LightColor = color.ToFColor(true);
            if (o->HasField(TEXT("vacio"))) profundas.Add(lamparas.Num());
            r->SetupAttachment(RootComponent);
            r->SetWorldLocationAndRotation(p - FVector(0, 0, 9), FRotator(-90, giro.Rotator().Yaw, 0));
            r->RegisterComponent();
            l.luz = r;
        }
        if (l.grupo > 0) conGrupo.Add(lamparas.Num());
        lamparas.Add(l);
    }
    cajas->AddInstances(tCajas, false, true);
    reflectores->AddInstances(tCajas, false, true);
    tubos->AddInstances(tTubos, false, true);
    for (int i = 0; i * 1 < datos.Num(); i++) tubos->SetCustomDataValue(i, 0, datos[i], false);
    tubos->MarkRenderStateDirty();

    for (int k = 0; k < 5; k++)
    {
        UAudioComponent* z = juego->Fuente(this, TEXT("Reactancia20"), 0, true, 1, 11);
        z->SetUsingAbsoluteLocation(true);
        zumbidos.Add(z);
        UAudioComponent* c = juego->Fuente(this, TEXT("Cebador20"), .3f, false, 1, 11);
        c->SetUsingAbsoluteLocation(true);
        chispas.Add(c);
    }
    UE_LOG(LogTemp, Display, TEXT("Lamparas: %d, tubos %d, con grupo %d"), lamparas.Num(), tTubos.Num(), conGrupo.Num());
}

// Las luces del Pozo a más distancia que el límite de visión no se calculan: no se ven.
void ALamparas::Apartar(const V3& ojo)
{
    for (int n : profundas)
    {
        FLampara& l = lamparas[n];
        const bool ver = FMath::Abs(l.p.y - ojo.y) < 66 && FMath::Abs(l.p.x - ojo.x) < 110 && FMath::Abs(l.p.z - ojo.z) < 110;
        if (ver == l.vista) continue;
        l.vista = ver;
        l.luz->SetVisibility(ver);
    }
}

void ALamparas::Elegir(const V3& ojo)
{
    const bool enSala = salaMedio.x > 0 && FMath::Abs(ojo.x - salaCentro.x) < salaMedio.x && FMath::Abs(ojo.z - salaCentro.z) < salaMedio.z;
    // Distancia en planta, penalizando las de otra altura (salas hundidas y pisos).
    auto Lejos = [&](int k)
    {
        V3 d = lamparas[k].p - ojo;
        d.y = FMath::Max(0.f, FMath::Abs(d.y - 2) - 2) * 3;
        return d.sqrMagnitude();
    };
    TArray<TPair<float, int>> cerca;
    for (int k = 0; k < lamparas.Num(); k++)
    {
        const float d = Lejos(k);
        if (lamparas[k].luz && d < 144) cerca.Add({ d, k });
    }
    cerca.Sort([](const TPair<float, int>& a, const TPair<float, int>& b) { return a.Key < b.Key; });
    for (int k = 0; k < 5; k++) sonando[k] = !enSala && k < cerca.Num() ? cerca[k].Value : -1;
}

void ALamparas::Tick(float dt)
{
    Super::Tick(dt);
    const float reloj = GetWorld()->GetTimeSeconds() + Adelanto;
    AExplorador* yo = Cast<AExplorador>(UGameplayStatics::GetPlayerPawn(this, 0));
    const bool pausa = yo && yo->EnPausa();

    float arco[2][4], resto[2][4], catodo[2][4];
    for (int g = 0; g < 2; g++)
    {
        const float fase = Instante(g, reloj);
        factor[g] = 0;
        for (int i = 0; i < 4; i++)
        {
            Estado(i, fase, arco[g][i], resto[g][i], catodo[g][i]);
            // Encendidas, algún tirón suelto en un tubo.
            if (i == 2 && fase < -1 && Ruido(reloj * .45f, 1.3f + g * 16.5f) < .30f)
            {
                const float x = Ruido(reloj * 19, 8.3f + g * 16.5f);
                arco[g][i] = x < .40f ? .05f : x < .52f ? .45f : 1;
            }
            factor[g] += arco[g][i] / 4;
        }
    }

    // Solo se manda al dibujo el dato que cambia: el motor lo actualiza sin rehacer los demás tubos.
    auto Dato = [this](int tubo, int cual, float valor)
    {
        if (FMath::Abs(tubos->PerInstanceSMCustomData[tubo * 2 + cual] - valor) > .002f) tubos->SetCustomDataValue(tubo, cual, valor, false);
    };
    // Averias locales independientes de los apagones generales.
    for (int n : intermitentes)
    {
        FLampara& l = lamparas[n];
        if (pausa) continue;
        l.espera -= dt;
        if (l.espera > 0) continue;
        l.fase += dt;
        if (l.fase >= .38f)
        {
            l.fase = 0;
            l.espera = azarLuces.FRandRange(4.f,13.f);
        }
        const float brillo = 1.f - .72f*FMath::Min(l.fase/.08f,(.38f-l.fase)/.30f);
        l.luz->SetIntensity(l.nominal*brillo);
        for (int i=0;i<4;++i)
            if (l.tubo[i]>=0) Dato(l.tubo[i],0,l.base[i]*brillo);
    }
    for (int n : conGrupo)
    {
        FLampara& l = lamparas[n];
        const int g = l.grupo - 1;
        float rinde = 0;
        for (int i = 0; i < 4; i++)
        {
            if (l.tubo[i] < 0) continue;
            const float sano = l.base[i];
            Dato(l.tubo[i], 0, sano * (arco[g][i] + .12f * resto[g][i]));
            Dato(l.tubo[i], 1, sano > 0 ? catodo[g][i] : 0);
            rinde += .25f * sano * arco[g][i];
        }
        if (l.luz)
        {
            const float lumenes = Lumenes * rinde;
            if (FMath::Abs(l.luz->Intensity - lumenes) > 1) l.luz->SetIntensity(lumenes);
        }
    }
    if (yo && reloj >= proxima) { proxima = reloj + .25f; Elegir(yo->OjosMundo()); Apartar(yo->OjosMundo()); }
    int canal[2] = { -1, -1 };
    for (int k = 0; k < zumbidos.Num(); k++)
    {
        const int n = sonando[k];
        UAudioComponent* z = zumbidos[k];
        if (n < 0 || pausa) { if (z->IsPlaying()) z->Stop(); continue; }
        const FLampara& l = lamparas[n];
        const FVector donde = U::A(l.p);
        z->SetWorldLocation(donde);
        chispas[k]->SetWorldLocation(donde);
        z->SetVolumeMultiplier(FMath::Max(.0001f, .16f * (l.grupo ? factor[l.grupo - 1] : 1) * l.potencia));
        if (!z->IsPlaying()) z->Play(FMath::FRandRange(0.f, 3.f));
        if (l.grupo && canal[l.grupo - 1] < 0) canal[l.grupo - 1] = k;
    }
    // El chispazo cuando un tubo vuelve a intentarlo y el «clac» cuando se rinde.
    AJuego* juego = AJuego::De(this);
    for (int g = 0; g < 2; g++)
    {
        const float fase = Instante(g, reloj);
        for (int i = 0; i < 4; i++)
        {
            const bool da = arco[g][i] > .2f;
            if (da == dabaLuz[g][i]) continue;
            dabaLuz[g][i] = da;
            const int k = canal[g];
            if (k < 0 || pausa || fase < -1) continue;
            if (da)
            {
                chispas[k]->SetPitchMultiplier(FMath::FRandRange(.9f, 1.1f));
                chispas[k]->SetVolumeMultiplier(.21f);
                chispas[k]->Play();
            }
            else if (fase >= Tramos(i)[Tramos(i).Num() - 4].b)
                juego->SonarEn(TEXT("ApagadoTubo"), lamparas[sonando[k]].p, .24f, 1, 11, FMath::FRandRange(.95f, 1.05f));
        }
    }
}
