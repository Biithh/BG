using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.IO;

public static class Montaje
{
    const string ScenePath="Assets/Scenes/Edificio.unity";
    const string Dir="Assets/Generado/";
    [InitializeOnLoadMethod]
    static void Boot() { EditorApplication.delayCall+=FirstImport; }
    static void FirstImport() {
        if(EditorApplication.isCompiling||EditorApplication.isUpdating) {
            EditorApplication.delayCall+=FirstImport; return;
        }
        if(!File.Exists(ScenePath) && !EditorApplication.isPlayingOrWillChangePlaymode &&
            !UnityEngine.SceneManagement.SceneManager.GetActiveScene().isDirty) Create();
    }
    static void Pipeline() {
        var rp=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Dir+"URP.asset");
        if(!rp) {
            var renderer=ScriptableObject.CreateInstance<UniversalRendererData>();
            AssetDatabase.CreateAsset(renderer,Dir+"Renderer.asset");
            rp=ScriptableObject.CreateInstance<UniversalRenderPipelineAsset>();
            var so=new SerializedObject(rp);
            var list=so.FindProperty("m_RendererDataList");
            list.arraySize=1;
            list.GetArrayElementAtIndex(0).objectReferenceValue=renderer;
            so.ApplyModifiedPropertiesWithoutUndo();
            rp.msaaSampleCount=4;
            AssetDatabase.CreateAsset(rp,Dir+"URP.asset");
        }
        GraphicsSettings.defaultRenderPipeline=rp;
        QualitySettings.renderPipeline=rp;
    }
    static void ReadMesh(BinaryReader r,string key,Mesh mesh) {
        int n=r.ReadInt32(),m=r.ReadInt32();
        var vertices=new Vector3[n]; var uv=new Vector2[n]; var colors=new Color[n];
        for(int j=0;j<n;j++) {
            vertices[j]=Read3(r);
            uv[j]=new Vector2(r.ReadSingle(),r.ReadSingle());
            var c=Read3(r); colors[j]=new Color(c.x,c.y,c.z,1);
        }
        var tris=new int[m];
        for(int j=0;j<m;j++)tris[j]=r.ReadInt32();
        // El cambio de ejes Y/Z de Blender invierte la orientación.
        for(int j=0;j<m;j+=3) (tris[j+1],tris[j+2])=(tris[j+2],tris[j+1]);
        mesh.Clear();
        mesh.name=key;
        mesh.indexFormat=IndexFormat.UInt32;
        mesh.vertices=vertices;
        mesh.uv=uv;
        mesh.colors=colors;
        mesh.triangles=tris;
        mesh.RecalculateNormals(); mesh.RecalculateBounds();
    }
    [MenuItem("Cartografo/Actualizar mallas existentes")]
    public static void RefreshMeshes() {
        using var r=new BinaryReader(File.OpenRead("Assets/Resources/Meshes/Nave.bytes"));
        int count=r.ReadInt32();
        for(int i=0;i<count;i++) {
            var key=r.ReadString();
            var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(Dir+key+".asset");
            if(!mesh) throw new IOException("Falta la malla "+key);
            ReadMesh(r,key,mesh);
            EditorUtility.SetDirty(mesh);
        }
        AssetDatabase.SaveAssets();
    }
    static Vector3 Read3(BinaryReader r) => new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
    [MenuItem("Cartografo/Crear o abrir demo")]
    public static void Create() {
        if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
        if(File.Exists(ScenePath)) { EditorSceneManager.OpenScene(ScenePath); return; }
        if(!AssetDatabase.IsValidFolder("Assets/Generado"))AssetDatabase.CreateFolder("Assets","Generado");
        if(!AssetDatabase.IsValidFolder("Assets/Scenes"))AssetDatabase.CreateFolder("Assets","Scenes");
        Pipeline();
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var building=new GameObject("Edificio sin fachada");
        var physics=new GameObject("Colisiones");
        var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Resources/Interior.shader");
        using(var r=new BinaryReader(File.OpenRead("Assets/Resources/Meshes/Nave.bytes"))) {
            int count=r.ReadInt32();
            for(int i=0;i<count;i++) {
                string key=r.ReadString();
                var mesh=new Mesh();
                ReadMesh(r,key,mesh);
                AssetDatabase.CreateAsset(mesh,Dir+key+".asset");
                var mat=new Material(shader);
                var texture=Resources.Load<Texture2D>("Textures/"+key);
                if(texture)mat.mainTexture=texture;
                AssetDatabase.CreateAsset(mat,Dir+key+".mat");
                var part=new GameObject(key);
                part.transform.SetParent(building.transform);
                part.AddComponent<MeshFilter>().sharedMesh=mesh;
                part.AddComponent<MeshRenderer>().sharedMaterial=mat;
            }
            int boxes=r.ReadInt32();
            for(int i=0;i<boxes;i++) {
                var b=physics.AddComponent<BoxCollider>(); b.center=Read3(r); b.size=Read3(r);
            }
        }
        var player=new GameObject("Visitante");
        player.transform.position=new Vector3(0,.04f,-10.65f);
        var cc=player.AddComponent<CharacterController>();
        cc.height=1.8f;cc.radius=.29f;cc.center=Vector3.up*.90f;
        cc.stepOffset=.29f;cc.skinWidth=.032f;cc.minMoveDistance=0;
        var view=new GameObject("Camara");view.tag="MainCamera";
        view.transform.SetParent(player.transform,false);
        view.transform.localPosition=Vector3.up*1.61f;
        var camera=view.AddComponent<Camera>();
        camera.nearClipPlane=.04f;camera.farClipPlane=85;camera.fieldOfView=69;
        camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;
        view.AddComponent<AudioListener>();
        player.AddComponent<Paseo>();
        AssetDatabase.SaveAssets();
        if(!EditorSceneManager.SaveScene(scene,ScenePath))throw new IOException(ScenePath);
        EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(ScenePath,true)};
        if(SceneView.lastActiveSceneView!=null) SceneView.lastActiveSceneView.LookAt(new Vector3(0,1.61f,1),Quaternion.identity,3);
        Debug.Log("Cartógrafo listo. Pulsa Play.");
    }
    [MenuItem("Cartografo/Compilar Windows x64")]
    public static void Build() {
        Create();
        if(!File.Exists(ScenePath))return;
        Directory.CreateDirectory("Build/Windows");
        BuildPipeline.BuildPlayer(new[]{ScenePath},"Build/Windows/Cartografo.exe",BuildTarget.StandaloneWindows64,BuildOptions.None);
    }
}

