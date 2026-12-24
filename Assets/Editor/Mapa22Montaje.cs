using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

// Monta el mapa de la Revisión 22 (exportado por Blender/Mapa22) en una escena nueva, Mapa22.unity, a partir
// de Backrooms15: conserva la Sala 0, el jugador y el tablero, y alrededor pone su mapa con nuestras luces.
public static class Mapa22Montaje
{
    const string DIR = "Assets/Mapa/", SUYO = "Assets/Mapa/Original/", ANTIGUA = "Assets/Scenes/Backrooms15.unity", ESCENA = "Assets/Mapa/Mapa.unity";

    [Serializable] class Malla { public string nombre, tipo, mat; public int atlas, cx, cy, nv, nt, desde; }
    [Serializable] class Material22
    {
        public string name, @base, cutout, normal, height, ao; public float[] color, emission;
        public float rough, metal, tile, transparent; public bool propio;
    }
    [Serializable] class Caja { public float x, y, z, w, h, d; }
    [Serializable] class Lampara { public float x, y, z, p, mx, mz; public int g; }
    [Serializable] class Hoja { public float x, y, z, giro; }
    [Serializable] class Agua { public float x0, z0, x1, z1, fondo, nivel; }
    [Serializable] class Punto { public float x, y, z; }
    [Serializable] class Ruta { public string n; public float[] p; }
    [Serializable] class Vista { public string n; public float[] ojo, mira; }
    [Serializable] class Nivel
    {
        public float[] origen, lado; public float trozo;
        public Malla[] mallas; public Material22[] materiales; public Caja[] colisiones; public Lampara[] lamparas;
        public Hoja[] puertas; public Agua[] aguas; public Punto[] sonidos, vado; public Ruta[] rutas; public Vista[] vistas;
    }

    // La tabla de color que escribe Blender/Mapa22/grado.py, como textura 3D.
    static Texture3D Tabla()
    {
        const int N = 33;
        var crudo = File.ReadAllBytes(DIR + "Grado.bytes");
        var f = new float[crudo.Length / 4];
        Buffer.BlockCopy(crudo, 0, f, 0, crudo.Length);
        var px = new Color[N * N * N];
        for (int k = 0; k < px.Length; k++) px[k] = new Color(f[k * 3], f[k * 3 + 1], f[k * 3 + 2], 1);
        var t = new Texture3D(N, N, N, TextureFormat.RGBAHalf, false) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
        t.SetPixels(px); t.Apply();
        AssetDatabase.DeleteAsset(DIR + "Generado/Grado.asset");
        AssetDatabase.CreateAsset(t, DIR + "Generado/Grado.asset");
        return t;
    }

    static Nivel Leer() => JsonUtility.FromJson<Nivel>(File.ReadAllText(DIR + "mapa22.json"));
    static string Ruta_(string textura) => textura.StartsWith("Mapa22/") ? DIR + "Texturas/" + textura.Substring(7) : SUYO + "Texturas/" + textura;

    static Texture2D Textura(string ruta, bool color, bool normal = false, bool altura = false, TextureWrapMode modo = TextureWrapMode.Repeat,
                             bool mips = true, int maximo = 2048, bool exacta = false)
    {
        var ti = AssetImporter.GetAtPath(ruta) as TextureImporter;
        if (!ti) throw new Exception("Falta " + ruta);
        ti.textureType = normal || altura ? TextureImporterType.NormalMap : TextureImporterType.Default;
        ti.sRGBTexture = color && !normal && !altura; ti.wrapMode = modo; ti.mipmapEnabled = mips; ti.anisoLevel = 8;
        ti.filterMode = mips ? FilterMode.Trilinear : FilterMode.Bilinear;
        ti.maxTextureSize = maximo; ti.alphaIsTransparency = false; ti.npotScale = TextureImporterNPOTScale.None;
        ti.alphaSource = ruta.EndsWith(".exr") ? TextureImporterAlphaSource.None : TextureImporterAlphaSource.FromInput;
        ti.textureCompression = exacta ? TextureImporterCompression.Uncompressed : TextureImporterCompression.CompressedHQ;
        ti.convertToNormalmap = altura;
        if (altura) { ti.heightmapScale = .047f; ti.normalmapFilter = TextureImporterNormalFilter.Sobel; }
        // Tres canales de luz independientes (fija y dos parpadeos): BC6H los destroza en cuadrados.
        if (ruta.EndsWith(".exr"))
            ti.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Standalone", overridden = true, format = TextureImporterFormat.RGB9E5, maxTextureSize = maximo });
        ti.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(ruta);
    }

    static void Guardar(Object o, string nombre)
    {
        var ruta = DIR + "Generado/" + nombre;
        AssetDatabase.DeleteAsset(ruta);
        AssetDatabase.CreateAsset(o, ruta);
    }

    // Rehacer sólo los grupos generados del mapa en la escena jugable actual.
    public static void MontarAlturas()
    {
        AssetDatabase.Refresh();
        var nivel = Leer();
        var escena = EditorSceneManager.OpenScene(ESCENA);
        var raiz = escena.GetRootGameObjects().Single(g => g.name == "Mapa22");
        var mapa = raiz.GetComponent<Mapa22>();
        if (nivel.lamparas.Length == 0) throw new Exception("Mapa sin luminarias");
        var grupos = new[] { "PuertasMapa", "ColisionMapa", "Agua" };
        foreach (var t in raiz.transform.Cast<Transform>().Where(t => grupos.Contains(t.name) || t.name.StartsWith("Trozo_")).ToArray())
            Object.DestroyImmediate(t.gameObject);
        var puertas = Puertas(nivel, raiz.transform);
        Mallas(nivel, raiz.transform, puertas);
        LuminariasMontaje.Poner(raiz.transform);
        Colisiones(nivel, raiz.transform);
        mapa.lamparas = nivel.lamparas.Select(l => new Vector4(l.x, l.y, l.z, l.p)).ToArray();
        mapa.grupos = nivel.lamparas.Select(l => l.g).ToArray();
        mapa.medidas = nivel.lamparas.Select(l => new Vector2(l.mx, l.mz)).ToArray();
        EditorUtility.SetDirty(mapa);
        Physics.SyncTransforms();
        int altas = 0, errores = 0;
        var paneles = raiz.transform.Find("Luminarias");
        if (paneles.childCount != nivel.lamparas.Length) throw new Exception("Faltan paneles");
        for (int i = 0; i < nivel.lamparas.Length; i++)
        {
            var l = nivel.lamparas[i];
            if (l.y < 3.9f) continue;
            altas++;
            var p = new Vector3(l.x, l.y, l.z);
            var panel = paneles.Find("Luminaria " + i);
            if (!panel || Vector3.Distance(panel.position,p) > .85f ||
                !Physics.Raycast(p - Vector3.up * .25f, Vector3.up, out var hit, .33f) ||
                Mathf.Abs(hit.point.y - l.y) > .01f)
            {
                Debug.LogWarning($"Techo sin verificar {i} en {p}");
                errores++;
            }
        }
        Debug.Log($"ALTURAS techos {altas}, errores {errores}, puertas {puertas.Count}");
        if (altas == 0 || errores > 0) throw new Exception("Revisar techos y paneles");
        PlacasMontaje.Poner(raiz.transform);
        VerticalidadMontaje.Poner(raiz.transform);
        Aguas(nivel, raiz);
        Oclusion();
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(escena);
        if (!EditorSceneManager.SaveScene(escena)) throw new Exception("No se pudo guardar el mapa");
        Debug.Log("ALTURAS guardadas");
    }

    [MenuItem("Cartografo/Mapa 22/Montar")]
    public static void Montar()
    {
        AssetDatabase.Refresh();
        var nivel = Leer();
        PuertasUltraMontaje.Preparar();
        var escena = EditorSceneManager.OpenScene(ANTIGUA);
        if (!EditorSceneManager.SaveScene(escena, ESCENA)) throw new Exception("No se pudo crear " + ESCENA);
        Lightmapping.lightingDataAsset = null;
        foreach (var n in new[] { "Backrooms", "Colisiones", "Luces", "Puertas", "Reflejos", "Atrezo15", "Galerias17", "Mapa22" })
        {
            var go = escena.GetRootGameObjects().FirstOrDefault(g => g.name == n);
            if (go) Object.DestroyImmediate(go);
        }
        // Restos de la puerta antigua que quedarían flotando en el vestíbulo.
        foreach (var n in new[] { "Sala0_JambaI2", "Sala0_JambaD2", "Sala0_Dintel2" })
            foreach (var t in Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(t => t && t.name == n).ToArray())
                Object.DestroyImmediate(t.gameObject);

        Directory.CreateDirectory(DIR + "Generado");
        var raiz = new GameObject("Mapa22");
        var puertas = Puertas(nivel, raiz.transform);
        Mallas(nivel, raiz.transform, puertas);
        LuminariasMontaje.Poner(raiz.transform);
        Colisiones(nivel, raiz.transform);
        Componente(nivel, raiz);
        Jugador(nivel, raiz);
        PlacasMontaje.Poner(raiz.transform);
        VerticalidadMontaje.Poner(raiz.transform);
        Aguas(nivel, raiz);
        Oclusion();
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(escena);
        EditorSceneManager.SaveScene(escena);
        Debug.Log("MAPA22 montado: " + nivel.mallas.Length + " mallas, " + nivel.colisiones.Length + " cajas, " + nivel.puertas.Length + " puertas");
    }

    // Las puertas son las de Assets/PuertasNivel0/Ultra (hoja con manilla y sonidos, y su cerco).
    // Las de moho van donde el suelo ya está húmedo; las de nogal, en el resto.
    const float PuertaHumeda = 30f;

    static List<Transform[]> Puertas(Nivel nivel, Transform raiz)
    {
        var grupo = new GameObject("PuertasMapa").transform; grupo.SetParent(raiz, false);
        GameObject Prefab(string n) => AssetDatabase.LoadAssetAtPath<GameObject>("Assets/PuertasNivel0/Ultra/" + n + ".prefab")
            ?? throw new Exception("Falta el prefab " + n);
        var nogal = Prefab("Puerta_Nogal"); var moho = Prefab("Puerta_Moho");
        var puestas = new List<Transform[]>();
        int k = 0;
        foreach (var h in nivel.puertas)
        {
            bool humeda = nivel.aguas.Any(a => new Vector2(h.x - Mathf.Clamp(h.x, a.x0, a.x1), h.z - Mathf.Clamp(h.z, a.z0, a.z1)).magnitude < PuertaHumeda);
            var puerta = Object.Instantiate(humeda ? moho : nogal);
            puerta.transform.SetPositionAndRotation(new Vector3(h.x, h.y - 1.073f, h.z), Quaternion.Euler(0, -h.giro, 0));
            var hoja = puerta.transform.Find("Hoja"); var marco = puerta.transform.Find("Marco");
            hoja.name = "Puerta " + k + (humeda ? " moho" : " nogal"); marco.name = hoja.name + " cerco";
            hoja.SetParent(grupo, true); marco.SetParent(grupo, true);
            Object.DestroyImmediate(puerta);
            foreach (var r in hoja.GetComponentsInChildren<MeshRenderer>().Concat(marco.GetComponentsInChildren<MeshRenderer>()))
            {
                r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            }
            puestas.Add(new[] { hoja, marco });
            k++;
        }
        return puestas;
    }

    // Puerta cuyo cerco antiguo contiene el triángulo, o -1.
    static int CercoDelMapa(Nivel nivel, Vector3 a, Vector3 b, Vector3 c) => Array.FindIndex(nivel.puertas, h =>
    {
        var giro = Quaternion.Inverse(Quaternion.Euler(0, -h.giro, 0)); var pie = new Vector3(h.x, h.y - 1.073f, h.z);
        return new[] { a, b, c }.Select(q => giro * (q - pie)).All(q => Mathf.Abs(q.x) < .8f && q.y > -.02f && q.y < 2.3f && Mathf.Abs(q.z) < .16f);
    });

    // Un punto de la luz horneada que tenían las puertas antiguas.
    struct Muestra { public Vector3 p, n, luz, color; }

    // Las puertas nuevas heredan, vértice a vértice, la luz que Blender horneó en las antiguas: así
    // parpadean, se nublan y se alumbran como todo lo demás. Su sombreador es PuertasNivel0/Ultra.
    // Actualiza únicamente los canales de luz. Conserva los identificadores de mallas y escena.
    public static void ActualizarLuz()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var nivel = Leer();
        var datos = File.ReadAllBytes(DIR + "mapa22.bytes");
        var mallas = AssetDatabase.LoadAllAssetsAtPath(DIR + "Generado/mallas.asset")
            .OfType<Mesh>().Where(m => m.name.StartsWith("V_")).ToDictionary(m => m.name);
        var hojas = nivel.puertas.Select(_ => new List<Muestra>()).ToArray();
        var cercos = nivel.puertas.Select(_ => new List<Muestra>()).ToArray();
        int total = 0;
        foreach (var d in nivel.mallas.Where(d => d.tipo == "V" || d.tipo == "P"))
        {
            int o = d.desde;
            Vector3[] Leer3()
            {
                var a = new float[d.nv * 3];
                Buffer.BlockCopy(datos, o, a, 0, a.Length * 4);
                o += a.Length * 4;
                var r = new Vector3[d.nv];
                for (int k = 0; k < r.Length; k++) r[k] = new Vector3(a[k*3], a[k*3+1], a[k*3+2]);
                return r;
            }
            var v = Leer3(); var n = Leer3(); o += 8 * d.nv;
            var lm = Leer3(); var co = Leer3();
            Muestra Punto(int k) => new Muestra { p=v[k], n=n[k], luz=lm[k], color=co[k] };
            if (d.tipo == "P")
            {
                for (int i = 0; i < d.nv; i++) hojas[d.cx].Add(Punto(i));
                continue;
            }
            if (d.mat == "Roble" || d.mat == "Barniz" || d.mat == "Laton")
            {
                var t = new int[d.nt]; Buffer.BlockCopy(datos, o, t, 0, 4*d.nt);
                for (int i=0; i<t.Length; i+=3)
                {
                    int id = CercoDelMapa(nivel,v[t[i]],v[t[i+1]],v[t[i+2]]);
                    if (id >= 0) for (int j=i; j<i+3; j++) cercos[id].Add(Punto(t[j]));
                }
            }
            if (!mallas.TryGetValue(d.nombre, out var m)) continue;
            if (!v.SequenceEqual(m.vertices)) throw new Exception("Geometría distinta en " + d.nombre);
            m.SetUVs(1,lm); m.SetUVs(2,co); EditorUtility.SetDirty(m);
            total++;
        }
        if (total == 0 || total != mallas.Count) throw new Exception("Mallas incompletas " + total);
        var grupo = GameObject.Find("Mapa22/PuertasMapa").transform;
        for (int k=0; k<hojas.Length; k++)
        {
            var hoja = grupo.Find($"Puerta {k} nogal") ?? grupo.Find($"Puerta {k} moho");
            if (hojas[k].Count == 0 || cercos[k].Count == 0) throw new Exception("Faltan muestras " + k);
            Iluminar(hoja, hojas[k], null);
            Iluminar(grupo.Find(hoja.name + " cerco"), cercos[k], null);
        }
        AssetDatabase.SaveAssets();
        Debug.Log($"LUZ ACTUALIZADA {total} mallas y {hojas.Length} puertas");
    }

    static void Iluminar(Transform pieza, List<Muestra> muestras, Object contenedor)
    {
        foreach (var filtro in pieza.GetComponentsInChildren<MeshFilter>())
        {
            var malla = contenedor ? Object.Instantiate(filtro.sharedMesh) : filtro.sharedMesh;
            if (contenedor) malla.name = pieza.name + " " + filtro.name;
            var v = malla.vertices; var n = malla.normals;
            var luz = new Vector3[v.Length]; var color = new Vector3[v.Length];
            // Los vértices casi iguales comparten cálculo, y los cálculos se reparten entre los núcleos.
            var hechas = new Dictionary<(Vector3Int, Vector3Int), int>();
            var clave = new int[v.Length];
            var puntos = new List<(Vector3 p, Vector3 d)>();
            for (int i = 0; i < v.Length; i++)
            {
                var p = filtro.transform.TransformPoint(v[i]);
                var d = filtro.transform.TransformDirection(n[i]).normalized;
                var c = (Vector3Int.RoundToInt(p * 25), Vector3Int.RoundToInt(d * 2));
                if (!hechas.TryGetValue(c, out clave[i])) { hechas[c] = clave[i] = puntos.Count; puntos.Add((p, d)); }
            }
            var lms = new Vector3[puntos.Count]; var cols = new Vector3[puntos.Count];
            Parallel.For(0, puntos.Count, i =>
            {
                var (p, d) = puntos[i];
                Vector3 l = Vector3.zero, c = Vector3.zero; float total = 0;
                for (int pasada = 0; pasada < 2 && total <= 0; pasada++)          // la segunda: caras sin equivalente antiguo
                    foreach (var q in muestras)
                    {
                        float cara = pasada == 0 ? Vector3.Dot(q.n, d) : 1;
                        if (cara < .5f) continue;
                        float cerca = (q.p - p).sqrMagnitude + .004f, peso = cara / (cerca * cerca);
                        l += q.luz * peso; c += q.color * peso; total += peso;
                    }
                if (total > 0) { lms[i] = l / total; cols[i] = c / total; }
            });
            for (int i = 0; i < v.Length; i++) { luz[i] = lms[clave[i]]; color[i] = cols[clave[i]]; }
            malla.SetUVs(1, luz); malla.SetUVs(2, color);
            if (!contenedor) { EditorUtility.SetDirty(malla); continue; }
            AssetDatabase.AddObjectToAsset(malla, contenedor);
            filtro.sharedMesh = malla;
        }
    }

    static readonly HashSet<string> Mojables = new HashSet<string> { "Moqueta", "Suelo", "Azulejo", "Gresite", "Parquet", "Acera" };
    static readonly HashSet<string> Paredes = new HashSet<string> { "Papel", "Rayas", "Lunares", "Lino", "Revoco", "Yeso" };

    static void Mallas(Nivel nivel, Transform raiz, List<Transform[]> puertas)
    {
        var datos = File.ReadAllBytes(DIR + "mapa22.bytes");
        float[] F(ref int desde, int cuantos) { var a = new float[cuantos]; Buffer.BlockCopy(datos, desde, a, 0, cuantos * 4); desde += cuantos * 4; return a; }

        int atlas = nivel.mallas.Where(m => m.tipo == "E").Max(m => m.atlas) + 1;
        var luz = new Texture2D[atlas]; var color = new Texture2D[atlas];
        for (int a = 0; a < atlas; a++)
        {
            luz[a] = Textura(DIR + $"Luz{a}.exr", false, modo: TextureWrapMode.Clamp, mips: false, maximo: 4096);
            color[a] = Textura(DIR + $"Color{a}.exr", false, modo: TextureWrapMode.Clamp, mips: false, maximo: 4096);
        }
        var tabla = nivel.materiales.ToDictionary(m => m.name);
        var shader = Shader.Find("BG/Mapa22");
        if (!shader || ShaderUtil.ShaderHasError(shader)) throw new Exception("El sombreador del mapa no compila");
        var lampara = new Material(Shader.Find("BG/Mapa22Lampara"));
        Guardar(lampara, "M_Lampara.mat");
        var cargadas = new Dictionary<string, Texture2D>();
        Texture2D T(string textura, bool esColor, bool normal = false, bool altura = false)
        {
            if (string.IsNullOrEmpty(textura)) return null;
            var clave = textura + normal + altura;
            if (!cargadas.TryGetValue(clave, out var t)) cargadas[clave] = t = Textura(Ruta_(textura), esColor, normal, altura);
            return t;
        }

        var materiales = new Dictionary<string, Material>();
        Material Mat(Malla d)
        {
            var clave = d.mat + (d.tipo == "E" ? "_" + d.atlas : "_V");
            if (materiales.TryGetValue(clave, out var m)) return m;
            var r = tabla[d.mat];
            m = new Material(shader);
            var basica = T(string.IsNullOrEmpty(r.cutout) ? r.@base : r.cutout, true);
            if (basica) m.SetTexture("_BaseMap", basica);
            var normal = T(r.normal, false, normal: true); var relieve = normal ? normal : T(r.height, false, altura: true);
            if (relieve) { m.SetTexture("_BumpMap", relieve); m.SetFloat("_Relieve", d.mat == "Moqueta" ? .48f : d.mat == "Papel" ? .27f : .83f); }
            var ao = T(r.ao, false); if (ao) m.SetTexture("_AO", ao);
            m.SetVector("_Tinte", new Vector4(r.color[0], r.color[1], r.color[2], 1));
            if (r.emission != null && r.emission.Length == 3) m.SetVector("_Emision", new Vector4(r.emission[0], r.emission[1], r.emission[2], 0));
            m.SetFloat("_Tile", r.tile > 0 ? r.tile : 1);
            m.SetFloat("_Rugoso", r.rough);
            m.SetFloat("_Metal", r.metal);
            m.SetFloat("_Clase", d.mat == "Moqueta" ? 0 : Paredes.Contains(d.mat) ? 1 : 2);
            m.SetFloat("_Mojable", Mojables.Contains(d.mat) ? 1 : 0);
            m.SetFloat("_EsTecho", d.mat == "Techo" ? 1 : 0);
            if (d.tipo == "E") { m.SetTexture("_Luz", luz[d.atlas]); m.SetTexture("_LuzColor", color[d.atlas]); }
            else m.SetFloat("_Vertice", 1);
            if (!string.IsNullOrEmpty(r.cutout)) { m.SetFloat("_Corte", .5f); m.SetFloat("_Cull", 0); }
            if (d.mat.Contains("leaves") || d.mat.Contains("fringe")) m.SetFloat("_Cull", 0);
            if (r.transparent > 0)
            {
                m.SetFloat("_Alfa", r.transparent); m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
                m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha); m.SetFloat("_ZWrite", 0); m.SetFloat("_Cull", 0);
                m.renderQueue = (int)RenderQueue.Transparent;
                m.SetShaderPassEnabled("DepthOnly", false); m.SetShaderPassEnabled("DepthNormals", false);
            }
            Guardar(m, "M_" + string.Join("_", clave.Split(Path.GetInvalidFileNameChars())) + ".mat");
            return materiales[clave] = m;
        }

        var trozos = new Dictionary<(int, int), Transform>();
        Transform Trozo(int x, int y)
        {
            if (!trozos.TryGetValue((x, y), out var t)) { trozos[(x, y)] = t = new GameObject($"Trozo_{x}_{y}").transform; t.SetParent(raiz, false); }
            return t;
        }
        var contenedor = ScriptableObject.CreateInstance<Nivel0Contenedor>();
        Guardar(contenedor, "mallas.asset");
        foreach (var d in nivel.mallas) if (d.tipo != "L" && d.tipo != "P") Mat(d);          // fuera del bloque de edición: importan texturas
        var deHoja = puertas.Select(_ => new List<Muestra>()).ToArray();
        var deCerco = puertas.Select(_ => new List<Muestra>()).ToArray();
        AssetDatabase.StartAssetEditing();
        try
        {
            foreach (var d in nivel.mallas)
            {
                int o = d.desde;
                var pos = F(ref o, d.nv * 3); var nor = F(ref o, d.nv * 3);
                var v = new Vector3[d.nv]; var n = new Vector3[d.nv];
                for (int k = 0; k < d.nv; k++) { v[k] = new Vector3(pos[k * 3], pos[k * 3 + 1], pos[k * 3 + 2]); n[k] = new Vector3(nor[k * 3], nor[k * 3 + 1], nor[k * 3 + 2]); }
                var m = new Mesh { name = d.nombre, indexFormat = d.nv > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                m.vertices = v; m.normals = n;
                Vector2[] Dos(ref int desde) { var a = F(ref desde, d.nv * 2); var r = new Vector2[d.nv]; for (int k = 0; k < d.nv; k++) r[k] = new Vector2(a[k * 2], a[k * 2 + 1]); return r; }
                Vector3[] Tres(ref int desde) { var a = F(ref desde, d.nv * 3); var r = new Vector3[d.nv]; for (int k = 0; k < d.nv; k++) r[k] = new Vector3(a[k * 3], a[k * 3 + 1], a[k * 3 + 2]); return r; }
                if (d.tipo == "L")
                {
                    var a = F(ref o, d.nv * 4); var c = new Color[d.nv];
                    for (int k = 0; k < d.nv; k++) c[k] = new Color(a[k * 4], a[k * 4 + 1], a[k * 4 + 2], a[k * 4 + 3]);
                    m.colors = c; m.uv = Dos(ref o); m.uv2 = Dos(ref o);
                }
                else if (d.tipo == "E") { m.uv = Dos(ref o); m.uv2 = Dos(ref o); }
                else
                {
                    m.uv = Dos(ref o); var lm = Tres(ref o); var co = Tres(ref o);
                    m.SetUVs(1, lm); m.SetUVs(2, co);
                    if (d.tipo == "P")                                          // hoja antigua: solo presta su luz
                    {
                        for (int k = 0; k < d.nv; k++) deHoja[d.cx].Add(new Muestra { p = v[k], n = n[k], luz = lm[k], color = co[k] });
                        Object.DestroyImmediate(m); continue;
                    }
                }
                var tri = new int[d.nt]; Buffer.BlockCopy(datos, o, tri, 0, d.nt * 4);
                if (d.tipo == "V" && (d.mat == "Roble" || d.mat == "Barniz" || d.mat == "Laton"))   // Laton: su umbral
                {
                    var quedan = new List<int>();
                    var lm = new List<Vector3>(); var co = new List<Vector3>(); m.GetUVs(1, lm); m.GetUVs(2, co);
                    for (int k = 0; k < tri.Length; k += 3)
                    {
                        int puerta = CercoDelMapa(nivel, v[tri[k]], v[tri[k + 1]], v[tri[k + 2]]);
                        if (puerta < 0) { quedan.AddRange(new[] { tri[k], tri[k + 1], tri[k + 2] }); continue; }
                        for (int j = k; j < k + 3; j++) deCerco[puerta].Add(new Muestra { p = v[tri[j]], n = n[tri[j]], luz = lm[tri[j]], color = co[tri[j]] });
                    }
                    if (quedan.Count == 0) { Object.DestroyImmediate(m); continue; }
                    tri = quedan.ToArray();
                }
                if (d.tipo == "L") tri = LuminariasMontaje.SinPanel(tri, m.colors, m.uv);
                m.triangles = tri; m.RecalculateBounds();
                AssetDatabase.AddObjectToAsset(m, contenedor);
                var go = new GameObject(d.nombre, typeof(MeshFilter), typeof(MeshRenderer));
                go.transform.SetParent(Trozo(d.cx, d.cy), false);
                go.GetComponent<MeshFilter>().sharedMesh = m;
                var mr = go.GetComponent<MeshRenderer>();
                mr.shadowCastingMode = ShadowCastingMode.Off; mr.lightProbeUsage = LightProbeUsage.Off; mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
                mr.receiveShadows = false;
                mr.sharedMaterial = d.tipo == "L" ? lampara : Mat(d);
                var flags = StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ReflectionProbeStatic;
                if (d.tipo == "E")
                {
                    flags |= StaticEditorFlags.OccluderStatic;
                    go.AddComponent<MeshCollider>().sharedMesh = m;
                }
                GameObjectUtility.SetStaticEditorFlags(go, flags);
            }
        }
        finally { AssetDatabase.StopAssetEditing(); }
        for (int k = 0; k < puertas.Count; k++)
        {
            Iluminar(puertas[k][0], deHoja[k], contenedor);
            Iluminar(puertas[k][1], deCerco[k], contenedor);
        }
    }

    static void Colisiones(Nivel nivel, Transform raiz)
    {
        var grupo = new GameObject("ColisionMapa").transform; grupo.SetParent(raiz, false);
        GameObject actual = null; int n = 0;
        foreach (var c in nivel.colisiones)
        {
            if (n++ % 200 == 0) { actual = new GameObject("Colision"); actual.transform.SetParent(grupo, false); }
            var b = actual.AddComponent<BoxCollider>(); b.center = new Vector3(c.x, c.y, c.z); b.size = new Vector3(c.w, c.h, c.d);
        }
    }

    static void Componente(Nivel nivel, GameObject raiz)
    {
        var m = raiz.AddComponent<Mapa22>();
        m.tabla = Tabla();
        m.origen = new Vector2(nivel.origen[0], nivel.origen[1]);
        m.lado = new Vector2(nivel.lado[0], nivel.lado[1]);
        m.lamparas = nivel.lamparas.Select(l => new Vector4(l.x, l.y, l.z, l.p)).ToArray();
        m.grupos = nivel.lamparas.Select(l => l.g).ToArray();
        m.medidas = nivel.lamparas.Select(l => new Vector2(l.mx, l.mz)).ToArray();
        m.humedad = Textura(DIR + "Texturas/Humedad.png", false, modo: TextureWrapMode.Clamp);
        m.ruido = Textura(DIR + "Texturas/Ruido.png", false);
        m.muros = Textura(DIR + "Texturas/Muros.png", false, modo: TextureWrapMode.Clamp, mips: false, exacta: true);
        var sala = GameObject.Find("Sala0").transform;
        var rs = sala.GetComponentsInChildren<MeshRenderer>().Where(r => r.name.StartsWith("Sala0_Solido")).ToArray();
        var bb = rs[0].bounds; foreach (var r in rs) bb.Encapsulate(r.bounds);
        m.sala0 = bb;
    }

    static void Jugador(Nivel nivel, GameObject raiz)
    {
        var mapa = raiz.GetComponent<Mapa22>();
        var jugador = Object.FindFirstObjectByType<Explorador15>();
        jugador.limiteCaida = -9;
        jugador.aguas = nivel.aguas.Select(a =>
        {
            var b = new Bounds(); b.SetMinMax(new Vector3(a.x0, a.fondo - .1f, a.z0), new Vector3(a.x1, a.nivel, a.z1)); return b;
        }).ToArray();
        var camara = jugador.GetComponentInChildren<Camera>();
        camara.farClipPlane = 170; camara.clearFlags = CameraClearFlags.SolidColor; camara.backgroundColor = mapa.niebla.gamma;
        camara.useOcclusionCulling = true;
        RenderSettings.fog = true; RenderSettings.fogMode = FogMode.Linear;
        RenderSettings.fogColor = mapa.niebla.gamma; RenderSettings.fogStartDistance = mapa.nieblaInicio; RenderSettings.fogEndDistance = mapa.nieblaFin;
        RenderSettings.skybox = null;
        EditorUtility.SetDirty(jugador); EditorUtility.SetDirty(camara);
        Debug.Log("MAPA22 jugador " + jugador.transform.position);
    }

    static void Aguas(Nivel nivel, GameObject raiz)
    {
        var urp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Generado/URP.asset");
        var so = new SerializedObject(urp);
        so.FindProperty("m_RequireDepthTexture").boolValue = true; so.FindProperty("m_RequireOpaqueTexture").boolValue = true;
        so.FindProperty("m_OpaqueDownsampling").intValue = 0;
        so.ApplyModifiedPropertiesWithoutUndo(); EditorUtility.SetDirty(urp);
        var sombreador = AssetDatabase.LoadAssetAtPath<Shader>("Assets/Mapa/Agua20.shader");
        if (!sombreador || ShaderUtil.ShaderHasError(sombreador)) throw new Exception("El sombreador del agua no compila");
        var material = new Material(sombreador); material.SetVector("_Absorcion", new Vector4(.20f, .045f, .032f, 0));
        Guardar(material, "M_Agua.mat");
        var plano = new Mesh { name = "Agua" };
        plano.vertices = new[] { new Vector3(-.5f, 0, -.5f), new Vector3(-.5f, 0, .5f), new Vector3(.5f, 0, .5f), new Vector3(.5f, 0, -.5f) };
        plano.triangles = new[] { 0, 1, 2, 0, 2, 3 }; plano.RecalculateNormals();
        Guardar(plano, "agua.asset");
        var grupo = new GameObject("Agua").transform; grupo.SetParent(raiz.transform, false);
        var sondas = new List<(ReflectionProbe, MeshRenderer)>();
        int k = 0;
        foreach (var a in nivel.aguas)
        {
            var centro = new Vector3((a.x0 + a.x1) / 2, a.nivel, (a.z0 + a.z1) / 2);
            var o = new GameObject("Lamina", typeof(MeshFilter), typeof(MeshRenderer));
            o.transform.SetParent(grupo, false); o.transform.position = centro; o.transform.localScale = new Vector3(a.x1 - a.x0, 1, a.z1 - a.z0);
            o.GetComponent<MeshFilter>().sharedMesh = plano;
            var mr = o.GetComponent<MeshRenderer>(); mr.sharedMaterial = material; mr.shadowCastingMode = ShadowCastingMode.Off; mr.receiveShadows = false;
            var rp = new GameObject("Sonda").AddComponent<ReflectionProbe>(); rp.transform.SetParent(grupo, false); rp.transform.position = centro + Vector3.up * 1.4f;
            rp.size = new Vector3(a.x1 - a.x0 + .4f, 3.4f, a.z1 - a.z0 + 4); rp.boxProjection = true; rp.blendDistance = .05f;
            rp.resolution = 128; rp.hdr = true; rp.clearFlags = ReflectionProbeClearFlags.SolidColor; rp.backgroundColor = Color.black;
            var ancla = new GameObject("Ancla").transform; ancla.SetParent(grupo, false); ancla.position = rp.transform.position; mr.probeAnchor = ancla;
            sondas.Add((rp, mr));
        }
        var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(SUYO + "Audio/Piscinas.wav"); float desfase = 0;
        foreach (var q in nivel.sonidos)
        {
            var s = new GameObject("Sonido de agua").AddComponent<AudioSource>(); s.transform.SetParent(grupo, false); s.transform.position = new Vector3(q.x, q.y, q.z);
            s.clip = clip; s.loop = true; s.playOnAwake = true; s.volume = .16f; s.spatialBlend = 1; s.spread = 140; s.dopplerLevel = 0;
            s.rolloffMode = AudioRolloffMode.Linear; s.minDistance = 5; s.maxDistance = 20; s.pitch = .96f + desfase; desfase += .02f;
        }
        // El reflejo del agua se fotografía aquí, con la luz ya puesta (sin horneado de Unity).
        Despertar(raiz.GetComponent<Mapa22>());
        foreach (var (rp, mr) in sondas)
        {
            mr.enabled = false;
            var ruta = DIR + $"Generado/Sonda{k++}.exr";
            rp.mode = ReflectionProbeMode.Baked;
            if (!Lightmapping.BakeReflectionProbe(rp, ruta)) throw new Exception("Sonda sin fotografiar " + ruta);
            rp.mode = ReflectionProbeMode.Custom; rp.customBakedTexture = AssetDatabase.LoadAssetAtPath<Cubemap>(ruta);
            mr.enabled = true;
        }
    }

    static void Despertar(Mapa22 m) =>
        typeof(Mapa22).GetMethod("Awake", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(m, null);

    static void Oclusion()
    {
        StaticOcclusionCulling.smallestOccluder = 2f;
        StaticOcclusionCulling.smallestHole = .2f;
        StaticOcclusionCulling.backfaceThreshold = 100;
        if (!StaticOcclusionCulling.Compute()) Debug.LogWarning("MAPA22 sin oclusión calculada");
        Debug.Log("MAPA22 oclusión " + StaticOcclusionCulling.umbraDataSize / 1024 + " KB");
    }

    // ---------------------------------------------------------- capturas del motor para revisar
    // M22_CAPTURAS carpeta; M22_VISTAS, comienzos de nombre separados por comas.
    public static void Capturas()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var mapa = Object.FindFirstObjectByType<Mapa22>();
        var nivel = Leer();
        var carpeta = Environment.GetEnvironmentVariable("M22_CAPTURAS") ?? "Capturas";
        Directory.CreateDirectory(carpeta);
        Despertar(mapa);
        var jugador = Object.FindFirstObjectByType<Explorador15>();
        var cam = jugador.GetComponentInChildren<Camera>();
        cam.useOcclusionCulling = false;
        var solo = Environment.GetEnvironmentVariable("M22_VISTAS");
        foreach (var vista in nivel.vistas)
        {
            if (!string.IsNullOrEmpty(solo) && !solo.Split(',').Any(s => vista.n.StartsWith(s))) continue;
            var ojo = new Vector3(vista.ojo[0], vista.ojo[1], vista.ojo[2]);
            var mira = new Vector3(vista.mira[0], vista.mira[1], vista.mira[2]);
            cam.transform.position = ojo; cam.transform.rotation = Quaternion.LookRotation(mira - ojo); cam.fieldOfView = 69;
            mapa.Globales(null);
            var luces = LucesCercanas(mapa, ojo);
            var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            cam.targetTexture = rt; cam.Render(); cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); tex.Apply();
            File.WriteAllBytes($"{carpeta}/{vista.n}.png", tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null;
            Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
            foreach (var l in luces) Object.DestroyImmediate(l);
        }
    }

    // Qué hace el posproceso de la escena con cada color (carta de 17x17x17 valores lineales), para
    // que Blender/Mapa22/grado.py calcule la tabla de color del mapa.
    public static void Calibrar()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var carpeta = Environment.GetEnvironmentVariable("M22_CAPTURAS") ?? "Capturas";
        Directory.CreateDirectory(carpeta);
        var cam = Object.FindFirstObjectByType<Explorador15>().GetComponentInChildren<Camera>();
        cam.useOcclusionCulling = false;
        var datos = cam.GetUniversalAdditionalCameraData();
        void Foto(string nombre)
        {
            var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            cam.targetTexture = rt; cam.Render(); cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); tex.Apply();
            File.WriteAllBytes($"{carpeta}/{nombre}.png", tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null;
            Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
        }
        datos.renderPostProcessing = true;
        foreach (var vol in Object.FindObjectsByType<Volume>(FindObjectsSortMode.None))
            foreach (var c in vol.profile.components)
                if (c is Vignette || c is FilmGrain || c is Bloom || c is ChromaticAberration || c is LensDistortion) c.active = false;
        float[] niveles = { 0, .002f, .005f, .01f, .02f, .035f, .06f, .095f, .15f, .23f, .34f, .5f, .72f, 1.05f, 1.6f, 2.8f, 6f };
        const int ANCHO = 80, ALTO = 62;            // 4913 parches
        var carta = new Texture2D(ANCHO, ALTO, TextureFormat.RGBAFloat, false, true) { filterMode = FilterMode.Point };
        var px = new Color[ANCHO * ALTO];
        for (int k = 0; k < 4913; k++)
            px[k] = new Color(Mathf.LinearToGammaSpace(niveles[k / 289]), Mathf.LinearToGammaSpace(niveles[k / 17 % 17]), Mathf.LinearToGammaSpace(niveles[k % 17]), 1);
        carta.SetPixels(px); carta.Apply();
        var plano = GameObject.CreatePrimitive(PrimitiveType.Quad);
        var mat = new Material(Shader.Find("Universal Render Pipeline/Unlit")); mat.SetTexture("_BaseMap", carta);
        plano.GetComponent<MeshRenderer>().sharedMaterial = mat;
        plano.layer = 31; cam.cullingMask = 1 << 31; RenderSettings.fog = false;
        cam.transform.position = new Vector3(500, 100, 500); cam.transform.rotation = Quaternion.identity;
        cam.orthographic = true; cam.orthographicSize = .5f;
        plano.transform.position = cam.transform.position + Vector3.forward; plano.transform.localScale = new Vector3(16f / 9f, 1, 1);
        Foto("carta");
    }

    static List<GameObject> LucesCercanas(Mapa22 mapa, Vector3 ojo) =>
        mapa.lamparas.Where(l => l.w > 0).OrderBy(l => (new Vector3(l.x, l.y, l.z) - ojo).sqrMagnitude).Take(14).Select(l =>
        {
            var go = new GameObject("LuzCaptura"); var luz = go.AddComponent<Light>();
            luz.type = LightType.Point; luz.color = new Color(1, .88f, .62f);
            go.transform.position = new Vector3(l.x, l.y - .35f, l.z); luz.range = 7.5f; luz.intensity = mapa.lucesObjetos * l.w;
            return go;
        }).ToList();
}
