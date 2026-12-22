using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// Mesa de trabajo de la Sala 0 (Blender/Sala0/mesa.py -> mesa_juego.py -> Assets/Sala0/Mesa).
// La llama Sala0Montaje al montar la sala: importa texturas, crea materiales y coloca el modelo y la luz del flexo.
public static class MesaMontaje
{
    const string DIR = "Assets/Sala0/Mesa/";
    [System.Serializable] class Datos { public float[] bombilla, eje; }
    static Vector3 U(float[] v) => new Vector3(v[0], v[2], v[1]);

    static Texture2D Tex(string n, bool color = true, bool normal = false, int max = 4096)
    {
        var ti = (TextureImporter)AssetImporter.GetAtPath(DIR + n);
        if (!ti) throw new System.Exception("Mesa: falta " + n);
        var tipo = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
        if (ti.textureType != tipo || ti.sRGBTexture != (color && !normal) || ti.maxTextureSize != max || ti.anisoLevel != 8)
        {
            ti.textureType = tipo; ti.sRGBTexture = color && !normal; ti.maxTextureSize = max; ti.anisoLevel = 8; ti.mipmapEnabled = true;
            ti.npotScale = TextureImporterNPOTScale.ToNearest; ti.textureCompression = TextureImporterCompression.CompressedHQ; ti.SaveAndReimport();
        }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(DIR + n);
    }

    static Material Mat(string n, Color c, float liso, float metal = 0, Texture2D baseMap = null, Texture2D normal = null, Texture2D ms = null, Texture2D emi = null, Color? brillo = null)
    {
        Directory.CreateDirectory(DIR + "Materiales");
        var ruta = DIR + "Materiales/" + n + ".mat"; var lit = Shader.Find("Universal Render Pipeline/Lit");
        var m = AssetDatabase.LoadAssetAtPath<Material>(ruta);
        if (!m) { m = new Material(lit); AssetDatabase.CreateAsset(m, ruta); }
        m.shader = lit; m.SetColor("_BaseColor", c); m.SetTexture("_BaseMap", baseMap); m.SetFloat("_Metallic", ms ? 1 : metal); m.SetFloat("_Smoothness", ms ? 1 : liso);
        m.SetTexture("_BumpMap", normal); m.SetFloat("_BumpScale", 1); CoreUtils.SetKeyword(m, "_NORMALMAP", normal);
        m.SetTexture("_MetallicGlossMap", ms); m.SetFloat("_SmoothnessTextureChannel", 0); CoreUtils.SetKeyword(m, "_METALLICSPECGLOSSMAP", ms);
        m.SetTexture("_OcclusionMap", ms); m.SetFloat("_OcclusionStrength", 1); CoreUtils.SetKeyword(m, "_OCCLUSIONMAP", ms);
        // Sin esta marca URP apaga _EMISSION al guardar el material.
        bool e = brillo.HasValue; m.globalIlluminationFlags = e ? MaterialGlobalIlluminationFlags.RealtimeEmissive : MaterialGlobalIlluminationFlags.EmissiveIsBlack;
        m.SetTexture("_EmissionMap", emi); m.SetColor("_EmissionColor", e ? brillo.Value : Color.black); CoreUtils.SetKeyword(m, "_EMISSION", e);
        EditorUtility.SetDirty(m); return m;
    }

    static Dictionary<string, Material> Materiales()
    {
        var r = new Dictionary<string, Material>(); var B = Color.white;
        foreach (var a in new[] { "Osciloscopio", "Medidor", "Generador" })
        {
            var n = "Mesa_" + a;
            r[n + "_Cuerpo"] = Mat(n + "_Cuerpo", B, 1, 1, Tex(n + "_diff.jpg"), Tex(n + "_nor.jpg", false, true), Tex(n + "_ms.png", false, false, 2048));
        }
        foreach (var a in new[] { "metal_office_desk", "classic_laptop", "desk_lamp_arm_01" })
            r[a] = Mat(a, B, 1, 1, Tex(a + "_diff_4k.jpg"), Tex(a + "_nor_gl_4k.jpg", false, true), Tex(a + "_ms.png", false, false, 2048));
        r["desk_lamp_arm_01_light"] = Mat("desk_lamp_arm_01_light", B, .6f, 0, null, null, null, null, new Color(1f, .80f, .52f) * 5f);
        foreach (var (n, t, s) in new[] { ("PanelOsciloscopio", "panel_osc", .5f), ("PanelMedidor", "panel_med", .55f), ("PanelGenerador", "panel_gen", .52f),
            ("EsferaA", "esfera_a", .35f), ("EsferaB", "esfera_b", .35f), ("EtiquetaCal", "et_cal", .45f), ("EtiquetaInv", "et_inv", .6f), ("CintaRotulada", "et_cinta", .65f) })
            r[n] = Mat(n, B, s, 0, Tex(t + ".png"));
        foreach (var (n, t, s, k) in new[] { ("TuboOsciloscopio", "crt", .93f, 1.5f), ("VisorGenerador", "vfd", .93f, 1.6f), ("PantallaPortatil", "portatil", .68f, .95f) })
            r[n] = Mat(n, new Color(.012f, .016f, .015f), s, 0, null, null, null, Tex(t + ".png"), B * k);
        r["LedRojo"] = Mat("LedRojo", new Color(.3f, .01f, .01f), .8f, 0, null, null, null, null, new Color(2.6f, .12f, .05f));
        r["LedVerde"] = Mat("LedVerde", new Color(.02f, .2f, .05f), .8f, 0, null, null, null, null, new Color(.25f, 2.2f, .5f));
        r["LedApagado"] = Mat("LedApagado", new Color(.33f, .21f, .11f), .8f);
        r["CableNegro"] = Mat("CableNegro", new Color(.13f, .13f, .13f), .45f);
        var g = Mat("CristalFino", new Color(1, 1, 1, .04f), .96f); r["CristalFino"] = g;
        g.SetFloat("_Surface", 1); g.SetFloat("_Blend", 0); g.SetFloat("_ZWrite", 0); g.SetFloat("_SrcBlend", (float)BlendMode.One); g.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
        g.SetFloat("_BlendModePreserveSpecular", 1); g.SetOverrideTag("RenderType", "Transparent"); g.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); g.EnableKeyword("_ALPHAPREMULTIPLY_ON"); g.renderQueue = (int)RenderQueue.Transparent;
        AssetDatabase.SaveAssets(); return r;
    }

    public static void Montar(Transform sala)
    {
        AssetDatabase.Refresh();
        var mats = Materiales();      // antes que el importador: reimportar texturas descarta sus cambios sin guardar
        var mi = (ModelImporter)AssetImporter.GetAtPath(DIR + "Mesa.fbx");
        mi.globalScale = 1; mi.useFileScale = true; mi.bakeAxisConversion = true; mi.animationType = ModelImporterAnimationType.None; mi.importAnimation = false;
        mi.importCameras = false; mi.importLights = false; mi.isReadable = true; mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription; mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
        foreach (var kv in mats) mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), kv.Key), kv.Value);
        mi.SaveAndReimport();
        var mesa = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(DIR + "Mesa.fbx")); mesa.name = "Mesa"; mesa.transform.SetParent(sala, true);
        int tri = 0;
        foreach (var r in mesa.GetComponentsInChildren<MeshRenderer>())
        {
            tri += r.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3;
            foreach (var m in r.sharedMaterials) if (!m || !mats.ContainsValue(m)) throw new System.Exception("Mesa: material sin asignar en " + r.name + ": " + (m ? m.name : "ninguno"));
            Debug.Log("Mesa: " + r.name + " " + r.bounds.min.ToString("0.00") + " " + r.bounds.max.ToString("0.00"));
        }
        var bb = mesa.GetComponentInChildren<Renderer>().bounds;
        if (Vector3.Distance(bb.center, new Vector3(41.6f, .6f, -4.3f)) > 2) throw new System.Exception("Mesa fuera de sitio: " + bb.center);
        Debug.Log("Mesa: montada, " + tri + " triángulos");
    }

    public static void Flexo(Transform sala)
    {
        var d = JsonUtility.FromJson<Datos>(File.ReadAllText(DIR + "mesa.json"));
        var go = new GameObject("Sala0_Flexo"); go.transform.SetParent(sala, false); go.transform.SetPositionAndRotation(U(d.bombilla), Quaternion.LookRotation(U(d.eje)));
        var l = go.AddComponent<Light>(); l.type = LightType.Spot; l.spotAngle = 118; l.innerSpotAngle = 50; l.color = new Color(1f, .76f, .48f); l.intensity = .5f; l.range = 3.5f;
        l.lightmapBakeType = LightmapBakeType.Realtime; l.shadows = LightShadows.Soft; l.shadowNearPlane = .1f; go.AddComponent<UniversalAdditionalLightData>();
        // Sonda propia: los mandos y conectores reflejan la mesa iluminada (se captura una vez al empezar).
        var s = new GameObject("Sala0_ReflejosMesa"); s.transform.SetParent(sala, false); s.transform.position = new Vector3(40.75f, 1.35f, -4.3f);
        var rp = s.AddComponent<ReflectionProbe>(); rp.mode = ReflectionProbeMode.Realtime; rp.refreshMode = ReflectionProbeRefreshMode.OnAwake; rp.timeSlicingMode = ReflectionProbeTimeSlicingMode.AllFacesAtOnce;
        rp.resolution = 128; rp.importance = 5; rp.nearClipPlane = .05f; rp.center = new Vector3(.75f, -.4f, 0); rp.size = new Vector3(2.4f, 2.2f, 2.8f); rp.blendDistance = .2f; rp.intensity = 1.6f;
    }

    // Capturas del motor (no son renders de Blender), desde las mismas vistas que mesa.py.
    public static void Capturas()
    {
        EditorSceneManager.OpenScene("Assets/Scenes/Backrooms15.unity");
        var cam = Object.FindFirstObjectByType<Explorador15>().GetComponentInChildren<Camera>(); float fov = cam.fieldOfView, cerca = cam.nearClipPlane; cam.nearClipPlane = .05f;
        foreach (var rp in Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None)) if (rp.mode == ReflectionProbeMode.Realtime) rp.RenderProbe();      // en el juego lo hace OnAwake
        Vector3 P(float x, float y, float z) => new Vector3(x + 36, z, y - 1.7f);
        foreach (var (n, p, m, f) in new[] {
            ("Mesa_General", P(3.35f, -4.35f, 1.62f), P(5.52f, -2.58f, .84f), 40f), ("Mesa_Osciloscopio", P(4.5f, -3.42f, 1.12f), P(5.28f, -3.215f, .885f), 33f),
            ("Mesa_Aparatos", P(4.42f, -2.2f, 1.14f), P(5.27f, -1.95f, .925f), 34f), ("Mesa_Portatil", P(4.72f, -2.9f, 1.24f), P(5.5f, -2.69f, .9f), 36f),
            ("Mesa_Trasera", P(6.8f, -3.75f, 1.45f), P(5.95f, -2.35f, .78f), 55f), ("Mesa_Jugador", P(3.6f, -2.9f, 1.61f), P(5.6f, -2.6f, .9f), fov) })
        {
            cam.transform.SetPositionAndRotation(p, Quaternion.LookRotation(m - p)); cam.fieldOfView = f;
            var rt = new RenderTexture(1600, 1000, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
            var t = new Texture2D(1600, 1000, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 1600, 1000), 0, 0); t.Apply(); File.WriteAllBytes("Prueba/Sala0/" + n + ".png", t.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null; Object.DestroyImmediate(rt); Object.DestroyImmediate(t);
        }
        cam.fieldOfView = fov; cam.nearClipPlane = cerca;
    }
    public static void MontarYCapturar() { Sala0Montaje.Montar(); Sala0Montaje.Capturas(); Capturas(); }
}
