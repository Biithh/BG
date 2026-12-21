using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// Revisión 13: monta en Unity los Backrooms exportados desde Blender
// (Blender/Revision13/backrooms.py -- unity) y hornea su iluminación.
public static class Backrooms13
{
    const string DIR = "Assets/Backrooms13/";
    const string ESCENA = "Assets/Scenes/Backrooms13.unity";
    const float K = .12f;        // calibración de las potencias de Blender (vatios -> unidades de Unity)
    static Vector3 sgn = new Vector3(1, 1, 1);   // comprobado: Blender (x, y, z) -> Unity (x, z, y)

    [MenuItem("Cartografo/Backrooms 13/Abrir")]
    public static void Abrir() { if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) EditorSceneManager.OpenScene(ESCENA); }

    // Blender (x, y, z) con Z arriba -> Unity con Y arriba
    static Vector3 U(IList<object> v) => new Vector3(sgn.x * F(v[0]), F(v[2]), sgn.z * F(v[1]));
    static float F(object o) => Convert.ToSingle(o, CultureInfo.InvariantCulture);
    static Color C3(object o, float a = 1) { var l = (IList<object>)o; return new Color(F(l[0]), F(l[1]), F(l[2]), a); }

    static Dictionary<string, object> Nivel() => (Dictionary<string, object>)Json.Parse(File.ReadAllText(DIR + "Nivel13.json"));

    [MenuItem("Cartografo/Backrooms 13/1 Preparar importación")]
    public static void Importar()
    {
        var nivel = Nivel();
        var mats = (List<object>)nivel["materials"];
        AssetDatabase.StartAssetEditing();
        try
        {
            foreach (Dictionary<string, object> m in mats)
            {
                void Tex(string key, Action<TextureImporter> set)
                {
                    if (!m.ContainsKey(key)) return;
                    var ti = AssetImporter.GetAtPath(DIR + "Texturas/" + m[key]) as TextureImporter;
                    if (!ti) { Debug.LogWarning("Falta " + m[key]); return; }
                    ti.maxTextureSize = 2048; ti.anisoLevel = 8; ti.mipmapEnabled = true;
                    ti.textureCompression = TextureImporterCompression.CompressedHQ;
                    set(ti); ti.SaveAndReimport();
                }
                Tex("base", t => { t.textureType = TextureImporterType.Default; t.sRGBTexture = true; });
                Tex("cutout", t => { t.textureType = TextureImporterType.Default; t.sRGBTexture = true; t.alphaSource = TextureImporterAlphaSource.FromInput; });
                Tex("normal", t => { t.textureType = TextureImporterType.NormalMap; });
                Tex("height", t => { t.textureType = TextureImporterType.NormalMap; t.convertToNormalmap = true; t.heightmapScale = .025f; t.normalmapFilter = TextureImporterNormalFilter.Sobel; });
                Tex("ms", t => { t.textureType = TextureImporterType.Default; t.sRGBTexture = false; t.alphaSource = TextureImporterAlphaSource.FromInput; });
                Tex("ao", t => { t.textureType = TextureImporterType.Default; t.sRGBTexture = false; });
            }
            foreach (var f in Directory.GetFiles(DIR + "Audio", "*.wav"))
            {
                var ai = AssetImporter.GetAtPath(f.Replace('\\', '/')) as AudioImporter;
                if (!ai) continue;
                var s = ai.defaultSampleSettings; s.loadType = AudioClipLoadType.CompressedInMemory; s.compressionFormat = AudioCompressionFormat.Vorbis; s.quality = .7f;
                ai.defaultSampleSettings = s; ai.SaveAndReimport();
            }
        }
        finally { AssetDatabase.StopAssetEditing(); }
        var porNombre = Materiales();
        // modelo: UV de lightmap, ejes de Blender y materiales propios
        var mi = (ModelImporter)AssetImporter.GetAtPath(DIR + "Backrooms13.fbx");
        mi.globalScale = 1; mi.useFileScale = true; mi.bakeAxisConversion = true;
        mi.importCameras = false; mi.importLights = false; mi.importVisibility = false; mi.importBlendShapes = false;
        mi.animationType = ModelImporterAnimationType.None; mi.importAnimation = false;
        mi.importNormals = ModelImporterNormals.Import; mi.importTangents = ModelImporterTangents.CalculateMikk;
        mi.meshCompression = ModelImporterMeshCompression.Off; mi.isReadable = false;
        mi.generateSecondaryUV = true; mi.secondaryUVMarginMethod = ModelImporterSecondaryUVMarginMethod.Calculate;
        mi.secondaryUVMinLightmapResolution = 12; mi.secondaryUVMinObjectScale = 1;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportStandard; mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
        foreach (var kv in porNombre) mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), kv.Key), kv.Value);
        mi.SaveAndReimport();
        Debug.Log("Backrooms13: importación preparada, " + porNombre.Count + " materiales");
    }

    // materiales URP Lit a partir de la descripción exportada por Blender
    public static Dictionary<string, Material> Materiales()
    {
        var mats = (List<object>)Nivel()["materials"];
        var lit = Shader.Find("Universal Render Pipeline/Lit");
        var porNombre = new Dictionary<string, Material>();
        foreach (Dictionary<string, object> m in mats)
        {
            string name = (string)m["name"]; string path = DIR + "Materiales/" + name + ".mat";
            Directory.CreateDirectory(DIR + "Materiales");
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat) { mat = new Material(lit); AssetDatabase.CreateAsset(mat, path); }
            mat.shader = lit; mat.shaderKeywords = new string[0];
            Texture2D T(string key) => m.ContainsKey(key) ? AssetDatabase.LoadAssetAtPath<Texture2D>(DIR + "Texturas/" + m[key]) : null;
            float alpha = m.ContainsKey("transparent") ? F(m["transparent"]) : 1;
            mat.SetColor("_BaseColor", C3(m["color"], alpha));
            var b = T("cutout") ?? T("base"); if (b) mat.SetTexture("_BaseMap", b);
            float tile = F(m["tile"]); mat.SetTextureScale("_BaseMap", new Vector2(tile, tile));
            var n = T("normal") ?? T("height");
            if (n) { mat.SetTexture("_BumpMap", n); mat.SetFloat("_BumpScale", 1); mat.EnableKeyword("_NORMALMAP"); }
            var ms = T("ms");
            if (ms) { mat.SetTexture("_MetallicGlossMap", ms); mat.EnableKeyword("_METALLICSPECGLOSSMAP"); mat.SetFloat("_Smoothness", 1); }
            else { mat.SetFloat("_Smoothness", Mathf.Clamp01(1 - F(m["rough"]))); mat.SetFloat("_Metallic", F(m["metal"])); }
            mat.SetFloat("_SmoothnessTextureChannel", 0);
            var ao = T("ao");
            if (ao) { mat.SetTexture("_OcclusionMap", ao); mat.SetFloat("_OcclusionStrength", .8f); mat.EnableKeyword("_OCCLUSIONMAP"); }
            mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            if (m.ContainsKey("emission"))
            {
                mat.SetColor("_EmissionColor", C3(m["emission"])); mat.EnableKeyword("_EMISSION");
                // brilla, pero la luz la ponen las lámparas: «Realtime» no entra en el horneado (no hay GI en tiempo real)
                // y evita que URP quite _EMISSION al reimportar, como hace con «None»
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
            else mat.SetColor("_EmissionColor", Color.black);
            if (alpha < 1)
            {
                mat.SetFloat("_Surface", 1); mat.SetFloat("_Blend", 0); mat.SetFloat("_ZWrite", 0);
                mat.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha); mat.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
                mat.SetFloat("_SrcBlendAlpha", (float)BlendMode.One); mat.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
                mat.SetOverrideTag("RenderType", "Transparent"); mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                mat.renderQueue = (int)RenderQueue.Transparent;
            }
            else
            {
                mat.SetFloat("_Surface", 0); mat.SetFloat("_ZWrite", 1); mat.SetOverrideTag("RenderType", "Opaque");
                mat.SetFloat("_SrcBlend", (float)BlendMode.One); mat.SetFloat("_DstBlend", (float)BlendMode.Zero);
                mat.renderQueue = -1;
            }
            if (m.ContainsKey("cutout")) { mat.SetFloat("_AlphaClip", 1); mat.SetFloat("_Cutoff", .5f); mat.EnableKeyword("_ALPHATEST_ON"); mat.renderQueue = (int)RenderQueue.AlphaTest; }
            mat.SetFloat("_EnvironmentReflections", 1); mat.SetFloat("_SpecularHighlights", 1);
            BaseShaderGUI.SetMaterialKeywords(mat, UnityEditor.Rendering.Universal.ShaderGUI.LitGUI.SetMaterialKeywords);
            if (m.ContainsKey("emission")) { mat.EnableKeyword("_EMISSION"); mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive; }
            EditorUtility.SetDirty(mat); porNombre[name] = mat;
        }
        AssetDatabase.SaveAssets();
        return porNombre;
    }


    [MenuItem("Cartografo/Backrooms 13/2 Montar escena")]
    public static void Montar()
    {
        var nivel = Nivel();
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var model = AssetDatabase.LoadAssetAtPath<GameObject>(DIR + "Backrooms13.fbx");
        var go = (GameObject)PrefabUtility.InstantiatePrefab(model);
        go.name = "Backrooms";
        // comprueba la orientación del FBX: el nivel ocupa x 0..72, y 0..56 en Blender
        var all = go.GetComponentsInChildren<Renderer>();
        var bb = all[0].bounds; foreach (var r in all) bb.Encapsulate(r.bounds);
        sgn = new Vector3(bb.center.x < 0 ? -1 : 1, 1, bb.center.z < 0 ? -1 : 1);
        Debug.Log("Backrooms13: límites " + bb + " signos " + sgn);
        var flags = StaticEditorFlags.ContributeGI | StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic |
                    StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic;
        int tris = 0;
        foreach (var r in all)
        {
            GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags);
            if (r is MeshRenderer mr0) mr0.receiveGI = ReceiveGI.Lightmaps;
            var mf = r.GetComponent<MeshFilter>(); if (mf && mf.sharedMesh) tris += (int)(mf.sharedMesh.GetIndexCount(0) / 3);
            string n = r.gameObject.name;
            bool emisivo = r.sharedMaterials.Any(m => m && m.IsKeywordEnabled("_EMISSION"));
            bool transp = r.sharedMaterials.Any(m => m && m.renderQueue >= 3000);
            if (emisivo || transp) r.shadowCastingMode = ShadowCastingMode.Off;
            if (transp) GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags & ~StaticEditorFlags.ContributeGI);
            var so = new SerializedObject(r);
            float escala = n.StartsWith("Techo") || n.StartsWith("Moqueta") || n.StartsWith("Papel") || n.StartsWith("Suelo") ? .8f :
                           (n.StartsWith("Sofa") || n.StartsWith("Arm") || n.StartsWith("Colchon") || n.StartsWith("cardboard") || n.StartsWith("plastic") ? 1.6f : 1.2f);
            so.FindProperty("m_ScaleInLightmap").floatValue = escala; so.ApplyModifiedPropertiesWithoutUndo();
        }
        // colisiones de cajas
        var colRoot = new GameObject("Colisiones"); GameObject grupo = null; int c = 0;
        foreach (List<object> b in (List<object>)nivel["colliders"])
        {
            if (c++ % 400 == 0) { grupo = new GameObject("Grupo" + c / 400); grupo.transform.SetParent(colRoot.transform); grupo.isStatic = true; }
            var bc = grupo.AddComponent<BoxCollider>();
            bc.center = U(b.GetRange(0, 3)); bc.size = new Vector3(Mathf.Max(F(b[3]), .02f), Mathf.Max(F(b[5]), .02f), Mathf.Max(F(b[4]), .02f));
        }
        // luces horneadas
        var luzRoot = new GameObject("Luces");
        foreach (Dictionary<string, object> l in (List<object>)nivel["lights"])
        {
            var o = new GameObject((string)l["type"] == "AREA" ? "Panel" : "Bombilla"); o.transform.SetParent(luzRoot.transform);
            var li = o.AddComponent<Light>();
            var size = (List<object>)l["size"]; float e = F(l["energy"]);
            li.color = C3(l["color"]); li.lightmapBakeType = LightmapBakeType.Baked; li.shadows = LightShadows.Soft;
            o.transform.position = U((List<object>)l["pos"]);
            if ((string)l["type"] == "AREA")
            {
                li.type = LightType.Rectangle; li.areaSize = new Vector2(F(size[0]), F(size[1]));
                li.intensity = K * e / (Mathf.PI * F(size[0]) * F(size[1]));
                o.transform.rotation = Quaternion.LookRotation(U((List<object>)l["dir"]) - new Vector3(0, 0, 0), U((List<object>)l["up"]));
                li.range = 14;
            }
            else
            {
                li.type = LightType.Point; li.intensity = K * e / (4 * Mathf.PI); li.range = 10; li.shadowRadius = .1f;
            }
        }
        // parpadeos, zumbidos y fuentes de sonido
        var sonRoot = new GameObject("Sonido");
        AudioClip Clip(string n) => AssetDatabase.LoadAssetAtPath<AudioClip>(DIR + "Audio/" + n + ".wav");
        AudioSource Fuente(GameObject o, string clip, float vol, float max)
        {
            var a = o.AddComponent<AudioSource>(); a.clip = Clip(clip); a.loop = true; a.playOnAwake = true; a.volume = vol;
            a.spatialBlend = 1; a.rolloffMode = AudioRolloffMode.Linear; a.minDistance = 1; a.maxDistance = max; a.dopplerLevel = 0; return a;
        }
        int q = 0;
        foreach (Dictionary<string, object> L in (List<object>)nivel["ceiling"])
        {
            string st = (string)L["state"];
            var p = new Vector3(sgn.x * F(L["x"]), F(L["z"]) - .1f, sgn.z * F(L["y"]));
            if (st == "flicker")
            {
                var o = new GameObject("Parpadeo"); o.transform.SetParent(sonRoot.transform); o.transform.position = p + Vector3.down * .15f;
                var li = o.AddComponent<Light>(); li.type = LightType.Point; li.lightmapBakeType = LightmapBakeType.Realtime; li.range = 5;
                li.color = new Color(1, .97f, .78f); li.shadows = LightShadows.None;
                o.AddComponent<Parpadeo>().intensidad = 1.6f; Fuente(o, "Parpadeo", .3f, 7);
            }
            else if (st == "on" && q++ % 3 == 0) { var o = new GameObject("Zumbido"); o.transform.SetParent(sonRoot.transform); o.transform.position = p; Fuente(o, "Fluorescente", .16f, 6); }
        }
        foreach (List<object> pr in (List<object>)nivel["props"])
        {
            string k = (string)pr[0]; var p = new Vector3(sgn.x * F(pr[1]), 1, sgn.z * F(pr[2]));
            var o = new GameObject("Sonido " + k); o.transform.SetParent(sonRoot.transform); o.transform.position = p;
            if (k == "maquina") Fuente(o, "Maquina", .45f, 9);
            else if (k == "tele") Fuente(o, "Television", .3f, 8);
            else if (k == "rejilla") Fuente(o, "Sala", .35f, 10);
        }
        // hallazgos: galería y rincón de casa
        foreach (Dictionary<string, object> r in (List<object>)nivel["rooms"])
        {
            string kind = (string)r["kind"]; if (kind != "casa" && kind != "dormitorio" && kind != "almacen") continue;
            var cells = (List<object>)r["cells"]; float cx = 0, cy = 0;
            foreach (List<object> ce in cells) { cx += F(ce[0]) * 2 + 1; cy += F(ce[1]) * 2 + 1; }
            var o = new GameObject("Hallazgo " + kind); o.transform.SetParent(sonRoot.transform);
            o.transform.position = new Vector3(sgn.x * cx / cells.Count, 1.2f, sgn.z * cy / cells.Count);
            var a = o.AddComponent<AudioSource>(); a.clip = Clip("Descubrimiento"); a.playOnAwake = false; a.loop = false; a.spatialBlend = 0; a.volume = .35f;
            o.AddComponent<Hallazgo>().radio = 3.5f;
        }
        {   // galería alta
            var o = new GameObject("Hallazgo galeria"); o.transform.SetParent(sonRoot.transform);
            o.transform.position = new Vector3(sgn.x * 40, 3.6f, sgn.z * 38);
            var a = o.AddComponent<AudioSource>(); a.clip = Clip("Descubrimiento"); a.playOnAwake = false; a.spatialBlend = 0; a.volume = .35f;
            o.AddComponent<Hallazgo>().radio = 4;
        }
        // sondas de reflejo cada 12 m
        var probeRoot = new GameObject("Reflejos");
        for (float x = 6; x < 72; x += 12)
            for (float y = 6; y < 56; y += 12)
            {
                var o = new GameObject("Sonda"); o.transform.SetParent(probeRoot.transform); o.transform.position = new Vector3(sgn.x * x, 1.5f, sgn.z * y);
                var rp = o.AddComponent<ReflectionProbe>(); rp.mode = ReflectionProbeMode.Baked; rp.size = new Vector3(12.5f, 6, 12.5f);
                rp.boxProjection = true; rp.resolution = 128; rp.hdr = true; rp.clearFlags = ReflectionProbeClearFlags.SolidColor; rp.backgroundColor = Color.black;
            }
        // postprocesado
        var profile = ScriptableObject.CreateInstance<VolumeProfile>();
        AssetDatabase.DeleteAsset(DIR + "Postproceso13.asset"); AssetDatabase.CreateAsset(profile, DIR + "Postproceso13.asset");
        T Add<T>() where T : VolumeComponent { var v = profile.Add<T>(true); AssetDatabase.AddObjectToAsset(v, profile); return v; }
        var tm = Add<Tonemapping>(); tm.mode.value = TonemappingMode.ACES;
        var ca = Add<ColorAdjustments>(); ca.postExposure.value = 0f; ca.contrast.value = 6; ca.saturation.value = -6;
        var wb = Add<WhiteBalance>(); wb.temperature.value = 4; wb.tint.value = -3;
        var bl = Add<Bloom>(); bl.threshold.value = 1.1f; bl.intensity.value = .45f; bl.scatter.value = .7f; bl.highQualityFiltering.value = true;
        var vg = Add<Vignette>(); vg.intensity.value = .3f; vg.smoothness.value = .45f;
        var fg = Add<FilmGrain>(); fg.type.value = FilmGrainLookup.Medium2; fg.intensity.value = .22f; fg.response.value = .75f;
        var cab = Add<ChromaticAberration>(); cab.intensity.value = .07f;
        var ld = Add<LensDistortion>(); ld.intensity.value = -.06f;
        var vol = new GameObject("Postprocesado").AddComponent<Volume>(); vol.isGlobal = true; vol.sharedProfile = profile;
        // jugador
        var spawn = (List<object>)nivel["spawn"];
        var player = new GameObject("Jugador"); player.transform.position = U(spawn) + Vector3.up * .05f;
        player.transform.rotation = Quaternion.Euler(0, sgn.x < 0 ? 180 : 0, 0);
        var cc = player.AddComponent<CharacterController>(); cc.height = 1.8f; cc.radius = .29f; cc.center = new Vector3(0, .9f, 0);
        cc.stepOffset = .32f; cc.slopeLimit = 50; cc.skinWidth = .03f;
        var view = new GameObject("Camara"); view.tag = "MainCamera"; view.transform.SetParent(player.transform, false); view.transform.localPosition = Vector3.up * 1.61f;
        var cam = view.AddComponent<Camera>(); cam.nearClipPlane = .05f; cam.farClipPlane = 120; cam.fieldOfView = 66;
        cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.allowHDR = true;
        var cd = view.AddComponent<UniversalAdditionalCameraData>(); cd.renderPostProcessing = true;
        cd.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing; cd.antialiasingQuality = AntialiasingQuality.High;
        view.AddComponent<AudioListener>();
        var amb = view.AddComponent<AudioSource>(); amb.clip = Clip("Sala"); amb.loop = true; amb.playOnAwake = true; amb.volume = .2f; amb.spatialBlend = 0;
        var ex = player.AddComponent<Explorador>();
        // suelo por celdas para los pasos
        ex.ancho = 36; ex.alto = 28; ex.celda = 2; ex.signo = new Vector2(sgn.x, sgn.z); ex.origen = Vector2.zero; ex.suelo = new int[36 * 28];
        foreach (Dictionary<string, object> r in (List<object>)nivel["rooms"])
        {
            string fl = r.ContainsKey("floor") ? (string)r["floor"] : "Moqueta"; int t = fl == "Suelo" ? 1 : fl == "Parquet" ? 2 : 0;
            foreach (List<object> ce in (List<object>)r["cells"]) { int i = (int)F(ce[0]), j = (int)F(ce[1]); if (i >= 0 && j >= 0 && i < 36 && j < 28) ex.suelo[j * 36 + i] = t; }
        }
        // iluminación: todo horneado, sin cielo
        RenderSettings.skybox = null; RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = Color.black;
        RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom; RenderSettings.fog = false;
        var ls = new LightingSettings
        {
            name = "Luz13", bakedGI = true, realtimeGI = false, lightmapper = LightingSettings.Lightmapper.ProgressiveGPU,
            lightmapResolution = 14, lightmapPadding = 3, lightmapMaxSize = 2048, directionalityMode = LightmapsMode.CombinedDirectional,
            directSampleCount = 48, indirectSampleCount = 320, environmentSampleCount = 32, maxBounces = 4,
            ao = true, aoMaxDistance = .5f, aoExponentIndirect = 1, aoExponentDirect = 0,
            lightmapCompression = LightmapCompression.HighQuality, mixedBakeMode = MixedLightingMode.IndirectOnly,
            filteringMode = LightingSettings.FilterMode.Auto, prioritizeView = false
        };
        AssetDatabase.DeleteAsset(DIR + "Luz13.lighting"); AssetDatabase.CreateAsset(ls, DIR + "Luz13.lighting");
        Lightmapping.lightingSettings = ls;
        EditorSceneManager.SaveScene(scene, ESCENA);
        var lista = EditorBuildSettings.scenes.Where(s => s.path != ESCENA).ToList();
        lista.Insert(0, new EditorBuildSettingsScene(ESCENA, true)); EditorBuildSettings.scenes = lista.ToArray();
        Debug.Log("Backrooms13: escena montada, " + all.Length + " mallas, " + tris + " triángulos, " + c + " colisiones");
    }

    [MenuItem("Cartografo/Backrooms 13/4 Compilar Windows")]
    public static void Compilar()
    {
        System.IO.Directory.CreateDirectory("Build/Backrooms13");
        PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
        PlayerSettings.defaultScreenWidth = 1920; PlayerSettings.defaultScreenHeight = 1080;
        PlayerSettings.bundleVersion = "0.13.0";
        var r = BuildPipeline.BuildPlayer(new[] { "Assets/Scenes/Backrooms13.unity" }, "Build/Backrooms13/Cartografo.exe",
            BuildTarget.StandaloneWindows64, BuildOptions.None);
        Debug.Log("Backrooms13: compilación " + r.summary.result + ", " + r.summary.totalErrors + " errores, " + (r.summary.totalSize / 1048576) + " MB");
        if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) throw new System.Exception(r.summary.result.ToString());
    }

    [MenuItem("Cartografo/Backrooms 13/3 Hornear luz")]
    public static void Hornear()
    {
        if (EditorSceneManager.GetActiveScene().path != ESCENA) EditorSceneManager.OpenScene(ESCENA);
        Lightmapping.BakeAsync();
    }

    // Capturas del motor (no son renders de Blender) desde las vistas de Blender/Revision13/layout.json
    public static string Fotos(string nombres, int w = 1600, int h = 900)
    {
        var lay = (Dictionary<string, object>)Json.Parse(File.ReadAllText("Blender/Revision13/layout.json"));
        var views = (Dictionary<string, object>)lay["views"];
        var cam = Camera.main; var rt = RenderTexture.GetTemporary(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB, 1);
        var old = cam.transform.parent; var pos = cam.transform.localPosition; var rot = cam.transform.localRotation;
        cam.transform.SetParent(null); cam.targetTexture = rt; Directory.CreateDirectory("Prueba13"); string log = "";
        foreach (var n in nombres.Split(','))
        {
            if (!views.ContainsKey(n) || views[n] == null) { log += n + "? "; continue; }
            var v = (List<object>)views[n]; var p = U((List<object>)v[0]); var t = U((List<object>)v[1]);
            cam.transform.SetPositionAndRotation(p, Quaternion.LookRotation(t - p));
            cam.Render(); RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
            File.WriteAllBytes("Prueba13/" + n + ".png", tex.EncodeToPNG()); UnityEngine.Object.DestroyImmediate(tex); log += n + " ";
        }
        RenderTexture.active = null; cam.targetTexture = null; RenderTexture.ReleaseTemporary(rt);
        cam.transform.SetParent(old, false); cam.transform.localPosition = pos; cam.transform.localRotation = rot;
        return log;
    }

    // Lector JSON mínimo (objetos, listas, números, textos, true/false/null)
    static class Json
    {
        public static object Parse(string s) { int i = 0; return Val(s, ref i); }
        static void Ws(string s, ref int i) { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }
        static object Val(string s, ref int i)
        {
            Ws(s, ref i); char ch = s[i];
            if (ch == '{')
            {
                var d = new Dictionary<string, object>(); i++; Ws(s, ref i);
                if (s[i] == '}') { i++; return d; }
                while (true) { Ws(s, ref i); var k = Str(s, ref i); Ws(s, ref i); i++; d[k] = Val(s, ref i); Ws(s, ref i); if (s[i++] == '}') return d; }
            }
            if (ch == '[')
            {
                var l = new List<object>(); i++; Ws(s, ref i);
                if (s[i] == ']') { i++; return l; }
                while (true) { l.Add(Val(s, ref i)); Ws(s, ref i); if (s[i++] == ']') return l; }
            }
            if (ch == '"') return Str(s, ref i);
            if (string.CompareOrdinal(s, i, "true", 0, 4) == 0) { i += 4; return true; }
            if (string.CompareOrdinal(s, i, "false", 0, 5) == 0) { i += 5; return false; }
            if (string.CompareOrdinal(s, i, "null", 0, 4) == 0) { i += 4; return null; }
            int j = i; while (j < s.Length && "+-0123456789.eE".IndexOf(s[j]) >= 0) j++;
            var num = double.Parse(s.Substring(i, j - i), CultureInfo.InvariantCulture); i = j; return num;
        }
        static string Str(string s, ref int i)
        {
            var sb = new System.Text.StringBuilder(); i++;
            while (s[i] != '"')
            {
                if (s[i] == '\\') { i++; char e = s[i]; if (e == 'u') { sb.Append((char)Convert.ToInt32(s.Substring(i + 1, 4), 16)); i += 4; } else sb.Append(e == 'n' ? '\n' : e == 't' ? '\t' : e); }
                else sb.Append(s[i]);
                i++;
            }
            i++; return sb.ToString();
        }
    }
}
