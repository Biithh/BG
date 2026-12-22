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

// Revisión 19: monta en Unity los Backrooms exportados desde Blender
// (Blender/Revision19/backrooms.py -- unity) y hornea su iluminación.
public static class Backrooms19
{
    const string DIR = "Assets/Backrooms19/";
    const string ESCENA = "Assets/Scenes/Backrooms19.unity";
    const float K = .102f;        // calibración de las potencias de Blender (vatios -> unidades de Unity)
    static Vector3 sgn = new Vector3(1, 1, 1);   // comprobado: Blender (x, y, z) -> Unity (x, z, y)

    [MenuItem("Cartografo/Backrooms 19/Abrir")]
    public static void Abrir() { if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) EditorSceneManager.OpenScene(ESCENA); }

    [MenuItem("Cartografo/Backrooms 19/Preparar todo")]
    public static void Preparar(){
        EditorApplication.delayCall+=()=>{
            try{
                if(EditorSceneManager.GetActiveScene().isDirty || Lightmapping.isRunning)throw new Exception("Hay cambios pendientes o un horneado activo");
                var pipe=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Generado/URP.asset");
                var so=new SerializedObject(pipe);
                foreach(var k in new[]{"m_AdditionalLightShadowsSupported","m_SoftShadowsSupported","m_ReflectionProbeBlending","m_ReflectionProbeBoxProjection"})
                    so.FindProperty(k).boolValue=true;
                so.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(pipe);AssetDatabase.SaveAssets();
                Importar();Montar();
                Lightmapping.bakeCompleted+=AlAcabar;
                if(!Lightmapping.BakeAsync())throw new Exception("No se pudo empezar el horneado");
                Debug.Log("BR19 HORNEANDO");
            }catch(Exception e){Debug.LogError("BR19 "+e);}
        };
    }
    static void AlAcabar(){
        Lightmapping.bakeCompleted-=AlAcabar;
        EditorApplication.delayCall+=()=>{
            if(EditorSceneManager.GetActiveScene().path!=ESCENA)return;
            EditorSceneManager.SaveOpenScenes();AssetDatabase.SaveAssets();
            Debug.Log("BR19 HORNEADO "+LightmapSettings.lightmaps.Length);
        };
    }
    public static void Recalcular(){
        if(EditorSceneManager.GetActiveScene().path!=ESCENA || Lightmapping.isRunning)throw new Exception("Escena o cálculo de luz incorrectos");
        Materiales();Montar();
        Lightmapping.bakeCompleted+=AlAcabar;
        if(!Lightmapping.BakeAsync())throw new Exception("Error al recalcular luz");
        Debug.Log("BR19 SEGUNDA LUZ");
    }
    [MenuItem("Cartografo/Backrooms 19/Revisar")]
    public static void Revisar(){
        if(EditorSceneManager.GetActiveScene().path==ESCENA && !Lightmapping.isRunning)
            EditorApplication.delayCall+=()=>Debug.Log("BR19 FOTOS "+Fotos("Llano,Llano2,Charcos,Umbrales,Alta,PozoAlto,Baja,Raya,Norte06,Norte40,Norte42,Norte01,Norte33,Norte54,Norte26,Norte20,Recepcion,Aula,Norte28,Atrio,Lectura,Vestibulo",960,540));
    }
    [MenuItem("Cartografo/Backrooms 19/Demo")]
    public static void Demo(){
        if(EditorSceneManager.GetActiveScene().path==ESCENA && !Lightmapping.isRunning && LightmapSettings.lightmaps.Length>0)
            EditorApplication.delayCall+=Compilar;
    }
    // Blender (x, y, z) con Z arriba -> Unity con Y arriba
    static Vector3 U(IList<object> v) => new Vector3(sgn.x * F(v[0]), F(v[2]), sgn.z * F(v[1]));
    static float F(object o) => Convert.ToSingle(o, CultureInfo.InvariantCulture);
    static Color C3(object o, float a = 1) { var l = (IList<object>)o; return new Color(F(l[0]), F(l[1]), F(l[2]), a); }

    static Dictionary<string, object> Nivel() => (Dictionary<string, object>)Json.Parse(File.ReadAllText(DIR + "Nivel19.json"));

    [MenuItem("Cartografo/Backrooms 19/1 Preparar importación")]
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
                    ti.maxTextureSize = 2048; ti.anisoLevel = 12; ti.filterMode=FilterMode.Trilinear; ti.mipmapEnabled = true;
                    ti.textureCompression = TextureImporterCompression.CompressedHQ;
                    set(ti); ti.SaveAndReimport();
                }
                Tex("base", t => { t.textureType = TextureImporterType.Default; t.sRGBTexture = true; });
                Tex("cutout", t => { t.textureType = TextureImporterType.Default; t.sRGBTexture = true; t.alphaSource = TextureImporterAlphaSource.FromInput; });
                Tex("normal", t => { t.textureType = TextureImporterType.NormalMap; });
                Tex("height", t => { t.textureType = TextureImporterType.NormalMap; t.convertToNormalmap = true; t.heightmapScale = .047f; t.normalmapFilter = TextureImporterNormalFilter.Sobel; });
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
        var mi = (ModelImporter)AssetImporter.GetAtPath(DIR + "Backrooms19.fbx");
        mi.globalScale = 1; mi.useFileScale = true; mi.bakeAxisConversion = true;
        mi.importCameras = false; mi.importLights = false; mi.importVisibility = false; mi.importBlendShapes = false;
        mi.animationType = ModelImporterAnimationType.None; mi.importAnimation = false;
        mi.importNormals = ModelImporterNormals.Import; mi.importTangents = ModelImporterTangents.CalculateMikk;
        mi.meshCompression = ModelImporterMeshCompression.Off; mi.isReadable = false;
        mi.generateSecondaryUV = true; mi.secondaryUVMarginMethod = ModelImporterSecondaryUVMarginMethod.Calculate;
        mi.secondaryUVMinLightmapResolution = 6; mi.secondaryUVMinObjectScale = 1;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportStandard; mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
        foreach (var kv in porNombre) mi.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), kv.Key), kv.Value);
        mi.SaveAndReimport();
        Debug.Log("Backrooms19: importación preparada, " + porNombre.Count + " materiales");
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
            var tint=C3(m["color"],alpha);
            if(name=="Moqueta")tint=new Color(1.14f,1.15f,1.14f);
            if(name=="Maniqui")tint=new Color(.764f,.743f,.702f);
            if(name=="Marfil" || name=="Porcelana" || name=="Blanco" || name=="Yeso" || name=="Carcasa" || name=="BiselTV")tint=tint.gamma;
            if(name=="Laton")tint=new Color(.89f,.654f,.357f);
            if(name=="PET")tint=new Color(.33f,.619f,.811f,.31f);
            if(name=="AguaReal")tint=new Color(.36f,.613f,.706f,.44f);
            mat.SetColor("_BaseColor",tint);
            var b = T("cutout") ?? T("base"); if (b) mat.SetTexture("_BaseMap", b);
            float tile = F(m["tile"]); mat.SetTextureScale("_BaseMap", new Vector2(tile, tile));
            var n = T("normal") ?? T("height");
            if (n) { mat.SetTexture("_BumpMap", n); mat.SetFloat("_BumpScale", name=="Moqueta"?.48f : name=="Papel"?.27f:.83f); mat.EnableKeyword("_NORMALMAP"); }
            var ms = T("ms");
            if (ms) { mat.SetTexture("_MetallicGlossMap", ms); mat.EnableKeyword("_METALLICSPECGLOSSMAP"); mat.SetFloat("_Smoothness", 1); }
            else { mat.SetFloat("_Smoothness", Mathf.Clamp01(1 - F(m["rough"]))); mat.SetFloat("_Metallic", F(m["metal"])); }
            if(name=="Laton" || name=="Acero"){mat.SetFloat("_Metallic",.53f);mat.SetFloat("_Smoothness",.77f);}
            mat.SetFloat("_SmoothnessTextureChannel", 0);
            var ao = T("ao");
            if (ao) { mat.SetTexture("_OcclusionMap", ao); mat.SetFloat("_OcclusionStrength", name=="Moqueta"?.35f:.66f); mat.EnableKeyword("_OCCLUSIONMAP"); }
            mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            if (m.ContainsKey("emission"))
            {
                float fuerza = name.StartsWith("Difusor") ? 1.24f : name=="Tulipa" ? 1.24f : 1f;
                mat.SetColor("_EmissionColor", C3(m["emission"])*fuerza); mat.EnableKeyword("_EMISSION");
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
            if(name=="Pantalla"){
                mat.SetTexture("_EmissionMap",b);
                mat.SetColor("_EmissionColor",C3(m["emission"])*.74f);
            }
            if (m.ContainsKey("emission")) { mat.EnableKeyword("_EMISSION"); mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive; }
            EditorUtility.SetDirty(mat); porNombre[name] = mat;
        }
        // Aporte mínimo de luz difusa para piezas estrechas que no cubren un texel completo.
        var rebote=new System.Collections.Generic.Dictionary<string,UnityEngine.Color>{
 {"Marfil",new UnityEngine.Color(.225f,.196f,.145f)},{"Porcelana",new UnityEngine.Color(.306f,.27f,.205f)},
 {"GrifoAzul",new UnityEngine.Color(.016f,.092f,.26f)},{"GrifoRojo",new UnityEngine.Color(.31f,.046f,.026f)},
 {"PET",new UnityEngine.Color(.012f,.070f,.086f)},{"AguaReal",new UnityEngine.Color(.015f,.065f,.078f)},
 {"Acero",new UnityEngine.Color(.084f,.075f,.058f)},{"Laton",new UnityEngine.Color(.075f,.038f,.009f)},
 {"Maniqui",new UnityEngine.Color(.083f,.073f,.062f)}};
 foreach(var pair in rebote){
 if(!porNombre.TryGetValue(pair.Key,out var m))continue;
 m.EnableKeyword("_EMISSION");m.SetColor("_EmissionColor",pair.Value);
 m.globalIlluminationFlags=UnityEngine.MaterialGlobalIlluminationFlags.RealtimeEmissive;
 UnityEditor.EditorUtility.SetDirty(m);
 }
 UnityEditor.AssetDatabase.SaveAssets();
        return porNombre;
    }


    // Grupos de herrajes y piezas pequeñas de esta exportación para los que
    // el empaquetador de UV2 de Unity devolvió triángulos de área nula.
    // Usan luz interpolada como las hojas móviles. Se conserva la UV del material.
    static readonly HashSet<string> DetallesConSondas = new HashSet<string>{
        "Vivo_3_0","Gris_0_3","Marfil_1_0","Negro_0_3","Negro_0_2",
        "Porcelana_1_2","Porcelana_3_0","Porcelana_0_0","Porcelana_1_4",
        "Porcelana_0_2","Porcelana_5_0","Porcelana_4_1","Porcelana_4_0",
        "Acero_2_1","Acero_1_4","Acero_3_0","Acero_1_0","Acero_1_3",
        "Acero_4_1","Acero_0_0","Acero_5_0","Acero_4_0","Acero_2_4"
    };
    static void IluminarDetalles(MeshRenderer mr)
    {
        var flags=GameObjectUtility.GetStaticEditorFlags(mr.gameObject);
        GameObjectUtility.SetStaticEditorFlags(mr.gameObject,flags & ~(StaticEditorFlags.ContributeGI|StaticEditorFlags.BatchingStatic));
        mr.receiveGI=ReceiveGI.LightProbes;
        mr.lightmapIndex=-1;
        mr.lightProbeUsage=LightProbeUsage.BlendProbes;
        EditorUtility.SetDirty(mr);
    }

    public static void ActualizarDetallesEnLote()
    {
        if (!Application.isBatchMode || Lightmapping.isRunning)throw new InvalidOperationException();
        var scene=EditorSceneManager.OpenScene(ESCENA);
        if(LightmapSettings.lightmaps.Length==0 || LightmapSettings.lightProbes==null || LightmapSettings.lightProbes.count==0)
            throw new InvalidOperationException("Falta la iluminación precalculada");
        var piezas=GameObject.Find("Backrooms").GetComponentsInChildren<MeshRenderer>()
            .Where(m=>DetallesConSondas.Contains(m.name)).ToArray();
        if(piezas.Length!=DetallesConSondas.Count)throw new InvalidOperationException("Revisar grupos "+piezas.Length);
        foreach(var mr in piezas)IluminarDetalles(mr);
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        EditorSceneManager.OpenScene(ESCENA);
        var total=GameObject.Find("Backrooms").GetComponentsInChildren<MeshRenderer>()
            .Count(m=>DetallesConSondas.Contains(m.name) && m.lightProbeUsage==LightProbeUsage.BlendProbes
                && (GameObjectUtility.GetStaticEditorFlags(m.gameObject)&StaticEditorFlags.ContributeGI)==0);
        if(total!=piezas.Length || LightmapSettings.lightmaps.Length==0)throw new InvalidOperationException("Revisar sondas");
        Debug.Log("BR19 piezas con sondas "+total+" puntos "+LightmapSettings.lightProbes.count);
        Compilar();
    }

    [MenuItem("Cartografo/Backrooms 19/2 Montar escena")]
    public static void Montar()
    {
        var nivel = Nivel();
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var model = AssetDatabase.LoadAssetAtPath<GameObject>(DIR + "Backrooms19.fbx");
        var go = UnityEngine.Object.Instantiate(model);
        go.name = "Backrooms";
        // comprueba la orientación del FBX: el nivel ocupa x 0..184, y 0..84 en Blender
        var all = go.GetComponentsInChildren<Renderer>();
        var bb = all[0].bounds; foreach (var r in all) bb.Encapsulate(r.bounds);
        sgn = new Vector3(bb.center.x < 0 ? -1 : 1, 1, bb.center.z < 0 ? -1 : 1);
        Debug.Log("Backrooms19: límites " + bb + " signos " + sgn);
        var flags = StaticEditorFlags.ContributeGI | StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic |
                    StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic;
        int tris = 0;
        foreach (var r in all)
        {
            if(r.name.StartsWith("Movil"))continue;
            GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags);
            if (r is MeshRenderer mr0) mr0.receiveGI = ReceiveGI.Lightmaps;
            var mf = r.GetComponent<MeshFilter>(); if (mf && mf.sharedMesh) tris += (int)(mf.sharedMesh.GetIndexCount(0) / 3);
            string n = r.gameObject.name;
            bool emisivo = r.sharedMaterials.Any(m => m && m.IsKeywordEnabled("_EMISSION"));
            bool transp = r.sharedMaterials.Any(m => m && m.renderQueue >= 3000);
            if (emisivo || transp || r.sharedMaterials.Any(m => m && m.name=="Yeso")) r.shadowCastingMode = ShadowCastingMode.Off;
            if (transp) GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags & ~(StaticEditorFlags.ContributeGI | StaticEditorFlags.OccluderStatic));
            // solo tapan la vista los paramentos macizos; vidrios, plantas y muebles no
            else if (!new[] { "Papel", "Lino", "Rayas", "Lunares", "Azulejo", "Techo", "Moqueta", "Suelo", "Parquet", "Mosaico" }.Any(k => n.StartsWith(k + "_")))
                GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags & ~StaticEditorFlags.OccluderStatic);
            var so = new SerializedObject(r);
            float escala = n.StartsWith("Techo") || n.StartsWith("Moqueta") || n.StartsWith("Papel") || n.StartsWith("Suelo") ? .8f :
                           (n.StartsWith("Sofa") || n.StartsWith("Arm") || n.StartsWith("Colchon") || n.StartsWith("cardboard") || n.StartsWith("plastic") ? 1.6f : 1.2f);
            if(n.StartsWith("Marfil")||n.StartsWith("Porcelana"))escala=18f;
            if(n.StartsWith("Yeso")||n.StartsWith("Laton")||n.StartsWith("Maniqui")||n.StartsWith("Blanco"))escala=4.5f;
            if(n.StartsWith("Carcasa")||n.StartsWith("BiselTV"))escala=5f;
            if(n.StartsWith("Grifo")||n.StartsWith("Acero"))escala=6;
            so.FindProperty("m_ScaleInLightmap").floatValue = escala; so.ApplyModifiedPropertiesWithoutUndo();
            if(r is MeshRenderer detalle && (DetallesConSondas.Contains(n) || ((r.bounds.center.x>72 || r.bounds.center.z>56) && (n.StartsWith("Laton_") || n.StartsWith("Acero_") || n.StartsWith("Marfil_")))))IluminarDetalles(detalle);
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
            li.bounceIntensity=1.22f;li.color = C3(l["color"]); li.lightmapBakeType = LightmapBakeType.Baked; li.shadows = LightShadows.Soft;
            o.transform.position = U((List<object>)l["pos"]);
            if ((string)l["type"] == "AREA")
            {
                li.type = LightType.Rectangle; li.areaSize = new Vector2(F(size[0]), F(size[1]));
                var pos = o.transform.position;
                bool ala = pos.x>72 || pos.z>56;
                if(ala)li.bounceIntensity=1.045f;
                float ajuste=ala ? .90f : 1f;
                if(pos.x>130 && pos.z>42 && pos.z<56)ajuste=.77f;
                if(pos.x>78 && pos.x<96 && pos.z>56 && pos.z<68)ajuste=1.03f;
                li.intensity = ajuste * K * e / (Mathf.PI * F(size[0]) * F(size[1]));
                o.transform.rotation = Quaternion.LookRotation(U((List<object>)l["dir"]) - new Vector3(0, 0, 0), U((List<object>)l["up"]));
                li.range = 14;
            }
            else
            {
                li.type = LightType.Point; li.intensity = K * e / (4 * Mathf.PI); li.range = 10; li.shadowRadius = .1f;
            }
        }
        var doorRoot=new GameObject("Puertas");
        int idx=0;
        var samples=new List<Vector3>();
        foreach(List<object> row in (List<object>)nivel["leaves"]){
            var door=new GameObject("Puerta "+idx);
            door.transform.SetParent(doorRoot.transform);
            door.transform.rotation=Quaternion.Euler(0,-F(row[3]),0);
            door.transform.position=U(row)-door.transform.right*.64f-Vector3.up*1.073f;
            var col=door.AddComponent<BoxCollider>();col.size=new Vector3(1.28f,2.116f,.065f);col.center=new Vector3(.64f,1.073f,0);
            door.AddComponent<Puerta17>();
            var anchor=new GameObject("Centro");anchor.transform.SetParent(door.transform,false);anchor.transform.localPosition=col.center;
            var key="Movil"+idx.ToString("000")+"_";
            var piezas=all.Where(r=>r.name.StartsWith(key)).ToArray();
            if(piezas.Length!=6)throw new Exception("Faltan piezas de "+key);
            foreach(var r in piezas){
                r.transform.SetParent(door.transform,true);
                GameObjectUtility.SetStaticEditorFlags(r.gameObject,0);
                if(r is MeshRenderer mr)mr.receiveGI=ReceiveGI.LightProbes;
                r.lightProbeUsage=LightProbeUsage.BlendProbes;r.probeAnchor=anchor.transform;
                r.shadowCastingMode=ShadowCastingMode.On;
                if(r.name.EndsWith("_Madera")&&Vector3.Distance(r.bounds.center,U(row))>.02f)throw new Exception("Hoja fuera del marco "+idx);
            }
            foreach(float x in new[]{.22f,1.06f})foreach(float y in new[]{.43f,1.71f})
                foreach(float z in new[]{-.87f,-.21f,.21f,.87f})samples.Add(door.transform.TransformPoint(x,y,z));
            idx++;
        }
        foreach(Dictionary<string,object> lum in (List<object>)nivel["lights"]){
            var xyz=U((List<object>)lum["pos"]);
            if(Mathf.Abs(xyz.x)<72 && Mathf.Abs(xyz.z)<56)continue;
            samples.Add(new Vector3(xyz.x,1.3f,xyz.z));
            if(xyz.y>5.5f)samples.Add(new Vector3(xyz.x,4.5f,xyz.z));
        }
        doorRoot.AddComponent<LightProbeGroup>().probePositions=samples.ToArray();
        // sondas de reflejo cada 12 m
        var probeRoot = new GameObject("Reflejos");
        for (float x = 9; x < 184; x += 18)
            for (float y = 9; y < 144; y += 18)
            {
                var o = new GameObject("Sonda"); o.transform.SetParent(probeRoot.transform); o.transform.position = new Vector3(sgn.x * x, 1.5f, sgn.z * y);
                var rp = o.AddComponent<ReflectionProbe>(); rp.mode = ReflectionProbeMode.Baked; rp.size = new Vector3(26.5f, 9.5f, 18.5f);
                rp.boxProjection = true; rp.resolution = 128; rp.hdr = true; rp.clearFlags = ReflectionProbeClearFlags.SolidColor; rp.backgroundColor = Color.black;
            }
        foreach(var pr in (List<object>)nivel["props"]){
            var row=(List<object>)pr;
            if((string)row[0]!="fuente")continue;
            var rp=new GameObject("Sonda cristal").AddComponent<ReflectionProbe>();
            rp.transform.SetParent(probeRoot.transform);
            rp.transform.position=new Vector3(F(row[1])+.63f,1.27f,F(row[2]));
            rp.resolution=256;rp.size=new Vector3(2.4f,3.8f,2.4f);rp.boxProjection=true;rp.importance=8;
            rp.mode=ReflectionProbeMode.Baked;rp.hdr=true;rp.clearFlags=ReflectionProbeClearFlags.SolidColor;rp.backgroundColor=Color.black;
        }
        // postprocesado
        var profile = ScriptableObject.CreateInstance<VolumeProfile>();
        AssetDatabase.DeleteAsset(DIR + "Postproceso19.asset"); AssetDatabase.CreateAsset(profile, DIR + "Postproceso19.asset");
        T Add<T>() where T : VolumeComponent { var v = profile.Add<T>(true); AssetDatabase.AddObjectToAsset(v, profile); return v; }
        var tm = Add<Tonemapping>(); tm.mode.value = TonemappingMode.ACES;
        var ca = Add<ColorAdjustments>(); ca.postExposure.value = -.21f; ca.contrast.value = 1; ca.saturation.value = -13;
        var wb = Add<WhiteBalance>(); wb.temperature.value = -3; wb.tint.value = 1;
        var bl = Add<Bloom>(); bl.threshold.value = .97f; bl.intensity.value = .26f; bl.scatter.value = .71f; bl.highQualityFiltering.value = true;
        var vg = Add<Vignette>(); vg.intensity.value = .22f; vg.smoothness.value = .45f;
        var fg = Add<FilmGrain>(); fg.type.value = FilmGrainLookup.Medium2; fg.intensity.value = .087f; fg.response.value = .75f;
        var cab = Add<ChromaticAberration>(); cab.intensity.value = .012f;
        var ld = Add<LensDistortion>(); ld.intensity.value = -.018f;
        var vol = new GameObject("Postprocesado").AddComponent<Volume>(); vol.isGlobal = true; vol.sharedProfile = profile;
        // jugador
        var spawn = (List<object>)nivel["spawn"];
        var player = new GameObject("Jugador"); player.transform.position = U(spawn) + Vector3.up * .05f;
        player.transform.rotation = Quaternion.Euler(0, Mathf.Atan2(sgn.x*6.25f,sgn.z*4.59f)*Mathf.Rad2Deg, 0);
        var cc = player.AddComponent<CharacterController>(); cc.height = 1.8f; cc.radius = .29f; cc.center = new Vector3(0, .9f, 0);
        cc.stepOffset = .32f; cc.slopeLimit = 50; cc.skinWidth = .03f;
        var view = new GameObject("Camara"); view.tag = "MainCamera"; view.transform.SetParent(player.transform, false); view.transform.localPosition = Vector3.up * 1.61f;
        var cam = view.AddComponent<Camera>(); cam.nearClipPlane = .05f; cam.farClipPlane = 120; cam.fieldOfView = 62;
        cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.allowHDR = true;
        var cd = view.AddComponent<UniversalAdditionalCameraData>(); cd.renderPostProcessing = true;
        cd.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing; cd.antialiasingQuality = AntialiasingQuality.High;
        view.AddComponent<AudioListener>();
        var amb=view.AddComponent<AudioSource>();amb.clip=AssetDatabase.LoadAssetAtPath<AudioClip>(DIR+"Audio/Sala.wav");
        amb.loop=true;amb.playOnAwake=true;amb.volume=.026f;amb.spatialBlend=0;
        var ex=player.AddComponent<Explorador17>();
        ex.aire=amb;
        var foco=new GameObject("Linterna").AddComponent<Light>();
        foco.transform.SetParent(view.transform,false);
        foco.transform.localPosition=new Vector3(.067f,-.062f,.023f);
        foco.transform.localRotation=Quaternion.Euler(-1,-1.2f,0);
        foco.type=LightType.Spot;foco.lightmapBakeType=LightmapBakeType.Realtime;
        foco.spotAngle=68;foco.innerSpotAngle=21;foco.range=27;
        foco.intensity=5.1f;foco.color=new Color(1,.964f,.891f);
        foco.shadows=LightShadows.Soft;foco.shadowStrength=.97f;
        foco.shadowBias=.026f;foco.shadowNormalBias=.1f;foco.shadowNearPlane=.06f;
        foco.gameObject.AddComponent<UniversalAdditionalLightData>().usePipelineSettings=false;
        foco.enabled=false;ex.linterna=foco;
        var views=(Dictionary<string,object>)((Dictionary<string,object>)Json.Parse(File.ReadAllText("Blender/Revision19/layout.json")))["views"];
        ex.vistas="Recepcion,RecepcionF,Cantina,CantinaF,Aula,AulaF,Lectura,LecturaF,Socios,Timbre,Cafe,Flexo,Hemeroteca,Reflejo,Tazas,Vestibulo,Umbral,Galeria,GaleriaF,Arcos,Mostrador,MostradorF,Atrio,AtrioF,Balcon,Anden,Linea,LineaF,Espera,Eco,Ausencia,Baldosas,Fibra,Rastro,Crujia,Esquina,Retorno,Tele,TeleF,Pasos,PasosF,Paso2,Paso2F,Abierta".Split(',');
        ex.origenes=ex.vistas.Select(n=>U((List<object>)((List<object>)views[n=="Abierta"?"Paso2":n.TrimEnd('F')])[0])).ToArray();
        ex.objetivos=ex.vistas.Select(n=>U((List<object>)((List<object>)views[n=="Abierta"?"Paso2":n.TrimEnd('F')])[1])).ToArray();
        // iluminación: todo horneado, sin cielo
        RenderSettings.skybox = null; RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = Color.black;
        RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom; RenderSettings.fog = false;
        var ls = new LightingSettings
        {
            name = "Luz19", bakedGI = true, realtimeGI = false, lightmapper = LightingSettings.Lightmapper.ProgressiveGPU,
            lightmapResolution = 9, lightmapPadding = 3, lightmapMaxSize = 2048, directionalityMode = LightmapsMode.CombinedDirectional,
            directSampleCount = 48, indirectSampleCount = 160, environmentSampleCount = 32, maxBounces = 4,
            ao = true, aoMaxDistance = .27f, aoExponentIndirect = .88f, aoExponentDirect = 0,
            lightmapCompression = LightmapCompression.HighQuality, mixedBakeMode = MixedLightingMode.IndirectOnly,
            filteringMode = LightingSettings.FilterMode.Auto, prioritizeView = false
        };
        AssetDatabase.DeleteAsset(DIR + "Luz19.lighting"); AssetDatabase.CreateAsset(ls, DIR + "Luz19.lighting");
        Lightmapping.lightingSettings = ls;
        EditorSceneManager.SaveScene(scene, ESCENA);
        var lista = EditorBuildSettings.scenes.Where(s => s.path != ESCENA).ToList();
        lista.Insert(0, new EditorBuildSettingsScene(ESCENA, true)); EditorBuildSettings.scenes = lista.ToArray();
        Debug.Log("Backrooms19: escena montada, " + all.Length + " mallas, " + tris + " triángulos, " + c + " colisiones");
    }

    // Solo materiales y compilación, sin volver a hornear la luz (modo por lotes)
    public static void MaterialesYCompilar()
    {
        EditorSceneManager.OpenScene(ESCENA);
        Materiales();
        AssetDatabase.SaveAssets();
        try { Debug.Log("BR19 FOTOS " + Fotos("Llano,Llano2,Charcos,Umbrales,Alta,PozoAlto,Baja,Raya,Norte06,Norte40,Norte42,Norte01,Norte33,Norte54,Norte26,Norte20,Recepcion,Aula,Norte28,Atrio,Lectura,Vestibulo", 960, 540)); } catch (Exception e) { Debug.LogWarning("BR19 sin fotos " + e.Message); }
        Compilar();
    }

    public static void PrepararDemoEnLote()
    {
        if (!Application.isBatchMode || Lightmapping.isRunning)
            throw new InvalidOperationException("Usar en modo por lotes sin horneado activo");
        if (Environment.GetCommandLineArgs().Contains("-soloGeometria19")) {
            var mi = AssetImporter.GetAtPath(DIR + "Backrooms19.fbx") as ModelImporter;
            var remaps = mi.GetExternalObjectMap();
            var materiales = Materiales();
            if (!materiales.Values.All(m => remaps.Values.Contains(m)))
                throw new InvalidOperationException("Reimportar el nivel con todos los materiales");
        } else Importar();
        Montar();
        if (!Lightmapping.Bake() || LightmapSettings.lightmaps.Length == 0)
            throw new InvalidOperationException("Faltan los mapas de iluminación");
        EditorSceneManager.SaveOpenScenes();
        AssetDatabase.SaveAssets();
        Debug.Log("BR19 HORNEADO " + LightmapSettings.lightmaps.Length);
        StaticOcclusionCulling.smallestOccluder = 2; StaticOcclusionCulling.smallestHole = .2f; StaticOcclusionCulling.backfaceThreshold = 100;
        Debug.Log("BR19 OCULTACION " + StaticOcclusionCulling.Compute());
        EditorSceneManager.SaveOpenScenes();
        try { Debug.Log("BR19 FOTOS " + Fotos("Llano,Llano2,Charcos,Umbrales,Alta,PozoAlto,Baja,Raya,Norte06,Norte40,Norte42,Norte01,Norte33,Norte54,Norte26,Norte20,Recepcion,Aula,Norte28,Atrio,Lectura,Vestibulo", 960, 540)); } catch (Exception e) { Debug.LogWarning("BR19 sin fotos " + e.Message); }
        Compilar();
    }

    [MenuItem("Cartografo/Backrooms 19/4 Compilar Windows")]
    public static void Compilar()
    {
        System.IO.Directory.CreateDirectory("Build/Backrooms19");
        PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth = 1600; PlayerSettings.defaultScreenHeight = 900;
        PlayerSettings.bundleVersion = "0.19.0";
        var r = BuildPipeline.BuildPlayer(new[] { "Assets/Scenes/Backrooms19.unity" }, "Build/Backrooms19/Cartografo.exe",
            BuildTarget.StandaloneWindows64, BuildOptions.None);
        Debug.Log("Backrooms19: compilación " + r.summary.result + ", " + r.summary.totalErrors + " errores, " + (r.summary.totalSize / 1048576) + " MB");
        if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) throw new System.Exception(r.summary.result.ToString());
    }

    [MenuItem("Cartografo/Backrooms 19/3 Hornear luz")]
    public static void Hornear()
    {
        if (EditorSceneManager.GetActiveScene().path != ESCENA) EditorSceneManager.OpenScene(ESCENA);
        Lightmapping.BakeAsync();
    }

    // Capturas del motor (no son renders de Blender) desde las vistas de Blender/Revision19/layout.json
    public static string Fotos(string nombres, int w = 1600, int h = 900)
    {
        var lay = (Dictionary<string, object>)Json.Parse(File.ReadAllText("Blender/Revision19/layout.json"));
        var views = (Dictionary<string, object>)lay["views"];
        var cam = Camera.main; var rt = RenderTexture.GetTemporary(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB, 1);
        var old = cam.transform.parent; var pos = cam.transform.localPosition; var rot = cam.transform.localRotation;
        cam.transform.SetParent(null); cam.targetTexture = rt; Directory.CreateDirectory("Prueba19"); string log = "";
        foreach (var n in nombres.Split(','))
        {
            if (!views.ContainsKey(n) || views[n] == null) { log += n + "? "; continue; }
            var v = (List<object>)views[n]; var p = U((List<object>)v[0]); var t = U((List<object>)v[1]);
            cam.transform.SetPositionAndRotation(p, Quaternion.LookRotation(t - p));
            cam.Render(); RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
            File.WriteAllBytes("Prueba19/" + n + ".png", tex.EncodeToPNG()); UnityEngine.Object.DestroyImmediate(tex); log += n + " ";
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
