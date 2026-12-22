using System.IO;
using UnityEngine;

// Coreografía de saltar y trepar aprobada en Blender (Blender/Trepar/trepar.py), exportada a
// Resources/Explorador/Trepar.json. El cálculo es el mismo que allí y se hace en sus ejes
// (x izquierda, y atrás, z arriba); la pose sale en los de Unity (x derecha, y arriba, z delante),
// relativa al punto y al rumbo en los que empieza el movimiento.
public sealed class Movimientos
{
    public const int Escalon = 0, Mesa = 1, Alto = 2, Salto = 3;
    const float AlturaTobillo = .151f;

    [System.Serializable] class Datos { public Clip[] clips; }
    [System.Serializable] public class Clip { public string nombre; public float h, d, fin; public float[] vueloI, vueloD; public Canal[] canales; }
    [System.Serializable] public class Canal { public string n; public int dim; public float[] claves; }

    public sealed class Pose
    {
        public readonly Vector3[] pos = new Vector3[24];
        public readonly Quaternion[] rot = new Quaternion[24];
        public Vector3 ojo;
        public float mirar, roll, sueltaI, sueltaD;
    }

    // Hermite monótona: pasa por las claves sin rebasarlas.
    sealed class Curva
    {
        readonly float[] t, v, m;
        readonly int dim;
        public Curva(Canal c, float h, float d)
        {
            dim = c.dim;
            int paso = 1 + 3 * dim, n = c.claves.Length / paso;
            t = new float[n]; v = new float[n * dim]; m = new float[n * dim];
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
        public float En(float x, int i = 0)
        {
            int n = t.Length;
            if (x <= t[0]) return v[i];
            if (x >= t[n - 1]) return v[(n - 1) * dim + i];
            int k = n - 2;
            while (t[k] > x) k--;
            float h = t[k + 1] - t[k], u = (x - t[k]) / h, u2 = u * u, u3 = u2 * u;
            return v[k * dim + i] * (2 * u3 - 3 * u2 + 1) + m[k * dim + i] * h * (u3 - 2 * u2 + u)
                 + v[(k + 1) * dim + i] * (-2 * u3 + 3 * u2) + m[(k + 1) * dim + i] * h * (u3 - u2);
        }
        public Vector3 V(float x) => new Vector3(En(x, 0), En(x, 1), En(x, 2));
    }

    static readonly string[] Nombres = { "cad", "incl", "pecho", "giro", "ladeo", "mirar", "roll", "sueltaI", "sueltaD", "manoI", "manoD",
        "brazoI", "brazoD", "alza", "puntaI", "puntaD", "rodI", "rodD", "hombro", "atras", "sube", "pieI", "pieD" };
    static readonly int[] Padre = { -1, 0, 1, 2, 3, 0, 5, 6, 7, 0, 9, 10, 11, 12, 13, 14, 11, 16, 17, 17, 11, 20, 21, 22 };
    static readonly int[] Tronco = { 0, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 21, 22 };

    readonly Clip[] clips;
    readonly Vector3[] R = new Vector3[24]; // reposo del esqueleto, en ejes de Blender

    public Movimientos()
    {
        clips = JsonUtility.FromJson<Datos>(Resources.Load<TextAsset>("Explorador/Trepar").text).clips;
        using (var r = new BinaryReader(new MemoryStream(Resources.Load<TextAsset>("Explorador/Hombre").bytes)))
            for (int i = 0; i < 24; i++)
            {
                float x = r.ReadSingle(), y = r.ReadSingle(), z = r.ReadSingle();
                R[i] = new Vector3(-x, -z, y);
            }
    }

    // Un movimiento concreto: el clip ajustado a la altura del objeto y a la distancia a su cara.
    public sealed class Movimiento
    {
        readonly Movimientos m;
        readonly Curva[] c = new Curva[Nombres.Length];
        public readonly int Tipo;
        public readonly float H, D, Fin;
        readonly float[] vueloI, vueloD;
        internal Movimiento(Movimientos duenio, int tipo, float h, float d)
        {
            m = duenio; Tipo = tipo; H = h; D = d;
            var clip = m.clips[tipo];
            Fin = clip.fin; vueloI = clip.vueloI; vueloD = clip.vueloD;
            foreach (var canal in clip.canales) c[System.Array.IndexOf(Nombres, canal.n)] = new Curva(canal, h, d);
        }

        static float Suave(float a, float b, float x) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(a, b, x));

        // desvio: cuánto más (o menos) adelante que en Blender se aterriza arriba. Cada pie lo recorre
        // mientras está en el aire, para que no patine, y la cadera entre el primero y el último.
        public void Calcular(float t, float desvio, Pose s)
        {
            float cadera = 0, pieI = 0, pieD = 0;
            if (desvio != 0 && vueloI != null && vueloI.Length == 2)
            {
                pieI = desvio * Suave(vueloI[0], vueloI[1], t);
                pieD = desvio * Suave(vueloD[0], vueloD[1], t);
                cadera = desvio * Suave(Mathf.Min(vueloI[0], vueloD[0]), Mathf.Max(vueloI[1], vueloD[1]), t);
            }
            m.Calcular(c, H, t, cadera, pieI, pieD, s);
        }
    }

    public Movimiento Crear(int tipo, float h, float d) => new Movimiento(this, tipo, h, d);
    public float AlturaBase(int tipo) => clips[tipo].h;
    public float DistanciaBase(int tipo) => clips[tipo].d;

    static Vector3 P(float x, float f, float z) => new Vector3(x, -f, z);
    static Quaternion Giro(Vector3 eje, float grados) => Quaternion.AngleAxis(grados, eje);
    static readonly Vector3 X = new Vector3(1, 0, 0), Y = new Vector3(0, 1, 0), Z = new Vector3(0, 0, 1);

    static Quaternion Marco(Vector3 dedos, Vector3 dorso)
    {
        var a = dedos.normalized;
        var b = (dorso - a * Vector3.Dot(dorso, a)).normalized;
        return Quaternion.LookRotation(Vector3.Cross(a, b), b);
    }

    // Punto medio de una extremidad de dos huesos; acerca el extremo si no se alcanza.
    static Vector3 Rodilla(Vector3 cadera, ref Vector3 fin, Vector3 polo, float a, float b)
    {
        var eje = fin - cadera;
        float largo = Mathf.Max(.001f, eje.magnitude);
        var d = eje / largo;
        float tope = (a + b) * .995f;
        if (largo > tope) { largo = tope; fin = cadera + d * largo; }
        float x = (a * a - b * b + largo * largo) / (2 * largo);
        float y = Mathf.Sqrt(Mathf.Max(0, a * a - x * x));
        var lado = polo - d * Vector3.Dot(polo, d);
        return cadera + d * x + lado.normalized * y;
    }

    // Giro de los dos huesos respetando el plano en que dobla la articulación.
    void Bisagra(int i, Vector3 baseP, Vector3 medio, Vector3 fin, Vector3 polo, Vector3 poloReposo, out Quaternion q0, out Quaternion q1)
    {
        var nReposo = Vector3.Cross(R[i + 2] - R[i], poloReposo);
        var n = Vector3.Cross(fin - baseP, polo);
        q0 = Marco(medio - baseP, n) * Quaternion.Inverse(Marco(R[i + 1] - R[i], nReposo));
        q1 = Marco(fin - medio, n) * Quaternion.Inverse(Marco(R[i + 2] - R[i + 1], nReposo));
    }

    readonly Vector3[] pos = new Vector3[24];
    readonly Quaternion[] giro = new Quaternion[24];

    void Calcular(Curva[] c, float h, float t, float avanceCadera, float avanceI, float avanceD, Pose s)
    {
        // El orden de los canales es el de Nombres.
        var cad = c[0].V(t);
        float incl = c[1].En(t), pechoG = c[2].En(t), rumboG = c[3].En(t), ladeo = c[4].En(t), mirar = c[5].En(t), roll = c[6].En(t);
        float sueltaI = Mathf.Clamp01(c[7].En(t)), sueltaD = Mathf.Clamp01(c[8].En(t)), alza = c[13].En(t), hombroZ = c[18].En(t);

        var rumbo = Giro(Z, rumboG);
        var cadera = rumbo * Giro(Y, ladeo) * Giro(X, incl);
        var pecho = rumbo * Giro(Y, ladeo * .5f) * Giro(X, pechoG);
        var cabeza = rumbo * Giro(X, mirar * .6f + pechoG * .2f);
        for (int i = 0; i < 24; i++) { pos[i] = Vector3.zero; giro[i] = Quaternion.identity; }
        pos[0] = P(cad.x, cad.y + avanceCadera, cad.z); giro[0] = cadera;
        for (int i = 9; i <= 11; i++)
        {
            int j = Padre[i];
            pos[i] = pos[j] + giro[j] * (R[i] - R[j]);
            giro[i] = Quaternion.Slerp(cadera, pecho, (i - 8) / 3f);
        }
        foreach (int i in new[] { 12, 20 })
        {
            pos[i] = pos[11] + pecho * (R[i] - R[11]);
            giro[i] = pecho;
            pos[i + 1] = pos[i] + pecho * (R[i + 1] - R[i]) + Z * hombroZ;
        }
        pos[16] = pos[11] + pecho * (R[16] - R[11]);
        giro[16] = Quaternion.Slerp(pecho, cabeza, .5f);
        pos[17] = pos[16] + giro[16] * (R[17] - R[16]);
        giro[17] = giro[18] = giro[19] = cabeza;
        pos[18] = pos[17] + cabeza * (R[18] - R[17]);
        pos[19] = pos[17] + cabeza * (R[19] - R[17]);

        // Si una mano apoyada queda fuera del alcance del brazo, el cuerpo va hacia ella.
        var mI = c[9].V(t); var mD = c[10].V(t);
        var objetivoI = P(mI.x, mI.y, mI.z); var objetivoD = P(mD.x, mD.y, mD.z);
        float brazoLargo = (R[14] - R[13]).magnitude + (R[15] - R[14]).magnitude;
        for (int vez = 0; vez < 3; vez++)
            for (int lado = 0; lado < 2; lado++)
            {
                var v = (lado == 0 ? objetivoI : objetivoD) - pos[lado == 0 ? 13 : 21];
                float apoyada = 1 - (lado == 0 ? sueltaI : sueltaD);
                float sobra = v.magnitude - brazoLargo * .985f;
                if (sobra > 0 && apoyada > 0)
                {
                    var tiron = v.normalized * (sobra * apoyada * apoyada);
                    foreach (int i in Tronco) pos[i] += tiron;
                }
            }

        // Piernas
        for (int n = 0; n < 2; n++)
        {
            int k = n == 0 ? 1 : 5;
            float lado = n == 0 ? 1 : -1;
            pos[k] = pos[0] + cadera * (R[k] - R[0]);
            giro[k] = cadera;
            var p = c[n == 0 ? 21 : 22].V(t);
            var tobillo = P(p.x, p.y + (n == 0 ? avanceI : avanceD), p.z);
            float punta = c[n == 0 ? 14 : 15].En(t), rod = c[n == 0 ? 16 : 17].En(t);
            var abre = Giro(Z, 7 * lado);
            var pie = abre * Giro(X, punta);
            // Apoyado, el talón sube girando sobre los dedos, que se quedan planos.
            float suelo = Mathf.Min(Mathf.Abs(tobillo.z - AlturaTobillo), Mathf.Abs(tobillo.z - (h + AlturaTobillo)));
            float apoyado = Mathf.Clamp01(1 - (suelo - .04f) / .12f);
            if (punta > 0)
            {
                var v = abre * (R[k + 3] - R[k + 2]);
                tobillo += (v - pie * (Quaternion.Inverse(abre) * v)) * apoyado;
            }
            var dedos = pie * Giro(X, -Mathf.Max(0, punta) * apoyado);
            var polo = rumbo * new Vector3(lado * rod, -1, rod * .75f);
            var rodilla = Rodilla(pos[k], ref tobillo, polo, (R[k + 1] - R[k]).magnitude, (R[k + 2] - R[k + 1]).magnitude);
            pos[k + 1] = rodilla; pos[k + 2] = tobillo;
            giro[k + 2] = pie; giro[k + 3] = dedos;
            pos[k + 3] = tobillo + pie * (R[k + 3] - R[k + 2]);
            Bisagra(k, pos[k], rodilla, tobillo, polo, new Vector3(0, -1, 0), out giro[k], out giro[k + 1]);
        }

        // Brazos
        for (int n = 0; n < 2; n++)
        {
            int k = n == 0 ? 13 : 21;
            float lado = n == 0 ? 1 : -1;
            var hombro = pos[k];
            float a = (R[k + 1] - R[k]).magnitude, b = (R[k + 2] - R[k + 1]).magnitude;
            float suelta = n == 0 ? sueltaI : sueltaD;
            var colgando = hombro + rumbo * Giro(X, pechoG * .12f) * P(lado * .085f, .035f + c[n == 0 ? 11 : 12].En(t), -.495f + alza);
            var muneca = Vector3.Lerp(n == 0 ? objetivoI : objetivoD, colgando, suelta);
            var polo = rumbo * Vector3.Lerp(new Vector3(lado * .95f, .65f, .05f), new Vector3(lado * .25f, 1, 0), suelta);
            var codo = Rodilla(hombro, ref muneca, polo, a, b);
            Bisagra(k, hombro, codo, muneca, polo, new Vector3(0, 1, 0), out var g0, out var g1);
            // Palma sobre el borde: dedos al frente, dorso arriba.
            var reposo = Marco(R[k + 2] - R[k + 1], new Vector3(lado, 0, 0));
            var apoyo = Marco(P(-lado * .18f, 1, -.04f), Z) * Quaternion.Inverse(reposo);
            var mano = Quaternion.Slerp(apoyo, g1, suelta);
            // La torsión de la muñeca se reparte con el antebrazo.
            var eje = (muneca - codo).normalized;
            var d = mano * Quaternion.Inverse(g1);
            var proy = eje * Vector3.Dot(new Vector3(d.x, d.y, d.z), eje);
            var torsion = new Quaternion(proy.x, proy.y, proy.z, d.w);
            float largoQ = Mathf.Sqrt(proy.sqrMagnitude + d.w * d.w);
            if (largoQ > 1e-6f)
            {
                float f = (d.w < 0 ? -1 : 1) / largoQ;
                torsion = new Quaternion(torsion.x * f, torsion.y * f, torsion.z * f, torsion.w * f);
                g1 = Quaternion.Slerp(Quaternion.identity, torsion, .6f) * g1;
            }
            giro[k] = g0; giro[k + 1] = g1; giro[k + 2] = mano;
            pos[k + 1] = codo; pos[k + 2] = muneca;
        }

        // La cámara se retrasa sobre la cabeza real para que las manos y las rodillas entren en plano.
        var ojo = pos[17] + cabeza * P(0, .125f, .07f) + rumbo * P(0, -c[19].En(t), c[20].En(t));

        for (int i = 0; i < 24; i++)
        {
            s.pos[i] = new Vector3(-pos[i].x, pos[i].z, -pos[i].y);
            var q = giro[i];
            s.rot[i] = new Quaternion(q.x, -q.z, q.y, q.w);
        }
        s.ojo = new Vector3(-ojo.x, ojo.z, -ojo.y);
        s.mirar = mirar; s.roll = -roll; s.sueltaI = sueltaI; s.sueltaD = sueltaD;
    }
}
