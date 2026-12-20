using System;
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
using UnityEditor.SceneManagement;
using System.IO;
using System.Collections.Generic;
using UnityEditor.Build.Reporting;
public static class Salas08 {
 const string path="Assets/Scenes/Salas08.unity";
 const string dir="Assets/Interior08/";

 [MenuItem("Cartografo/Abrir salas 08")]
 public static void Abrir(){if(EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())EditorSceneManager.OpenScene(path);}
 public static void Crear(){

 var scene=EditorSceneManager.OpenScene("Assets/Scenes/Orbita07.unity");
 if(!AssetDatabase.IsValidFolder("Assets/Interior08"))AssetDatabase.CreateFolder("Assets","Interior08");
 foreach(var nombre in new[]{"Balneario, hotel y cine","Orbita 08"}){
 var parent=GameObject.Find(nombre);
 foreach(var m in parent.GetComponentsInChildren<MeshFilter>())UnityEngine.Object.DestroyImmediate(m.gameObject);}
 var root=new GameObject("Salas 08");
 var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Salas08.shader");
 if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Shader Salas");
 var atlas=new Texture2D(4096,4096,TextureFormat.RGB24,false,true);
 atlas.LoadRawTextureData(File.ReadAllBytes("Blender/Revision08/Luz128.bin"));atlas.filterMode=FilterMode.Bilinear;
 atlas.Apply();AssetDatabase.CreateAsset(atlas,dir+"Luz.asset");
 var env=new Texture2D[4];
 for(int j=0;j<4;j++){
 var e=new Texture2D(4,4,TextureFormat.RGB24,true,true);
 if(!e.LoadImage(File.ReadAllBytes("Blender/Revision08/Entorno"+j+".png")))throw new Exception("Panorama");
 e.Apply(true);e.wrapModeV=TextureWrapMode.Clamp;e.filterMode=FilterMode.Trilinear;env[j]=e;AssetDatabase.CreateAsset(e,dir+"Entorno"+j+".asset");
 }
 using var br=new BinaryReader(File.OpenRead("Blender/Revision08/Salas.bin"));
  Vector3 Vec()=>new Vector3(br.ReadSingle(),br.ReadSingle(),br.ReadSingle());
  using var luz=new BinaryReader(File.OpenRead("Blender/Revision08/Suave.bin"));
 int count=br.ReadInt32();
  for(int j=0;j<count;j++){
   var k=br.ReadString();var rgb=Vec();
   var rough=br.ReadSingle();var metal=br.ReadSingle();
   int n=br.ReadInt32(),m=br.ReadInt32();
   var v=new Vector3[n];var normals=new Vector3[n];var uv=new Vector2[n];
   for(int a=0;a<n;a++){v[a]=Vec();normals[a]=Vec();uv[a]=new Vector2(br.ReadSingle(),br.ReadSingle());}
   var indices=new int[m];Buffer.BlockCopy(br.ReadBytes(m*4),0,indices,0,m*4);
   var mesh=new Mesh{name=k,indexFormat=IndexFormat.UInt32,vertices=v,normals=normals,uv=uv,triangles=indices};
   var col=new Color32[n];for(int a=0;a<n;a++)col[a]=new Color32(luz.ReadByte(),luz.ReadByte(),luz.ReadByte(),255);
   mesh.colors32=col;mesh.RecalculateBounds();
   AssetDatabase.CreateAsset(mesh,dir+k+".asset");


   var mat=new Material(shader);var key=k.Substring(1);int zone=k[0]-'0';
   int type=key switch{
    "Agua"=>9,"Pantalla"=>10,"Baldosa" or "Piscina" or "Gres"=>2,"Piedra"=>3,"Nogal" or "Latte"=>4,"Ash"=>5,
    "Merlot" or "Butaca" or "Terciopelo"=>6,"Cine" or "Vino" or "Rug" or "Bosque"=>7,"Esfera" or "Jaspe" or "Onix"=>8,_=>0};
   float e=key switch{"Pantalla"=>.5f,"Cielo"=>.84f,"Luz" or "Tulipa" or "Lector"=>.49f,"Salida"=>.35f,"Guia"=>.16f,"Amber"=>.22f,"Ice"=>.58f,_=>0};
   mat.SetVector("_Pigmento",new Vector4(rgb.x,rgb.y,rgb.z,1));
   mat.SetVector("_Acabado",new Vector4(rough,(type==6||type==8||key=="Piel"||key=="Red"||key=="Welting"||key=="Oxford")?1:0,0,0));
   mat.SetVector("_Tipo",new Vector4(zone,type,e,metal));
   mat.SetTexture("_Luz",atlas);mat.SetTexture("_Entorno",env[zone]);
   AssetDatabase.CreateAsset(mat,dir+k+".mat");
   var part=new GameObject(k);part.transform.SetParent(root.transform);
   part.layer=type==9?29:zone==0?28:zone==3?27:0;
   part.AddComponent<MeshFilter>().sharedMesh=mesh;
   part.AddComponent<MeshRenderer>().sharedMaterial=mat;
 }
 if(luz.BaseStream.Position!=luz.BaseStream.Length)throw new Exception("Datos de iluminación");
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
        
 Caminar(55,52);Caminar(58.48f,52);Caminar(51.5f,52);Caminar(55,52);Caminar(55,38.17f);
 Caminar(46.7f,38.17f);Caminar(46.7f,10.5f);Caminar(63.4f,10.5f);Caminar(63.4f,38.17f);
 Caminar(55,38.17f);Caminar(55,68.1f);Caminar(63.96f,68.1f);Caminar(63.96f,70.5f);Caminar(70,70.5f);Caminar(70,72.5f);Caminar(76,72.5f);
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
        Directory.CreateDirectory("Vistas08");File.WriteAllBytes("Vistas08/"+label+".png",tex.EncodeToPNG());
        RenderTexture.active=null;
        UnityEngine.Object.DestroyImmediate(tex);
        }
        
 Foto("Bolera",new Vector3(70.35f,1.56f,71.88f),new Vector3(76f,1.18f,74.62f));
 Foto("Cine",new Vector3(54.36f,1.57f,69.28f),new Vector3(57f,2.7f,82f));
 Foto("Hotel",new Vector3(54.45f,1.56f,42.34f),new Vector3(55.58f,1.54f,47.76f));
 Foto("Piscina",new Vector3(49.52f,1.58f,16.33f),new Vector3(55.1f,2.1f,23.73f));
 Foto("Lectura",new Vector3(56.88f,1.56f,51.57f),new Vector3(60.5f,1.28f,52.26f));
 Foto("Butacas",new Vector3(54.7f,1.52f,76.26f),new Vector3(52.5f,0.9f,75.2f));
 Foto("Bolas",new Vector3(73.41f,1.27f,73.43f),new Vector3(74.12f,0.64f,74.51f));
 Foto("Orilla",new Vector3(51.85f,1.6f,10.48f),new Vector3(55.75f,2f,22.69f));
 Foto("Alquiler",new Vector3(71.34f,1.56f,72f),new Vector3(67f,1.48f,76f));
 Foto("Pistas",new Vector3(73.55f,1.57f,68.94f),new Vector3(85,1.62f,75));
 cam.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
 EditorSceneManager.OpenScene(path);
 }
 public static void Revisar(){Crear();Comprobar();}
 public static void Compilar(){

 Crear();Comprobar();
         Directory.CreateDirectory("Build/Salas08");
        PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth=1600;
        PlayerSettings.defaultScreenHeight=900;
        PlayerSettings.bundleVersion="0.8.0";
        var report=BuildPipeline.BuildPlayer(new[]{path},"Build/Salas08/Cartografo.exe",BuildTarget.StandaloneWindows64,BuildOptions.None);
        if(report.summary.result!=BuildResult.Succeeded)throw new Exception(report.summary.result.ToString());
    }
}



