#include "Fisica.h"
#include "Components/PrimitiveComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "PhysicsEngine/BodyInstance.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"

namespace
{
    FCollisionObjectQueryParams Que()
    {
        FCollisionObjectQueryParams q;
        q.AddObjectTypesToQuery(ECC_WorldStatic);
        q.AddObjectTypesToQuery(ECC_WorldDynamic);
        return q;
    }
    FCollisionQueryParams Como(const AActor* menos)
    {
        FCollisionQueryParams p(SCENE_QUERY_STAT(Cartografo), false);
        if (menos) p.AddIgnoredActor(menos);
        return p;
    }
    // El primer golpe que no empiece ya dentro.
    bool Primero(const TArray<FHitResult>& golpes, Fisica::Golpe& g)
    {
        const FHitResult* mejor = nullptr;
        for (const FHitResult& h : golpes)
            if (!h.bStartPenetrating && (!mejor || h.Distance < mejor->Distance)) mejor = &h;
        if (!mejor) return false;
        g.point = U::De(mejor->ImpactPoint);
        g.normal = U::DeDir(mejor->ImpactNormal);
        g.distance = mejor->Distance / 100.f;
        g.comp = mejor->GetComponent();
        return true;
    }
}

namespace Fisica
{
    FString Golpe::Nombre() const { return comp && comp->ComponentTags.Num() ? comp->ComponentTags[0].ToString() : FString(); }

    int32 Golpe::Id() const
    {
        const AActor* a = comp ? comp->GetOwner() : nullptr;
        if (!a || !a->Tags.Num()) return 0;
        FString t = a->Tags[0].ToString();
        return t.Len() > 1 && (t[0] == 'u' || t[0] == 'c') ? FCString::Atoi(*t.Mid(1)) : 0;
    }

    bool Raycast(const UWorld* mundo, const U::V3& origen, const U::V3& dir, float largo, Golpe& golpe, const AActor* menos)
    {
        TArray<FHitResult> golpes;
        mundo->LineTraceMultiByObjectType(golpes, U::A(origen), U::A(origen + dir.normalized() * largo), Que(), Como(menos));
        return Primero(golpes, golpe);
    }

    bool SphereCast(const UWorld* mundo, const U::V3& origen, float radio, const U::V3& dir, Golpe& golpe, float largo, const AActor* menos)
    {
        TArray<FHitResult> golpes;
        mundo->SweepMultiByObjectType(golpes, U::A(origen), U::A(origen + dir.normalized() * largo), FQuat::Identity, Que(),
                                      FCollisionShape::MakeSphere(radio * 100), Como(menos));
        return Primero(golpes, golpe);
    }

    bool Ocupado(const UWorld* mundo, const U::V3& a, const U::V3& b, float radio, const AActor* menos)
    {
        U::V3 eje = b - a;
        float largo = eje.magnitude();
        FQuat giro = largo > 1e-4f ? FQuat::FindBetweenNormals(FVector::UpVector, U::Dir(eje / largo)) : FQuat::Identity;
        return mundo->OverlapAnyTestByObjectType(U::A((a + b) * .5f), giro, Que(),
            FCollisionShape::MakeCapsule(radio * 100, (largo * .5f + radio) * 100), Como(menos));
    }
}

bool FControlador::Barrer(U::V3& pos, const U::V3& d, Fisica::Golpe& golpe) const
{
    float largo = d.magnitude();
    if (largo < 1e-6f) return false;
    // Una malla da un solo contacto por barrido: si se empieza ya rozando su pared, su suelo no saldría. Por eso
    // se barre 3 mm más fino que el cuerpo que Despenetrar separa.
    const float r = radius + skin - .003f, medio = height * .5f + skin - .003f;
    U::V3 centro = pos + U::V3(0, height * .5f, 0);
    TArray<FHitResult> golpes;
    mundo->SweepMultiByObjectType(golpes, U::A(centro), U::A(centro + d), FQuat::Identity, Que(),
                                  FCollisionShape::MakeCapsule(r * 100, medio * 100), Como(propio));
    const FHitResult* mejor = nullptr;
    for (const FHitResult& h : golpes)
    {
        // Lo que ya se toca solo frena si se va contra ello.
        if (h.bStartPenetrating && U::Dot(U::DeDir(h.Normal), d) >= 0) continue;
        if (!mejor || h.Distance < mejor->Distance) mejor = &h;
    }
    if (!mejor) { pos += d; return false; }
    float anda = FMath::Max(0.f, mejor->Distance / 100.f - .001f);
    pos += d / largo * FMath::Min(anda, largo);
    golpe.point = U::De(mejor->ImpactPoint);
    golpe.normal = U::DeDir(mejor->bStartPenetrating ? mejor->Normal : mejor->ImpactNormal);
    // Para deslizarse vale la normal de la forma que empuja, no la de la arista tocada.
    if (!mejor->bStartPenetrating) golpe.normal = U::DeDir(mejor->Normal);
    golpe.distance = anda;
    golpe.comp = mejor->GetComponent();
    return true;
}

void FControlador::Deslizar(U::V3& pos, U::V3 d) const
{
    U::V3 primera;
    for (int vez = 0; vez < 4 && d.sqrMagnitude() > 1e-9f; vez++)
    {
        U::V3 antes = pos;
        Fisica::Golpe g;
        if (!Barrer(pos, d, g)) return;
        U::V3 queda = d - (pos - antes);
        U::V3 n(g.normal.x, 0, g.normal.z);
        if (n.sqrMagnitude() < 1e-6f) return;
        n = n.normalized();
        d = U::ProjectOnPlane(queda, n);
        if (vez == 0) primera = n;
        else if (U::Dot(d, primera) < 0)                    // rincón: solo a lo largo de la arista
            d = U::V3();
    }
}

void FControlador::Despenetrar()
{
    const float r = radius + skin, medio = height * .5f + skin;
    for (int vez = 0; vez < 3; vez++)
    {
        U::V3 centro = position + U::V3(0, height * .5f, 0);
        TArray<FOverlapResult> tocan;
        mundo->OverlapMultiByObjectType(tocan, U::A(centro), FQuat::Identity, Que(),
                                        FCollisionShape::MakeCapsule((r - .004f) * 100, (medio - .004f) * 100), Como(propio));
        bool movido = false;
        for (const FOverlapResult& o : tocan)
        {
            UPrimitiveComponent* c = o.GetComponent();
            FMTDResult m;
            const FCollisionShape capsula = FCollisionShape::MakeCapsule(r * 100, medio * 100);
            // En las mallas repetidas cada instancia tiene su propio cuerpo.
            const FBodyInstance* cuerpo = Cast<UInstancedStaticMeshComponent>(c) ? c->GetBodyInstance(NAME_None, true, o.ItemIndex) : nullptr;
            const bool toca = cuerpo ? cuerpo->OverlapTest(U::A(centro), FQuat::Identity, capsula, &m)
                                     : c && c->ComputePenetration(m, capsula, U::A(centro), FQuat::Identity);
            if (toca && m.Distance > 0)
            {
                position += U::De(m.Direction * m.Distance);
                centro = position + U::V3(0, height * .5f, 0);
                movido = true;
            }
        }
        if (!movido) return;
    }
}

void FControlador::Move(const U::V3& desplazamiento, float dt)
{
    if (!enabled || !mundo) return;
    const U::V3 antes = position;
    Despenetrar();
    const U::V3 lado(desplazamiento.x, 0, desplazamiento.z);
    const float dy = desplazamiento.y;
    const float llano = FMath::Cos(slopeLimit * U::Deg2Rad);
    Fisica::Golpe g;
    if (dy > 0) { Barrer(position, U::V3(0, dy, 0), g); }

    U::V3 simple = position;
    Deslizar(simple, lado);
    U::V3 andado = simple - position;
    if (isGrounded && dy <= 0 && lado.sqrMagnitude() > 1e-9f && U::Dot(andado, lado) < .97f * lado.sqrMagnitude())
    {
        // Algo estorba: probar a subirlo como un escalón.
        U::V3 alto = position;
        Barrer(alto, U::V3(0, stepOffset, 0), g);
        float subido = alto.y - position.y;
        Deslizar(alto, lado);
        Fisica::Golpe suelo;
        bool apoya = Barrer(alto, U::V3(0, -subido - skin, 0), suelo);
        U::V3 delante = lado.normalized();
        Fisica::Golpe rayo;
        bool firme = apoya && (suelo.normal.y >= llano ||
            (Fisica::Raycast(mundo, alto + delante * (radius * .6f) + U::V3(0, .25f, 0), U::V3::down(), .5f, rayo, propio) && rayo.normal.y >= llano));
        U::V3 subida = alto - position;
        subida.y = 0;
        if (firme && U::Dot(subida, delante) > U::Dot(andado, delante) + .002f) simple = alto;
    }
    position = simple;

    isGrounded = false;
    if (dy <= 0)
    {
        U::V3 p = position;
        if (Barrer(p, U::V3(0, FMath::Min(dy, -.001f), 0), g))
        {
            isGrounded = true;
            // Sobre una arista o una rampa demasiado empinada se resbala hacia fuera.
            if (g.normal.y < llano)
            {
                Fisica::Golpe rayo;
                if (!Fisica::Raycast(mundo, p + U::V3(0, .2f, 0), U::V3::down(), .4f, rayo, propio))
                {
                    U::V3 queda(0, dy - (p.y - position.y), 0);
                    U::V3 resto = U::ProjectOnPlane(queda, g.normal);
                    Fisica::Golpe otro;
                    if (Barrer(p, resto, otro)) isGrounded = true;
                }
            }
        }
        position = p;
    }
    velocity = dt > 0 ? (position - antes) / dt : U::V3();
}
