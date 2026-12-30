#include "Equipo.h"
#include "Explorador.h"
#include "Juego.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundWave.h"

using U::V3;
using U::Q;

namespace
{
    constexpr float Contacto = .255f, Clic = .8f;
    constexpr float CaderaMaxima = 65;                      // lo más que giran las caderas al ir de lado (grados)
    const V3 Funda(.046f, .012f, -.012f), PalmaLibre(.042f, -.004f, -.028f);
    Q PalmaAbajo() { return Q::Euler(0, 0, 90); }
    float Curva(float a, float b, float t) { return U::Suave(a, b, t); }

    float Real(const uint8*& d) { float f; FMemory::Memcpy(&f, d, 4); d += 4; return f; }
    int32 Entero(const uint8*& d) { int32 i; FMemory::Memcpy(&i, d, 4); d += 4; return i; }
    V3 Vec(const uint8*& d) { float x = Real(d), y = Real(d), z = Real(d); return V3(x, y, z); }
    FVector Local(const V3& v) { return U::A(v); }
}

FEquipo::FEquipo(AExplorador& yo_) : yo(yo_)
{
    TArray<uint8> datos, dd;
    FFileHelper::LoadFileToArray(datos, *(FPaths::ProjectContentDir() / TEXT("Datos/EquipoAjustado.bytes")));
    FFileHelper::LoadFileToArray(dd, *(FPaths::ProjectContentDir() / TEXT("Datos/Dedos15.bytes")));
    if (datos.Num() > 100)
    {
        const uint8* d = datos.GetData();
        FPieza botas;                                       // las botas no se ven: el cuerpo ya las lleva
        LeerPieza(d, TEXT("Bota izquierda"), botas);
        LeerPieza(d, TEXT("Bota derecha"), botas);
        LeerPieza(d, TEXT("Cinturón"), cintura);
        LeerPieza(d, TEXT("Linterna de mano"), tubo);
        const uint8* origen = d;
        LeerPieza(d, TEXT("Mano derecha"), manoD);
        d = origen;
        LeerPieza(d, TEXT("Mano izquierda"), manoI);
        LeerPieza(d, TEXT("Interruptor"), boton);
    }
    if (dd.Num() > 100)
    {
        UMaterialInterface* base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/BG/Materiales/M_Guante.M_Guante"));
        UMaterialInstanceDynamic* tejido = base ? UMaterialInstanceDynamic::Create(base, &yo) : nullptr;
        if (tejido)
        {
            tejido->SetVectorParameterValue(TEXT("Color"), FLinearColor(.041f, .047f, .051f));
            tejido->SetScalarParameterValue(TEXT("Rugoso"), .62f);
        }
        const uint8* d = dd.GetData();
        for (int j = 0; j < 5; j++)
        {
            const uint8* origen = d;
            dedosI[j].Leer(d, j);
            d = origen;
            dedos[j].Leer(d, j);
            dedosI[j].malla = Componente(TEXT("DedoI"), tejido);
            dedos[j].malla = Componente(TEXT("DedoD"), tejido);
        }
    }
    hombre.Crear(this, &yo);
    Actualizar(0, 0, V3(), false);
}

UProceduralMeshComponent* FEquipo::Componente(const TCHAR* nombre, UMaterialInstanceDynamic* mat)
{
    UProceduralMeshComponent* c = NewObject<UProceduralMeshComponent>(&yo, MakeUniqueObjectName(&yo, UProceduralMeshComponent::StaticClass(), nombre));
    c->SetupAttachment(yo.GetRootComponent());
    c->SetUsingAbsoluteLocation(true);
    c->SetUsingAbsoluteRotation(true);
    c->SetUsingAbsoluteScale(true);
    c->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    c->SetCastShadow(false);
    c->RegisterComponent();
    if (mat) c->SetMaterial(0, mat);
    return c;
}

void FEquipo::LeerPieza(const uint8*& d, const TCHAR* nombre, FPieza& pieza)
{
    UMaterialInterface* base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/BG/Materiales/M_Guante.M_Guante"));
    const FString quien(nombre);
    int grupos = Entero(d);
    for (int i = 0; i < grupos; i++)
    {
        float r = Real(d), g = Real(d), b = Real(d), metal = Real(d), rugoso = Real(d);
        int n = Entero(d), nt = Entero(d);
        TArray<V3> pos, nor;
        TArray<int32> idx;
        pos.SetNum(n); nor.SetNum(n); idx.SetNum(nt);
        for (int j = 0; j < n; j++) { pos[j] = Vec(d); nor[j] = Vec(d); }
        for (int j = 0; j < nt; j++) idx[j] = Entero(d);
        if (quien.StartsWith(TEXT("Bota"))) continue;
        if (quien == TEXT("Cinturón"))
        {
            TArray<int32> funda;
            for (int j = 0; j + 2 < nt; j += 3)
            {
                V3 centro = pos[idx[j]];
                if (centro.y < .86f && centro.z > 0) funda.Append({ idx[j], idx[j + 1], idx[j + 2] });
            }
            if (funda.Num() == 0) continue;
            idx = funda;
        }
        const bool mano = quien.StartsWith(TEXT("Mano"));
        UMaterialInstanceDynamic* mat = base ? UMaterialInstanceDynamic::Create(base, &yo) : nullptr;
        if (mat)
        {
            mat->SetVectorParameterValue(TEXT("Color"), mano ? (i == 4 ? FLinearColor(.065f, .085f, .066f) : FLinearColor(.068f, .073f, .072f)) : FLinearColor(r, g, b));
            mat->SetScalarParameterValue(TEXT("Metalico"), metal);
            mat->SetScalarParameterValue(TEXT("Rugoso"), rugoso);
            mat->SetScalarParameterValue(TEXT("Grano"), mano ? 1 : .35f);
        }
        TArray<FVector> v, no;
        TArray<FVector2D> uv;
        for (int j = 0; j < n; j++)
        {
            V3 p = pos[j];
            if (quien == TEXT("Cinturón")) p += Funda;
            v.Add(Local(p));
            no.Add(U::Dir(nor[j]));
            uv.Add(FVector2D(pos[j].x * 20, pos[j].z * 20));
        }
        UProceduralMeshComponent* c = Componente(TEXT("Pieza"), mat);
        TArray<FColor> colores;
        TArray<FProcMeshTangent> tang;
        c->CreateMeshSection(0, v, CarasDeUnreal(idx), no, uv, colores, tang, false);
        pieza.mallas.Add(c);
        if (mano) pieza.mangas.Add({ c, mat, pos, nor, i });
    }
}

namespace
{
    // Escalón suave entre dos bordes, como en los sombreadores.
    float Borde(float a, float b, float x) { return U::SmoothStep(0, 1, U::InverseLerp(a, b, x)); }
    // Por dónde va el centro de la manga a cada altura z (milímetros).
    FVector2D Eje(float z)
    {
        const float d = FMath::Max(0.f, -z - 62);
        return FVector2D(42 + .37f * d + 6 * Borde(0, 59, d), -4 - .65f * d - 5 * Borde(0, 52, d));
    }
}

void FEquipo::Manga(FPieza& pieza, float libre, bool sinManga)
{
    const float corte = sinManga ? -8.4f : hombre.Completo ? -10.8f : -1000.f;
    for (FManga& m : pieza.mangas)
        if (m.material.IsValid()) m.material->SetScalarParameterValue(TEXT("Corte"), corte);
    if (FMath::Abs(pieza.libre - libre) < .002f) return;
    pieza.libre = libre;
    for (FManga& m : pieza.mangas)
    {
        if (!m.malla.IsValid()) continue;
        TArray<FVector> v, no;
        v.SetNumUninitialized(m.pos.Num());
        no.SetNumUninitialized(m.pos.Num());
        for (int j = 0; j < m.pos.Num(); j++)
        {
            V3 p = m.pos[j], n = m.nor[j];
            const V3 q = p * 1000;
            const FVector2D r = FVector2D(q.x, q.y) - Eje(q.z);
            const float d = FMath::Max(0.f, -q.z - 62);
            const FVector2D centro(42 + .35f * d, -4 + .27f * d);
            const FVector2D radio = r * FVector2D(U::Lerp(.72f, .925f, Borde(55, 160, -q.z)), .99f);
            if (m.panel == 4)
            {
                const float fase = q.z * .122f + 1.3f * FMath::Sin(q.z * .037f + r.X * .036f) + r.Y * .053f;
                const float f = (FMath::Sin(fase) + .38f * FMath::Sin(fase * 2.08f + .05f * r.X) + .25f * FMath::Sin(q.z * .304f - r.X * .07f)) *
                                (.67f + .33f * FMath::Sin(.042f * r.Y + .018f * q.z)) * Borde(122, 156, -q.z);
                const FVector2D fuera = (r + FVector2D(.001, .001)).GetSafeNormal() * (.0055f * f - .007f * Borde(170, 340, -q.z));
                p.x += fuera.X;
                p.y += fuera.Y;
            }
            const FVector2D mueve = (centro + radio - FVector2D(q.x, q.y)) * (.001f * libre);
            p.x += mueve.X;
            p.y += mueve.Y;
            n.z += libre * (.80f * n.y + .06f * n.x);
            v[j] = Local(p);
            no[j] = U::Dir(n.normalized());
        }
        m.malla->UpdateMeshSection(0, v, no, TArray<FVector2D>(), TArray<FColor>(), TArray<FProcMeshTangent>());
    }
}

// ---------------------------------------------------------------- dedos
void FEquipo::FDedo::Leer(const uint8*& d, int dedo)
{
    int n = Entero(d);
    indices.SetNum(Entero(d));
    for (int32& i : indices) i = Entero(d);
    puntos.SetNum(n);
    normales.SetNum(n);
    for (TArray<V3>& pose : poses)
    {
        pose.SetNum(n);
        for (V3& v : pose) v = Vec(d);
    }
    int anillos = n / Lados;
    baseAnillo.SetNum(anillos); extendido.SetNum(anillos); descansado.SetNum(anillos);
    giroLibre.SetNum(anillos); giroApoyo.SetNum(anillos);
    for (V3& v : baseAnillo) v = V3();
    for (int j = 0; j < n; j++) baseAnillo[j / Lados] += poses[0][j] / float(Lados);
    // Variar el alcance de las yemas sin mover la base ni el contacto del pulgar.
    if (dedo < 4)
    {
        float largo = dedo == 3 ? -.0065f : dedo == 1 ? .003f : dedo == 2 ? -.001f : 0;
        for (int k = 1; k < 5; k++)
            for (int i = 0; i < n; i++)
            {
                float u = float(i / Lados) / (anillos - 1);
                float ang = largo * Curva(.52f, 1, u) * k * .25f / .031f;
                poses[k][i] = Q::Euler(0, 0, -ang * U::Rad2Deg) * poses[k][i];
            }
    }
    PrepararArco(extendido, giroApoyo, dedo, true);
    PrepararArco(descansado, giroLibre, dedo, false);
    puntos = poses[0];
}

// Transportar la sección de cada falange sin aplastarla al extender la mano.
void FEquipo::FDedo::PrepararArco(TArray<V3>& eje, TArray<Q>& giros, int dedo, bool plano) const
{
    bool pulgar = dedo == 4;
    float ancho = dedo - 1.5f;
    float largo = dedo == 3 ? .074f : dedo == 1 ? .094f : .086f;
    const int n = eje.Num();
    for (int j = 0; j < n; j++)
    {
        float u = float(j) / (n - 1);
        float y = -.004f - ancho * (.021f + .009f * u);
        float flexion = (plano ? .009f : .024f + .004f * dedo) * u * u;
        eje[j] = pulgar ? V3(.033f - (plano ? .004f : .016f) * u, .014f + .055f * u - .006f * u * u, -.05f + .082f * u)
                        : V3(.041f - flexion, y, -.009f + largo * u - (plano ? 0 : .013f * u * u * u));
    }
    for (int j = 0; j < n; j++)
    {
        int a = FMath::Max(0, j - 1), b = FMath::Min(n - 1, j + 1);
        giros[j] = U::FromToRotation(baseAnillo[b] - baseAnillo[a], eje[b] - eje[a]);
    }
}

void FEquipo::FDedo::Posar(float pose, float libre, float apoyo)
{
    if (puntos.Num() == 0) return;
    if (libre == 0) apoyo = 0;
    if (anterior == pose && anteriorLibre == libre && anteriorApoyo == apoyo) return;
    anterior = pose; anteriorLibre = libre; anteriorApoyo = apoyo;
    int k = FMath::Min(3, int(pose));
    V3 anteriorEje, posicion;
    for (int j = 0; j < baseAnillo.Num(); j++)
    {
        V3 centro = U::Lerp(descansado[j], extendido[j], apoyo);
        // Interpolar las direcciones de las falanges mantiene la longitud a mitad del giro.
        if (j == 0) posicion = U::Lerp(baseAnillo[0], centro, libre);
        else posicion += U::Slerp(baseAnillo[j] - baseAnillo[j - 1], centro - anteriorEje, libre);
        anteriorEje = centro;
        Q giro = U::Slerp(Q(), U::Slerp(giroLibre[j], giroApoyo[j], apoyo), libre);
        for (int i = j * Lados; i < (j + 1) * Lados; i++)
        {
            V3 v = poses[k][i] + (poses[k + 1][i] - poses[k][i]) * (pose - k);
            V3 radio = poses[0][i] - baseAnillo[j];
            puntos[i] = v + (posicion - baseAnillo[j]) + (giro * radio - radio);
        }
    }
    pendiente = true;
}

void FEquipo::FDedo::Subir()
{
    UProceduralMeshComponent* c = malla.Get();
    if (!c || !pendiente) return;
    pendiente = false;
    const int n = puntos.Num();
    for (V3& v : normales) v = V3();
    for (int i = 0; i + 2 < indices.Num(); i += 3)
    {
        int a = indices[i], b = indices[i + 1], d = indices[i + 2];
        V3 cara = U::Cross(puntos[b] - puntos[a], puntos[d] - puntos[a]);
        normales[a] += cara; normales[b] += cara; normales[d] += cara;
    }
    TArray<FVector> v, no;
    v.SetNum(n); no.SetNum(n);
    for (int i = 0; i < n; i++) { v[i] = Local(puntos[i]); no[i] = U::Dir(normales[i].normalized()); }
    TArray<FVector2D> uv;
    TArray<FColor> colores;
    TArray<FProcMeshTangent> tang;
    if (!creada)
    {
        uv.SetNum(n);
        for (int i = 0; i < n; i++) uv[i] = FVector2D(float(i % Lados) / Lados, float(i / Lados) * .25f);
        c->CreateMeshSection(0, v, CarasDeUnreal(indices), no, uv, colores, tang, false);
        creada = true;
    }
    else c->UpdateMeshSection(0, v, no, uv, colores, tang);
}

float FEquipo::Articular()
{
    // El índice guía la aproximación. Los otros dedos envuelven el tubo en cascada. Corriendo, puño suelto.
    float puno = .7f * carrera * hombre.PesoMarcha;
    float planoI = trepa ? FMath::Max(suelo, trepa->peso * trepa->apoyoI) : suelo;
    for (int j = 0; j < 5; j++) dedosI[j].Posar(4 * puno, 1 - puno, planoI);
    for (int j = 0; j < 4; j++)
    {
        float inicio = .045f + .009f * j;
        float cerrar = .195f + .010f * j;
        dedos[j].Posar(4 * FMath::Max(puno, Curva(cerrar, cerrar + .134f, tiempo)), FMath::Min(1 - puno, 1 - Curva(inicio, cerrar, tiempo)), suelo);
    }
    // El pulgar se separa del mango, toca el pulsador y lo hunde 4 mm.
    float distancia = FMath::Abs(tiempo - Clic);
    float presion = 1 - Curva(.01f, .067f, distancia);
    float elevar = 1 - Curva(.114f, .199f, distancia);
    float tocar = 1 - Curva(.076f, .114f, distancia);
    dedos[4].Posar(FMath::Max(puno * (1 - tiempo), Curva(.213f, .366f, tiempo) + elevar + tocar + presion),
                   FMath::Min(1 - puno * (1 - tiempo), 1 - Curva(.055f, .213f, tiempo)), suelo);
    botonPos = V3(.00134f, -.00377f, 0) * presion;
    return 1 - Curva(.065f, .2f, distancia);
}

void FEquipo::Apoyar(U::T& brazo, FContacto& ancla, float lado, float ciclo, float intensidad, float vaiven)
{
    const UWorld* w = yo.GetWorld();
    U::T raiz = yo.Cuerpo();
    float u = U::Repeat(ciclo, 1);
    float retorno = U::Clamp01((u - .61f) / .39f);
    float arco = FMath::Sin(PI * retorno);
    float alcance = u < .61f ? .19f - u * .62f : -.1882f + .3782f * Curva(0, 1, retorno);
    V3 baseMano(lado * (.212f + .04f * arco * intensidad), 0, .365f);
    V3 objetivo = baseMano + rumbo * (alcance * intensidad);
    objetivo.x = lado * U::Clamp(lado * objetivo.x, .135f, .39f);
    V3 radio = raiz.q * objetivo;
    Fisica::Golpe pared, piso;
    if (Fisica::SphereCast(w, raiz.p + V3::up() * .12f, .048f, radio.normalized(), pared, radio.magnitude() + .095f))
        objetivo *= U::Clamp((pared.distance - .095f) / radio.magnitude(), .24f, 1);
    V3 mundo = raiz.Punto(objetivo);
    bool plantar = suelo > .96f && retorno <= 0 && intensidad > .35f;
    if (!plantar || !ancla.fijo || (ancla.punto - mundo).sqrMagnitude() > .0225f) ancla.punto = mundo;
    ancla.fijo = plantar;
    V3 apoyo = raiz.Inverso(ancla.punto);
    V3 normal = V3::up();
    if (Fisica::SphereCast(w, ancla.punto + V3::up() * .26f, .015f, V3::down(), piso, .56f))
    {
        apoyo.y = U::Clamp(piso.point.y - raiz.p.y, -.12f, .19f);
        normal = raiz.DirInversa(piso.normal);
    }
    apoyo.y += .003f + .073f * arco * intensidad;
    // Sin apoyarse, el brazo cuelga: palma hacia el muslo y dedos hacia abajo.
    float quieto = 1 - U::Clamp01(paso * 1.6f);
    float delante = FMath::Max(0.f, vaiven), detras = FMath::Max(0.f, -vaiven);
    V3 muneca(lado * (lado < 0 ? .285f : .305f) - lado * .03f * delante,
              (lado < 0 ? .915f : .905f) + .07f * delante + .025f * detras, .035f + .15f * vaiven - hombre.Retro);
    Q colgar = U::LookRotation(V3(-lado * .05f, -1, .2f + .55f * vaiven), V3(lado, 0, .3f));
    V3 bajoMuneca = U::Lerp(V3(lado * .29f, .58f, -.09f + .12f * vaiven), V3(lado * .31f, .50f, .02f), quieto);
    Q bajoGiro = U::LookRotation(V3(0, -1, .55f), V3(lado, 0, .2f));
    if (lado < 0)
    {
        // Quieto y agachado, el antebrazo izquierdo descansa sobre la rodilla.
        bajoMuneca = U::Lerp(bajoMuneca, hombre.Punto(2) + V3(-.035f, .095f, -.035f), quieto);
        bajoGiro = U::Slerp(bajoGiro, U::LookRotation(V3(.35f, -.45f, .8f), V3(-.2f, 1, .4f)), quieto);
    }
    muneca = U::Lerp(muneca, bajoMuneca, bajo);
    Q reposo = U::Slerp(colgar, bajoGiro, bajo);
    // Andando o corriendo, el guante va donde la animación pone la mano.
    float marcha = hombre.PesoMarcha;
    if (marcha > 0)
    {
        V3 manoAccion;
        Q giroAccion;
        hombre.ManoMarcha(int(lado), manoAccion, giroAccion);
        muneca = U::Lerp(muneca, manoAccion, marcha);
        reposo = U::Slerp(reposo, giroAccion, marcha);
    }
    V3 libre = muneca - reposo * V3(0, .028f, -.056f);
    brazo.p = U::Lerp(libre, apoyo, suelo) + V3::up() * (hombre.Desfase * (1 - suelo));
    Q giro = U::FromToRotation(V3::up(), normal) * Q::Euler(-9 * arco * intensidad, -lado * 9, 0);
    brazo.q = U::Slerp(reposo, giro, suelo);
}

void FEquipo::Reiniciar()
{
    anclaI.fijo = anclaD.fijo = false;
    tiempo = paso = carrera = andando = giroCadera = 0;
    escala = 1;
    sacar = false;
    trepa = nullptr;
    rumbo = V3::forward();
}

// Apoyo lineal respecto al suelo y vuelta del pie con flexión de rodilla.
void FEquipo::Pierna(bool izquierda, float fase)
{
    float apoyo = .5f - .105f * carrera;
    float vuelo = U::Clamp01((fase - apoyo) / (1 - apoyo));
    float arco = FMath::Sin(PI * vuelo);
    float avance = fase < apoyo ? 1 - 2 * fase / apoyo : 2 * Curva(0, 1, vuelo) - 1;
    float distancia = U::Lerp(.74f, .95f, carrera) * apoyo;
    float z = avance * distancia * paso * (1 - .4f * bajo);
    float subir = arco * (.092f + .108f * carrera) * paso;
    float lateral = rumbo.x * z * .44f;
    lateral = izquierda ? FMath::Min(lateral, .066f) : FMath::Max(lateral, -.066f);
    (izquierda ? avanceI : avanceD) = V3(lateral, subir, z * rumbo.z);
}

void FEquipo::TreparMano(U::T& brazo, int hueso, int lado)
{
    Q giro;
    hombre.ManoClip(trepa->rot[hueso], lado, giro);
    V3 p = trepa->pos[hueso] - giro * V3(0, .028f, -.056f);
    brazo.p = U::Lerp(brazo.p, p, trepa->peso);
    brazo.q = U::Slerp(brazo.q, giro, trepa->peso);
}

// Con la linterna en la mano no se suelta: se apoyan los nudillos en el borde.
void FEquipo::TreparLinterna()
{
    float k = trepa->peso * trepa->apoyoD * Curva(.718f, 1, tiempo);
    if (k <= 0) return;
    Q rot = Q::Euler(6, -8, -90);
    V3 p = trepa->pos[23] - rot * V3(.045f, -.024f, -.064f) + V3::up() * .012f;
    tTubo.p = U::Lerp(tTubo.p, p, k);
    tTubo.q = U::Slerp(tTubo.q, rot, k);
    tTubo.s = U::Lerp(tTubo.s, V3::one(), k);
}

bool FEquipo::Actualizar(float dt, float ciclo, const V3& movimiento, bool luz)
{
    const UWorld* w = yo.GetWorld();
    const V3 vista = yo.ojoPos;
    const Q vistaGiro = yo.ojoRot;
    bajo = 1 - Curva(1.02f, 1.56f, vista.y);
    suelo = 1 - Curva(.55f, .945f, vista.y);
    // Trepando la cámara sube y baja sin que eso signifique agacharse o tumbarse.
    if (trepa) { bajo = trepa->bajo; suelo = 0; }
    float velocidad = movimiento.magnitude() / FMath::Max(dt, .0001f);
    if (velocidad > .05f) rumbo = U::Lerp(rumbo, movimiento.normalized(), 1 - FMath::Exp(-16 * dt));
    paso = U::MoveTowards(paso, U::Clamp01(velocidad / 2.5f), dt * 6);
    carrera = U::MoveTowards(carrera, Curva(2.1f, 4.3f, velocidad), dt * 4);
    andando = U::MoveTowards(andando, U::Clamp01(velocidad / U::Lerp(1.3f, .9f, bajo)), dt * 5);
    // Hacia atrás la vuelta se recorre al revés: caderas y pies toman el rumbo opuesto.
    float angulo = FMath::Atan2(rumbo.x, rumbo.z) * U::Rad2Deg;
    if (rumbo.z < -.3f * rumbo.magnitude()) angulo = U::DeltaAngle(180, angulo);
    float giroPedido = U::Clamp(angulo, -CaderaMaxima, CaderaMaxima);
    giroCadera = andando > 0 ? U::MoveTowards(giroCadera, giroPedido, 360 * dt) : giroPedido;
    float a = ciclo * 2 * PI;
    float fase = FMath::Cos(a - .32f) * paso;
    float vertical = FMath::Sin(2 * a - .65f) * paso;
    Pierna(true, ciclo);
    Pierna(false, U::Repeat(ciclo + .5f, 1));
    hombre.PosarCuerpo(bajo, suelo, ciclo, paso, carrera, avanceI, avanceD, Curva(0, 1, andando) * (1 - suelo), angulo, giroCadera);
    // La funda va cosida al muslo derecho en cualquier postura.
    hombre.Seguir(5, tCintura, 1);
    tCintura.s = V3::one();
    float arrastre = U::Clamp01(paso * 3.85f);
    Apoyar(tApoyoI, anclaI, -1, ciclo * 2, arrastre, -fase);
    Apoyar(tApoyoD, anclaD, 1, ciclo * 2 + .5f, arrastre, fase);
    tApoyoI.s = V3(-1, 1, 1);
    if (trepa) { TreparMano(tApoyoI, 15, -1); TreparMano(tApoyoD, 23, 1); }

    float previo = tiempo;
    tiempo = U::MoveTowards(tiempo, sacar ? 1.f : 0.f, dt);
    // No adelantar la depresión completa al fotograma anterior al clic.
    if (sacar && tiempo < Clic && tiempo > Clic - .016f && previo < Clic - .016f) tiempo = Clic - .016f;
    if (!sacar && tiempo > Clic && tiempo < Clic + .016f && previo > Clic + .016f) tiempo = Clic + .016f;
    bool activar = tiempo > Clic || (tiempo == Clic && sacar);
    if (activar != luz)
    {
        if (yo.juego) yo.juego->Sonar(activar ? TEXT("Encender15") : TEXT("Apagar15"), .78f);
        tiempo = Clic;
    }
    float gesto = Articular();
    float agarre = Curva(0, Contacto, tiempo);
    float t = Curva(.36f, .718f, tiempo);
    V3 origen = tCintura.p + tCintura.q * (V3(.18f, .833f, .102f) + Funda);
    Q rot = tCintura.q * Q::Euler(65, -5, 0);
    float limite = 1;
    Fisica::Golpe hit;
    U::T raiz = yo.Cuerpo();
    if (Fisica::SphereCast(w, raiz.Punto(vista), .088f, raiz.q * (vistaGiro * V3::forward()), hit, .59f))
        limite = U::Clamp(hit.distance / .54f, .39f, 1);
    escala = U::MoveTowards(escala, limite, dt * 7);
    // El brazo derecho avanza con la pierna izquierda. El codo absorbe el impacto.
    float amplitud = (1 - gesto * .74f) * (1 + carrera * 1.1f);
    float balanceo = FMath::Sin(a - .46f) * paso;
    V3 oscilar = V3(.012f * balanceo - .009f * paso * rumbo.x, .011f * vertical + .005f * fase - .009f * carrera, .021f * fase) * amplitud;
    V3 destino = vista + vistaGiro * ((V3(.182f - .041f * gesto, -.135f + .052f * gesto, .397f - .074f * gesto) + oscilar) * escala);
    float inclinacion = U::DeltaAngle(0, yo.Cabeceo());
    Q mirar = Q::Euler(U::Clamp(inclinacion, -35, 54), 0, 0);
    float esfuerzo = FMath::Sin(4 * PI * ciclo) * arrastre;
    V3 enSuelo(.168f + .014f * esfuerzo, .216f + .013f * esfuerzo, .332f + .032f * esfuerzo);
    enSuelo.y = FMath::Max(.133f, enSuelo.y - .001f * inclinacion);
    destino = U::Lerp(destino, vista + (enSuelo - vista) * escala, suelo);
    V3 arco = V3(.062f, .053f, .071f) * (4 * t * (1 - t));
    tTubo.p = U::Lerp(origen, destino, t) + arco;
    Q muneca = Q::Euler(-1 + 9 * gesto + amplitud * (1.15f * vertical - .64f * fase), -2.4f - 18 * gesto + amplitud * 1.44f * balanceo,
                        amplitud * (2.45f * fase + balanceo));
    Q apuntar = U::Slerp(vistaGiro, mirar, suelo);
    tTubo.q = U::Slerp(rot, apuntar * muneca, t);
    tTubo.s = V3::one() * U::Lerp(1, escala, t);
    if (trepa) TreparLinterna();

    // Una sola palma y cinco dedos por lado, también al invertir el gesto.
    float libre = 1 - agarre;
    float alturaPalma = U::Lerp(.022f, .020f, suelo);
    tManoI.q = PalmaAbajo();
    tManoI.p = V3::up() * alturaPalma - PalmaAbajo() * PalmaLibre;
    V3 inicio = tApoyoD.p + tApoyoD.q * V3::up() * alturaPalma;
    Q giroInicial = tApoyoD.q * PalmaAbajo();
    V3 centro = U::Lerp(inicio, tTubo.p + tTubo.q * PalmaLibre * tTubo.s.x, agarre);
    centro += V3(.021f, .032f, .018f) * (4 * agarre * libre);
    tMano.q = U::Slerp(giroInicial, tTubo.q, Curva(0, .224f, tiempo));
    tMano.p = centro - tMano.q * PalmaLibre * tTubo.s.x;
    tMano.s = tTubo.s;
    hombre.PosarBrazos(tMano, tApoyoI, libre, carrera);
    if (trepa)
    {
        hombre.PosarClip(trepa, tMano, agarre > .5f);
        hombre.Seguir(5, tCintura, 1);
        // La linterna enfundada va con la funda, que acaba de moverse con la cadera.
        if (t < 1)
        {
            V3 corregir = (tCintura.p + tCintura.q * (V3(.18f, .833f, .102f) + Funda) - origen) * (1 - t);
            tTubo.p += corregir;
            tTubo.q = U::Slerp(tCintura.q * Q::Euler(65, -5, 0), apuntar * muneca, t);
            tMano.p += corregir * agarre;
        }
    }
    else hombre.PosarClip(nullptr, tMano, false);
    // Con la mano colgando se ve el brazo articulado del cuerpo, no la manga recta del guante.
    libreD = libre;
    sinMangaD = (suelo < .5f && libre > .5f) || (trepa && trepa->peso > .5f);
    sinMangaI = suelo < .5f;
    return activar != luz;
}

U::T FEquipo::Foco() const
{
    U::T raiz = yo.Cuerpo();
    U::T tubo_ = raiz.Hijo(tTubo);
    // El extremo del reflector está a 11,1 cm del centro de la empuñadura.
    V3 origen = tubo_.Punto(V3::forward() * .113f);
    V3 ojos = yo.OjosMundo();
    V3 v = origen - ojos;
    Fisica::Golpe pared;
    if (Fisica::SphereCast(yo.GetWorld(), ojos, .025f, v.normalized(), pared, v.magnitude()))
        origen = ojos + v.normalized() * FMath::Max(0.f, pared.distance - .015f);
    return U::T(origen, tubo_.q);
}

U::T FEquipo::VistaTercera(float altura)
{
    hombre.Completo = true;
    U::T raiz = yo.Cuerpo();
    V3 centro = raiz.Punto(V3(0, altura * .55f, altura < .66f ? -.38f : 0));
    const FEscaleras& e = yo.escaleras;
    centro.y += (e.Cuerpo - raiz.p.y) * e.Peso;            // la vista no da el tirón de cada peldaño
    V3 v = raiz.q * V3(.64f, .25f, 2.48f);
    Fisica::Golpe h;
    if (Fisica::SphereCast(yo.GetWorld(), centro, .11f, v.normalized(), h, v.magnitude()))
        v = v.normalized() * FMath::Max(.23f, h.distance - .07f);
    return U::T(centro + v, U::LookRotation(-v));
}

void FEquipo::Colocar()
{
    const U::T raiz = yo.Cuerpo();
    const FTransform cuerpo = U::A(raiz);
    auto Poner = [](FPieza& p, const FTransform& t)
    {
        for (TWeakObjectPtr<UProceduralMeshComponent>& c : p.mallas)
            if (c.IsValid()) c->SetWorldTransform(t);
    };
    const FTransform tubo_ = U::A(tTubo) * cuerpo, mano_ = U::A(tMano) * cuerpo;
    const FTransform izquierda = U::A(tManoI) * U::A(tApoyoI) * cuerpo;
    Poner(cintura, U::A(tCintura) * cuerpo);
    Poner(tubo, tubo_);
    Poner(boton, U::A(U::T(botonPos, Q())) * tubo_);
    Poner(manoD, mano_);
    Poner(manoI, izquierda);
    Manga(manoD, libreD, sinMangaD);
    Manga(manoI, 1, sinMangaI);
    for (int j = 0; j < 5; j++)
    {
        dedos[j].Subir();
        dedosI[j].Subir();
        if (dedos[j].malla.IsValid()) dedos[j].malla->SetWorldTransform(mano_);
        if (dedosI[j].malla.IsValid()) dedosI[j].malla->SetWorldTransform(izquierda);
    }
    hombre.Dibujar(raiz);
}
