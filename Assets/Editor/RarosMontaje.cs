using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;
using Azar = System.Random;
using V3 = UnityEngine.Vector3;

// Reparte por el mapa las cosas atravesadas y los ventanales de Blender/Verticalidad/raros.py, y pone en El Atrio
// un ventanal y la puerta de lamas. Cada copia se ilumina con la luz de las paredes y el suelo que la rodean.
// Lo llama VerticalidadMontaje; se puede repetir.
public static class RarosMontaje
{
    const string DIR = "Assets/Raros/", GEN = "Assets/Raros/Generado/";
    const float AltoSala = 2.7f;

    [Serializable] class Trozo { public string nombre, textura, pieza; public float[] color; public float escala; public int nv, ni, desde; }
    [Serializable] class Comp { public string nombre; public Trozo[] mallas; }
    [Serializable] class Datos { public Comp[] piezas; }
    class Molde { public Trozo d; public V3[] v, n; public Vector2[] uv; public float[] ao; public int[] t; }
    struct Luz { public V3 p, n, lm, co; }

    // cuántas copias de cada cosa van por el Nivel 0, en el orden en que eligen sitio
    static readonly (string comp, string nombre, int cuantas)[] Reparto =
    {
        ("raro_ventanal", "Ventanal", 16),
        ("raro_sofa", "Sofá hundido", 3),
        ("raro_silla_pared", "Silla en la pared", 3),
        ("raro_cama", "Cama en la pared", 2),
        ("raro_estante", "Estantería en la pared", 2),
        ("raro_escritorio", "Escritorio tragado", 2),
        ("raro_sillas", "Sillas fundidas", 2),
        ("raro_tele", "Teles en el suelo", 2),
        ("raro_techo", "Sillas en el techo", 3),
    };

    static Dictionary<string, List<Molde>> moldes;
    static Object cubo;
    static readonly Dictionary<string, Material> materiales = new Dictionary<string, Material>();

    static void Leer()
    {
        var datos = JsonUtility.FromJson<Datos>(File.ReadAllText(DIR + "raros.json"));
        var bytes = File.ReadAllBytes(DIR + "raros.bytes");
        moldes = new Dictionary<string, List<Molde>>();
        foreach (var c in datos.piezas)
        {
            var lista = moldes[c.nombre] = new List<Molde>();
            foreach (var d in c.mallas)
            {
                int o = d.desde;
                float[] F(int n) { var a = new float[n]; Buffer.BlockCopy(bytes, o, a, 0, n * 4); o += n * 4; return a; }
                V3[] T(int n) { var a = F(n * 3); return Enumerable.Range(0, n).Select(k => new V3(a[k * 3], a[k * 3 + 1], a[k * 3 + 2])).ToArray(); }
                var m = new Molde { d = d, v = T(d.nv), n = T(d.nv) };
                var uv = F(d.nv * 2);
                m.uv = Enumerable.Range(0, d.nv).Select(k => new Vector2(uv[k * 2], uv[k * 2 + 1])).ToArray();
                m.ao = F(d.nv);
                m.t = new int[d.ni]; Buffer.BlockCopy(bytes, o, m.t, 0, d.ni * 4);
                lista.Add(m);
            }
        }
    }

    static void Guardar(Object o) => AssetDatabase.AddObjectToAsset(o, cubo);

    static Texture2D Foto(string ruta) => AssetDatabase.LoadAssetAtPath<Texture2D>(ruta) ?? throw new Exception("Falta " + ruta);

    static Material Material(Trozo d, Shader sombreador, bool mapa)
    {
        string clave = d.nombre + (mapa ? "" : " atrio");
        if (materiales.TryGetValue(clave, out var m)) return m;
        m = new Material(sombreador) { name = clave };
        if (!string.IsNullOrEmpty(d.textura)) m.SetTexture("_BaseMap", Foto(d.textura));
        m.SetVector("_Tinte", new Vector4(d.color[0], d.color[1], d.color[2], 1));
        if (mapa)
        {
            m.SetFloat("_Tile", d.escala); m.SetFloat("_Vertice", 1); m.SetFloat("_Clase", 2);
            m.SetFloat("_Rugoso", .65f); m.SetFloat("_Cull", 0);
        }
        else { m.SetFloat("_Escala", d.escala); m.SetFloat("_Exposicion", 1.25f); }
        Guardar(m);
        return materiales[clave] = m;
    }

    // ---------------------------------------------------------------- la luz

    static readonly Dictionary<Texture, (Color[] c, int w, int h)> leidas = new Dictionary<Texture, (Color[], int, int)>();

    static V3 Muestrear(Texture t, Vector2 uv)
    {
        if (!leidas.TryGetValue(t, out var x))
        {
            int w = Mathf.Min(1024, t.width), h = Mathf.Min(1024, t.height);
            var rt = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGBFloat, RenderTextureReadWrite.Linear);
            Graphics.Blit(t, rt);
            var antes = RenderTexture.active; RenderTexture.active = rt;
            var copia = new Texture2D(w, h, TextureFormat.RGBAFloat, false, true);
            copia.ReadPixels(new Rect(0, 0, w, h), 0, 0); copia.Apply();
            RenderTexture.active = antes; RenderTexture.ReleaseTemporary(rt);
            leidas[t] = x = (copia.GetPixels(), w, h);
            Object.DestroyImmediate(copia);
        }
        var p = x.c[Mathf.Clamp((int)(uv.y * x.h), 0, x.h - 1) * x.w + Mathf.Clamp((int)(uv.x * x.w), 0, x.w - 1)];
        // como en el sombreador: los .exr vienen en gamma
        return new V3(Mathf.GammaToLinearSpace(p.r), Mathf.GammaToLinearSpace(p.g), Mathf.GammaToLinearSpace(p.b));
    }

    static readonly RaycastHit[] golpes = new RaycastHit[64];

    // La superficie del mapa (la que lleva mapa de luz) que se ve desde o mirando hacia d.
    static bool Superficie(V3 o, V3 d, float lejos, out RaycastHit hit, out Material mat)
    {
        hit = default; mat = null;
        int n = Physics.RaycastNonAlloc(o, d, golpes, lejos, ~0, QueryTriggerInteraction.Ignore);
        float mejor = float.MaxValue;
        for (int k = 0; k < n; k++)
        {
            var h = golpes[k];
            if (h.distance >= mejor || !(h.collider is MeshCollider) || !h.collider.TryGetComponent<MeshRenderer>(out var r)) continue;
            var m = r.sharedMaterial;
            if (!m || !m.HasProperty("_Luz") || !m.GetTexture("_Luz")) continue;
            mejor = h.distance; hit = h; mat = m;
        }
        return mat;
    }

    static List<Luz> LuzAlrededor(V3 centro, V3 lado)
    {
        var lista = new List<Luz>();
        const int N = 420;
        foreach (var o in new[] { centro, centro + lado * .9f, centro - lado * .9f })
            for (int k = 0; k < N; k++)
            {
                float y = 1 - 2 * (k + .5f) / N, r = Mathf.Sqrt(1 - y * y), a = k * 2.39996f;
                var d = new V3(r * Mathf.Cos(a), y, r * Mathf.Sin(a));
                if (!Superficie(o, d, 7, out var h, out var m)) continue;
                lista.Add(new Luz
                {
                    p = h.point, n = Vector3.Dot(h.normal, d) > 0 ? -h.normal : h.normal,
                    lm = Muestrear(m.GetTexture("_Luz"), h.textureCoord2), co = Muestrear(m.GetTexture("_LuzColor"), h.textureCoord2)
                });
            }
        return lista;
    }

    // Cada vértice toma la luz de las superficies cercanas que miran como él, apagada donde se tapa.
    static (List<V3>, List<V3>) Iluminar(V3[] p, V3[] n, float[] ao, List<Luz> luces)
    {
        var lm = new V3[p.Length]; var co = new V3[p.Length];
        var hechas = new Dictionary<(Vector3Int, Vector3Int), int>();
        var clave = new int[p.Length];
        var puntos = new List<int>();
        for (int i = 0; i < p.Length; i++)
        {
            var c = (Vector3Int.RoundToInt(p[i] * 8), Vector3Int.RoundToInt(n[i] * 2));
            if (!hechas.TryGetValue(c, out clave[i])) { hechas[c] = clave[i] = puntos.Count; puntos.Add(i); }
        }
        var a = new V3[puntos.Count]; var b = new V3[puntos.Count];
        System.Threading.Tasks.Parallel.For(0, puntos.Count, k =>
        {
            int i = puntos[k];
            V3 l = V3.zero, c = V3.zero; float total = 0;
            for (int pasada = 0; pasada < 2 && total <= 0; pasada++)
                foreach (var q in luces)
                {
                    float cara = pasada == 0 ? Vector3.Dot(q.n, n[i]) : 1;
                    if (cara < .35f) continue;
                    float cerca = (q.p - p[i]).sqrMagnitude + .12f, peso = cara / (cerca * Mathf.Sqrt(cerca));
                    l += q.lm * peso; c += q.co * peso; total += peso;
                }
            if (total > 0) { a[k] = l / total; b[k] = c / total; }
        });
        for (int i = 0; i < p.Length; i++)
        {
            float tapa = .28f + .72f * ao[i];
            lm[i] = a[clave[i]] * tapa; co[i] = b[clave[i]] * tapa;
        }
        return (lm.ToList(), co.ToList());
    }

    // ---------------------------------------------------------------- colocar una copia

    static GameObject Hijo(string nombre, Transform padre, Mesh malla, Material mat)
    {
        var go = new GameObject(nombre);
        go.transform.SetParent(padre, false);
        go.AddComponent<MeshFilter>().sharedMesh = malla;
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = mat;
        r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
        r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
        return go;
    }

    static Mesh Malla(string nombre, Molde m, V3 desplazo)
    {
        var malla = new Mesh { name = nombre, indexFormat = IndexFormat.UInt32 };
        malla.vertices = desplazo == V3.zero ? m.v : m.v.Select(v => v + desplazo).ToArray();
        malla.normals = m.n; malla.uv = m.uv; malla.triangles = m.t;
        malla.RecalculateBounds();
        return malla;
    }

    // El pasillo que se ve por el ventanal: un plano casi pegado a la pared.
    static void Cristal(Transform padre, int variante, float fuerza)
    {
        var malla = new Mesh { name = "Cristal" };
        malla.vertices = new[] { new V3(-1.4f, .85f, -.004f), new V3(1.4f, .85f, -.004f), new V3(1.4f, 2.35f, -.004f), new V3(-1.4f, 2.35f, -.004f) };
        malla.triangles = new[] { 0, 2, 1, 0, 3, 2 };
        malla.normals = Enumerable.Repeat(V3.back, 4).ToArray();
        malla.RecalculateBounds();
        Guardar(malla);
        var clave = "Ventanal " + variante + " " + fuerza;
        if (!materiales.TryGetValue(clave, out var mat))
        {
            mat = new Material(Shader.Find("BG/Ventanal") ?? throw new Exception("Falta BG/Ventanal")) { name = clave };
            mat.SetTexture("_Papel", Foto("Assets/Backrooms15/Texturas/Papel.png"));
            mat.SetTexture("_Moqueta", Foto("Assets/Backrooms15/Texturas/Bucle.png"));
            mat.SetTexture("_Placas", Foto("Assets/Backrooms15/Texturas/Techo.png"));
            mat.SetFloat("_Semilla", variante); mat.SetFloat("_Fuerza", fuerza);
            Guardar(mat);
            materiales[clave] = mat;
        }
        Hijo("Cristal", padre, malla, mat);
    }

    static Transform Mirar(Transform padre, string nivel, string grupo, string nombre, V3 desde, V3 hacia)
    {
        var m = new GameObject($"Mirar|{nivel}|{grupo}|{nombre}").transform;
        m.SetParent(padre, false);
        m.position = desde;
        m.rotation = Quaternion.LookRotation(hacia - (desde + V3.up * 1.61f));
        var objetivo = new GameObject("Objetivo").transform;
        objetivo.SetParent(m, false);
        objetivo.position = hacia;
        return m;
    }

    // ---------------------------------------------------------------- dónde caben

    struct Sitio { public V3 pie, normal; public float giro, alto; }

    static List<V3> prohibidos;
    static bool Lejos(V3 p, float cuanto) => prohibidos.All(q => Mathf.Abs(q.y - p.y) > 2.5f || new Vector2(q.x - p.x, q.z - p.z).sqrMagnitude > cuanto * cuanto);

    // Pared lisa del mapa de «medio» metros a cada lado, desde el suelo hasta 2,45.
    static bool ParedLisa(V3 p, V3 hacia, float medio, out float distancia)
    {
        distancia = 0;
        var lado = Vector3.Cross(Vector3.up, hacia);
        if (!Superficie(p + Vector3.up * 1.3f, hacia, 1.2f, out var centro, out _)) return false;
        distancia = centro.distance;
        for (float s = -medio; s <= medio + .001f; s += medio / 3)
            foreach (var h in new[] { .2f, .8f, 1.6f, 2.45f })
            {
                if (!Physics.Raycast(p + lado * s + Vector3.up * h, hacia, out var hit, distancia + .1f, ~0, QueryTriggerInteraction.Ignore)) return false;
                if (Mathf.Abs(hit.distance - distancia) > .03f || Vector3.Dot(hit.normal, -hacia) < .99f) return false;
            }
        return true;
    }

    static bool Hueco(V3 centro, V3 medidas, Quaternion giro) =>
        !Physics.CheckBox(centro, medidas, giro, ~0, QueryTriggerInteraction.Ignore);

    static bool Plano(V3 p, float radio)
    {
        foreach (var dx in new[] { -radio, 0, radio })
            foreach (var dz in new[] { -radio, 0, radio })
                if (!Physics.Raycast(p + new V3(dx, .5f, dz), Vector3.down, out var h, .7f, ~0, QueryTriggerInteraction.Ignore) || Mathf.Abs(h.point.y - p.y) > .012f)
                    return false;
        return true;
    }

    // Cuánta luz tiene el suelo alrededor, para que lo que se ponga se vea.
    static float Brillo(V3 p)
    {
        float total = 0;
        foreach (var d in new[] { V3.zero, Vector3.right * .8f, Vector3.left * .8f, Vector3.forward * .8f, Vector3.back * .8f })
            if (Superficie(p + d + Vector3.up, Vector3.down, 2, out var h, out var mat))
            {
                var c = Muestrear(mat.GetTexture("_Luz"), h.textureCoord2);
                var k = Muestrear(mat.GetTexture("_LuzColor"), h.textureCoord2);
                total += c.x + c.y + c.z + (k.x + k.y + k.z) / 3;
            }
        return total / 5;
    }

    // La penumbra por zonas del mapa (la misma que aplica su sombreador).
    static byte[] ambiente;
    static V3 origenMapa;
    static float Zona(V3 p)
    {
        int i = Mathf.Clamp((int)((p.x - origenMapa.x) * 4), 0, 879), j = Mathf.Clamp((int)((p.z - origenMapa.y) * 4), 0, 799);
        return Mathf.Max(.045f, ambiente[(j * 880 + i) * 4] / 255f);
    }

    static List<Sitio> Candidatos(string comp, List<VerticalidadMontaje.Celda> celdas, Azar azar)
    {
        var lista = new List<Sitio>();
        var vistos = new HashSet<Vector3Int>();
        bool ventana = comp == "raro_ventanal";
        bool pared = ventana || comp == "raro_silla_pared" || comp == "raro_cama" || comp == "raro_estante";
        float medio = ventana ? 1.55f : 1.05f;
        foreach (var c in celdas)
        {
            if (Mathf.Abs(c.pie.y) > .15f || !Lejos(c.pie, 3.5f)) continue;
            if (pared)
            {
                foreach (var hacia in new[] { Vector3.forward, Vector3.back, Vector3.right, Vector3.left })
                {
                    if (!ParedLisa(c.pie, hacia, medio, out var d)) continue;
                    var pie = c.pie + hacia * d;
                    if (!vistos.Add(Vector3Int.RoundToInt(pie))) continue;
                    var giro = Quaternion.LookRotation(hacia);
                    // sitio libre delante: para verlo y para que no corte el paso
                    if (!Hueco(pie - hacia * .9f + Vector3.up * 1.05f, new V3(medio - .1f, .75f, .65f), giro)) continue;
                    if (!Physics.Raycast(pie - hacia * .6f + Vector3.up, Vector3.up, out var t, 3, ~0, QueryTriggerInteraction.Ignore) || t.distance < 1.5f) continue;
                    lista.Add(new Sitio { pie = pie, normal = -hacia });
                }
            }
            else
            {
                if (!vistos.Add(Vector3Int.RoundToInt(c.pie / 1.5f))) continue;
                if (!Physics.Raycast(c.pie + Vector3.up, Vector3.up, out var techo, 3, ~0, QueryTriggerInteraction.Ignore)) continue;
                float alto = techo.point.y - c.pie.y;
                if (comp == "raro_techo")
                {
                    if (alto < 2.55f || alto > 2.95f) continue;
                    if (!new[] { -.45f, .45f }.All(x => new[] { -.45f, .45f }.All(z =>
                            Physics.Raycast(c.pie + new V3(x, 1, z), Vector3.up, out var h, 3, ~0, QueryTriggerInteraction.Ignore) && Mathf.Abs(h.point.y - techo.point.y) < .012f))) continue;
                    if (!Hueco(c.pie + Vector3.up * (alto - .45f), new V3(.6f, .35f, .6f), Quaternion.identity)) continue;
                }
                else
                {
                    if (alto < 2.3f || !Plano(c.pie, .9f)) continue;
                    if (!Hueco(c.pie + Vector3.up * .85f, new V3(1.45f, .65f, 1.45f), Quaternion.identity)) continue;
                }
                lista.Add(new Sitio { pie = c.pie, normal = Quaternion.Euler(0, azar.Next(360), 0) * Vector3.forward, alto = alto });
            }
        }
        return lista;
    }

    // ---------------------------------------------------------------- el Nivel 0

    static void Nivel0(Transform mapa, Transform raiz, Verticalidad logica)
    {
        var jugador = Object.FindFirstObjectByType<Explorador15>();
        var salida = jugador.transform.position;
        var celdas = VerticalidadMontaje.Recorrer(salida);
        int antes = celdas.Count;

        // donde no se pone nada: la salida, las puertas, el vano, las llegadas y las placas sueltas
        prohibidos = new List<V3> { salida };
        var puertas = mapa.Find("PuertasMapa");
        if (puertas) prohibidos.AddRange(puertas.GetComponentsInChildren<Puerta15>().Select(p => p.transform.position));
        prohibidos.AddRange(logica.pasos.Select(p => p.destino));
        prohibidos.Add(mapa.Find("Verticalidad/Vano").position);
        var placas = mapa.Find("Placas");
        if (placas) prohibidos.AddRange(placas.GetComponentsInChildren<Renderer>().Select(r => { var c = r.bounds.center; c.y = 0; return c; }));

        var sombreador = AssetDatabase.LoadAssetAtPath<Shader>("Assets/Mapa/Mapa22.shader") ?? throw new Exception("Falta el sombreador del mapa");
        var azar = new Azar(7);
        var sala0 = mapa.GetComponent<Mapa22>().sala0; sala0.Expand(2);
        var puestos = new List<V3>();
        ambiente = Resources.Load<TextAsset>("Ambiente22").bytes;
        origenMapa = mapa.GetComponent<Mapa22>().origen;
        var cuenta = new Dictionary<string, int>();
        // primero se buscan todos los sitios, con el mapa todavía sin nada de esto
        var sitios = Reparto.ToDictionary(r => r.comp, r => Candidatos(r.comp, celdas, azar)
            .Where(s => !sala0.Contains(new V3(s.pie.x, sala0.center.y, s.pie.z))).OrderBy(_ => azar.Next()).ToList());

        foreach (var (comp, nombre, cuantas) in Reparto)
        {
            var libres = sitios[comp];
            bool ventana = comp == "raro_ventanal";
            var brillo = libres.Select(s => s.pie).Distinct().ToDictionary(p => p, p => Brillo(p) * Zona(p));
            // los ventanales se ven también en penumbra; lo demás, en la mitad clara del mapa
            float corte = brillo.Count == 0 ? 0 : brillo.Values.OrderBy(v => v).ElementAt((int)(brillo.Count * (ventana ? .4f : .65f)));
            int puesto = 0;
            while (puesto < cuantas)
            {
                float Hueco_(Sitio s) => puestos.Count == 0 ? 1e9f : puestos.Min(q => Vector2.Distance(new Vector2(q.x, q.z), new Vector2(s.pie.x, s.pie.z)));
                var vale = libres.Where(s => Hueco_(s) > (comp == "raro_ventanal" ? 9 : 6)).ToList();
                if (vale.Count == 0) break;
                Sitio elegido;
                float Cerca(Sitio s) => Vector2.Distance(new Vector2(s.pie.x, s.pie.z), new Vector2(salida.x, salida.z));
                // lo que no sea un ventanal, nunca en las zonas a oscuras: si no queda sitio con luz, hay una menos
                if (!ventana) vale = vale.Where(s => Zona(s.pie) >= .35f).ToList();
                if (vale.Count == 0) break;
                var claros = vale.Where(s => brillo[s.pie] >= corte).ToList();
                if (claros.Count == 0) claros = vale;
                // la primera de cada cosa, cerca de la salida para que se vea pronto; las demás, repartidas
                if (puesto == 0) elegido = claros.OrderBy(s => Mathf.Abs(Cerca(s) - 14)).First();
                else elegido = claros.OrderByDescending(s => Mathf.Min(Hueco_(s), 45) + (float)azar.NextDouble() * 6).First();
                libres.Remove(elegido);
                puestos.Add(elegido.pie);
                puesto++;
                Poner1(raiz, comp, $"{nombre} {puesto}", elegido, sombreador);
            }
            cuenta[nombre] = puesto;
        }
        Physics.SyncTransforms();
        int despues = VerticalidadMontaje.Recorrer(salida).Count;
        Debug.Log($"RAROS Nivel 0: {string.Join(", ", cuenta.Select(k => k.Key + " " + k.Value))}; celdas andables {antes} -> {despues}");
    }

    static void Poner1(Transform raiz, string comp, string nombre, Sitio s, Shader sombreador)
    {
        bool pared = s.alto == 0, techo = comp == "raro_techo";
        var go = new GameObject(nombre).transform;
        go.SetParent(raiz, false);
        // en la composición, +z entra en la pared
        go.SetPositionAndRotation(s.pie + (techo ? Vector3.up * (s.alto - AltoSala) : V3.zero),
            Quaternion.LookRotation(pared ? -s.normal : s.normal));
        var centro = pared ? s.pie + s.normal * .7f + Vector3.up * 1.2f : s.pie + Vector3.up * (techo ? s.alto - .7f : 1.1f);
        var luces = LuzAlrededor(centro, go.right);
        if (luces.Count < 30) throw new Exception($"Sin luz alrededor de {nombre} en {s.pie}");
        int k = 0;
        foreach (var molde in moldes[comp])
        {
            var malla = Malla($"{nombre} {k++}", molde, V3.zero);
            var mundo = molde.v.Select(v => go.TransformPoint(v)).ToArray();
            var (lm, co) = Iluminar(mundo, molde.n.Select(n => go.TransformDirection(n)).ToArray(), molde.ao, luces);
            malla.SetUVs(1, lm); malla.SetUVs(2, co);
            Guardar(malla);
            var hijo = Hijo(molde.d.nombre, go, malla, Material(molde.d, sombreador, true));
            hijo.AddComponent<MeshCollider>().sharedMesh = malla;
        }
        if (comp == "raro_ventanal") Cristal(go, int.Parse(nombre.Split(' ').Last()) % 6, 1.3f);
        var mira = s.pie + (pared ? Vector3.up * (comp == "raro_ventanal" ? 1.55f : .9f) : Vector3.up * (techo ? s.alto - .35f : .2f));
        // contra la pared se mira desde la sala; lo del suelo y el techo, desde su frente (su -z)
        var desde = s.pie + s.normal * (comp == "raro_ventanal" ? 2.4f : pared ? 2.1f : -2.3f);
        if (!pared)
        {
            // un sitio desde el que no lo tape un murete: de frente o, si no, rodeándolo
            Physics.SyncTransforms();
            foreach (var giro in new[] { 0, 35, -35, 70, -70, 110, -110, 180 })
            {
                var p = s.pie - Quaternion.Euler(0, giro, 0) * s.normal * 2.3f;
                var ojos = p + Vector3.up * 1.61f;
                if (!Physics.Raycast(p + Vector3.up * .5f, Vector3.down, out var suelo, .7f) || Mathf.Abs(suelo.point.y - s.pie.y) > .1f) continue;
                if (Physics.CheckCapsule(p + Vector3.up * .4f, p + Vector3.up * 1.5f, .3f)) continue;
                if (Physics.Linecast(ojos, mira, out var tapa, ~0, QueryTriggerInteraction.Ignore) && !tapa.transform.IsChildOf(go)) continue;
                desde = p;
                break;
            }
        }
        Mirar(go, "Nivel 0", comp == "raro_ventanal" ? "Ventanales" : "Cosas atravesadas", nombre, desde, mira);
    }

    // ---------------------------------------------------------------- El Atrio

    static void Atrio(Transform salas, List<(V3 p, V3 n, V3 luz)> muestras, Verticalidad logica)
    {
        var entrada = logica.pasos.First(p => p.nombre == "entrar").destino;
        var celdas = VerticalidadMontaje.Recorrer(entrada).Where(c => Mathf.Abs(c.pie.y - salas.position.y) < .1f && c.pie.x > salas.position.x + 80).ToList();
        var fuera = logica.pasos.Select(p => p.caja).ToList();
        var sombreador = Shader.Find("BG/Sala") ?? throw new Exception("Falta BG/Sala");
        var usados = new List<V3>();

        Sitio Buscar(float medio)
        {
            foreach (var c in celdas.OrderBy(c => (c.pie - entrada).sqrMagnitude))
            {
                if ((c.pie - entrada).magnitude < 3 || usados.Any(u => (u - c.pie).magnitude < 7)) continue;
                foreach (var hacia in new[] { Vector3.forward, Vector3.right, Vector3.left, Vector3.back })
                {
                    if (!VerticalidadMontaje.Pared(c.pie, hacia, out var d)) continue;
                    var lado = Vector3.Cross(Vector3.up, hacia);
                    var pie = c.pie + hacia * d;
                    bool lisa = new[] { -medio, -medio / 2, 0, medio / 2, medio }.All(x => new[] { .2f, 1.3f, 2.45f }.All(h =>
                        Physics.Raycast(c.pie + lado * x + Vector3.up * h, hacia, out var hit, d + .1f, ~0, QueryTriggerInteraction.Ignore) && Mathf.Abs(hit.distance - d) < .015f));
                    if (!lisa || fuera.Any(b => b.SqrDistance(pie + Vector3.up) < 6.25f)) continue;
                    if (!Hueco(pie - hacia * .9f + Vector3.up * 1.05f, new V3(medio - .1f, .75f, .65f), Quaternion.LookRotation(hacia))) continue;
                    usados.Add(c.pie);
                    return new Sitio { pie = pie, normal = -hacia };
                }
            }
            throw new Exception("No hay pared en El Atrio para " + medio);
        }

        void Poner2(string comp, string nombre, Sitio s)
        {
            var go = new GameObject(nombre).transform;
            go.SetParent(salas, false);
            go.SetPositionAndRotation(s.pie, Quaternion.LookRotation(-s.normal));
            var local = salas.InverseTransformPoint(s.pie + s.normal * .3f + Vector3.up * 1.2f);
            var cerca = muestras.Where(q => (q.p - local).sqrMagnitude < 2.6f * 2.6f).Select(q => (p: salas.TransformPoint(q.p), q.n, q.luz)).ToList();
            if (cerca.Count == 0) throw new Exception("Sin luz en El Atrio para " + nombre);
            Transform bisagra = null;
            var eje = new V3(-.45f, 0, -.039f);
            foreach (var molde in moldes[comp])
            {
                bool hoja = molde.d.pieza == "hoja";
                if (hoja && !bisagra)
                {
                    bisagra = new GameObject("Puerta lamas").transform;
                    bisagra.SetParent(go, false); bisagra.localPosition = eje;
                }
                var malla = Malla($"{nombre} {molde.d.nombre} {molde.d.pieza}", molde, hoja ? -eje : V3.zero);
                var color = new V3[molde.v.Length];
                for (int i = 0; i < color.Length; i++)
                {
                    var p = go.TransformPoint(molde.v[i]); var n = go.TransformDirection(molde.n[i]);
                    V3 suma = V3.zero; float total = 0;
                    for (int pasada = 0; pasada < 2 && total <= 0; pasada++)
                        foreach (var q in cerca)
                        {
                            float cara = pasada == 0 ? Vector3.Dot(q.n, n) : 1;
                            if (cara < .35f) continue;
                            float lejos = (q.p - p).sqrMagnitude + .12f, peso = cara / (lejos * lejos);
                            suma += q.luz * peso; total += peso;
                        }
                    if (total > 0) color[i] = suma / total * (.28f + .72f * molde.ao[i]);
                }
                malla.SetUVs(1, color);
                Guardar(malla);
                var hijo = Hijo(molde.d.nombre, hoja ? bisagra : go, malla, Material(molde.d, sombreador, false));
                if (!hoja) hijo.AddComponent<MeshCollider>().sharedMesh = malla;
            }
            if (comp == "raro_ventanal") Cristal(go, 7, 1.3f);
            else PuertaLamas(go, bisagra, cerca.Count);
            Mirar(go, "El Atrio", "Abajo", nombre, s.pie + s.normal * 2.2f, s.pie + Vector3.up * 1.3f);
        }

        Poner2("raro_ventanal", "Ventanal del atrio", Buscar(1.55f));
        Poner2("raro_puerta_lamas", "Puerta de lamas", Buscar(.6f));
        Debug.Log($"RAROS El Atrio: ventanal y puerta en {string.Join(" y ", usados.Select(u => (u - salas.position).ToString("F1")))}");
    }

    // Se abre con E como las demás, hacia la habitación; detrás solo hay oscuridad.
    static void PuertaLamas(Transform go, Transform bisagra, int _)
    {
        var negro = new Material(Shader.Find("BG/Sala")) { name = "Puerta de lamas, fondo" };
        negro.SetVector("_Tinte", Vector4.zero);
        Guardar(negro);
        var fondo = new Mesh { name = "Fondo" };
        fondo.vertices = new[] { new V3(-.45f, 0, -.004f), new V3(.45f, 0, -.004f), new V3(.45f, 2.05f, -.004f), new V3(-.45f, 2.05f, -.004f) };
        fondo.triangles = new[] { 0, 2, 1, 0, 3, 2 };
        fondo.normals = Enumerable.Repeat(V3.back, 4).ToArray();
        fondo.uv = new Vector2[4]; fondo.SetUVs(1, new V3[4]); fondo.RecalculateBounds();
        Guardar(fondo);
        Hijo("Fondo", go, fondo, negro);

        var caja = bisagra.gameObject.AddComponent<BoxCollider>();
        caja.center = new V3(.45f, 1.03f, 0); caja.size = new V3(.89f, 2.04f, .045f);
        var puerta = bisagra.gameObject.AddComponent<Puerta15>();
        puerta.sentido = 90;
        var modelo = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/PuertasNivel0/Ultra/Puerta_Nogal.prefab").GetComponentInChildren<HerrajesNivel0>();
        var herrajes = bisagra.gameObject.AddComponent<HerrajesNivel0>();
        var manilla = new GameObject("Manilla").transform; manilla.SetParent(bisagra, false);
        herrajes.manilla = manilla;
        AudioSource Fuente()
        {
            var f = bisagra.gameObject.AddComponent<AudioSource>();
            f.playOnAwake = false; f.spatialBlend = 1; f.maxDistance = 12; f.minDistance = 1; f.rolloffMode = AudioRolloffMode.Linear;
            return f;
        }
        herrajes.mecanismo = Fuente(); herrajes.giro = Fuente();
        herrajes.pestillo = modelo.pestillo; herrajes.bisagra = modelo.bisagra; herrajes.cierre = modelo.cierre;
        herrajes.segundosGiro = modelo.segundosGiro;
    }

    // ----------------------------------------------------------------

    public static void Poner(Transform mapa, Transform salas, List<(V3 p, V3 n, V3 luz)> muestrasAtrio, Verticalidad logica)
    {
        var antes = mapa.Find("Raros");
        if (antes) Object.DestroyImmediate(antes.gameObject);
        Physics.SyncTransforms();
        Leer();
        leidas.Clear(); materiales.Clear();
        Directory.CreateDirectory(GEN);
        AssetDatabase.DeleteAsset(GEN + "raros.asset");
        cubo = ScriptableObject.CreateInstance<Nivel0Contenedor>();
        AssetDatabase.CreateAsset(cubo, GEN + "raros.asset");
        var raiz = new GameObject("Raros").transform; raiz.SetParent(mapa, false);
        Atrio(salas, muestrasAtrio, logica);
        Nivel0(mapa, raiz, logica);
        EditorUtility.SetDirty(cubo);
        leidas.Clear();
    }
}
