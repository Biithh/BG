using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// Sala 0: antesala de la puerta acorazada donde empieza la partida (modelo de Blender/Sala0).
// Monta la sala en Backrooms15, abre el muro sur del nivel en x 34,85..37,15, mueve el inicio
// del jugador a la antesala y pone luces en tiempo real (la sala no entra en el horneado del nivel).
// Plano del nivel (Blender x, y, z) -> Unity (x, z, y).
public static class Sala0Montaje
{
    const string DIR = "Assets/Sala0/";
    const string ESCENA = "Assets/Scenes/Backrooms15.unity";
    const float HuecoX0 = 34.85f, HuecoX1 = 37.15f, HuecoAlto = 2.56f;
    static readonly Vector3 Inicio = new Vector3(36f, .05f, -11.3f);
    static Vector3 U(float x, float y, float z) => new Vector3(x, z, y);

    class Mat { public string tex; public float tiling = 1, metal, liso = .3f, normal = 1; public Color color = Color.white; public Color emision = Color.black; }
    static readonly Dictionary<string, Mat> Materiales = new Dictionary<string, Mat>
    {
        ["Hormigon"] = new Mat { tex = "concrete_floor_damaged_01", tiling = .32f, color = new Color(.62f, .66f, .70f), liso = .22f, normal = 1.2f },
        ["Ladrillo"] = new Mat { tex = "brick_wall_09", tiling = .45f, color = new Color(.34f, .36f, .40f), liso = .15f },
        ["PanelPintado"] = new Mat { tex = "concrete_wall_006", tiling = .55f, color = new Color(1.0f, 1.05f, 1.1f), metal = .15f, liso = .5f, normal = .15f },
        ["PanelPintado2"] = new Mat { tex = "concrete_wall_006", tiling = .7f, color = new Color(.92f, .97f, 1.02f), metal = .15f, liso = .47f, normal = .16f },
        ["MetalOscuro"] = new Mat { tex = "rusty_metal_02", tiling = .8f, color = new Color(.22f, .23f, .26f), metal = .7f, liso = .4f, normal = .6f },
        ["Hierro"] = new Mat { tex = "rusty_metal_02", tiling = 1.2f, color = new Color(.33f, .34f, .37f), metal = .85f, liso = .45f, normal = .5f },
        ["TechoHormigon"] = new Mat { tex = "concrete_wall_006", tiling = .3f, color = new Color(.2f, .21f, .24f), liso = .12f },
        ["ParedAmarilla"] = new Mat { tex = "concrete_wall_006", tiling = .5f, color = new Color(1.0f, .82f, .2f), liso = .3f, normal = .3f },
        ["Remache"] = new Mat { color = new Color(.42f, .45f, .47f), metal = .6f, liso = .6f },
        ["Junta"] = new Mat { color = new Color(.02f, .02f, .025f), liso = .15f },
        ["Cable"] = new Mat { color = new Color(.015f, .015f, .017f), liso = .5f },
        ["VentanaAzul"] = new Mat { color = new Color(.05f, .1f, .2f), emision = new Color(.3f, .55f, 1f) },
        ["Pantalla"] = new Mat { color = new Color(.01f, .02f, .015f), liso = .85f, emision = new Color(.35f, .95f, .6f) },
        ["Equipo"] = new Mat { color = new Color(.78f, .76f, .70f), liso = .45f },
        ["FrenteEquipo"] = new Mat { color = new Color(.08f, .08f, .09f), liso = .55f },
        ["Alfombra"] = new Mat { tex = "dirty_carpet", tiling = .6f, color = new Color(.75f, .45f, .3f), liso = .05f, normal = .6f },
        ["TableroCarcasa"] = new Mat { color = new Color(.035f, .037f, .04f), metal = .2f, liso = .65f },
        ["TableroPie"] = new Mat { color = new Color(.25f, .26f, .28f), metal = .9f, liso = .65f },
        ["TableroPantalla"] = new Mat { color = new Color(.01f, .015f, .02f), liso = .92f, emision = new Color(.36f, .55f, .85f) },
    };

    [MenuItem("Cartografo/Sala 0/Montar")]
    public static void Montar()
    {
        ForwardPlus();
        var mats = CrearMateriales();
        Importar(mats);
        foreach (var kv in MaterialesAtrezo()) mats[kv.Key] = kv.Value;
        Importar(mats);
        Escena();
    }
    public static void MontarYCompilar() { Montar(); Backrooms15.Compilar(); }

    static Dictionary<string, Material> CrearMateriales()
    {
        AssetDatabase.Refresh();
        foreach (var f in Directory.GetFiles(DIR + "Texturas", "*_nor_gl_2k.jpg"))
        {
            var ti = (TextureImporter)AssetImporter.GetAtPath(f.Replace('\\', '/'));
            if (ti.textureType != TextureImporterType.NormalMap) { ti.textureType = TextureImporterType.NormalMap; ti.SaveAndReimport(); }
        }
        Directory.CreateDirectory(DIR + "Materiales");
        var lit = Shader.Find("Universal Render Pipeline/Lit");
        var r = new Dictionary<string, Material>();
        foreach (var kv in Materiales)
        {
            var ruta = DIR + "Materiales/" + kv.Key + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if (!m) { m = new Material(lit); AssetDatabase.CreateAsset(m, ruta); }
            var d = kv.Value;
            m.shader = lit;
            m.SetColor("_BaseColor", d.color); m.SetFloat("_Metallic", d.metal); m.SetFloat("_Smoothness", d.liso);
            if (d.tex != null)
            {
                var b = AssetDatabase.LoadAssetAtPath<Texture2D>(DIR + "Texturas/" + d.tex + "_diff_2k.jpg");
                var n = AssetDatabase.LoadAssetAtPath<Texture2D>(DIR + "Texturas/" + d.tex + "_nor_gl_2k.jpg");
                m.SetTexture("_BaseMap", b); m.SetTextureScale("_BaseMap", Vector2.one * d.tiling);
                m.SetTexture("_BumpMap", n); m.SetFloat("_BumpScale", d.normal); m.EnableKeyword("_NORMALMAP");
            }
            if (d.emision.maxColorComponent > 0)
            {
                // Lo que brilla (pantallas, ventanales) usa Unlit: la emisión de Lit se pierde al guardar.
                m.shader = Shader.Find("Universal Render Pipeline/Unlit");
                var c = d.emision / Mathf.Max(1, d.emision.maxColorComponent); c.a = 1;
                m.SetColor("_BaseColor", c);
            }
            EditorUtility.SetDirty(m); r[kv.Key] = m;
        }
        AssetDatabase.SaveAssets();
        return r;
    }

    // Sin límite de 4 luces por objeto: evita cuadros de luz entre trozos de la sala.
    static void ForwardPlus()
    {
        var urp = GraphicsSettings.defaultRenderPipeline as UniversalRenderPipelineAsset;
        var datos = typeof(UniversalRenderPipelineAsset).GetField("m_RendererDataList", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance)?.GetValue(urp) as ScriptableRendererData[];
        foreach (var d in datos ?? new ScriptableRendererData[0])
            if (d is UniversalRendererData u && u.renderingMode != RenderingMode.ForwardPlus) { u.renderingMode = RenderingMode.ForwardPlus; EditorUtility.SetDirty(u); Debug.Log("Sala0: render en Forward+"); }
        AssetDatabase.SaveAssets();
    }

    // Materiales URP para el atrezo de Poly Haven a partir de sus texturas (las incrustadas salen en blanco).
    static Dictionary<string, Material> MaterialesAtrezo()
    {
        var r = new Dictionary<string, Material>();
        var lit = Shader.Find("Universal Render Pipeline/Lit");
        Directory.CreateDirectory(DIR + "Materiales/Atrezo");
        foreach (var src in AssetDatabase.LoadAllAssetsAtPath(DIR + "Sala0.fbx").OfType<Material>())
        {
            var n = src.name; if (Materiales.ContainsKey(n) || r.ContainsKey(n)) continue;
            Texture2D T(string suf)
            {
                for (var b = n; b.Length > 2; b = b.Contains("_") ? b.Substring(0, b.LastIndexOf('_')) : "")
                {
                    var t = AssetDatabase.LoadAssetAtPath<Texture2D>(DIR + "Props/" + b + suf);
                    if (t) return t;
                }
                return null;
            }
            var ruta = DIR + "Materiales/Atrezo/" + n + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if (!m) { m = new Material(lit); AssetDatabase.CreateAsset(m, ruta); }
            m.shader = lit;
            bool vidrio = n.ToLower().Contains("glass");
            var dif = T("_diff_2k.jpg"); var nor = T("_nor_gl_2k.jpg");
            if (nor) { var ti = (TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(nor)); if (ti.textureType != TextureImporterType.NormalMap) { ti.textureType = TextureImporterType.NormalMap; ti.SaveAndReimport(); } }
            m.SetTexture("_BaseMap", vidrio ? null : dif); m.SetColor("_BaseColor", vidrio ? new Color(.9f, .88f, .8f) : Color.white);
            if (nor && !vidrio) { m.SetTexture("_BumpMap", nor); m.EnableKeyword("_NORMALMAP"); }
            m.SetFloat("_Metallic", 0); m.SetFloat("_Smoothness", vidrio ? .9f : .35f);
            bool lampara = n.Contains("lamp");
            if (vidrio && lampara) { m.shader = Shader.Find("Universal Render Pipeline/Unlit"); m.SetColor("_BaseColor", new Color(1f, .86f, .62f)); }
            EditorUtility.SetDirty(m); r[n] = m;
        }
        AssetDatabase.SaveAssets();
        Debug.Log("Sala0: " + r.Count + " materiales de atrezo");
        return r;
    }

    static void Importar(Dictionary<string, Material> mats)
    {
        var mi = (ModelImporter)AssetImporter.GetAtPath(DIR + "Sala0.fbx");
        mi.globalScale = 1; mi.useFileScale = true; mi.bakeAxisConversion = true;
        mi.animationType = ModelImporterAnimationType.None; mi.importAnimation = false; mi.importCameras = false; mi.importLights = false;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
        mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
        mi.isReadable = true;
        foreach (var kv in mats) mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), kv.Key), kv.Value);
        mi.SaveAndReimport();
    }

    static void Escena()
    {
        var escena = EditorSceneManager.OpenScene(ESCENA);
        var viejo = GameObject.Find("Sala0"); if (viejo) Object.DestroyImmediate(viejo);
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(DIR + "Sala0.fbx");
        var sala = (GameObject)PrefabUtility.InstantiatePrefab(prefab); sala.name = "Sala0";
        var rs = sala.GetComponentsInChildren<Renderer>();
        var bb = rs[0].bounds; foreach (var x in rs) bb.Encapsulate(x.bounds);
        Debug.Log("Sala0: límites " + bb.min + " " + bb.max);
        if (bb.center.x < 0 || bb.center.z > 0) throw new System.Exception("Sala0 con ejes inesperados " + bb.center);
        foreach (var x in sala.GetComponentsInChildren<Transform>())
            GameObjectUtility.SetStaticEditorFlags(x.gameObject, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic);
        foreach (var mf in sala.GetComponentsInChildren<MeshFilter>())
        {
            var n = mf.gameObject.name;
            if (n.StartsWith("Sala0_Solido")) mf.gameObject.AddComponent<MeshCollider>().sharedMesh = mf.sharedMesh;
            else if (n.StartsWith("Tablero_Carcasa") || n.StartsWith("Tablero_Mastil") || n.StartsWith("Tablero_Base"))
                mf.gameObject.AddComponent<BoxCollider>();
            else if (n.StartsWith("Prop_") && !n.Contains("hanging") && !n.Contains("wall_lamp") && !n.Contains("clock") && !n.Contains("leaves") && !n.Contains("thermos"))
            {
                var s = mf.sharedMesh.bounds.size;
                if (s.x * s.y * s.z > .015f && !n.Contains("laptop")) mf.gameObject.AddComponent<BoxCollider>();
            }
            var mr = mf.GetComponent<MeshRenderer>();
            mr.shadowCastingMode = n.StartsWith("Sala0_Detalle") ? ShadowCastingMode.Off : ShadowCastingMode.On;
            if (n.StartsWith("Tablero_Pantalla")) mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.lightProbeUsage = LightProbeUsage.Off; mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }
        AbrirMuro(sala);
        Luces(sala.transform);
        var ex = Object.FindFirstObjectByType<Explorador15>();
        ex.transform.SetPositionAndRotation(Inicio, Quaternion.identity);
        EditorSceneManager.MarkSceneDirty(escena);
        EditorSceneManager.SaveScene(escena);
        Debug.Log("Sala0: montada, inicio del jugador " + Inicio);
    }

    // Recorta las caras del muro sur (z ≈ ±0,1) en el hueco y parte su colisión en dos.
    static readonly float[] Muros = { 0f, 2f };
    static float muro;
    static void AbrirMuro(GameObject sala)
    {
        foreach (var mz in Muros) { muro = mz; AbrirUno(sala); }
        Remates(sala);
    }
    static void AbrirUno(GameObject sala)
    {
        Directory.CreateDirectory(DIR + "Cortes");
        int caras = 0;
        foreach (var mf in Object.FindObjectsByType<MeshFilter>(FindObjectsSortMode.None))
        {
            if (mf.transform.IsChildOf(sala.transform) || !mf.sharedMesh) continue;
            var b = mf.GetComponent<Renderer>() ? mf.GetComponent<Renderer>().bounds : new Bounds();
            if (b.max.z < muro - .2f || b.min.z > muro + .2f || b.max.x < HuecoX0 || b.min.x > HuecoX1 || b.min.y > HuecoAlto) continue;
            var m = mf.sharedMesh;
            var nueva = Recortar(m, mf.transform, ref caras);
            if (!nueva) continue;
            var ruta = DIR + "Cortes/" + mf.gameObject.name + "_" + muro + ".asset";
            AssetDatabase.DeleteAsset(ruta); AssetDatabase.CreateAsset(nueva, ruta);
            mf.sharedMesh = nueva;
            var mc = mf.GetComponent<MeshCollider>(); if (mc && mc.sharedMesh == m) mc.sharedMesh = nueva;
        }
        int cajas = 0;
        foreach (var bc in Object.FindObjectsByType<BoxCollider>(FindObjectsSortMode.None))
        {
            if (bc.transform.IsChildOf(sala.transform)) continue;
            var b = bc.bounds;
            if (b.max.z < muro - .15f || b.min.z > muro + .15f || b.size.z > .5f || b.max.x <= HuecoX0 || b.min.x >= HuecoX1 || b.min.y > HuecoAlto || b.size.y < .5f) continue;
            foreach (var (a, c) in new[] { (b.min.x, HuecoX0), (HuecoX1, b.max.x) })
            {
                if (c - a < .01f) continue;
                var go = new GameObject("MuroSala0_" + muro + (a < HuecoX0 ? "I" : "D"));
                go.transform.SetParent(bc.transform.parent, true); go.transform.position = Vector3.zero;
                var nb = go.AddComponent<BoxCollider>();
                nb.center = go.transform.InverseTransformPoint(new Vector3((a + c) / 2, b.center.y, b.center.z));
                nb.size = new Vector3(c - a, b.size.y, b.size.z);
            }
            Object.DestroyImmediate(bc); cajas++;
        }
        Debug.Log("Sala0: muro z=" + muro + " abierto, " + caras + " triángulos recortados, " + cajas + " colisiones partidas");
        if (caras == 0) Debug.Log("Sala0: el muro z=" + muro + " ya estaba abierto");
    }

    static void Remates(GameObject sala)
    {
        var papel = AssetDatabase.LoadAssetAtPath<Material>(DIR + "Materiales/ParedAmarilla.mat");
        foreach (var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
            if (!r.transform.IsChildOf(sala.transform) && r.sharedMaterial && r.sharedMaterial.name.StartsWith("Papel")) { papel = r.sharedMaterial; break; }
        void Caja(string n, Vector3 a, Vector3 b)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube); go.name = n; go.transform.SetParent(sala.transform, true);
            go.transform.position = (a + b) / 2; go.transform.localScale = b - a;
            go.GetComponent<MeshRenderer>().sharedMaterial = papel;
            GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic);
        }
        Caja("Sala0_JambaI2", new Vector3(HuecoX0 - .1f, 0, 1.915f), new Vector3(HuecoX0, 2.69f, 2.085f));
        Caja("Sala0_JambaD2", new Vector3(HuecoX1, 0, 1.915f), new Vector3(HuecoX1 + .1f, 2.69f, 2.085f));
        Caja("Sala0_Dintel2", new Vector3(HuecoX0, HuecoAlto - .02f, 1.915f), new Vector3(HuecoX1, 2.69f, 2.085f));
    }

    struct V { public Vector3 p, n; public Vector4 t; public Vector2 u0, u1; public Color c; }
    static V Lerp(V a, V b, float k) => new V { p = Vector3.Lerp(a.p, b.p, k), n = Vector3.Lerp(a.n, b.n, k).normalized, t = Vector4.Lerp(a.t, b.t, k), u0 = Vector2.Lerp(a.u0, b.u0, k), u1 = Vector2.Lerp(a.u1, b.u1, k), c = Color.Lerp(a.c, b.c, k) };

    static Mesh Recortar(Mesh m, Transform tr, ref int caras)
    {
        var pos = m.vertices; var nor = m.normals; var tan = m.tangents; var uv0 = m.uv; var uv1 = m.uv2; var col = m.colors;
        V Leer(int i) => new V { p = pos[i], n = nor.Length > 0 ? nor[i] : Vector3.up, t = tan.Length > 0 ? tan[i] : Vector4.zero, u0 = uv0.Length > 0 ? uv0[i] : Vector2.zero, u1 = uv1.Length > 0 ? uv1[i] : Vector2.zero, c = col.Length > 0 ? col[i] : Color.white };
        var vs = Enumerable.Range(0, pos.Length).Select(Leer).ToList();
        var subs = new List<List<int>>(); bool cambio = false;
        for (int s = 0; s < m.subMeshCount; s++)
        {
            var tri = m.GetTriangles(s); var res = new List<int>();
            for (int i = 0; i < tri.Length; i += 3)
            {
                var w = new[] { tr.TransformPoint(pos[tri[i]]), tr.TransformPoint(pos[tri[i + 1]]), tr.TransformPoint(pos[tri[i + 2]]) };
                bool enMuro = w.All(q => Mathf.Abs(q.z - muro) < .13f) && w.Max(q => q.x) > HuecoX0 && w.Min(q => q.x) < HuecoX1 && w.Min(q => q.y) < HuecoAlto - .02f;
                if (!enMuro) { res.Add(tri[i]); res.Add(tri[i + 1]); res.Add(tri[i + 2]); continue; }
                cambio = true; caras++;
                var poli = new List<V> { vs[tri[i]], vs[tri[i + 1]], vs[tri[i + 2]] };
                // Conservar lo que queda fuera del hueco: a la izquierda, a la derecha y por encima.
                foreach (var trozo in new[] { Cortar(poli, tr, q => HuecoX0 - q.x), Cortar(poli, tr, q => q.x - HuecoX1),
                                              Cortar(Cortar(Cortar(poli, tr, q => q.x - HuecoX0), tr, q => HuecoX1 - q.x), tr, q => q.y - HuecoAlto) })
                {
                    if (trozo.Count < 3) continue;
                    int b0 = vs.Count; vs.AddRange(trozo);
                    for (int k = 1; k + 1 < trozo.Count; k++) { res.Add(b0); res.Add(b0 + k); res.Add(b0 + k + 1); }
                }
            }
            subs.Add(res);
        }
        if (!cambio) return null;
        var nm = new Mesh { name = m.name + "_Hueco", indexFormat = vs.Count > 65000 ? IndexFormat.UInt32 : m.indexFormat };
        nm.SetVertices(vs.Select(v => v.p).ToList());
        if (nor.Length > 0) nm.SetNormals(vs.Select(v => v.n).ToList());
        if (tan.Length > 0) nm.SetTangents(vs.Select(v => v.t).ToList());
        if (uv0.Length > 0) nm.SetUVs(0, vs.Select(v => v.u0).ToList());
        if (uv1.Length > 0) nm.SetUVs(1, vs.Select(v => v.u1).ToList());
        if (col.Length > 0) nm.SetColors(vs.Select(v => v.c).ToList());
        nm.subMeshCount = subs.Count;
        for (int s = 0; s < subs.Count; s++) nm.SetTriangles(subs[s], s);
        nm.RecalculateBounds();
        return nm;
    }

    // Sutherland–Hodgman contra un semiplano: se conserva donde f(punto del mundo) >= 0.
    static List<V> Cortar(List<V> poli, Transform tr, System.Func<Vector3, float> f)
    {
        var r = new List<V>();
        for (int i = 0; i < poli.Count; i++)
        {
            var a = poli[i]; var b = poli[(i + 1) % poli.Count];
            float fa = f(tr.TransformPoint(a.p)), fb = f(tr.TransformPoint(b.p));
            if (fa >= 0) r.Add(a);
            if ((fa >= 0) != (fb >= 0)) r.Add(Lerp(a, b, fa / (fa - fb)));
        }
        return r;
    }

    static void Luces(Transform sala)
    {
        Light L(string n, LightType t, Vector3 p, Vector3 mira, Color c, float i, float rango, float angulo, bool sombra)
        {
            var go = new GameObject(n); go.transform.SetParent(sala, false); go.transform.position = p;
            if (mira != p) go.transform.rotation = Quaternion.LookRotation(mira - p);
            var l = go.AddComponent<Light>(); l.type = t; l.color = c; l.intensity = i; l.range = rango;
            l.lightmapBakeType = LightmapBakeType.Realtime;
            if (t == LightType.Spot) { l.spotAngle = angulo; l.innerSpotAngle = angulo * .45f; }
            l.shadows = sombra ? LightShadows.Soft : LightShadows.None;
            go.AddComponent<UniversalAdditionalLightData>();
            return l;
        }
        var azul = new Color(.3f, .55f, 1f);
        // URP en Forward: hasta 4 luces adicionales por objeto; la sala va por trozos de 3,5 m.
        var calida = new Color(1f, .74f, .46f);
        L("Sala0_Fachada", LightType.Spot, U(36, -10.2f, 7.6f), U(36, -1.8f, 3.0f), new Color(.45f, .62f, 1f), 50f, 30, 115, true);
        L("Sala0_Derrame", LightType.Spot, U(36, -.6f, 2.3f), U(36, -6, 0), new Color(1f, .74f, .3f), 26f, 14, 115, true);
        foreach (var (x, y) in new[] { (-2.6f, -9.4f), (2.6f, -9.4f), (-2.6f, -4.6f), (2.6f, -4.6f) })
            L("Sala0_Colgante", LightType.Point, U(36 + x, y - 1.7f, 4.42f), U(36 + x, y - 1.7f, 4.42f), calida, 34f, 13, 0, false);
        foreach (var (x, y) in new[] { (6.45f, -12.2f), (6.45f, -6.6f), (-6.45f, -12.2f), (-6.45f, -3.0f) })
            L("Sala0_Aplique", LightType.Point, U(36 + x, y - 1.7f, 2.5f), U(36 + x, y - 1.7f, 2.5f), calida, 4f, 6, 0, false);
        L("Sala0_Tablero", LightType.Point, U(36 - 3.45f, -5.8f - 1.7f, 2.2f), U(36 - 3.45f, -7.5f, 2.2f), new Color(.55f, .75f, 1f), 2.5f, 3.5f, 0, false);
    }

    // Capturas del motor (no son renders de Blender) para revisar la sala montada.
    [MenuItem("Cartografo/Sala 0/Capturas")]
    public static void Capturas()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var cam = Object.FindFirstObjectByType<Explorador15>().GetComponentInChildren<Camera>();
        Directory.CreateDirectory("Prueba/Sala0");
        foreach (var (n, p, mira) in new[] {
            ("Inicio", U(36, -11.3f, 1.61f), U(36, -1.7f, 2.4f)),
            ("Puerta", U(36, -4.2f, 1.61f), U(36, 4, 1.4f)),
            ("Mesa", U(36.6f, -14.5f, 1.6f), U(41f, -10.3f, .8f)),
            ("Tablero", U(33.7f, -8.1f, 1.6f), U(31.7f, -6.9f, 1.25f)),
            ("Vuelta", U(36, 5.5f, 1.61f), U(36, -6, 1.4f)) })
        {
            cam.transform.SetPositionAndRotation(p, Quaternion.LookRotation(mira - p));
            var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            cam.targetTexture = rt; cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); tex.Apply();
            File.WriteAllBytes("Prueba/Sala0/" + n + ".png", tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null; Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
        }
        Debug.Log("Sala0: capturas en Prueba/Sala0");
    }
    public static void MontarCapturarYCompilar() { Montar(); Capturas(); Backrooms15.Compilar(); }
}
