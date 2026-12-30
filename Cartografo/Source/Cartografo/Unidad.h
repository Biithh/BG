// El juego se escribió para Unity (x derecha, y arriba, z delante, en metros). El código portado hace
// las cuentas en esos ejes y solo convierte al hablar con Unreal: Unreal (X, Y, Z) = Unity (z, x, y) * 100.
#pragma once
#include "CoreMinimal.h"
#include "Math/UnrealMathUtility.h"

// Unreal toma la cara delantera de un triángulo al revés que Unity: las mallas propias se crean invertidas.
inline TArray<int32> CarasDeUnreal(TArray<int32> indices)
{
    for (int32 i = 0; i + 2 < indices.Num(); i += 3) Swap(indices[i + 1], indices[i + 2]);
    return indices;
}

namespace U
{
    constexpr float Rad2Deg = 180.f / PI, Deg2Rad = PI / 180.f;

    struct V3
    {
        float x = 0, y = 0, z = 0;
        V3() = default;
        V3(float X, float Y, float Z) : x(X), y(Y), z(Z) {}
        V3 operator+(const V3& b) const { return {x + b.x, y + b.y, z + b.z}; }
        V3 operator-(const V3& b) const { return {x - b.x, y - b.y, z - b.z}; }
        V3 operator-() const { return {-x, -y, -z}; }
        V3 operator*(float k) const { return {x * k, y * k, z * k}; }
        V3 operator/(float k) const { return {x / k, y / k, z / k}; }
        V3& operator+=(const V3& b) { x += b.x; y += b.y; z += b.z; return *this; }
        V3& operator-=(const V3& b) { x -= b.x; y -= b.y; z -= b.z; return *this; }
        V3& operator*=(float k) { x *= k; y *= k; z *= k; return *this; }
        float sqrMagnitude() const { return x * x + y * y + z * z; }
        float magnitude() const { return FMath::Sqrt(sqrMagnitude()); }
        V3 normalized() const { float m = magnitude(); return m > 1e-5f ? *this / m : V3(); }
        static V3 up() { return {0, 1, 0}; }
        static V3 down() { return {0, -1, 0}; }
        static V3 forward() { return {0, 0, 1}; }
        static V3 back() { return {0, 0, -1}; }
        static V3 right() { return {1, 0, 0}; }
        static V3 one() { return {1, 1, 1}; }
    };
    inline V3 operator*(float k, const V3& v) { return v * k; }
    inline float Dot(const V3& a, const V3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
    inline V3 Cross(const V3& a, const V3& b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
    inline V3 Scale(const V3& a, const V3& b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
    inline V3 ProjectOnPlane(const V3& v, const V3& n)
    {
        float m = Dot(n, n);
        return m < 1e-12f ? v : v - n * (Dot(v, n) / m);
    }

    // ---------------------------------------------------------------- escalares (como Mathf)
    inline float Clamp(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
    inline float Clamp01(float v) { return Clamp(v, 0, 1); }
    inline float Lerp(float a, float b, float t) { return a + (b - a) * Clamp01(t); }
    inline float InverseLerp(float a, float b, float v) { return a != b ? Clamp01((v - a) / (b - a)) : 0; }
    inline float SmoothStep(float a, float b, float t) { t = Clamp01(t); t = t * t * (3 - 2 * t); return b * t + a * (1 - t); }
    inline float Suave(float a, float b, float x) { return SmoothStep(0, 1, InverseLerp(a, b, x)); }
    inline float MoveTowards(float v, float meta, float paso) { return FMath::Abs(meta - v) <= paso ? meta : v + FMath::Sign(meta - v) * paso; }
    inline float Repeat(float t, float largo) { return Clamp(t - FMath::FloorToFloat(t / largo) * largo, 0.f, largo); }
    inline float DeltaAngle(float a, float b) { float d = Repeat(b - a, 360.f); return d > 180 ? d - 360 : d; }
    inline float Perlin(float x, float y) { return Clamp01(.5f + .5f * FMath::PerlinNoise2D(FVector2D(x, y))); }
    inline float SmoothDamp(float actual, float meta, float& vel, float tiempo, float maximo, float dt)
    {
        tiempo = FMath::Max(.0001f, tiempo);
        float omega = 2 / tiempo, x = omega * dt, e = 1 / (1 + x + .48f * x * x + .235f * x * x * x);
        float cambio = actual - meta, original = meta;
        float tope = maximo * tiempo;
        cambio = Clamp(cambio, -tope, tope);
        meta = actual - cambio;
        float temp = (vel + omega * cambio) * dt;
        vel = (vel - omega * temp) * e;
        float salida = meta + (cambio + temp) * e;
        if ((original - actual > 0) == (salida > original)) { salida = original; vel = (salida - original) / dt; }
        return salida;
    }

    inline V3 Lerp(const V3& a, const V3& b, float t) { return a + (b - a) * Clamp01(t); }
    inline V3 MoveTowards(const V3& v, const V3& meta, float paso)
    {
        V3 d = meta - v; float m = d.magnitude();
        return m <= paso || m == 0 ? meta : v + d / m * paso;
    }
    inline V3 ClampMagnitude(const V3& v, float maximo) { float m = v.magnitude(); return m > maximo ? v / m * maximo : v; }

    // ---------------------------------------------------------------- giros (como Quaternion)
    struct Q
    {
        float x = 0, y = 0, z = 0, w = 1;
        Q() = default;
        Q(float X, float Y, float Z, float W) : x(X), y(Y), z(Z), w(W) {}
        Q operator*(const Q& b) const
        {
            return { w * b.x + x * b.w + y * b.z - z * b.y, w * b.y + y * b.w + z * b.x - x * b.z,
                     w * b.z + z * b.w + x * b.y - y * b.x, w * b.w - x * b.x - y * b.y - z * b.z };
        }
        V3 operator*(const V3& v) const
        {
            V3 q(x, y, z); V3 t = Cross(q, v) * 2;
            return v + t * w + Cross(q, t);
        }
        static Q AngleAxis(float grados, const V3& eje)
        {
            V3 n = eje.normalized(); float a = grados * Deg2Rad * .5f, s = FMath::Sin(a);
            return { n.x * s, n.y * s, n.z * s, FMath::Cos(a) };
        }
        // Orden de Unity: primero Z, luego X y por último Y.
        static Q Euler(float ex, float ey, float ez) { return AngleAxis(ey, {0, 1, 0}) * AngleAxis(ex, {1, 0, 0}) * AngleAxis(ez, {0, 0, 1}); }
        static Q Euler(const V3& e) { return Euler(e.x, e.y, e.z); }
    };
    inline Q Inverse(const Q& q) { return {-q.x, -q.y, -q.z, q.w}; }
    inline float Dot(const Q& a, const Q& b) { return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w; }
    inline Q Normalizar(const Q& q)
    {
        float m = FMath::Sqrt(Dot(q, q));
        return m > 1e-8f ? Q(q.x / m, q.y / m, q.z / m, q.w / m) : Q();
    }
    inline Q Slerp(const Q& a, Q b, float t)
    {
        t = Clamp01(t);
        float d = Dot(a, b);
        if (d < 0) { b = {-b.x, -b.y, -b.z, -b.w}; d = -d; }
        if (d > .9995f) return Normalizar({a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t, a.w + (b.w - a.w) * t});
        float th = FMath::Acos(d), s = FMath::Sin(th), ka = FMath::Sin((1 - t) * th) / s, kb = FMath::Sin(t * th) / s;
        return {a.x * ka + b.x * kb, a.y * ka + b.y * kb, a.z * ka + b.z * kb, a.w * ka + b.w * kb};
    }
    inline Q FromToRotation(const V3& de, const V3& a)
    {
        V3 u = de.normalized(), v = a.normalized();
        float d = Dot(u, v);
        if (d > .999999f) return Q();
        if (d < -.999999f)
        {
            V3 eje = Cross(V3::right(), u);
            if (eje.sqrMagnitude() < 1e-6f) eje = Cross(V3::up(), u);
            return Q::AngleAxis(180, eje);
        }
        V3 c = Cross(u, v);
        return Normalizar({c.x, c.y, c.z, 1 + d});
    }
    inline Q LookRotation(const V3& delante, const V3& arriba = V3(0, 1, 0))
    {
        V3 f = delante.normalized();
        if (f.sqrMagnitude() < 1e-8f) return Q();
        V3 r = Cross(arriba, f).normalized();
        if (r.sqrMagnitude() < 1e-8f) return FromToRotation(V3::forward(), f);
        V3 u = Cross(f, r);
        float m00 = r.x, m01 = u.x, m02 = f.x, m10 = r.y, m11 = u.y, m12 = f.y, m20 = r.z, m21 = u.z, m22 = f.z;
        float tr = m00 + m11 + m22;
        if (tr > 0) { float s = FMath::Sqrt(tr + 1) * 2; return {(m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, s / 4}; }
        if (m00 > m11 && m00 > m22) { float s = FMath::Sqrt(1 + m00 - m11 - m22) * 2; return {s / 4, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s}; }
        if (m11 > m22) { float s = FMath::Sqrt(1 + m11 - m00 - m22) * 2; return {(m01 + m10) / s, s / 4, (m12 + m21) / s, (m02 - m20) / s}; }
        float s = FMath::Sqrt(1 + m22 - m00 - m11) * 2;
        return {(m02 + m20) / s, (m12 + m21) / s, s / 4, (m10 - m01) / s};
    }
    inline float Yaw(const Q& q) { V3 f = q * V3::forward(); return Repeat(FMath::Atan2(f.x, f.z) * Rad2Deg, 360.f); }
    inline V3 Slerp(const V3& a, const V3& b, float t)
    {
        float ma = a.magnitude(), mb = b.magnitude();
        if (ma < 1e-6f || mb < 1e-6f) return Lerp(a, b, t);
        Q giro = FromToRotation(a, b);
        return (Slerp(Q(), giro, t) * (a / ma)) * Lerp(ma, mb, t);
    }

    // Posición y giro (la escala del juego siempre es 1, salvo la linterna y la mano izquierda).
    struct T
    {
        V3 p; Q q; V3 s = V3(1, 1, 1);
        T() = default;
        T(const V3& P, const Q& R, const V3& S = V3(1, 1, 1)) : p(P), q(R), s(S) {}
        V3 Punto(const V3& local) const { return p + q * Scale(s, local); }
        V3 Inverso(const V3& mundo) const { V3 v = U::Inverse(q) * (mundo - p); return {v.x / s.x, v.y / s.y, v.z / s.z}; }
        V3 Dir(const V3& local) const { return q * local; }
        V3 DirInversa(const V3& mundo) const { return U::Inverse(q) * mundo; }
        T Hijo(const T& local) const { return T(Punto(local.p), q * local.q, Scale(s, local.s)); }
    };

    // ---------------------------------------------------------------- hacia y desde Unreal
    inline FVector A(const V3& v) { return FVector(v.z, v.x, v.y) * 100.0; }
    inline FVector Dir(const V3& v) { return FVector(v.z, v.x, v.y); }
    inline V3 De(const FVector& v) { return V3(float(v.Y / 100.0), float(v.Z / 100.0), float(v.X / 100.0)); }
    inline V3 DeDir(const FVector& v) { return V3(float(v.Y), float(v.Z), float(v.X)); }
    inline FQuat A(const Q& q) { return FQuat(q.z, q.x, q.y, q.w); }
    inline Q De(const FQuat& q) { return Q(float(q.Y), float(q.Z), float(q.X), float(q.W)); }
    inline FTransform A(const T& t) { return FTransform(A(t.q), A(t.p), FVector(t.s.z, t.s.x, t.s.y)); }
}
