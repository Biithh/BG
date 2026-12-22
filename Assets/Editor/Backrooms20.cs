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

// Revisión 20: monta en Unity los Backrooms exportados desde Blender
// (Blender/Revision20/backrooms.py -- unity) y hornea su iluminación.
public static class Backrooms20
{
    const string DIR = "Assets/Backrooms20/";
    const string ESCENA = "Assets/Scenes/Backrooms20.unity";
    const float K = .102f;        // calibración de las potencias de Blender (vatios -> unidades de Unity)
    static Vector3 sgn = new Vector3(1, 1, 1);   // comprobado: Blender (x, y, z) -> Unity (x, z, y)

    [MenuItem("Cartografo/Backrooms 20/Abrir")]
    public static void Abrir() { if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) EditorSceneManager.OpenScene(ESCENA); }

    [MenuItem("Cartografo/Backrooms 20/Preparar todo")]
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
                Debug.Log("BR20 HORNEANDO");
            }catch(Exception e){Debug.LogError("BR20 "+e);}
        };
    }
    static void AlAcabar(){
        Lightmapping.bakeCompleted-=AlAcabar;
        EditorApplication.delayCall+=()=>{
            if(EditorSceneManager.GetActiveScene().path!=ESCENA)return;
            EditorSceneManager.SaveOpenScenes();AssetDatabase.SaveAssets();
            Debug.Log("BR20 HORNEADO "+LightmapSettings.lightmaps.Length);
        };
    }
    public static void Recalcular(){
        if(EditorSceneManager.GetActiveScene().path!=ESCENA || Lightmapping.isRunning)throw new Exception("Escena o cálculo de luz incorrectos");
        Materiales();Montar();
        Lightmapping.bakeCompleted+=AlAcabar;
        if(!Lightmapping.BakeAsync())throw new Exception("Error al recalcular luz");
        Debug.Log("BR20 SEGUNDA LUZ");
    }
    [MenuItem("Cartografo/Backrooms 20/Revisar")]
    public static void Revisar(){
        if(EditorSceneManager.GetActiveScene().path==ESCENA && !Lightmapping.isRunning)
            EditorApplication.delayCall+=()=>Debug.Log("BR20 FOTOS "+Fotos(string.Join(",",Vistas().Keys),960,540));
    }
    [MenuItem("Cartografo/Backrooms 20/Demo")]
    public static void Demo(){
        if(EditorSceneManager.GetActiveScene().path==ESCENA && !Lightmapping.isRunning && LightmapSettings.lightmaps.Length>0)
            EditorApplication.delayCall+=Compilar;
    }
    static Dictionary<string,object> Vistas()=>(Dictionary<string,object>)((Dictionary<string,object>)Json.Parse(File.ReadAllText("Blender/Revision20/layout.json")))["views"];
    // Blender (x, y, z) con Z arriba -> Unity con Y arriba
    static Vector3 U(IList<object> v) => new Vector3(sgn.x * F(v[0]), F(v[2]), sgn.z * F(v[1]));
    static float F(object o) => Convert.ToSingle(o, CultureInfo.InvariantCulture);
    static Color C3(object o, float a = 1) { var l = (IList<object>)o; return new Color(F(l[0]), F(l[1]), F(l[2]), a); }

    static Dictionary<string, object> Nivel() => (Dictionary<string, object>)Json.Parse(File.ReadAllText(DIR + "Nivel20.json"));

    [MenuItem("Cartografo/Backrooms 20/1 Preparar importación")]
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
        var mi = (ModelImporter)AssetImporter.GetAtPath(DIR + "Backrooms20.fbx");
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
        Debug.Log("Backrooms20: importación preparada, " + porNombre.Count + " materiales");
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
            if(name=="Papel")tint=new Color(.95f,.92f,.70f);
            if(name=="Rodapie"||name=="Persiana"||name=="Bordillo")tint=tint.gamma;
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
                mat.SetColor("_EmissionColor", (name=="Tulipa"?new Color(4.2f,2.7f,1.35f):name=="Difusor"?new Color(5.3f,5.0f,4.0f):C3(m["emission"])*fuerza)); mat.EnableKeyword("_EMISSION");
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
 m.EnableKeyword("_EMISSION");m.SetColor("_EmissionColor",pair.Value*.1f);
 m.globalIlluminationFlags=UnityEngine.MaterialGlobalIlluminationFlags.RealtimeEmissive;
 UnityEditor.EditorUtility.SetDirty(m);
 }
 UnityEditor.AssetDatabase.SaveAssets();
        return porNombre;
    }


    // Herrajes y piezas finas: usan luz interpolada, sus UV de luz degeneran.
    static readonly string[] Finas={"Vivo","Gris","Marfil","Negro","Porcelana","Acero","Laton","Grifo"};
    static void IluminarDetalles(MeshRenderer mr)
    {
        var flags=GameObjectUtility.GetStaticEditorFlags(mr.gameObject);
        GameObjectUtility.SetStaticEditorFlags(mr.gameObject,flags & ~(StaticEditorFlags.ContributeGI|StaticEditorFlags.BatchingStatic));
        mr.receiveGI=ReceiveGI.LightProbes;
        mr.lightmapIndex=-1;
        mr.lightProbeUsage=LightProbeUsage.BlendProbes;
        EditorUtility.SetDirty(mr);
    }

    [MenuItem("Cartografo/Backrooms 20/2 Montar escena")]
    public static void Montar()
    {
        var nivel = Nivel();
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var model = AssetDatabase.LoadAssetAtPath<GameObject>(DIR + "Backrooms20.fbx");
        var go = UnityEngine.Object.Instantiate(model);
        go.name = "Backrooms";
        // comprueba la orientación del FBX: el nivel ocupa x 0..184, y 0..84 en Blender
        var all = go.GetComponentsInChildren<Renderer>();
        var bb = all[0].bounds; foreach (var r in all) bb.Encapsulate(r.bounds);
        sgn = new Vector3(bb.center.x < 0 ? -1 : 1, 1, bb.center.z < 0 ? -1 : 1);
        Debug.Log("Backrooms20: límites " + bb + " signos " + sgn);
        var flags = StaticEditorFlags.ContributeGI | StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic |
                    StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic;
        int tris = 0, estructura = 0;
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
            // la luz de las claraboyas la ponen sus lámparas; el panel solo se ve encendido
            if (transp || n.StartsWith("Claraboya_")) GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags & ~(StaticEditorFlags.ContributeGI | StaticEditorFlags.OccluderStatic));
            // solo tapan la vista los paramentos macizos; vidrios, plantas y muebles no
            else if (!new[] { "Papel", "Lino", "Rayas", "Lunares", "Azulejo", "Techo", "Moqueta", "Suelo",  "Parquet", "Mosaico", "Revoco", "Acera", "Asfalto", "Bordillo", "Gresite", "Boveda" }.Any(k => n.StartsWith(k + "_")))
                GameObjectUtility.SetStaticEditorFlags(r.gameObject, flags & ~StaticEditorFlags.OccluderStatic);
            var so = new SerializedObject(r);
            float escala = n.StartsWith("Techo") || n.StartsWith("Moqueta") || n.StartsWith("Papel") || n.StartsWith("Suelo") || n.StartsWith("Gresite") || n.StartsWith("Boveda") || n.StartsWith("Columna") ? .8f :
                           (n.StartsWith("Sofa") || n.StartsWith("Arm") || n.StartsWith("Colchon") || n.StartsWith("cardboard") || n.StartsWith("plastic") ? 1.6f : 1.2f);
            if(n.StartsWith("Marfil")||n.StartsWith("Porcelana"))escala=18f;
            if(n.StartsWith("Yeso")||n.StartsWith("Laton")||n.StartsWith("Maniqui")||n.StartsWith("Blanco"))escala=4.5f;
            if(n.StartsWith("Carcasa")||n.StartsWith("BiselTV"))escala=5f;
            if(n.StartsWith("Grifo")||n.StartsWith("Acero"))escala=6;
            if(n.StartsWith("Moqueta_") && r.bounds.size.x*r.bounds.size.z<40)escala=3; // escaleras estrechas
            so.FindProperty("m_ScaleInLightmap").floatValue = escala; so.ApplyModifiedPropertiesWithoutUndo();
            if(r is MeshRenderer detalle && Finas.Any(k=>n.StartsWith(k+"_")))IluminarDetalles(detalle);
            // la estructura choca con su propia malla (los nombres 1000-1999 son zonas del nivel)
            var trozos=n.Split('_');
            if(trozos.Length>2 && int.TryParse(trozos[1],out int zona) && zona>=1000 && zona<2000){r.gameObject.AddComponent<MeshCollider>().sharedMesh=mf.sharedMesh;estructura++;}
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
                li.intensity = K * e / (Mathf.PI * F(size[0]) * F(size[1]));
                o.transform.rotation = Quaternion.LookRotation(U((List<object>)l["dir"]) - new Vector3(0, 0, 0), U((List<object>)l["up"]));
                li.range = 45;
            }
            else
            {
                li.type = LightType.Point; li.color=Color.Lerp(li.color,Color.white,.3f); li.intensity = 2.6f * K * e / (4 * Mathf.PI); li.range = 14; li.shadowRadius = .1f;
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
            samples.Add(new Vector3(xyz.x,1.3f,xyz.z));
            if(xyz.y>5.5f)samples.Add(new Vector3(xyz.x,4.5f,xyz.z));
        }
        Physics.SyncTransforms();
        foreach(Dictionary<string,object> z in (List<object>)nivel["zonas"])foreach(List<object> q in (List<object>)z["cajas"]){
            var p0=U(q.GetRange(0,3)); var p1=U(q.GetRange(3,3));
            for(float x=p0.x+.6f;x<p1.x;x+=4)for(float y=p0.z+.6f;y<p1.z;y+=4)foreach(float h in new[]{.4f,1.9f}){
                var p=new Vector3(x,p0.y+h,y); if(p.y<p1.y && !Physics.CheckSphere(p,.2f))samples.Add(p);
            }
        }
        doorRoot.AddComponent<LightProbeGroup>().probePositions=samples.ToArray();
        // sondas de reflejo: una por volumen del plano, con su misma caja
        Physics.SyncTransforms();
        var probeRoot = new GameObject("Reflejos");
        foreach(Dictionary<string,object> z in (List<object>)nivel["zonas"])foreach(List<object> q in (List<object>)z["cajas"]){
            var p0=U(q.GetRange(0,3)); var p1=U(q.GetRange(3,3)); var tam=p1-p0;
            if(tam.x*tam.z<5 || tam.y<1.5f || p0.y<-3.1f)continue; // los vasos usan la sonda de su sala
            var centro=(p0+p1)/2;centro.y=p0.y+1.7f;
            for(int k=1;k<12 && Physics.CheckSphere(centro,.5f);k++)centro=new Vector3((p0.x+p1.x)/2+Mathf.Cos(k*2.4f)*Mathf.Min(k*.4f,tam.x*.4f),p0.y+1.7f,(p0.z+p1.z)/2+Mathf.Sin(k*2.4f)*Mathf.Min(k*.4f,tam.z*.4f));
            var rp=new GameObject("Sonda "+z["n"]).AddComponent<ReflectionProbe>(); rp.transform.SetParent(probeRoot.transform); rp.transform.position=centro;
            rp.mode=ReflectionProbeMode.Baked; rp.size=tam+Vector3.one*.4f; rp.center=(p0+p1)/2-centro;
            rp.boxProjection=true; rp.blendDistance=.05f; rp.resolution=128; rp.hdr=true; rp.clearFlags=ReflectionProbeClearFlags.SolidColor; rp.backgroundColor=Color.black;
        }
        // agua: planos con sombreador propio y zonas donde se flota
        var urp=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Generado/URP.asset"); var urpSo=new SerializedObject(urp);
        urpSo.FindProperty("m_RequireDepthTexture").boolValue=true; urpSo.FindProperty("m_RequireOpaqueTexture").boolValue=true; urpSo.FindProperty("m_OpaqueDownsampling").intValue=0;
        urpSo.ApplyModifiedPropertiesWithoutUndo(); EditorUtility.SetDirty(urp);
        var sombreador=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Scripts/Agua20.shader");
        if(!sombreador || ShaderUtil.ShaderHasError(sombreador))throw new Exception("El sombreador del agua no compila");
        var matAgua=AssetDatabase.LoadAssetAtPath<Material>(DIR+"Materiales/Agua20.mat");
        if(!matAgua){matAgua=new Material(sombreador);AssetDatabase.CreateAsset(matAgua,DIR+"Materiales/Agua20.mat");} matAgua.shader=sombreador; matAgua.SetVector("_Absorcion",new Vector4(.20f,.045f,.032f,0));
        var plano=new Mesh{name="Agua"}; plano.vertices=new[]{new Vector3(-.5f,0,-.5f),new Vector3(-.5f,0,.5f),new Vector3(.5f,0,.5f),new Vector3(.5f,0,-.5f)};
        plano.triangles=new[]{0,1,2,0,2,3}; plano.RecalculateNormals(); AssetDatabase.DeleteAsset(DIR+"Agua20.asset"); AssetDatabase.CreateAsset(plano,DIR+"Agua20.asset");
        var aguaRoot=new GameObject("Agua"); var aguas=new List<Bounds>();
        foreach(List<object> w in (List<object>)nivel["agua"]){
            float x0=F(w[0]),y0=F(w[1]),x1=F(w[2]),y1=F(w[3]),f=F(w[4]),a=F(w[5]);
            var o=new GameObject("Lamina"); o.transform.SetParent(aguaRoot.transform); o.transform.position=new Vector3((x0+x1)/2,a,(y0+y1)/2); o.transform.localScale=new Vector3(x1-x0,1,y1-y0);
            o.AddComponent<MeshFilter>().sharedMesh=plano; var mr=o.AddComponent<MeshRenderer>(); mr.sharedMaterial=matAgua; mr.shadowCastingMode=ShadowCastingMode.Off; mr.receiveShadows=false;
            var sitio=new Vector3((x0+x1)/2,a+1.4f,(y0+y1)/2);
            if(!probeRoot.GetComponentsInChildren<ReflectionProbe>().Any(q=>Mathf.Abs(q.transform.position.x+q.center.x-sitio.x)<q.size.x/2&&Mathf.Abs(q.transform.position.y+q.center.y-sitio.y)<q.size.y/2&&Mathf.Abs(q.transform.position.z+q.center.z-sitio.z)<q.size.z/2)){
                var rp=new GameObject("Sonda agua").AddComponent<ReflectionProbe>(); rp.transform.SetParent(probeRoot.transform); rp.transform.position=sitio;
                rp.mode=ReflectionProbeMode.Baked; rp.size=new Vector3(x1-x0+.4f,3.4f,y1-y0+4); rp.boxProjection=true; rp.blendDistance=.05f; rp.resolution=128; rp.hdr=true; rp.clearFlags=ReflectionProbeClearFlags.SolidColor; rp.backgroundColor=Color.black;
            }
            var ancla=new GameObject("Ancla").transform; ancla.SetParent(aguaRoot.transform); ancla.position=new Vector3((x0+x1)/2,a+1.4f,(y0+y1)/2); mr.probeAnchor=ancla;
            var b=new Bounds(); b.SetMinMax(new Vector3(x0,f-.1f,y0),new Vector3(x1,a,y1)); aguas.Add(b);
        }
        var clipAgua=AssetDatabase.LoadAssetAtPath<AudioClip>(DIR+"Audio/Piscinas.wav"); float desfase=0;
        foreach(List<object> q in (List<object>)nivel["sonido"]){
            var s=new GameObject("Sonido de agua").AddComponent<AudioSource>(); s.transform.SetParent(aguaRoot.transform); s.transform.position=U(q);
            s.clip=clipAgua; s.loop=true; s.playOnAwake=true; s.volume=.16f; s.spatialBlend=1; s.spread=140; s.dopplerLevel=0; s.rolloffMode=AudioRolloffMode.Linear; s.minDistance=5; s.maxDistance=20; s.pitch=.96f+desfase; desfase+=.02f;
        }
        // postprocesado
        var profile = ScriptableObject.CreateInstance<VolumeProfile>();
        AssetDatabase.DeleteAsset(DIR + "Postproceso20.asset"); AssetDatabase.CreateAsset(profile, DIR + "Postproceso20.asset");
        T Add<T>() where T : VolumeComponent { var v = profile.Add<T>(true); AssetDatabase.AddObjectToAsset(v, profile); return v; }
        var tm = Add<Tonemapping>(); tm.mode.value = TonemappingMode.ACES;
        var ca = Add<ColorAdjustments>(); ca.postExposure.value = .08f; ca.contrast.value = 1; ca.saturation.value = -4;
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
        player.transform.rotation = Quaternion.Euler(0, Mathf.Atan2(F(((List<object>)nivel["mira"])[0])-F(spawn[0]),F(((List<object>)nivel["mira"])[1])-F(spawn[1]))*Mathf.Rad2Deg, 0);
        var cc = player.AddComponent<CharacterController>(); cc.height = 1.8f; cc.radius = .29f; cc.center = new Vector3(0, .9f, 0);
        cc.stepOffset = .32f; cc.slopeLimit = 50; cc.skinWidth = .03f;
        var view = new GameObject("Camara"); view.tag = "MainCamera"; view.transform.SetParent(player.transform, false); view.transform.localPosition = Vector3.up * 1.61f;
        var cam = view.AddComponent<Camera>(); cam.nearClipPlane = .05f; cam.farClipPlane = 170; cam.fieldOfView = 62;
        cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.allowHDR = true;
        var cd = view.AddComponent<UniversalAdditionalCameraData>(); cd.renderPostProcessing = true;
        cd.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing; cd.antialiasingQuality = AntialiasingQuality.High;
        view.AddComponent<AudioListener>();
        var amb=view.AddComponent<AudioSource>();amb.clip=AssetDatabase.LoadAssetAtPath<AudioClip>(DIR+"Audio/Sala.wav");
        amb.loop=true;amb.playOnAwake=true;amb.volume=.026f;amb.spatialBlend=0;
        var ex=player.AddComponent<Explorador20>();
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
        var rutas=(List<object>)nivel["rutas"];
        ex.aguas=aguas.ToArray(); ex.vado=((List<object>)nivel["vado"]).Select(o=>new Vector3(F(((List<object>)o)[0]),0,F(((List<object>)o)[1]))).ToArray();
        ex.destinos=rutas.Select(o=>(string)((Dictionary<string,object>)o)["n"]).ToArray();
        ex.largos=rutas.Select(o=>((List<object>)((Dictionary<string,object>)o)["p"]).Count).ToArray();
        ex.pasos=rutas.SelectMany(o=>((List<object>)((Dictionary<string,object>)o)["p"]).Select(p=>U((List<object>)p))).ToArray();
        // iluminación: todo horneado, sin cielo
        RenderSettings.skybox = null; RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = Color.black;
        RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom; RenderSettings.fog = false;
        var ls = new LightingSettings
        {
            name = "Luz20", bakedGI = true, realtimeGI = false, lightmapper = LightingSettings.Lightmapper.ProgressiveGPU,
            lightmapResolution = 12, lightmapPadding = 3, lightmapMaxSize = 2048, directionalityMode = LightmapsMode.CombinedDirectional,
            directSampleCount = 48, indirectSampleCount = 160, environmentSampleCount = 32, maxBounces = 4,
            ao = true, aoMaxDistance = .27f, aoExponentIndirect = .88f, aoExponentDirect = 0,
            lightmapCompression = LightmapCompression.HighQuality, mixedBakeMode = MixedLightingMode.IndirectOnly,
            filteringMode = LightingSettings.FilterMode.Auto, prioritizeView = false
        };
        AssetDatabase.DeleteAsset(DIR + "Luz20.lighting"); AssetDatabase.CreateAsset(ls, DIR + "Luz20.lighting");
        Lightmapping.lightingSettings = ls;
        EditorSceneManager.SaveScene(scene, ESCENA);
        var lista = EditorBuildSettings.scenes.Where(s => s.path != ESCENA).ToList();
        lista.Insert(0, new EditorBuildSettingsScene(ESCENA, true)); EditorBuildSettings.scenes = lista.ToArray();
        Debug.Log("Backrooms20: escena montada, " + all.Length + " mallas, " + tris + " triángulos, " + c + " colisiones, "+estructura+" mallas de estructura");
    }

    // Solo materiales y compilación, sin volver a hornear la luz (modo por lotes)
    public static void MaterialesYCompilar()
    {
        EditorSceneManager.OpenScene(ESCENA);
        Materiales();
        AssetDatabase.SaveAssets();
        try { Debug.Log("BR20 FOTOS " + Fotos(string.Join(",",Vistas().Keys), 960, 540)); } catch (Exception e) { Debug.LogWarning("BR20 sin fotos " + e.Message); }
        Compilar();
    }

    public static void PrepararDemoEnLote()
    {
        if (!Application.isBatchMode || Lightmapping.isRunning)
            throw new InvalidOperationException("Usar en modo por lotes sin horneado activo");
        if (Environment.GetCommandLineArgs().Contains("-soloGeometria20")) {
            var mi = AssetImporter.GetAtPath(DIR + "Backrooms20.fbx") as ModelImporter;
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
        Debug.Log("BR20 HORNEADO " + LightmapSettings.lightmaps.Length);
        StaticOcclusionCulling.smallestOccluder = 2; StaticOcclusionCulling.smallestHole = .2f; StaticOcclusionCulling.backfaceThreshold = 100;
        Debug.Log("BR20 OCULTACION " + StaticOcclusionCulling.Compute());
        EditorSceneManager.SaveOpenScenes();
        try { Debug.Log("BR20 FOTOS " + Fotos(string.Join(",",Vistas().Keys), 960, 540)); } catch (Exception e) { Debug.LogWarning("BR20 sin fotos " + e.Message); }
        Compilar();
    }

    [MenuItem("Cartografo/Backrooms 20/4 Compilar Windows")]
    public static void Compilar()
    {
        System.IO.Directory.CreateDirectory("Build/Backrooms20");
        PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth = 1600; PlayerSettings.defaultScreenHeight = 900;
        PlayerSettings.bundleVersion = "0.23.0";
        var r = BuildPipeline.BuildPlayer(new[] { "Assets/Scenes/Backrooms20.unity" }, "Build/Backrooms20/Cartografo.exe",
            BuildTarget.StandaloneWindows64, BuildOptions.None);
        Debug.Log("Backrooms20: compilación " + r.summary.result + ", " + r.summary.totalErrors + " errores, " + (r.summary.totalSize / 1048576) + " MB");
        if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) throw new System.Exception(r.summary.result.ToString());
    }

    [MenuItem("Cartografo/Backrooms 20/3 Hornear luz")]
    public static void Hornear()
    {
        if (EditorSceneManager.GetActiveScene().path != ESCENA) EditorSceneManager.OpenScene(ESCENA);
        Lightmapping.BakeAsync();
    }

    // Capturas del motor (no son renders de Blender) desde las vistas de Blender/Revision20/layout.json
    public static string Fotos(string nombres, int w = 1600, int h = 900)
    {
        var lay = (Dictionary<string, object>)Json.Parse(File.ReadAllText("Blender/Revision20/layout.json"));
        var views = (Dictionary<string, object>)lay["views"];
        var cam = Camera.main; var rt = RenderTexture.GetTemporary(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB, 1);
        var old = cam.transform.parent; var pos = cam.transform.localPosition; var rot = cam.transform.localRotation;
        cam.transform.SetParent(null); cam.targetTexture = rt; Directory.CreateDirectory("Prueba20"); string log = "";
        foreach (var n in nombres.Split(','))
        {
            if (!views.ContainsKey(n) || views[n] == null) { log += n + "? "; continue; }
            var v = (List<object>)views[n]; var p = U((List<object>)v[0]); var t = U((List<object>)v[1]);
            cam.transform.SetPositionAndRotation(p, Quaternion.LookRotation(t - p));
            cam.Render(); RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
            File.WriteAllBytes("Prueba20/" + n + ".png", tex.EncodeToPNG()); UnityEngine.Object.DestroyImmediate(tex); log += n + " ";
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
