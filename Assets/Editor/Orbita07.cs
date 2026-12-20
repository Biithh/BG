using System;
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
using UnityEditor.SceneManagement;
using System.IO;
using System.Collections.Generic;
using UnityEditor.Build.Reporting;
public static class Orbita07 {
 const string path="Assets/Scenes/Orbita07.unity";
 const string dir="Assets/Interior07/";

 [MenuItem("Cartografo/Abrir bolera")]
 public static void Abrir(){if(EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())EditorSceneManager.OpenScene(path);}
 public static void Crear(){
 var scene=EditorSceneManager.OpenScene("Assets/Scenes/Palacio06.unity");
 if(!AssetDatabase.IsValidFolder("Assets/Interior07"))AssetDatabase.CreateFolder("Assets","Interior07");
 var root=new GameObject("Orbita 08");
 var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Orbita.shader");
 if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Shader Orbita");
 var wall=GameObject.Find("Límites del anexo");
 int removed=0;
 foreach(var c in wall.GetComponents<BoxCollider>())if(Mathf.Abs(c.center.x-64.78f)<.01f&&c.size.z>21){
 UnityEngine.Object.DestroyImmediate(c);removed++;}
 if(removed!=1)throw new Exception("Tabique "+removed);
 using var br=new BinaryReader(File.OpenRead("Blender/Revision07/Orbita.bin"));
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

   if(k[0]=='2'){GameObject.Find(k).GetComponent<MeshFilter>().sharedMesh=mesh;continue;}
   var mat=new Material(shader);var key=k.Substring(1);
   mat.SetVector("_Pigmento",new Vector4(rgb.x,rgb.y,rgb.z,1));
   mat.SetVector("_Tipo",new Vector4(rough,key=="Ash"?1:key=="Rug"?2:0,key=="Ice"||key=="Amber"?1:0,metal));
   AssetDatabase.CreateAsset(mat,dir+k+".mat");
   var part=new GameObject(k);part.transform.SetParent(root.transform);
   part.AddComponent<MeshFilter>().sharedMesh=mesh;
   part.AddComponent<MeshRenderer>().sharedMaterial=mat;
 }
 int boxes=br.ReadInt32();
 for(int j=0;j<boxes;j++){var c=root.AddComponent<BoxCollider>();c.center=Vec();c.size=Vec();}
 foreach(float z in new[]{70.5f,82.5f}){
 var c=root.AddComponent<BoxCollider>();c.center=new Vector3(65,-.1f,z);c.size=new Vector3(.43f,.2f,1.9f);}
 for(int j=0;j<8;j++){var c=root.AddComponent<BoxCollider>();c.center=new Vector3(93.3f,.19f,69.5f+2*j);c.size=new Vector3(1.05f,.38f,1.1f);}
 if(!EditorSceneManager.SaveScene(scene,path))throw new Exception("Guardar");
 AssetDatabase.SaveAssets();
 }
 public static void Comprobar(){
 EditorSceneManager.OpenScene(path);
 var cam=Camera.main;
 var body=cam.GetComponentInParent<CharacterController>();
 var umbral=body.GetComponent<Umbral>();umbral.Estado(11);
 body.enabled=false;body.transform.position=new Vector3(55,.04f,68.1f);body.enabled=true;Physics.SyncTransforms();
 void Caminar(float x,float z){
            Vector3 dest=new Vector3(x,0,z);
            for(int i=0;i<1600;i++){
                var delta=dest-body.transform.position;delta.y=0;
                if(delta.magnitude<.055f && body.isGrounded)return;
                body.Move(Vector3.ClampMagnitude(delta,.045f)+Vector3.down*.05f);
            }
            throw new Exception("Paso bloqueado "+body.transform.position+" hacia "+dest);
        }
        
 Caminar(63.96f,68.1f);Caminar(63.96f,70.5f);Caminar(70,70.5f);Caminar(70,72.5f);Caminar(76,72.5f);
 Caminar(76,73.5f);Caminar(92,73.5f);Caminar(92,80.5f);Caminar(70,80.5f);Caminar(70,82.5f);
 Caminar(63.96f,82.5f);Caminar(63.96f,68.1f);Caminar(55,68.1f);
 Debug.Log("Circuito Orbita correcto");
 var rt=RenderTexture.GetTemporary(1280,720,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,4);
        cam.targetTexture=rt;
        var original=cam.transform.position;
        var rotation=cam.transform.rotation;
        void Foto(string label,Vector3 position,Vector3 target) {
        cam.transform.SetPositionAndRotation(position,Quaternion.LookRotation(target-position));
        cam.GetComponent<EspejoTermal>().Preparar(true);
        cam.Render();
        RenderTexture.active=rt;
        var tex=new Texture2D(1280,720,TextureFormat.RGB24,false);
        tex.ReadPixels(new Rect(0,0,1280,720),0,0);
        Directory.CreateDirectory("Vistas07");File.WriteAllBytes("Vistas07/"+label+".png",tex.EncodeToPNG());
        RenderTexture.active=null;
        UnityEngine.Object.DestroyImmediate(tex);
        }
        
 Foto("Paso",new Vector3(63.93f,1.55f,70.5f),new Vector3(69,1.69f,70.5f));
 Foto("Pistas",new Vector3(73.55f,1.57f,68.94f),new Vector3(85,1.62f,75));
 Foto("Alquiler",new Vector3(71.34f,1.56f,72),new Vector3(67,1.48f,76));
 cam.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
 EditorSceneManager.OpenScene(path);
 }
 public static void Compilar(){

 Crear();Comprobar();
         Directory.CreateDirectory("Build/Orbita07");
        PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth=1600;
        PlayerSettings.defaultScreenHeight=900;
        PlayerSettings.bundleVersion="0.7.0";
        var report=BuildPipeline.BuildPlayer(new[]{path},"Build/Orbita07/Cartografo.exe",BuildTarget.StandaloneWindows64,BuildOptions.None);
        if(report.summary.result!=BuildResult.Succeeded)throw new Exception(report.summary.result.ToString());
    }
}



