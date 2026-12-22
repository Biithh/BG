using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

// Atrezo del Nivel 0 (Blender/Revision15/Atrezo/colocar.py -> Assets/Backrooms15/Atrezo).
// Se puede repetir: solo sustituye el objeto raíz "Atrezo15" de la escena.
public static class AtrezoMontaje
{
    const string DIR = "Assets/Backrooms15/Atrezo/", ESCENA = "Assets/Scenes/Backrooms15.unity";
    [System.Serializable] public class Puesto { public string id; public float[] min, max; public bool solido; }
    [System.Serializable] public class Vista { public string id; public float[] ojo, mira; }
    [System.Serializable] public class Datos { public Puesto[] puestos; public Vista[] vistas; }
    static Vector3 U(float[] v) => new Vector3(v[0], v[2], v[1]);
    static Datos Leer() => JsonUtility.FromJson<Datos>(File.ReadAllText(DIR + "atrezo.json"));

    static Texture2D Tex(string n, bool color, bool normal)
    {
        var ti = AssetImporter.GetAtPath(DIR + n) as TextureImporter; if (!ti) return null;
        var tipo = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
        if (ti.textureType != tipo || ti.sRGBTexture != color || ti.anisoLevel != 4)
        { ti.textureType = tipo; ti.sRGBTexture = color; ti.anisoLevel = 4; ti.mipmapEnabled = true; ti.SaveAndReimport(); }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(DIR + n);
    }
    static Dictionary<string, Material> Materiales()
    {
        Directory.CreateDirectory(DIR + "Materiales"); var r = new Dictionary<string, Material>(); var lit = Shader.Find("Universal Render Pipeline/Lit");
        foreach (var f in Directory.GetFiles(DIR, "*_diff_2k.jpg"))
        {
            var b = Path.GetFileName(f).Replace("_diff_2k.jpg", ""); var ruta = DIR + "Materiales/AT_" + b + ".mat";
            var dif = Tex(b + "_diff_2k.jpg", true, false); var nor = Tex(b + "_nor_gl_2k.jpg", false, true); var ms = Tex(b + "_ms.png", false, false);
            if (!nor || !ms) throw new System.Exception("Atrezo: faltan texturas de " + b);
            var m = AssetDatabase.LoadAssetAtPath<Material>(ruta); if (!m) { m = new Material(lit); AssetDatabase.CreateAsset(m, ruta); }
            m.SetTexture("_BaseMap", dif); m.SetTexture("_BumpMap", nor); m.EnableKeyword("_NORMALMAP");
            m.SetTexture("_MetallicGlossMap", ms); m.SetFloat("_Metallic", 1); m.SetFloat("_Smoothness", 1); m.EnableKeyword("_METALLICSPECGLOSSMAP");
            m.SetTexture("_OcclusionMap", ms); m.EnableKeyword("_OCCLUSIONMAP");
            if (b.EndsWith("_glass"))
            {
                m.SetColor("_BaseColor", new Color(1, 1, 1, .3f)); m.SetFloat("_Surface", 1); m.SetFloat("_ZWrite", 0); m.SetFloat("_SrcBlend", (float)BlendMode.One); m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
                m.SetOverrideTag("RenderType", "Transparent"); m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); m.EnableKeyword("_ALPHAPREMULTIPLY_ON"); m.renderQueue = (int)RenderQueue.Transparent;
            }
            EditorUtility.SetDirty(m); r["AT_" + b] = m;
        }
        AssetDatabase.SaveAssets(); return r;
    }
    public static void Montar()
    {
        AssetDatabase.Refresh(); var mats = Materiales(); var d = Leer();
        var mi = (ModelImporter)AssetImporter.GetAtPath(DIR + "Atrezo15.fbx");
        mi.globalScale = 1; mi.useFileScale = true; mi.bakeAxisConversion = true; mi.animationType = ModelImporterAnimationType.None; mi.importAnimation = false; mi.importCameras = false; mi.importLights = false;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription; mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
        foreach (var kv in mats) mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), kv.Key), kv.Value);
        mi.SaveAndReimport();
        var esc = EditorSceneManager.OpenScene(ESCENA);
        foreach (var g in esc.GetRootGameObjects().Where(g => g.name == "Atrezo15")) Object.DestroyImmediate(g);
        var raiz = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(DIR + "Atrezo15.fbx")); raiz.name = "Atrezo15";
        var rs = raiz.GetComponentsInChildren<MeshRenderer>();
        if (rs.Length != d.puestos.Length) throw new System.Exception("Atrezo: " + rs.Length + " mallas y " + d.puestos.Length + " puestos");
        var col = new GameObject("Colisiones"); col.transform.SetParent(raiz.transform, false);
        foreach (var p in d.puestos)
        {
            var r = rs.Single(x => x.name == "AT_" + p.id); var a = U(p.min); var b = U(p.max);
            if (Vector3.Distance(r.bounds.min, a) > .03f || Vector3.Distance(r.bounds.max, b) > .03f) throw new System.Exception("Atrezo fuera de sitio: " + p.id + " " + r.bounds + " / " + a + b);
            foreach (var m in r.sharedMaterials) if (!mats.ContainsValue(m)) throw new System.Exception("Atrezo: material sin asignar en " + p.id);
            r.lightProbeUsage = LightProbeUsage.BlendProbes; r.shadowCastingMode = ShadowCastingMode.On;
            if (!p.solido) continue;
            var c = new GameObject("Col_" + p.id).AddComponent<BoxCollider>(); c.transform.SetParent(col.transform, false); c.transform.position = (a + b) / 2; c.size = b - a;
        }
        Medir(raiz, rs);
        EditorSceneManager.SaveScene(esc); Debug.Log("ATREZO montado: " + rs.Length + " puestos, " + rs.Sum(r => r.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3) + " triángulos");
    }
    // Fotografía en HDR lo que rodea a cada objeto (oculto) y lo proyecta a armónicos esféricos.
    static void Medir(GameObject raiz, MeshRenderer[] rs)
    {
        const int N = 32; var puntos = rs.Select(r => { var c = r.bounds.center; c.y = Mathf.Max(c.y, .35f); return c; }).ToArray();
        raiz.SetActive(false);
        var cam = new GameObject("tmp").AddComponent<Camera>(); cam.fieldOfView = 90; cam.aspect = 1; cam.nearClipPlane = .02f; cam.farClipPlane = 80; cam.allowHDR = true; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black;
        cam.gameObject.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>().renderPostProcessing = false;
        var rt = new RenderTexture(N, N, 24, RenderTextureFormat.ARGBHalf, RenderTextureReadWrite.Linear); cam.targetTexture = rt; var t = new Texture2D(N, N, TextureFormat.RGBAHalf, false, true);
        var giros = new[] { Quaternion.identity, Quaternion.Euler(0, 90, 0), Quaternion.Euler(0, 180, 0), Quaternion.Euler(0, 270, 0), Quaternion.Euler(-90, 0, 0), Quaternion.Euler(90, 0, 0) };
        var res = new List<SphericalHarmonicsL2>();
        foreach (var p in puntos)
        {
            var s = new SphericalHarmonicsL2();
            foreach (var q in giros)
            {
                cam.transform.SetPositionAndRotation(p, q); cam.Render(); RenderTexture.active = rt; t.ReadPixels(new Rect(0, 0, N, N), 0, 0); t.Apply(); var px = t.GetPixels();
                for (int i = 0; i < px.Length; i++)
                {
                    float u = (i % N + .5f) / N * 2 - 1, v = (i / N + .5f) / N * 2 - 1; var d = new Vector3(u, v, 1); float w = 4f / (N * N) / Mathf.Pow(d.sqrMagnitude, 1.5f);
                    var c = px[i]; c.a = 1; s.AddDirectionalLight(q * d.normalized, c, w / Mathf.PI);
                }
            }
            res.Add(s);
        }
        RenderTexture.active = null; cam.targetTexture = null; Object.DestroyImmediate(cam.gameObject); Object.DestroyImmediate(rt); Object.DestroyImmediate(t); raiz.SetActive(true);
        for (int k = 0; k < rs.Length; k++)
        {
            var l = rs[k].gameObject.AddComponent<LuzAtrezo>(); for (int c = 0; c < 3; c++) for (int i = 0; i < 9; i++) l.sh[c * 9 + i] = res[k][c, i];
            l.Aplicar(); Debug.Log("ATREZO luz " + rs[k].name + " " + res[k][0, 0].ToString("0.000") + " " + res[k][1, 0].ToString("0.000") + " " + res[k][2, 0].ToString("0.000"));
        }
    }
    // Capturas del motor (no son renders de Blender) desde las mismas vistas.
    public static void Capturas()
    {
        EditorSceneManager.OpenScene(ESCENA); Directory.CreateDirectory("Prueba/Atrezo");
        var cam = Object.FindFirstObjectByType<Explorador15>().GetComponentInChildren<Camera>(); cam.fieldOfView = 55;
        foreach (var v in Leer().vistas)
        {
            cam.transform.SetPositionAndRotation(U(v.ojo), Quaternion.LookRotation(U(v.mira) - U(v.ojo)));
            var rt = new RenderTexture(960, 540, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
            var t = new Texture2D(960, 540, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 960, 540), 0, 0); t.Apply(); File.WriteAllBytes("Prueba/Atrezo/" + v.id + ".png", t.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null; Object.DestroyImmediate(rt); Object.DestroyImmediate(t);
        }
        Debug.Log("ATREZO capturas");
    }
    public static void MontarYCapturar() { Montar(); Capturas(); }
    public static void MontarCapturarYCompilar() { Montar(); Capturas(); Compilar(); }
    // Carpeta propia para no chocar con otra partida abierta en Build/Backrooms15.
    public static void Compilar()
    {
        var r = BuildPipeline.BuildPlayer(new[] { ESCENA }, "Build/Atrezo15/Cartografo.exe", BuildTarget.StandaloneWindows64, BuildOptions.None);
        Debug.Log("ATREZO compilación " + r.summary.result); if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) throw new System.Exception("Compilación fallida");
    }
}
