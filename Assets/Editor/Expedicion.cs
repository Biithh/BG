using System;
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
using UnityEditor.SceneManagement;
using System.IO;
using System.Collections.Generic;
using UnityEditor.Build.Reporting;
public static class Expedicion {
 const string path="Assets/Scenes/Umbral.unity";
 const string dir="Assets/Interior03/";
 [MenuItem("Cartografo/Iniciar expedición")]
 public static void Jugar(){
  if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
  EditorSceneManager.OpenScene(path);
  EditorApplication.isPlaying=true;
 }
 public static void Abrir(){
  if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
  EditorSceneManager.OpenScene(path);
  if(SceneView.lastActiveSceneView)SceneView.lastActiveSceneView.LookAt(new Vector3(0,1.58f,-3),Quaternion.identity,5);
 }
 public static void Contacto(){
  string asset=dir+"Contacto.asset";
  var tex=AssetDatabase.LoadAssetAtPath<Texture3D>(asset);
  bool create=!tex;
  if(create)tex=new Texture3D(768,384,80,TextureFormat.R8,false);
  tex.SetPixelData(File.ReadAllBytes("Blender/Umbral/contacto.bin"),0);
  tex.wrapMode=TextureWrapMode.Clamp;tex.filterMode=FilterMode.Bilinear;tex.Apply();
  if(create)AssetDatabase.CreateAsset(tex,asset);
  foreach(var file in Directory.GetFiles(dir,"*.mat")){
   var mat=AssetDatabase.LoadAssetAtPath<Material>(file);
   mat.SetTexture("_AO",tex);EditorUtility.SetDirty(mat);
  }
  EditorUtility.SetDirty(tex);AssetDatabase.SaveAssets();
 }
 public static void Acabado(){
  var scene=EditorSceneManager.OpenScene(path);
  if(!GameObject.Find("Herramientas")){
   Sector.Detalles();
   AssetDatabase.SaveAssets();EditorSceneManager.SaveScene(scene,path);
  }
  Compilar();
 }
 public static void Importar(){
  if(File.Exists(path))throw new IOException("Escena ya creada");
  if(!AssetDatabase.IsValidFolder("Assets/Interior03"))AssetDatabase.CreateFolder("Assets","Interior03");
  var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
  var root=new GameObject("Edificio sin fachada 0.3");
  var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Fluorescentes.shader");
  var mats=new List<Material>();
  using var br=new BinaryReader(File.OpenRead("Blender/Interior03.bin"));
  Vector3 Vec()=>new Vector3(br.ReadSingle(),br.ReadSingle(),br.ReadSingle());
  int count=br.ReadInt32();
  for(int j=0;j<count;j++){
   var k=br.ReadString();var rgb=Vec();
   var rough=br.ReadSingle();var metal=br.ReadSingle();
   int n=br.ReadInt32(),m=br.ReadInt32();
   var v=new Vector3[n];var normals=new Vector3[n];var uv=new Vector2[n];
   for(int a=0;a<n;a++){v[a]=Vec();normals[a]=Vec();uv[a]=new Vector2(br.ReadSingle(),br.ReadSingle());}
   var indices=new int[m];Buffer.BlockCopy(br.ReadBytes(m*4),0,indices,0,m*4);
   var mesh=new Mesh{name=k,indexFormat=IndexFormat.UInt32,vertices=v,normals=normals,uv=uv,triangles=indices};
   mesh.RecalculateBounds();
   AssetDatabase.CreateAsset(mesh,dir+k+".asset");
   var mat=new Material(shader);
   int type=k switch {"Neon" or "Frio"=>1,"Roble"=>2,"Azulejo"=>3,"Baldosa"=>4,"Terrazo"=>5,"Papel"=>6,_=>0};
   mat.SetVector("_Tinte",new Vector4(rgb.x,rgb.y,rgb.z,1));
   mat.SetVector("_Datos",new Vector4(rough,metal,type,0));
   var tex=Resources.Load<Texture2D>("Textures/"+k);
   if(tex)mat.mainTexture=tex;
   mats.Add(mat);
   var part=new GameObject(k);part.transform.SetParent(root.transform);
   part.AddComponent<MeshFilter>().sharedMesh=mesh;
   part.AddComponent<MeshRenderer>().sharedMaterial=mat;
  }
  var physics=new GameObject("Colisiones");
  int boxes=br.ReadInt32();
  for(int j=0;j<boxes;j++){
   var box=physics.AddComponent<BoxCollider>();box.center=Vec();box.size=Vec();
  }
  int lights=br.ReadInt32(),size=br.ReadInt32();
  var lamps=new Texture2D(lights,1,TextureFormat.RGBAFloat,false,true);
  lamps.LoadRawTextureData(br.ReadBytes(lights*16));lamps.Apply();
  AssetDatabase.CreateAsset(lamps,dir+"Fuentes.asset");
  int width=8*size,height=((lights+7)/8)*size;
  var depth=new Texture2D(width,height,TextureFormat.RFloat,false,true);
  var data=new byte[width*height*4];
  for(int j=0;j<lights;j++)for(int y=0;y<size;y++)
   br.Read(data,4*((j/8*size+y)*width+j%8*size),size*4);
  depth.LoadRawTextureData(data);depth.Apply();
  AssetDatabase.CreateAsset(depth,dir+"Visibilidad.asset");
  for(int j=0;j<count;j++){
   var mat=mats[j];var d=mat.GetVector("_Datos");d.w=lights;
   mat.SetVector("_Datos",d);mat.SetTexture("_Sombras",depth);mat.SetTexture("_Luces",lamps);
   AssetDatabase.CreateAsset(mat,dir+root.transform.GetChild(j).name+".mat");
  }
  var player=new GameObject("Visitante");player.transform.position=new Vector3(0,.04f,-18.45f);
  var cc=player.AddComponent<CharacterController>();cc.height=1.8f;cc.radius=.29f;cc.center=Vector3.up*.9f;cc.stepOffset=.29f;cc.skinWidth=.032f;cc.minMoveDistance=0;
  var view=new GameObject("Camara");view.tag="MainCamera";view.transform.SetParent(player.transform,false);view.transform.localPosition=Vector3.up*1.61f;
  var camera=view.AddComponent<Camera>();camera.nearClipPlane=.035f;camera.farClipPlane=95;camera.fieldOfView=69;
  camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;
  view.AddComponent<AudioListener>();player.AddComponent<Paseo>();
  var umbral=player.AddComponent<Umbral>();
  umbral.apertura=Resources.Load<AudioClip>("Audio/Induccion");
  umbral.cruce=Resources.Load<AudioClip>("Audio/Desfase");
  AssetDatabase.StartAssetEditing();
  try{Sector.Crear(umbral);}finally{AssetDatabase.StopAssetEditing();}
  AssetDatabase.SaveAssets();
  if(!EditorSceneManager.SaveScene(scene,path))throw new IOException(path);
  EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(path,true)};
  Contacto();Comprobar();
 }
 public static void Comprobar(){
 EditorSceneManager.OpenScene(path);
        var cam=Camera.main;
        var body=cam.GetComponentInParent<CharacterController>();
        if(!GameObject.Find("Verde") || !body) throw new Exception("Montaje incompleto");
        foreach(var key in new[]{"Red","Aire","Conducto","Balasto","Paso","Suela"})
            for(int i=0;i<6;i++) {
                string name=key=="Paso" || key=="Suela" ? key+i : key;
                if(!Resources.Load<AudioClip>("Audio/"+name))throw new Exception(name);
            }
        Physics.SyncTransforms();
        Vector3 start=body.transform.position;
        var umbral=body.GetComponent<Umbral>();
        if(!umbral.apertura||!umbral.cruce)throw new Exception("Falta audio");
        umbral.Estado(-1);Physics.SyncTransforms();
        for(int i=0;i<175;i++)body.Move(new Vector3(0,-.05f,.04f));
        if(body.transform.position.z> -13)throw new Exception("Puerta atravesada");
        umbral.Estado(10);Physics.SyncTransforms();
        for(int i=0;i<224;i++)body.Move(new Vector3(0,-.05f,.04f));
        Debug.Log("Entrada "+body.transform.position);
        if(body.transform.position.z<-5 || !body.isGrounded) throw new Exception("Entrada bloqueada");
        void Caminar(float x,float z){
            Vector3 dest=new Vector3(x,0,z);
            for(int i=0;i<1600;i++){
                var delta=dest-body.transform.position;delta.y=0;
                if(delta.magnitude<.055f && body.isGrounded)return;
                body.Move(Vector3.ClampMagnitude(delta,.045f)+Vector3.down*.05f);
            }
            throw new Exception("Paso bloqueado "+body.transform.position+" hacia "+dest);
        }
        Caminar(0,-3.42f);Caminar(16.7f,-3.42f);Caminar(47.2f,-3.53f);
        Caminar(47.2f,-1);Caminar(50.5f,-1);Caminar(50.5f,1);
        Caminar(47.2f,1);Caminar(47.2f,3.52f);Caminar(30.7f,3.52f);
        Caminar(30.7f,-.89f);Caminar(27.59f,-.89f);Caminar(27.59f,3.48f);
        Caminar(6.56f,3.48f);Caminar(6.56f,-3.42f);Caminar(0,-3.42f);Caminar(0,-10.65f);
        Debug.Log("Recorrido continuo completado desde la entrada hasta las duchas y vuelta");
        foreach(int sign in new[]{-1,1}) {
            body.enabled=false;
            body.transform.position=new Vector3(14*sign,.04f,8);
            body.enabled=true;
            Physics.SyncTransforms();
            for(int i=0;i<700;i++)body.Move(new Vector3(-sign*.04f,-.05f,0));
            Debug.Log("Escaleras "+body.transform.position);
            if(body.transform.position.x*sign>-13 || !body.isGrounded)throw new Exception("Escalera bloqueada");
        }
        body.enabled=false;
        body.transform.position=start;
        body.enabled=true;
        var rt=RenderTexture.GetTemporary(1280,720,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,4);
        cam.targetTexture=rt;
        var original=cam.transform.position;
        var rotation=cam.transform.rotation;
        void Foto(string label,Vector3 position,Vector3 target) {
        cam.transform.SetPositionAndRotation(position,Quaternion.LookRotation(target-position));
        cam.Render();
        RenderTexture.active=rt;
        var tex=new Texture2D(1280,720,TextureFormat.RGB24,false);
        tex.ReadPixels(new Rect(0,0,1280,720),0,0);
        Directory.CreateDirectory("Vistas03");File.WriteAllBytes("Vistas03/"+label+".png",tex.EncodeToPNG());
        RenderTexture.active=null;
        UnityEngine.Object.DestroyImmediate(tex);
        }
        umbral.Estado(-1);Foto("Camara",original,original+Vector3.forward);
        umbral.Estado(6.1f);Foto("Carga",original,original+Vector3.forward);
        umbral.Estado(10);Foto("Apertura",original,original+Vector3.forward);
        Foto("Arco",new Vector3(22,1.66f,-3.6f),new Vector3(24,2.38f,-1.85f));
        Foto("Matriz",new Vector3(9,1.6f,16.3f),new Vector3(9,1.63f,30));
        body.enabled=false;body.transform.position=new Vector3(9,.04f,26);body.enabled=true;
        umbral.Encuentros(1.25f);
        Foto("Operario",new Vector3(10,1.5f,28.2f),new Vector3(9,1.13f,30.4f));
        umbral.Encuentros(4.5f);
        if(umbral.personas[0].gameObject.activeSelf)throw new Exception("Fallo de noclip");
        Foto("Marca",new Vector3(9,1.6f,31),new Vector3(9,1.28f,34));
        Foto("Garaje",new Vector3(220,1.6f,3.8f),new Vector3(220,1.36f,-4));
        Foto("Tienda",new Vector3(260,1.6f,0),new Vector3(270,1.5f,-1));
        body.enabled=false;body.transform.position=new Vector3(13.45f,.04f,4);body.enabled=true;
        Caminar(13.45f,11.6f);Caminar(1.7f,11.6f);Caminar(1.7f,14.68f);
        Caminar(9,14.68f);Caminar(9,33.52f);
        Debug.Log("Acceso a matriz desde galería confirmado");
        for(int j=0;j<2;j++){
         var puerta=umbral.entradas[j];body.enabled=false;body.transform.position=puerta+new Vector3(0,.04f,-2.5f);body.enabled=true;
         Caminar(puerta.x,puerta.z-.48f);
         if(umbral.Destino(body.transform.position,false)!=j)throw new Exception("Marca inaccesible");
         puerta=umbral.salidas[j];body.enabled=false;body.transform.position=puerta+new Vector3(0,.04f,-1.23f);body.enabled=true;
         Caminar(puerta.x,puerta.z-.48f);
         if(umbral.Destino(body.transform.position,true)!=j)throw new Exception("Retorno inaccesible");
        }
        Debug.Log("Accesos y retornos de las dos marcas comprobados");
        body.enabled=false;body.transform.position=start;body.enabled=true;
        Foto("Nave",new Vector3(1,1.61f,-5.51f),new Vector3(0,1.95f,5));
        Foto("Archivo",new Vector3(5.65f,1.6f,-1.7f),new Vector3(10,1.3f,0));
        Foto("Telefono",new Vector3(-6,1.61f,11.1f),new Vector3(-11,1.5f,12.6f));
        Foto("Espera",new Vector3(6.34f,1.42f,-5.18f),new Vector3(6.44f,1.26f,-.38f));
        Foto("Pasaje",new Vector3(18.35f,1.53f,-3.85f),new Vector3(26,1.6f,-3.13f));
        Foto("Detalle",new Vector3(-9.86f,1.49f,12.58f),new Vector3(-10,1.428f,12.795f));
        Foto("Taquillas",new Vector3(38.1f,1.52f,-3.68f),new Vector3(43,1.25f,-1.7f));
        Foto("Duchas",new Vector3(49,1.55f,-6.6f),new Vector3(52,1.2f,1));
        cam.transform.SetPositionAndRotation(original,rotation);
        cam.targetTexture=null;
        RenderTexture.ReleaseTemporary(rt);

 }
 public static void Compilar(){
 Contacto();
 Comprobar();
         Directory.CreateDirectory("Build/Demo03");
        PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth=1600;
        PlayerSettings.defaultScreenHeight=900;
        PlayerSettings.bundleVersion="0.3.0";
        var report=BuildPipeline.BuildPlayer(new[]{path},"Build/Demo03/Cartografo.exe",BuildTarget.StandaloneWindows64,BuildOptions.None);
        if(report.summary.result!=BuildResult.Succeeded)throw new Exception(report.summary.result.ToString());
    }
}