using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

// Monta el laberinto del Nivel 0 (Blender/Nivel0Laberinto) en una escena nueva, Nivel0.unity, a partir
// de Backrooms15: conserva la Sala 0, el jugador y el tablero; trae al laberinto las piezas del mapa
// anterior que usan las misiones y deja Backrooms15.unity como estaba.
public static class Nivel0Montaje
{
    const string DIR = "Assets/Nivel0/", ANTIGUA = "Assets/Scenes/Backrooms15.unity", ESCENA = "Assets/Scenes/Nivel0.unity";
    const string MATS15 = "Assets/Backrooms15/Materiales/", TEX15 = "Assets/Backrooms15/Texturas/";

    [Serializable] class Malla { public string nombre, mat; public int cx, cy, nv, nt, desde; }
    [Serializable] class Caja { public int cx, cy; public float x, y, z, w, h, d; }
    [Serializable] class Lampara { public float x, y, z, p; public int g; public string e; }
    [Serializable] class Objeto { public string tipo; public float x, y, giro; }
    [Serializable] class Pieza { public string nombre; public int sala; public int[] viejo, celdas; public float alto; public float[] delta; }
    [Serializable] class Puerta { public int i, j; public string d; }
    [Serializable] class Nivel
    {
        public float periodo, trozo; public int n;
        public Malla[] mallas; public Caja[] colisiones; public Lampara[] lamparas; public Objeto[] objetos;
        public Pieza[] piezas; public Puerta[] puertas; public int[] enchufe, muros; public float[] origen, entrada;
    }

    static Nivel nivel;
    static Vector2 origen;
    static Transform[] trozos;
    static GameObject raiz;

    static Vector3 U(float x, float alto, float y) => new Vector3(x + origen.x, alto, y + origen.y);

    static int Trozo(Vector3 mundo)
    {
        int i = Mathf.FloorToInt(Mathf.Repeat(mundo.x - origen.x, nivel.periodo) / nivel.trozo);
        int j = Mathf.FloorToInt(Mathf.Repeat(mundo.z - origen.y, nivel.periodo) / nivel.trozo);
        return Mathf.Min(i, nivel.n - 1) + Mathf.Min(j, nivel.n - 1) * nivel.n;
    }
    static Vector3 BaseTrozo(int k) => U((k % nivel.n + .5f) * nivel.trozo, 0, (k / nivel.n + .5f) * nivel.trozo);

    // Cuelga algo (colocado en coordenadas del plano) del trozo que le corresponde, dentro del dominio.
    static void Colgar(Transform t)
    {
        int k = Trozo(t.position);
        var b = BaseTrozo(k);
        var p = t.position;
        p.x += nivel.periodo * Mathf.Round((b.x - p.x) / nivel.periodo);
        p.z += nivel.periodo * Mathf.Round((b.z - p.z) / nivel.periodo);
        t.position = p;
        t.SetParent(trozos[k], true);
    }

    [MenuItem("Cartografo/Nivel 0/Montar laberinto")]
    public static void Montar()
    {
        AssetDatabase.Refresh();
        nivel = JsonUtility.FromJson<Nivel>(File.ReadAllText(DIR + "nivel0.json"));
        origen = new Vector2(nivel.origen[0], nivel.origen[1]);
        var escena = EditorSceneManager.OpenScene(ANTIGUA);
        if (!EditorSceneManager.SaveScene(escena, ESCENA)) throw new Exception("No se pudo crear " + ESCENA);
        Lightmapping.lightingDataAsset = null;
        var viejo = GameObject.Find("Laberinto"); if (viejo) Object.DestroyImmediate(viejo);
        raiz = new GameObject("Laberinto");
        trozos = new Transform[nivel.n * nivel.n];
        for (int k = 0; k < trozos.Length; k++)
        {
            trozos[k] = new GameObject($"Trozo_{k % nivel.n}_{k / nivel.n}").transform;
            trozos[k].SetParent(raiz.transform, false);
            trozos[k].position = BaseTrozo(k);
        }
        Directory.CreateDirectory(DIR + "Generado");
        Mallas();
        Colisiones();
        Piezas();
        Puertas();
        Objetos();
        foreach (var n in new[] { "Backrooms", "Colisiones", "Luces", "Puertas", "Reflejos", "Atrezo15", "Galerias17" })
        {
            var go = escena.GetRootGameObjects().FirstOrDefault(g => g.name == n);
            if (go) Object.DestroyImmediate(go);
        }
        Componente();
        Ambiente();
        Physics.SyncTransforms();
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(escena);
        EditorSceneManager.SaveScene(escena);
        Debug.Log("NIVEL0 montado: " + trozos.Sum(t => t.childCount) + " objetos en " + trozos.Length + " trozos");
    }

    // ---------------------------------------------------------- mallas exportadas desde Blender
    static Texture2D Textura(string ruta, bool color, bool normal = false, TextureWrapMode modo = TextureWrapMode.Repeat, bool mips = true)
    {
        var ti = AssetImporter.GetAtPath(ruta) as TextureImporter;
        if (!ti) throw new Exception("Falta " + ruta);
        ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
        ti.sRGBTexture = color; ti.wrapMode = modo; ti.mipmapEnabled = mips; ti.anisoLevel = 12;
        ti.maxTextureSize = 4096; ti.alphaSource = ruta.EndsWith(".exr") ? TextureImporterAlphaSource.None : TextureImporterAlphaSource.FromInput;
        ti.alphaIsTransparency = false; ti.npotScale = TextureImporterNPOTScale.None;
        ti.textureCompression = TextureImporterCompression.CompressedHQ;
        // Los mapas de luz llevan tres canales independientes (fija y dos parpadeos): BC6H ajusta cada
        // bloque a una sola recta de color y los destroza en cuadrados. RGB9E5 los conserva.
        if (ruta.EndsWith(".exr"))
            ti.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Standalone", overridden = true, format = TextureImporterFormat.RGB9E5, maxTextureSize = 4096 });
        ti.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(ruta);
    }

    static void Mallas()
    {
        var datos = File.ReadAllBytes(DIR + "nivel0.bytes");
        float[] F(ref int desde, int cuantos) { var a = new float[cuantos]; Buffer.BlockCopy(datos, desde, a, 0, cuantos * 4); desde += cuantos * 4; return a; }

        var papel = Textura(DIR + "Texturas/Papel.png", true);
        var techo = Textura(DIR + "Texturas/Techo.png", true);
        var luz = new Texture2D[2];
        for (int a = 0; a < 2; a++) luz[a] = Textura(DIR + $"Luz{a}.exr", false, false, TextureWrapMode.Clamp, false);
        var shader = Shader.Find("BG/Nivel0");
        var lampara = new Material(Shader.Find("BG/Nivel0Lampara"));
        var materiales = new Dictionary<string, Material>();

        Material Mat(string clave)
        {
            if (clave == "Lampara") return lampara;
            if (materiales.TryGetValue(clave, out var m)) return m;
            var partes = clave.Split('|'); var nombre = partes[0];
            m = new Material(shader);
            var antiguo = AssetDatabase.LoadAssetAtPath<Material>(MATS15 + nombre + ".mat");
            m.SetTexture("_Luz", luz[int.Parse(partes[1])]);
            void Tipo(int t) => m.SetFloat("_Tipo", t);
            switch (nombre)
            {
                case "Moqueta":
                    Tipo(0);
                    m.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(TEX15 + "dirty_carpet_diff.jpg"));
                    m.SetTexture("_Normal", AssetDatabase.LoadAssetAtPath<Texture2D>(TEX15 + "dirty_carpet_nor.jpg"));
                    m.SetTexture("_AO", AssetDatabase.LoadAssetAtPath<Texture2D>(TEX15 + "dirty_carpet_ao.jpg"));
                    break;
                case "Papel": Tipo(1); m.SetTexture("_BaseMap", papel); m.SetColor("_Tinte", new Color(.95f, .92f, .80f).gamma); break;
                case "Techo": Tipo(2); m.SetTexture("_BaseMap", techo); break;
                case "Zocalo": Tipo(3); m.SetColor("_Tinte", new Color(.075f, .045f, .022f).gamma); break;
                default:
                    Tipo(nombre == "Parquet" || nombre == "Suelo" ? 4 : 1);
                    m.SetTexture("_BaseMap", antiguo.GetTexture("_BaseMap"));
                    m.SetTextureScale("_BaseMap", antiguo.GetTextureScale("_BaseMap"));
                    m.SetColor("_Tinte", antiguo.GetColor("_BaseColor"));
                    break;
            }
            materiales[clave] = m;
            return m;
        }

        var rutaMallas = DIR + "Generado/mallas.asset";
        AssetDatabase.DeleteAsset(rutaMallas);
        var contenedor = ScriptableObject.CreateInstance<Nivel0Contenedor>();
        AssetDatabase.CreateAsset(contenedor, rutaMallas);
        AssetDatabase.StartAssetEditing();
        try
        {
            foreach (var d in nivel.mallas)
            {
                int o = d.desde;
                var pos = F(ref o, d.nv * 3); var nor = F(ref o, d.nv * 3); var uv0 = F(ref o, d.nv * 2); var uv1 = F(ref o, d.nv * 2); var ex = F(ref o, d.nv * 4);
                var tri = new int[d.nt]; Buffer.BlockCopy(datos, o, tri, 0, d.nt * 4);
                var m = new Mesh { name = d.nombre, indexFormat = d.nv > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                var v = new Vector3[d.nv]; var n = new Vector3[d.nv]; var a = new Vector2[d.nv]; var b = new Vector2[d.nv];
                for (int k = 0; k < d.nv; k++)
                {
                    v[k] = new Vector3(pos[k * 3], pos[k * 3 + 1], pos[k * 3 + 2]);
                    n[k] = new Vector3(nor[k * 3], nor[k * 3 + 1], nor[k * 3 + 2]);
                    a[k] = new Vector2(uv0[k * 2], uv0[k * 2 + 1]); b[k] = new Vector2(uv1[k * 2], uv1[k * 2 + 1]);
                }
                m.vertices = v; m.normals = n; m.uv = a; m.uv2 = b;
                if (d.mat == "Lampara")
                {
                    var c = new Color[d.nv]; for (int k = 0; k < d.nv; k++) c[k] = new Color(ex[k * 4], ex[k * 4 + 1], ex[k * 4 + 2], ex[k * 4 + 3]);
                    m.colors = c;
                }
                else
                {
                    var e = new Vector4[d.nv]; for (int k = 0; k < d.nv; k++) e[k] = new Vector4(ex[k * 4], 0, 0, 0);
                    m.SetUVs(2, e);
                }
                m.triangles = tri; m.RecalculateBounds(); m.UploadMeshData(false);
                AssetDatabase.AddObjectToAsset(m, contenedor);
                var go = new GameObject(d.nombre, typeof(MeshFilter), typeof(MeshRenderer));
                go.transform.SetParent(trozos[d.cx + d.cy * nivel.n], false);
                go.GetComponent<MeshFilter>().sharedMesh = m;
                var r = go.GetComponent<MeshRenderer>();
                r.shadowCastingMode = ShadowCastingMode.Off; r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                r.sharedMaterial = Mat(d.mat);
            }
        }
        finally { AssetDatabase.StopAssetEditing(); }
        foreach (var kv in materiales) Guardar(kv.Value, "M_" + kv.Key.Replace('|', '_'));
        Guardar(lampara, "M_Lampara");
    }

    static void Guardar(Material m, string nombre)
    {
        var ruta = DIR + "Generado/" + nombre + ".mat";
        AssetDatabase.DeleteAsset(ruta);
        AssetDatabase.CreateAsset(m, ruta);
    }

    static void Colisiones()
    {
        var cuerpos = new GameObject[trozos.Length];
        BoxCollider Caja(int k)
        {
            if (!cuerpos[k]) { cuerpos[k] = new GameObject("Colision"); cuerpos[k].transform.SetParent(trozos[k], false); }
            return cuerpos[k].AddComponent<BoxCollider>();
        }
        foreach (var c in nivel.colisiones)
        {
            int k = c.cx + c.cy * nivel.n;
            var b = Caja(k);
            b.center = U(c.x, c.y, c.z) - BaseTrozo(k); b.size = new Vector3(c.w, c.h, c.d);
        }
        for (int k = 0; k < trozos.Length; k++)
        {
            var b = Caja(k); b.center = new Vector3(0, -.2f, 0); b.size = new Vector3(nivel.trozo, .4f, nivel.trozo);
        }
    }

    // ---------------------------------------------------------- piezas del mapa anterior
    static readonly HashSet<string> Estructura = new HashSet<string> { "Papel", "Zocalo", "Moqueta", "Parquet", "Suelo", "Techo", "Marco", "Difusor", "DifusorFrio", "Apagado", "Panel", "Rayas", "Lunares", "Azulejo", "Mancha", "Yeso" };

    class Recorte
    {
        public List<Vector3> v = new List<Vector3>(), n = new List<Vector3>();
        public List<Vector4> t = new List<Vector4>();
        public List<Vector2> u = new List<Vector2>();
        public List<int> tri = new List<int>();
        public Dictionary<(int, int), int> usados = new Dictionary<(int, int), int>();
    }

    // Copia los triángulos de 'fuentes' que cumplen 'vale' y los desplaza. Devuelve cuántos.
    static int Recortar(string nombre, IEnumerable<MeshRenderer> fuentes, Func<string, Vector3, Vector3, Vector3, bool> vale, Func<Vector3, Vector3> mover,
                        Func<Vector3, int> destino, Func<int, Transform> padre, ScriptableObject contenedor)
    {
        var grupos = new Dictionary<(Material, int), Recorte>();
        int total = 0, fuente = 0;
        foreach (var r in fuentes)
        {
            fuente++;
            var mf = r.GetComponent<MeshFilter>(); if (!mf || !mf.sharedMesh || !r.sharedMaterial) continue;
            var m = mf.sharedMesh; var tr = r.transform; var mats = r.sharedMaterials;
            var pos = m.vertices; var nor = m.normals; var tan = m.tangents; var uv = m.uv;
            var mundo = pos.Select(tr.TransformPoint).ToArray();
            for (int s = 0; s < m.subMeshCount; s++)
            {
                var mat = mats[Mathf.Min(s, mats.Length - 1)];
                var tri = m.GetTriangles(s);
                for (int i = 0; i < tri.Length; i += 3)
                {
                    Vector3 a = mundo[tri[i]], b = mundo[tri[i + 1]], c = mundo[tri[i + 2]];
                    if (!vale(mat.name, a, b, c)) continue;
                    total++;
                    var clave = (mat, destino(mover((a + b + c) / 3)));
                    if (!grupos.TryGetValue(clave, out var g)) grupos[clave] = g = new Recorte();
                    for (int j = 0; j < 3; j++)
                    {
                        int k = tri[i + j];
                        if (!g.usados.TryGetValue((fuente, k), out var nuevo))
                        {
                            nuevo = g.v.Count; g.usados[(fuente, k)] = nuevo;
                            g.v.Add(mover(mundo[k]));
                            g.n.Add(tr.TransformDirection(nor.Length > 0 ? nor[k] : Vector3.up).normalized);
                            var tg = tan.Length > 0 ? tan[k] : new Vector4(1, 0, 0, 1);
                            var d = tr.TransformDirection(tg).normalized; g.t.Add(new Vector4(d.x, d.y, d.z, tg.w));
                            g.u.Add(uv.Length > 0 ? uv[k] : Vector2.zero);
                        }
                        g.tri.Add(nuevo);
                    }
                }
            }
        }
        foreach (var kv in grupos)
        {
            var (mat, k) = kv.Key; var g = kv.Value;
            var t = padre(k);
            var m = new Mesh { name = $"{nombre}_{mat.name}_{k}", indexFormat = g.v.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            m.SetVertices(g.v.Select(p => t.InverseTransformPoint(p)).ToList());
            m.SetNormals(g.n); m.SetTangents(g.t); m.SetUVs(0, g.u); m.SetTriangles(g.tri, 0); m.RecalculateBounds();
            AssetDatabase.AddObjectToAsset(m, contenedor);
            var go = new GameObject(m.name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(t, false);
            go.GetComponent<MeshFilter>().sharedMesh = m;
            var mr = go.GetComponent<MeshRenderer>(); mr.sharedMaterial = mat;
            mr.lightProbeUsage = LightProbeUsage.Off; mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
            mr.shadowCastingMode = ShadowCastingMode.On;
        }
        return total;
    }

    static ScriptableObject Contenedor(string nombre)
    {
        var ruta = DIR + "Generado/" + nombre + ".asset";
        AssetDatabase.DeleteAsset(ruta);
        var c = ScriptableObject.CreateInstance<Nivel0Contenedor>();
        AssetDatabase.CreateAsset(c, ruta);
        return c;
    }

    // Hay otros objetos con el mismo nombre colgando de otras raíces (Atrezo15 tiene su "Colisiones").
    static GameObject Raiz(string nombre) => EditorSceneManager.GetActiveScene().GetRootGameObjects().First(g => g.name == nombre);

    static void Piezas()
    {
        var antiguos = Raiz("Backrooms").GetComponentsInChildren<MeshRenderer>(true);
        var cajas = Raiz("Colisiones").GetComponentsInChildren<BoxCollider>().Where(c => c.enabled && c.gameObject.activeInHierarchy).ToArray();
        var luces = Raiz("Luces").GetComponentsInChildren<Light>(true).Where(l => !l.name.StartsWith("Panel")).ToArray();
        var contenedor = Contenedor("piezas");
        var colisiones = new Dictionary<int, GameObject>();
        void Caja(Vector3 centro, Vector3 medida)
        {
            int k = Trozo(centro);
            if (!colisiones.TryGetValue(k, out var go)) { colisiones[k] = go = new GameObject("ColisionPiezas"); go.transform.SetParent(trozos[k], false); }
            var p = centro; var b0 = BaseTrozo(k);
            p.x += nivel.periodo * Mathf.Round((b0.x - p.x) / nivel.periodo);
            p.z += nivel.periodo * Mathf.Round((b0.z - p.z) / nivel.periodo);
            var b = go.AddComponent<BoxCollider>(); b.center = p - b0; b.size = medida;
        }

        foreach (var p in nivel.piezas)
        {
            float x0 = p.viejo[0] * 2, z0 = p.viejo[1] * 2, x1 = x0 + p.celdas[2] * 2, z1 = z0 + p.celdas[3] * 2;
            var mover = new Vector3(p.delta[0] + origen.x, 0, p.delta[1] + origen.y);
            bool nave = p.nombre == "nave";
            const float banda = .105f;   // grosor de los muros antiguos a cada lado de la línea
            bool Dentro(Vector3 q) => q.x > x0 - .11f && q.x < x1 + .11f && q.z > z0 - .11f && q.z < z1 + .11f && q.y < p.alto + .02f;
            bool EnMuro(Vector3 a, Vector3 b, Vector3 c) =>
                (a.x < x0 + banda && b.x < x0 + banda && c.x < x0 + banda) || (a.x > x1 - banda && b.x > x1 - banda && c.x > x1 - banda) ||
                (a.z < z0 + banda && b.z < z0 + banda && c.z < z0 + banda) || (a.z > z1 - banda && b.z > z1 - banda && c.z > z1 - banda);
            bool Vale(string mat, Vector3 a, Vector3 b, Vector3 c)
            {
                if (!Dentro(a) || !Dentro(b) || !Dentro(c) || EnMuro(a, b, c)) return false;
                float alto = Mathf.Max(a.y, b.y, c.y), bajo = Mathf.Min(a.y, b.y, c.y);
                if (alto < .006f) return false;                                      // suelo antiguo
                if (bajo > p.alto - .12f) return false;                              // techo y lámparas
                // cercos y arcos del mapa anterior: sobresalen un poco más que el muro
                if ((mat == "Roble" || mat == "Barniz" || mat == "Laton" || mat == "Yeso") &&
                    (new[] { a, b, c }.All(q => q.x < x0 + .18f) || new[] { a, b, c }.All(q => q.x > x1 - .18f) ||
                     new[] { a, b, c }.All(q => q.z < z0 + .18f) || new[] { a, b, c }.All(q => q.z > z1 - .18f))) return false;
                if (mat == "Marco" || mat == "Difusor" || mat == "DifusorFrio" || mat == "Apagado" || mat == "Panel" || mat == "Mancha") return false;
                if (p.nombre == "tele") return (a.x + b.x + c.x) / 3 > 11.5f && (a.x + b.x + c.x) / 3 < 14.5f && (a.z + b.z + c.z) / 3 > 6.4f;
                return nave || !Estructura.Contains(mat);
            }
            // En el dormitorio la cama tapaba la única puerta que le queda en el laberinto: se corre 1,5 m.
            Vector3 Correr(Vector3 q) => p.nombre == "dormitorio" && q.x > 19.7f && q.x < 21.9f && q.z > 9.3f && q.z < 11.95f && q.y < 1.6f ? q + Vector3.left * 1.5f : q;
            int n = Recortar(p.nombre, antiguos, Vale, q => Correr(q) + mover, Trozo, k => trozos[k], contenedor);
            if (p.nombre == "archivo")       // marco y cristal de la ventana interior
                n += Recortar("ventana", antiguos, (mat, a, b, c) => (mat == "Roble" || mat == "Gris" || mat == "Vidrio") &&
                        new[] { a, b, c }.All(q => q.x > 17.8f && q.x < 18.2f && q.z > 25.8f && q.z < 30.2f && q.y > .9f && q.y < 2.1f),
                        q => q + mover, Trozo, k => trozos[k], contenedor);
            Debug.Log($"NIVEL0 pieza {p.nombre}: {n} triángulos");
            if (n == 0 && p.nombre != "azulejo") throw new Exception("Pieza vacía " + p.nombre);   // los azulejos son solo paredes y suelo

            foreach (var c in cajas)
            {
                var b = c.bounds;
                if (b.center.x < x0 || b.center.x > x1 || b.center.z < z0 || b.center.z > z1 || b.center.y > p.alto) continue;
                if (b.min.x < x0 - .2f || b.max.x > x1 + .2f || b.min.z < z0 - .2f || b.max.z > z1 + .2f) continue;
                bool pegada = b.max.x < x0 + .13f || b.min.x > x1 - .13f || b.max.z < z0 + .13f || b.min.z > z1 - .13f;
                if (pegada || b.max.y < .02f) continue;
                if (p.nombre == "tele" && (b.center.x < 11.5f || b.center.x > 14.5f || b.center.z < 6.4f)) continue;
                Caja(Correr(b.center) + mover, b.size);
            }
            foreach (var l in luces)
            {
                var q = l.transform.position;
                if (q.x < x0 || q.x > x1 || q.z < z0 || q.z > z1) continue;
                if (p.nombre == "tele" && (q.x < 11.5f || q.x > 14.5f || q.z < 6f)) continue;
                var go = Object.Instantiate(l.gameObject);
                go.name = "Luz_" + p.nombre; go.SetActive(true);
                go.transform.position = q + mover;
                var copia = go.GetComponent<Light>();
                copia.lightmapBakeType = LightmapBakeType.Realtime; copia.enabled = true; copia.shadows = LightShadows.None;
                if (copia.type == LightType.Rectangle || copia.type == LightType.Disc)
                {
                    copia.type = LightType.Spot; copia.spotAngle = 150; copia.innerSpotAngle = 90; copia.range = Mathf.Max(copia.range, 6);
                }
                Colgar(go.transform);
            }
        }
        Caja(U(18 + nivel.piezas.First(q => q.nombre == "archivo").delta[0], 1.5f, 28 + nivel.piezas.First(q => q.nombre == "archivo").delta[1]), new Vector3(.06f, 1.14f, 4.16f));

        // Enchufe junto a la entrada (misión N0-03): estaba en la pared x = 40 del mapa anterior.
        var e = new Vector3((nivel.enchufe[0] + 1) * 2 - 40 + .02f + origen.x, 0, nivel.enchufe[1] * 2 - 6 + origen.y);
        int caras = Recortar("enchufe", antiguos, (mat, a, b, c) => (mat == "Grafito" || mat == "Marfil" || mat == "Porcelana") &&
                new[] { a, b, c }.All(q => q.x > 39.8f && q.x < 40.05f && q.z > 6.7f && q.z < 7.1f && q.y > .2f && q.y < .46f),
                q => q + e, Trozo, k => trozos[k], contenedor);
        Debug.Log("NIVEL0 enchufe: " + caras + " triángulos");
    }

    // ---------------------------------------------------------- puertas con hoja
    static void Puertas()
    {
        var antiguas = Object.FindObjectsByType<Puerta15>(FindObjectsInactive.Exclude, FindObjectsSortMode.InstanceID).OrderBy(p => p.name).ToArray();
        var plantilla = antiguas[0].gameObject;
        var antiguos = Raiz("Backrooms").GetComponentsInChildren<MeshRenderer>(true);
        var contenedor = Contenedor("puertas");

        // Cerco: se recorta el que rodeaba la puerta plantilla y se guarda en coordenadas de la bisagra.
        var giro = Quaternion.Inverse(plantilla.transform.rotation); var bisagra = plantilla.transform.position;
        var cerco = new GameObject("Cerco");
        Vector3 Local(Vector3 q) => giro * (q - bisagra);
        int caras = Recortar("cerco", antiguos, (mat, a, b, c) => (mat == "Roble" || mat == "Barniz" || mat == "Laton") &&
                new[] { a, b, c }.Select(Local).All(q => q.x > -.16f && q.x < 1.44f && Mathf.Abs(q.z) < .14f && q.y < 2.26f),
                q => { var l = Local(q); l.z *= .8f; return l; }, q => 0, k => cerco.transform, contenedor);
        Debug.Log("NIVEL0 cerco: " + caras + " triángulos");

        int n = 0;
        foreach (var p in nivel.puertas)
        {
            var centro = p.d == "E" ? U((p.i + 1) * 2, 0, p.j * 2 + 1) : U(p.i * 2 + 1, 0, (p.j + 1) * 2);
            var rot = p.d == "E" ? Quaternion.Euler(0, -90, 0) : Quaternion.identity;
            var pos = centro - rot * new Vector3(.64f, 0, 0);
            var hoja = Object.Instantiate(plantilla);
            hoja.name = "Puerta " + n++; hoja.SetActive(true);
            hoja.transform.SetPositionAndRotation(pos, rot);
            foreach (var x in hoja.GetComponentsInChildren<Transform>()) GameObjectUtility.SetStaticEditorFlags(x.gameObject, 0);
            foreach (var r in hoja.GetComponentsInChildren<MeshRenderer>()) { r.lightmapIndex = -1; r.lightProbeUsage = LightProbeUsage.Off; r.receiveGI = ReceiveGI.LightProbes; }
            var marco = Object.Instantiate(cerco);
            marco.name = hoja.name + " cerco";
            marco.transform.SetPositionAndRotation(pos, rot);
            int k = Trozo(centro);
            var b0 = BaseTrozo(k);
            var salto = new Vector3(nivel.periodo * Mathf.Round((b0.x - centro.x) / nivel.periodo), 0, nivel.periodo * Mathf.Round((b0.z - centro.z) / nivel.periodo));
            hoja.transform.position += salto; marco.transform.position += salto;
            hoja.transform.SetParent(trozos[k], true); marco.transform.SetParent(trozos[k], true);
        }
        Object.DestroyImmediate(cerco);
    }

    // ---------------------------------------------------------- objetos sueltos
    static void Objetos()
    {
        GameObject Buscar(string nombre) => Resources.FindObjectsOfTypeAll<MeshRenderer>()
            .Where(r => r.gameObject.scene.IsValid() && r.name.StartsWith(nombre)).OrderBy(r => r.name).Select(r => r.gameObject).FirstOrDefault();
        var moldes = new Dictionary<string, GameObject>
        {
            ["silla"] = Buscar("Butaca"), ["caja"] = Buscar("AT_Cajas"), ["cartel"] = Buscar("AT_Senal"),
            ["maleta"] = Buscar("AT_Maleta"), ["papelera"] = Buscar("AT_Papelera")
        };
        var plastico = AssetDatabase.LoadAssetAtPath<Material>(MATS15 + "plastic_monobloc_chair_01.mat");
        foreach (var o in nivel.objetos)
        {
            var molde = moldes[o.tipo];
            if (!molde) throw new Exception("Sin molde para " + o.tipo);
            var go = Object.Instantiate(molde);
            go.name = "Obj_" + o.tipo; go.SetActive(true);
            go.transform.rotation = Quaternion.Euler(0, -o.giro * Mathf.Rad2Deg, 0) * molde.transform.rotation;
            go.transform.localScale = molde.transform.lossyScale;
            var r = go.GetComponent<MeshRenderer>(); r.enabled = true;
            if (o.tipo == "silla") r.sharedMaterial = plastico;
            r.lightmapIndex = -1; r.receiveGI = ReceiveGI.LightProbes; r.lightProbeUsage = LightProbeUsage.Off;
            GameObjectUtility.SetStaticEditorFlags(go, 0);
            foreach (var c in go.GetComponents<Collider>()) Object.DestroyImmediate(c);
            var b = r.bounds;
            go.transform.position += U(o.x, 0, o.y) - new Vector3(b.center.x, b.min.y, b.center.z);
            go.AddComponent<BoxCollider>();
            Colgar(go.transform);
        }
    }

    // ---------------------------------------------------------- componente, cámara y niebla
    static void Componente()
    {
        var lab = raiz.AddComponent<Laberinto>();
        lab.periodo = nivel.periodo; lab.origen = origen;
        lab.trozos = trozos;
        lab.bases = trozos.Select(t => new Vector2(t.position.x, t.position.z)).ToArray();
        lab.lamparas = nivel.lamparas.Select(l => { var p = U(l.x, l.y, l.z); return new Vector4(p.x, p.y, p.z, l.p); }).ToArray();
        lab.grupos = nivel.lamparas.Select(l => l.g).ToArray();
        lab.muros = nivel.muros;
        lab.humedad = Textura(DIR + "Texturas/Humedad.png", false);
        lab.ruido = Textura(DIR + "Texturas/Ruido.png", false);
        var sala = GameObject.Find("Sala0").transform;
        var rs = sala.GetComponentsInChildren<MeshRenderer>().Where(r => r.name.StartsWith("Sala0_Solido")).ToArray();
        var bb = rs[0].bounds; foreach (var r in rs) bb.Encapsulate(r.bounds);
        lab.sala0 = bb;
        lab.centro = new Vector2(bb.center.x, bb.center.z);

        var jugador = Object.FindFirstObjectByType<Explorador15>();
        var camara = jugador.GetComponentInChildren<Camera>();
        camara.farClipPlane = 64; camara.clearFlags = CameraClearFlags.SolidColor; camara.backgroundColor = lab.niebla.gamma;
        RenderSettings.fog = true; RenderSettings.fogMode = FogMode.Linear;
        RenderSettings.fogColor = lab.niebla.gamma; RenderSettings.fogStartDistance = lab.nieblaInicio; RenderSettings.fogEndDistance = lab.nieblaFin;
        RenderSettings.skybox = null;
        EditorUtility.SetDirty(camara);
        Debug.Log("NIVEL0 Sala0 " + bb.min + " " + bb.max + " jugador " + jugador.transform.position);
    }

    // ---------------------------------------------------------- luz de lo que no está horneado
    // Luz que llega a un punto desde las lámparas encendidas que lo ven (las paredes tapan), en las
    // mismas unidades que los mapas de luz. Con 'n' cero no tiene en cuenta la orientación.
    static float LuzEn(Vector3 p, Vector3 n, Laberinto lab)
    {
        p.y = Mathf.Clamp(p.y, .7f, 2.1f) + (p.y > 3 ? 1.6f : 0);
        float e = 0;
        foreach (var l in lab.lamparas)
        {
            if (l.w <= 0) continue;
            var q = lab.Cercano(new Vector3(l.x, l.y - .25f, l.z), p);
            var v = q - p;
            float d2 = v.sqrMagnitude;
            if (v.x * v.x + v.z * v.z > 15 * 15) continue;
            float d = Mathf.Sqrt(d2);
            var dir = v / d;
            var desde = p + n * .12f;
            if (Physics.RaycastAll(desde, (q - desde).normalized, Vector3.Distance(desde, q), Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)
                .Any(h => h.collider.name == "Colision")) continue;
            float cara = n == Vector3.zero ? 1 : Mathf.Lerp(.25f, 1, Mathf.Clamp01(Vector3.Dot(n, dir) * .5f + .5f));
            e += l.w * Mathf.Pow(l.y / 2.7f, 1.1f) * cara / (d2 + 2.5f);
        }
        return e * 1.15f + .012f;
    }

    static void Ambiente()
    {
        Physics.SyncTransforms();
        var lab = raiz.GetComponent<Laberinto>();

        // Rampa de luz: permite usar el material horneado en piezas sin mapa (uv1.x = luz / 2).
        var rampa = new Texture2D(256, 1, TextureFormat.RGBAHalf, false, true) { name = "rampa", wrapMode = TextureWrapMode.Clamp };
        for (int k = 0; k < 256; k++) rampa.SetPixel(k, 0, new Color(2f * (k + .5f) / 256, 0, 0, 1));
        rampa.Apply();
        AssetDatabase.DeleteAsset(DIR + "Generado/rampa.asset");
        AssetDatabase.CreateAsset(rampa, DIR + "Generado/rampa.asset");

        var estructura = new Dictionary<string, Material>();
        Material Horneado(string nombre)
        {
            if (estructura.TryGetValue(nombre, out var m)) return m;
            var origenMat = AssetDatabase.LoadAssetAtPath<Material>(DIR + $"Generado/M_{nombre}_0.mat");
            if (!origenMat) return null;
            m = new Material(origenMat);
            m.SetTexture("_Luz", rampa);
            Guardar(m, "P_" + nombre);
            return estructura[nombre] = m;
        }

        var muebles = new List<Renderer>(); var colores = new List<Color>();
        foreach (var r in raiz.GetComponentsInChildren<MeshRenderer>())
        {
            var mat = r.sharedMaterial;
            if (!mat || mat.shader.name.StartsWith("BG/")) continue;
            var sustituto = r.name.StartsWith("nave_") && (mat.name == "Papel" || mat.name == "Zocalo" || mat.name == "Moqueta" || mat.name == "Techo") ? Horneado(mat.name) : null;
            if (sustituto)
            {
                var m = r.GetComponent<MeshFilter>().sharedMesh;
                var v = m.vertices; var n = m.normals; var uv = new Vector2[v.Length]; var alto = new Vector4[v.Length];
                for (int k = 0; k < v.Length; k++)
                {
                    var w = r.transform.TransformPoint(v[k]);
                    uv[k] = new Vector2(Mathf.Clamp01(LuzEn(w, r.transform.TransformDirection(n[k]).normalized, lab) / 2), .5f);
                    alto[k] = new Vector4(4.8f, 0, 0, 0);
                }
                m.uv2 = uv; m.SetUVs(2, alto); EditorUtility.SetDirty(m);
                r.sharedMaterial = sustituto;
                continue;
            }
            float luz = LuzEn(r.bounds.center, Vector3.zero, lab);
            muebles.Add(r); colores.Add(new Color(1.12f * luz, .95f * luz, .62f * luz, 1));
        }
        lab.muebles = muebles.ToArray(); lab.luzMuebles = colores.ToArray();
        Debug.Log($"NIVEL0 luz de muebles: {muebles.Count}, media {colores.Average(c => c.g):0.000}, máxima {colores.Max(c => c.g):0.000}");
    }

    // ---------------------------------------------------------- capturas del motor para revisar
    public static void Capturas()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var lab = Object.FindFirstObjectByType<Laberinto>();
        var carpeta = Environment.GetEnvironmentVariable("NIVEL0_CAPTURAS") ?? "Capturas";
        Directory.CreateDirectory(carpeta);
        nivel = JsonUtility.FromJson<Nivel>(File.ReadAllText(DIR + "nivel0.json"));
        origen = new Vector2(nivel.origen[0], nivel.origen[1]);
        typeof(Laberinto).GetMethod("Awake", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(lab, null);
        var jugador = Object.FindFirstObjectByType<Explorador15>();
        var cam = jugador.GetComponentInChildren<Camera>();
        var vistas = File.ReadAllLines(Environment.GetEnvironmentVariable("NIVEL0_VISTAS") ?? DIR + "vistas.txt").Where(l => l.Trim().Length > 0 && l[0] != '#');
        foreach (var linea in vistas)
        {
            var c = linea.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            float F(int i) => float.Parse(c[i], System.Globalization.CultureInfo.InvariantCulture);
            // nombre  plano_x plano_y alto  mira_x mira_y mira_alto
            var ojo = U(F(1), F(3), F(2)); var mira = U(F(4), F(6), F(5));
            lab.Colocar(ojo);
            cam.transform.position = ojo; cam.transform.rotation = Quaternion.LookRotation(mira - ojo); cam.fieldOfView = 69;
            var luces = LucesCercanas(lab, ojo);
            var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            cam.targetTexture = rt; cam.Render(); cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); tex.Apply();
            File.WriteAllBytes(carpeta + "/" + c[0] + ".png", tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null;
            Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
            foreach (var l in luces) Object.DestroyImmediate(l);
        }
    }

    static List<GameObject> LucesCercanas(Laberinto lab, Vector3 ojo)
    {
        return lab.lamparas.Select((l, k) => (l, p: lab.Cercano(new Vector3(l.x, l.y, l.z), ojo)))
            .Where(q => q.l.w > 0).OrderBy(q => (q.p - ojo).sqrMagnitude).Take(14).Select(q =>
            {
                var go = new GameObject("LuzCaptura"); var l = go.AddComponent<Light>();
                l.type = LightType.Point; l.color = new Color(1, .93f, .8f);
                go.transform.position = q.p - Vector3.up * .35f; l.range = Mathf.Max(7.5f, q.p.y + 4);
                l.intensity = lab.lucesObjetos * q.l.w * Mathf.Max(1, q.p.y / 2.7f);
                return go;
            }).ToList();
    }
}
