#include "Movimientos.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"

using U::V3;
using U::Q;

namespace
{
    constexpr float AlturaTobillo = .151f;
    const TCHAR* Nombres[23] = { TEXT("cad"), TEXT("incl"), TEXT("pecho"), TEXT("giro"), TEXT("ladeo"), TEXT("mirar"), TEXT("roll"),
        TEXT("sueltaI"), TEXT("sueltaD"), TEXT("manoI"), TEXT("manoD"), TEXT("brazoI"), TEXT("brazoD"), TEXT("alza"), TEXT("puntaI"),
        TEXT("puntaD"), TEXT("rodI"), TEXT("rodD"), TEXT("hombro"), TEXT("atras"), TEXT("sube"), TEXT("pieI"), TEXT("pieD") };
    const int Padre[24] = { -1, 0, 1, 2, 3, 0, 5, 6, 7, 0, 9, 10, 11, 12, 13, 14, 11, 16, 17, 17, 11, 20, 21, 22 };
    const int Tronco[] = { 0, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 21, 22 };

    V3 P(float x, float f, float z) { return V3(x, -f, z); }
    Q Giro(const V3& eje, float grados) { return Q::AngleAxis(grados, eje); }
    const V3 X(1, 0, 0), Y(0, 1, 0), Z(0, 0, 1);

    Q Marco(const V3& dedos, const V3& dorso)
    {
        V3 a = dedos.normalized();
        V3 b = (dorso - a * U::Dot(dorso, a)).normalized();
        return U::LookRotation(U::Cross(a, b), b);
    }

    // Punto medio de una extremidad de dos huesos; acerca el extremo si no se alcanza.
    V3 Rodilla(const V3& cadera, V3& fin, const V3& polo, float a, float b)
    {
        V3 eje = fin - cadera;
        float largo = FMath::Max(.001f, eje.magnitude());
        V3 d = eje / largo;
        float tope = (a + b) * .995f;
        if (largo > tope) { largo = tope; fin = cadera + d * largo; }
        float x = (a * a - b * b + largo * largo) / (2 * largo);
        float y = FMath::Sqrt(FMath::Max(0.f, a * a - x * x));
        V3 lado = polo - d * U::Dot(polo, d);
        return cadera + d * x + lado.normalized() * y;
    }

    TArray<float> Lista(const TSharedPtr<FJsonObject>& o, const TCHAR* k)
    {
        TArray<float> r;
        const TArray<TSharedPtr<FJsonValue>>* a = nullptr;
        if (o->TryGetArrayField(k, a)) for (const TSharedPtr<FJsonValue>& v : *a) r.Add(float(v->AsNumber()));
        return r;
    }
}

void FMovimientos::Curva::Preparar(const Canal& c, float h, float d)
{
    dim = c.dim;
    int paso = 1 + 3 * dim, n = c.claves.Num() / paso;
    t.SetNumZeroed(n);
    v.SetNumZeroed(n * dim);
    m.SetNumZeroed(n * dim);
    for (int k = 0; k < n; k++)
    {
        t[k] = c.claves[k * paso];
        for (int i = 0; i < dim; i++)
        {
            int j = k * paso + 1 + 3 * i;
            v[k * dim + i] = c.claves[j] + c.claves[j + 1] * h + c.claves[j + 2] * d;
        }
    }
    for (int k = 1; k < n - 1; k++)
    {
        float h0 = t[k] - t[k - 1], h1 = t[k + 1] - t[k];
        for (int i = 0; i < dim; i++)
        {
            float a = (v[k * dim + i] - v[(k - 1) * dim + i]) / h0, b = (v[(k + 1) * dim + i] - v[k * dim + i]) / h1;
            if (a * b <= 0) continue;
            float w0 = 2 * h1 + h0, w1 = h1 + 2 * h0;
            m[k * dim + i] = (w0 + w1) / (w0 / a + w1 / b);
        }
    }
}

float FMovimientos::Curva::En(float x, int i) const
{
    int n = t.Num();
    if (n == 0) return 0;
    if (x <= t[0]) return v[i];
    if (x >= t[n - 1]) return v[(n - 1) * dim + i];
    int k = n - 2;
    while (t[k] > x) k--;
    float h = t[k + 1] - t[k], u = (x - t[k]) / h, u2 = u * u, u3 = u2 * u;
    return v[k * dim + i] * (2 * u3 - 3 * u2 + 1) + m[k * dim + i] * h * (u3 - 2 * u2 + u)
         + v[(k + 1) * dim + i] * (-2 * u3 + 3 * u2) + m[(k + 1) * dim + i] * h * (u3 - u2);
}

FMovimientos::FMovimientos()
{
    FString texto;
    TSharedPtr<FJsonObject> raiz;
    if (FFileHelper::LoadFileToString(texto, *(FPaths::ProjectContentDir() / TEXT("Datos/Trepar.json"))) &&
        FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(texto), raiz))
        for (const TSharedPtr<FJsonValue>& valor : raiz->GetArrayField(TEXT("clips")))
        {
            TSharedPtr<FJsonObject> o = valor->AsObject();
            Clip c;
            c.nombre = o->GetStringField(TEXT("nombre"));
            c.h = float(o->GetNumberField(TEXT("h")));
            c.d = float(o->GetNumberField(TEXT("d")));
            c.fin = float(o->GetNumberField(TEXT("fin")));
            c.vueloI = Lista(o, TEXT("vueloI"));
            c.vueloD = Lista(o, TEXT("vueloD"));
            for (const TSharedPtr<FJsonValue>& cv : o->GetArrayField(TEXT("canales")))
            {
                TSharedPtr<FJsonObject> co = cv->AsObject();
                Canal canal;
                canal.dim = int(co->GetNumberField(TEXT("dim")));
                canal.claves = Lista(co, TEXT("claves"));
                c.canales.Add(co->GetStringField(TEXT("n")), MoveTemp(canal));
            }
            clips.Add(MoveTemp(c));
        }
    TArray<uint8> bytes;
    if (FFileHelper::LoadFileToArray(bytes, *(FPaths::ProjectContentDir() / TEXT("Datos/Hombre.bytes"))) && bytes.Num() >= 288)
    {
        const float* f = reinterpret_cast<const float*>(bytes.GetData());
        for (int i = 0; i < 24; i++) R[i] = V3(-f[i * 3], -f[i * 3 + 2], f[i * 3 + 1]);
    }
}

TSharedPtr<FMovimientos::Movimiento> FMovimientos::Crear(int tipo, float h, float d) const
{
    TSharedPtr<Movimiento> s = MakeShared<Movimiento>();
    s->m = this;
    s->Tipo = tipo;
    s->H = h;
    s->D = d;
    if (!clips.IsValidIndex(tipo)) return s;
    const Clip& clip = clips[tipo];
    s->Fin = clip.fin;
    for (int i = 0; i < 23; i++)
        if (const Canal* c = clip.canales.Find(Nombres[i])) s->c[i].Preparar(*c, h, d);
    return s;
}

void FMovimientos::Movimiento::Calcular(float t, float desvio, Pose& s) const
{
    float cadera = 0, pieI = 0, pieD = 0;
    if (desvio != 0 && m->clips.IsValidIndex(Tipo) && m->clips[Tipo].vueloI.Num() == 2)
    {
        const TArray<float>& I = m->clips[Tipo].vueloI;
        const TArray<float>& Dr = m->clips[Tipo].vueloD;
        pieI = desvio * U::Suave(I[0], I[1], t);
        pieD = desvio * U::Suave(Dr[0], Dr[1], t);
        cadera = desvio * U::Suave(FMath::Min(I[0], Dr[0]), FMath::Max(I[1], Dr[1]), t);
    }
    m->Calcular(c, H, t, cadera, pieI, pieD, s);
}

// Giro de los dos huesos respetando el plano en que dobla la articulación.
void FMovimientos::Bisagra(int i, const V3& base, const V3& medio, const V3& fin, const V3& polo, const V3& poloReposo, Q& q0, Q& q1) const
{
    V3 nReposo = U::Cross(R[i + 2] - R[i], poloReposo);
    V3 n = U::Cross(fin - base, polo);
    q0 = Marco(medio - base, n) * U::Inverse(Marco(R[i + 1] - R[i], nReposo));
    q1 = Marco(fin - medio, n) * U::Inverse(Marco(R[i + 2] - R[i + 1], nReposo));
}

void FMovimientos::Calcular(const Curva* c, float h, float t, float avanceCadera, float avanceI, float avanceD, Pose& s) const
{
    V3 pos[24];
    Q giro[24];
    // El orden de los canales es el de Nombres.
    V3 cad = c[0].V(t);
    float incl = c[1].En(t), pechoG = c[2].En(t), rumboG = c[3].En(t), ladeo = c[4].En(t), mirar = c[5].En(t), roll = c[6].En(t);
    float sueltaI = U::Clamp01(c[7].En(t)), sueltaD = U::Clamp01(c[8].En(t)), alza = c[13].En(t), hombroZ = c[18].En(t);

    Q rumbo = Giro(Z, rumboG);
    Q cadera = rumbo * Giro(Y, ladeo) * Giro(X, incl);
    Q pecho = rumbo * Giro(Y, ladeo * .5f) * Giro(X, pechoG);
    Q cabeza = rumbo * Giro(X, mirar * .6f + pechoG * .2f);
    pos[0] = P(cad.x, cad.y + avanceCadera, cad.z);
    giro[0] = cadera;
    for (int i = 9; i <= 11; i++)
    {
        int j = Padre[i];
        pos[i] = pos[j] + giro[j] * (R[i] - R[j]);
        giro[i] = U::Slerp(cadera, pecho, (i - 8) / 3.f);
    }
    for (int i : { 12, 20 })
    {
        pos[i] = pos[11] + pecho * (R[i] - R[11]);
        giro[i] = pecho;
        pos[i + 1] = pos[i] + pecho * (R[i + 1] - R[i]) + Z * hombroZ;
    }
    pos[16] = pos[11] + pecho * (R[16] - R[11]);
    giro[16] = U::Slerp(pecho, cabeza, .5f);
    pos[17] = pos[16] + giro[16] * (R[17] - R[16]);
    giro[17] = giro[18] = giro[19] = cabeza;
    pos[18] = pos[17] + cabeza * (R[18] - R[17]);
    pos[19] = pos[17] + cabeza * (R[19] - R[17]);

    // Si una mano apoyada queda fuera del alcance del brazo, el cuerpo va hacia ella.
    V3 mI = c[9].V(t), mD = c[10].V(t);
    V3 objetivoI = P(mI.x, mI.y, mI.z), objetivoD = P(mD.x, mD.y, mD.z);
    float brazoLargo = (R[14] - R[13]).magnitude() + (R[15] - R[14]).magnitude();
    for (int vez = 0; vez < 3; vez++)
        for (int lado = 0; lado < 2; lado++)
        {
            V3 v = (lado == 0 ? objetivoI : objetivoD) - pos[lado == 0 ? 13 : 21];
            float apoyada = 1 - (lado == 0 ? sueltaI : sueltaD);
            float sobra = v.magnitude() - brazoLargo * .985f;
            if (sobra > 0 && apoyada > 0)
            {
                V3 tiron = v.normalized() * (sobra * apoyada * apoyada);
                for (int i : Tronco) pos[i] += tiron;
            }
        }

    // Piernas
    for (int n = 0; n < 2; n++)
    {
        int k = n == 0 ? 1 : 5;
        float lado = n == 0 ? 1.f : -1.f;
        pos[k] = pos[0] + cadera * (R[k] - R[0]);
        giro[k] = cadera;
        V3 p = c[n == 0 ? 21 : 22].V(t);
        V3 tobillo = P(p.x, p.y + (n == 0 ? avanceI : avanceD), p.z);
        float punta = c[n == 0 ? 14 : 15].En(t), rod = c[n == 0 ? 16 : 17].En(t);
        Q abre = Giro(Z, 7 * lado);
        Q pie = abre * Giro(X, punta);
        // Apoyado, el talón sube girando sobre los dedos, que se quedan planos.
        float suelo = FMath::Min(FMath::Abs(tobillo.z - AlturaTobillo), FMath::Abs(tobillo.z - (h + AlturaTobillo)));
        float apoyado = U::Clamp01(1 - (suelo - .04f) / .12f);
        if (punta > 0)
        {
            V3 v = abre * (R[k + 3] - R[k + 2]);
            tobillo += (v - pie * (U::Inverse(abre) * v)) * apoyado;
        }
        Q dedos = pie * Giro(X, -FMath::Max(0.f, punta) * apoyado);
        V3 polo = rumbo * V3(lado * rod, -1, rod * .75f);
        V3 rodilla = Rodilla(pos[k], tobillo, polo, (R[k + 1] - R[k]).magnitude(), (R[k + 2] - R[k + 1]).magnitude());
        pos[k + 1] = rodilla;
        pos[k + 2] = tobillo;
        giro[k + 2] = pie;
        giro[k + 3] = dedos;
        pos[k + 3] = tobillo + pie * (R[k + 3] - R[k + 2]);
        Bisagra(k, pos[k], rodilla, tobillo, polo, V3(0, -1, 0), giro[k], giro[k + 1]);
    }

    // Brazos
    for (int n = 0; n < 2; n++)
    {
        int k = n == 0 ? 13 : 21;
        float lado = n == 0 ? 1.f : -1.f;
        V3 hombro = pos[k];
        float a = (R[k + 1] - R[k]).magnitude(), b = (R[k + 2] - R[k + 1]).magnitude();
        float suelta = n == 0 ? sueltaI : sueltaD;
        V3 colgando = hombro + rumbo * Giro(X, pechoG * .12f) * P(lado * .085f, .035f + c[n == 0 ? 11 : 12].En(t), -.495f + alza);
        V3 muneca = U::Lerp(n == 0 ? objetivoI : objetivoD, colgando, suelta);
        V3 polo = rumbo * U::Lerp(V3(lado * .95f, .65f, .05f), V3(lado * .25f, 1, 0), suelta);
        V3 codo = Rodilla(hombro, muneca, polo, a, b);
        Q g0, g1;
        Bisagra(k, hombro, codo, muneca, polo, V3(0, 1, 0), g0, g1);
        // Palma sobre el borde: dedos al frente, dorso arriba.
        Q reposo = Marco(R[k + 2] - R[k + 1], V3(lado, 0, 0));
        Q apoyo = Marco(P(-lado * .18f, 1, -.04f), Z) * U::Inverse(reposo);
        Q mano = U::Slerp(apoyo, g1, suelta);
        // La torsión de la muñeca se reparte con el antebrazo.
        V3 eje = (muneca - codo).normalized();
        Q d = mano * U::Inverse(g1);
        V3 proy = eje * U::Dot(V3(d.x, d.y, d.z), eje);
        Q torsion(proy.x, proy.y, proy.z, d.w);
        float largoQ = FMath::Sqrt(proy.sqrMagnitude() + d.w * d.w);
        if (largoQ > 1e-6f)
        {
            float f = (d.w < 0 ? -1 : 1) / largoQ;
            torsion = Q(torsion.x * f, torsion.y * f, torsion.z * f, torsion.w * f);
            g1 = U::Slerp(Q(), torsion, .6f) * g1;
        }
        giro[k] = g0;
        giro[k + 1] = g1;
        giro[k + 2] = mano;
        pos[k + 1] = codo;
        pos[k + 2] = muneca;
    }

    // La cámara se retrasa sobre la cabeza real para que las manos y las rodillas entren en plano.
    V3 ojo = pos[17] + cabeza * P(0, .125f, .07f) + rumbo * P(0, -c[19].En(t), c[20].En(t));

    for (int i = 0; i < 24; i++)
    {
        s.pos[i] = V3(-pos[i].x, pos[i].z, -pos[i].y);
        Q q = giro[i];
        s.rot[i] = Q(q.x, -q.z, q.y, q.w);
    }
    s.ojo = V3(-ojo.x, ojo.z, -ojo.y);
    s.mirar = mirar;
    s.roll = -roll;
    s.sueltaI = sueltaI;
    s.sueltaD = sueltaD;
}
