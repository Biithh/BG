using System;
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
using UnityEditor.SceneManagement;
using System.IO;
using System.Collections.Generic;
using UnityEditor.Build.Reporting;
public static class Induccion {
 const string path="Assets/Scenes/Induccion.unity";
 const string dir="Assets/Interior03/";
 [MenuItem("Cartografo/Jugar con compuerta final")]
 public static void Jugar(){
  if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
  EditorSceneManager.OpenScene(path);
  EditorApplication.isPlaying=true;
 }
 public static void Abrir(){
  if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
  EditorSceneManager.OpenScene(path);
  if(SceneView.lastActiveSceneView)SceneView.lastActiveSceneView.LookAt(new Vector3(0,1.58f,-13),Quaternion.identity,5);
 }

 public static void Montar(){
  if(File.Exists(path))throw new IOException("Ya existe la sala");
  var scene=EditorSceneManager.OpenScene("Assets/Scenes/Umbral.unity");
  var gate=UnityEngine.Object.FindFirstObjectByType<Umbral>();
  var lab=GameObject.Find("Cámara de inducción");
  using var reader=new BinaryReader(File.OpenRead("Blender/CamaraFinal/Puerta.bin"));
  Vector3 V()=>new Vector3(reader.ReadSingle(),reader.ReadSingle(),reader.ReadSingle());
  int index=0;
  foreach(var go in new[]{lab,gate.izquierda.gameObject,gate.derecha.gameObject}){
    int n=reader.ReadInt32(),m=reader.ReadInt32();
    var pos=new Vector3[n];var normals=new Vector3[n];var colors=new Color[n];var triangles=new int[m];
    for(int j=0;j<n;j++){
      pos[j]=V();normals[j]=V();var c=V();colors[j]=new Color(c.x,c.y,c.z,reader.ReadSingle());
    }
    Buffer.BlockCopy(reader.ReadBytes(4*m),0,triangles,0,4*m);
    var mesh=new Mesh{name=go.name,indexFormat=IndexFormat.UInt32,vertices=pos,normals=normals,colors=colors,triangles=triangles};
    mesh.RecalculateBounds();AssetDatabase.CreateAsset(mesh,dir+"PuertaFinal"+index++ +".asset");
    go.GetComponent<MeshFilter>().sharedMesh=mesh;
    Debug.Log(go.name+" desde Blender "+m/3);
  }
  foreach(var b in lab.GetComponents<BoxCollider>())UnityEngine.Object.DestroyImmediate(b);
  void Box(float x,float y,float z,float w,float h,float d){
   var b=lab.AddComponent<BoxCollider>();b.center=new Vector3(x,y,z);b.size=new Vector3(w,h,d);
  }
  Box(0,-.1f,-16.35f,10,.2f,8.7f);Box(0,2.4f,-20.78f,10,4.8f,.2f);
  foreach(int side in new[]{-1,1}){
    Box(4.47f*side,2.4f,-16.5f,.28f,4.8f,8.64f);
    Box(2.98f*side,1.42f,-12.63f,3.62f,2.84f,1);
  }
  gate.campo.transform.position=Vector3.forward*.12f;
  gate.transform.position=new Vector3(0,.04f,-18.68f);
  var cam=gate.GetComponentInChildren<Camera>();cam.fieldOfView=61;
  if(!EditorSceneManager.SaveScene(scene,path))throw new IOException(path);
  EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(path,true)};
  AssetDatabase.SaveAssets(); Compilar();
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
        Directory.CreateDirectory("VistasAjustes");File.WriteAllBytes("VistasAjustes/"+label+".png",tex.EncodeToPNG());
        RenderTexture.active=null;
        UnityEngine.Object.DestroyImmediate(tex);
        }
        umbral.Estado(-1);Foto("Camara",original,original+Vector3.forward);
        umbral.Estado(3);Foto("Vacio",original,original+Vector3.forward);umbral.Estado(6.1f);Foto("Carga",original,original+Vector3.forward);
        umbral.Estado(7.92f);Foto("Blanco",original,original+Vector3.forward);umbral.Estado(10);Foto("Apertura",original,original+Vector3.forward);
        Foto("Arco",new Vector3(22,1.66f,-3.6f),new Vector3(24,2.38f,-1.85f));
        Foto("Matriz",new Vector3(9,1.6f,16.3f),new Vector3(9,1.63f,30));
        body.enabled=false;body.transform.position=new Vector3(9,.04f,26);body.enabled=true;
        if(umbral.personas[0].gameObject.activeSelf)throw new Exception("Personaje provisional activo");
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

 Comprobar();
         Directory.CreateDirectory("Build/Ajustes");
        PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth=1600;
        PlayerSettings.defaultScreenHeight=900;
        PlayerSettings.bundleVersion="0.3.2";
        var report=BuildPipeline.BuildPlayer(new[]{path},"Build/Ajustes/Cartografo.exe",BuildTarget.StandaloneWindows64,BuildOptions.None);
        if(report.summary.result!=BuildResult.Succeeded)throw new Exception(report.summary.result.ToString());
    }
}