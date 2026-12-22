using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;

public static class Salas17 {
    [System.Serializable] class Punto { public float x,z,y,w,d,h; }
    [System.Serializable] class Plano { public float altura; public Punto[] luces,cajas; }
    const string Escena="Assets/Scenes/Backrooms15.unity", Dir="Assets/Salas17/";
    static readonly Vector3 traslado=Vector3.back*24;
    public static void AlinearEntrada(Transform sala){
        if(sala.position.z<=-12)return;
        sala.position+=traslado;
        foreach(var t in sala.GetComponentsInChildren<Transform>())
            if(t.name.StartsWith("Sala0_Jamba")||t.name=="Sala0_Dintel2") t.position-=traslado;
        Object.FindFirstObjectByType<Explorador15>().transform.position+=traslado;
        var tablero=Object.FindFirstObjectByType<Tablero>();
        tablero.origen+=traslado;
        PrefabUtility.RecordPrefabInstancePropertyModifications(sala);
        PrefabUtility.RecordPrefabInstancePropertyModifications(tablero);
    }
    public static void Montar(){
        var e=EditorSceneManager.OpenScene(Escena);
        var anterior=GameObject.Find("Galerias17");
        var sala=GameObject.Find("Sala0").transform;
        if(anterior)Object.DestroyImmediate(anterior);
        AlinearEntrada(sala);
        var mi=(ModelImporter)AssetImporter.GetAtPath(Dir+"Salas.fbx");
        mi.bakeAxisConversion=true;mi.importAnimation=false;mi.importLights=false;mi.importCameras=false;
        mi.SaveAndReimport();
        var go=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Dir+"Salas.fbx"));go.name="Galerias17";
        var materiales=new System.Collections.Generic.Dictionary<string,Material>();
        var bb=new Bounds(new Vector3(36,1,-12),Vector3.zero);
        foreach(var mr in go.GetComponentsInChildren<MeshRenderer>()){
            string k=mr.name.StartsWith("Butaca")?"plastic_monobloc_chair_01":mr.name.Split('_')[0];
            if(!materiales.TryGetValue(k,out var m)){
                var baseMat=AssetDatabase.LoadAssetAtPath<Material>("Assets/Backrooms15/Materiales/"+k+".mat");
                if(!baseMat)throw new System.Exception(mr.name);
                var ruta=Dir+k+".mat";
                m=AssetDatabase.LoadAssetAtPath<Material>(ruta);
                if(!m){m=new Material(baseMat);AssetDatabase.CreateAsset(m,ruta);}
                else m.CopyPropertiesFromMaterial(baseMat);
                if(k=="plastic_monobloc_chair_01")m.SetColor("_BaseColor",new Color(.72f,.45f,.23f));
                if(k=="Papel")m.SetColor("_BaseColor",new Color(1,.95f,.71f));
                if(k=="Techo"||k=="Marco"||k=="Difusor"||k=="Apagado"||k=="Metal"){
                    m.shader=Shader.Find("BG/Techo19");
                    m.SetFloat("_Parte",k=="Techo"?0:k=="Marco"?1:k=="Difusor"?2:k=="Metal"?4:3);
                }else if(k=="Papel"||k=="Moqueta"||k=="Zocalo"||k=="plastic_monobloc_chair_01"){
                    m.EnableKeyword("_EMISSION");m.SetTexture("_EmissionMap",m.GetTexture("_BaseMap"));
                    m.SetTextureScale("_EmissionMap",m.GetTextureScale("_BaseMap"));
                    var tinte=k=="Moqueta"?new Color(.54f,.49f,.41f):k=="plastic_monobloc_chair_01"?new Color(.28f,.18f,.12f):new Color(.52f,.47f,.36f);
                    m.SetColor("_EmissionColor",tinte);
                }
                EditorUtility.SetDirty(m);materiales.Add(k,m);
            }
            mr.sharedMaterial=m;
            if(k=="Techo"||k=="Marco"||k=="Difusor"||k=="Apagado"||k=="Metal")mr.shadowCastingMode=ShadowCastingMode.Off;
            mr.lightProbeUsage=LightProbeUsage.Off;bb.Encapsulate(mr.bounds);
        }
        Debug.Log("GALERIAS limites "+bb+" sala "+sala.position);
        if(bb.min.z< -25||bb.max.z>57||bb.min.x< -1||bb.max.x<71)throw new System.Exception("Ejes FBX");
        var p=JsonUtility.FromJson<Plano>(File.ReadAllText("Blender/Salas17/planta.json"));
        if(Mathf.Abs(bb.max.y-p.altura-.09f)>.02f)throw new System.Exception("Altura del modelo distinta del plano");
        foreach(var b in p.cajas){
            var c=go.AddComponent<BoxCollider>();c.center=new Vector3(b.x,b.y,b.z);c.size=new Vector3(b.w,b.h,b.d);
        }
        // Desactivar únicamente las secciones sustituidas del FBX original.
        string[] renovados={"Moqueta","Parquet","Suelo","Techo","Papel","Zocalo","Rayas","Lunares","Azulejo","Difusor","DifusorFrio","Apagado","Marco","Grafito","Roble","Barniz","Laton","Yeso"};
        foreach(var r in GameObject.Find("Backrooms").GetComponentsInChildren<MeshRenderer>(true)){
            var k=r.name.Split('_')[0];
            if(renovados.Contains(k)){r.enabled=false;continue;}
        }
        // Reservar el barrido completo de la puerta del dormitorio y su zona de paso.
        foreach(var mueble in new[]{"old_bed_frame.001","Colchon"}){
            var t=GameObject.Find(mueble).transform;
            if(Mathf.Abs(t.position.x-20.2f)<.01f)t.position+=Vector3.right*.72f;
        }
        foreach(var n in new[]{"Grupo0","Grupo1"}){
            foreach(var c in GameObject.Find(n).GetComponents<BoxCollider>()){
                if((c.center-new Vector3(20.19528f,.5f,10.60241f)).sqrMagnitude<.0001f)
                    c.center+=Vector3.right*.72f;
                float ancho=Mathf.Min(c.size.x,c.size.z);
                if((Mathf.Abs(ancho-.2f)<.001f||ancho<.021f)&&c.center.y>0)c.enabled=false;
            }
        }
        foreach(var t in e.GetRootGameObjects().SelectMany(o=>o.GetComponentsInChildren<Transform>(true))){
            if(t.name.StartsWith("MuroSala0_")||t.name.StartsWith("Sala0_Jamba")||t.name=="Sala0_Dintel2")t.gameObject.SetActive(false);
        }
        go.AddComponent<Fluorescentes19>();
        foreach(var q in p.luces){
            var l=new GameObject("Fluorescente").AddComponent<Light>();
            l.transform.SetParent(go.transform,false);l.transform.position=new Vector3(q.x,q.y-.19f,q.z);
            l.transform.rotation=Quaternion.Euler(90,0,0);
            l.type=LightType.Spot;l.spotAngle=148;l.innerSpotAngle=76;l.range=8.8f;l.intensity=q.y>4.5f?6.5f:5.7f;
            l.color=q.x<24?new Color(.96f,.97f,.92f):new Color(1,.93f,.78f);
            l.gameObject.AddComponent<UniversalAdditionalLightData>();
        }
        Physics.SyncTransforms();
        Debug.Log("GALERIAS entrada "+Object.FindFirstObjectByType<Explorador15>().transform.position+" tablero "+Object.FindFirstObjectByType<Tablero>().origen);
        EditorSceneManager.MarkSceneDirty(e);EditorSceneManager.SaveScene(e);AssetDatabase.SaveAssets();
        Compilar();
    }
    public static void Compilar(){
        Directory.CreateDirectory("Build/Windows");
        var r=BuildPipeline.BuildPlayer(new[]{Escena},"Build/Windows/Cartografo.exe",BuildTarget.StandaloneWindows64,BuildOptions.None);
        if(r.summary.result!=UnityEditor.Build.Reporting.BuildResult.Succeeded)throw new System.Exception("Build Salas17");
    }
}

