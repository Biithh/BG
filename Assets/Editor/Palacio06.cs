using System;
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
using UnityEditor.SceneManagement;
using System.IO;
using System.Collections.Generic;
using UnityEditor.Build.Reporting;
public static class Palacio06 {
 const string path="Assets/Scenes/Palacio06.unity";
 const string dir="Assets/Interior06/";
 [MenuItem("Cartografo/Termas y cine")]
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
 static void Persona(string key,Material baseMat, Paseo p,bool mujer){
 using var r=new BinaryReader(File.OpenRead("Blender/Revision04/"+key+".bin"));
 Vector3 V()=>new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
 var go=new GameObject(key);
 var bones=new Transform[r.ReadInt32()];
 var pose=new Matrix4x4[bones.Length];
 for(int i=0;i<bones.Length;i++){
  var b=bones[i]=new GameObject(r.ReadString()).transform;
  int parent=r.ReadInt32();b.SetParent(parent<0?go.transform:bones[parent]);b.position=V();
  pose[i]=b.worldToLocalMatrix;
 }
 int n=r.ReadInt32(),m=r.ReadInt32();
 var v=new Vector3[n];var normals=new Vector3[n];var uv=new Vector2[n];var weights=new BoneWeight[n];
 for(int j=0;j<n;j++){
 v[j]=V();normals[j]=V();uv[j]=new Vector2(r.ReadSingle(),r.ReadSingle());
 weights[j]=new BoneWeight{boneIndex0=r.ReadInt32(),weight0=r.ReadSingle(),boneIndex1=r.ReadInt32(),weight1=r.ReadSingle(),boneIndex2=r.ReadInt32(),weight2=r.ReadSingle(),boneIndex3=r.ReadInt32(),weight3=r.ReadSingle()};
 }
 var idx=new int[m];Buffer.BlockCopy(r.ReadBytes(4*m),0,idx,0,4*m);
 var mesh=new Mesh{name=key,vertices=v,normals=normals,uv=uv,triangles=idx,bindposes=pose,boneWeights=weights};
 mesh.RecalculateBounds();AssetDatabase.CreateAsset(mesh,dir+key+".asset");
 var mat=new Material(baseMat);mat.mainTexture=AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/"+key+".png");
 var props=mat.GetVector("_Datos");props.z=7;mat.SetVector("_Datos",props);mat.SetVector("_Tinte",new Vector4(1.34f,1.34f,1.34f,1));
 AssetDatabase.CreateAsset(mat,dir+key+".mat");
 var skin=go.AddComponent<SkinnedMeshRenderer>();skin.sharedMesh=mesh;skin.bones=bones;skin.rootBone=bones[0];skin.sharedMaterial=mat;
 skin.localBounds=new Bounds(Vector3.zero,new Vector3(3,4,3));skin.updateWhenOffscreen=true;
 var c=go.AddComponent<Civil>();c.huesos=bones;c.visitante=p;c.lectora=mujer;
 go.transform.SetPositionAndRotation(mujer?new Vector3(1.46f,0,4.46f):new Vector3(-1.41f,0,4.89f),Quaternion.Euler(0,mujer?-97.5f:24.16f,0));
 var col=go.AddComponent<CapsuleCollider>();col.radius=.28f;col.height=1.72f;col.center=Vector3.up*.86f;
 var rb=go.AddComponent<Rigidbody>();rb.isKinematic=true;rb.useGravity=false;
 }
 static void Agregar(){
  var root=new GameObject("Balneario, hotel y cine");
  var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Palacio.shader");

  using var br=new BinaryReader(File.OpenRead("Blender/Anexo06.bin"));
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
   var mat=new Material(shader);var key=k.Substring(1);
   int type=key switch{"Agua"=>9,"Baldosa"=>2,"Piedra"=>3,"Nogal"=>4,"Butaca" or "Terciopelo"=>6,_=>0};
   float e=key switch{"Cielo"=>.98f,"Pantalla"=>.48f,"Luz" or "Tulipa"=>.54f,"Salida"=>.35f,"Guia"=>.16f,_=>0};
   mat.SetVector("_Pigmento",new Vector4(rgb.x,rgb.y,rgb.z,1));
   mat.SetVector("_Tipo",new Vector4(k[0]-'0',type,e,metal));
   AssetDatabase.CreateAsset(mat,dir+k+".mat");
   var part=new GameObject(k);part.layer=type==9?29:28;part.transform.SetParent(root.transform);
   part.AddComponent<MeshFilter>().sharedMesh=mesh;
   part.AddComponent<MeshRenderer>().sharedMaterial=mat;
  }

 Camera.main.gameObject.AddComponent<EspejoTermal>();
 var col=new GameObject("Límites del anexo");
 void B(float x,float z,float w,float d,float h=3,float y=0){
  var box=col.AddComponent<BoxCollider>();box.center=new Vector3(x+55,y+h/2,z);box.size=new Vector3(w,h,d);
 }
 B(0,24,20,30,.2f,-.2f);B(0,53,4,28,.2f,-.2f);B(0,78,20,22,.2f,-.2f);
 B(-8.83f,9,2.34f,.25f);B(1.93f,9,16.14f,.25f);
 B(0,24,10.06f,22.07f,1);
 foreach(int t in new[]{-1,1}){
  B(t*10,24,.28f,30);B(t*5.7f,39,8.6f,.25f);
  for(int z=12;z<=37;z+=5)B(t*6.2f,z,.92f,.96f);
  foreach(var z in new[]{15,26,32})B(t*5.2f,z,.51f,.72f,.91f);
  B(t*1.94f,44.7f,.28f,11.4f);B(t*1.94f,60.3f,.28f,13.4f);
  B(t*4.5f,52,5,3.2f,.2f,-.2f);
  foreach(float z in new[]{50.4f,53.6f})B(t*4.5f,z,5.2f,.18f);
  B(t*6.72f,52,.75f,3.2f);
  foreach(float z in new[]{50.86f,53.14f})B(t*4.86f,z,1.31f,.75f,1.02f);
  B(t*4.9f,52,.83f,.83f,.64f);
  B(t*5.56f,67,8.88f,.28f);
  B(t*9.78f,78,.4f,22);
  for(int j=0;j<10;j++)B(t*4.63f,69.96f+1.36f*j,7.53f,.78f,1.21f);
 }
 B(0,86.9f,20,4.2f,.53f);B(0,88.8f,20,.4f);
 }
 public static void Importar(){
  var scene=EditorSceneManager.OpenScene("Assets/Scenes/Induccion.unity");
  var gate=UnityEngine.Object.FindFirstObjectByType<Umbral>();
  gate.gameObject.AddComponent<EcoLocal>();
  gate.archivo=true;gate.entradas=new[]{new Vector3(2.54f,0,16.12f),new Vector3(-13.88f,0,31)};
  gate.personas=gate.miembros=Array.Empty<Transform>();gate.origen=Array.Empty<Vector3>();
  foreach(var go in scene.GetRootGameObjects()){
    if(go.name.StartsWith("Tramo ")||go.name.StartsWith("Operario ")||go.name.StartsWith("Edificio sin")||go.name=="Colisiones")UnityEngine.Object.DestroyImmediate(go);
  }
  if(!AssetDatabase.IsValidFolder("Assets/Interior06"))AssetDatabase.CreateFolder("Assets","Interior06");
  var ao=new Texture3D(768,512,80,TextureFormat.R8,false);
  ao.SetPixelData(File.ReadAllBytes("Blender/Revision05/contacto.bin"),0);
  ao.wrapMode=TextureWrapMode.Clamp;ao.filterMode=FilterMode.Bilinear;ao.Apply();
  AssetDatabase.CreateAsset(ao,dir+"Contacto.asset");
  var rebote=new Texture3D(384,256,32,TextureFormat.R8,false);
  rebote.SetPixelData(File.ReadAllBytes("Blender/Revision05/rebote.bin"),0);
  rebote.wrapMode=TextureWrapMode.Clamp;rebote.filterMode=FilterMode.Bilinear;rebote.Apply();
  AssetDatabase.CreateAsset(rebote,dir+"Rebote.asset");
  var root=new GameObject("Edificio sin fachada 0.4");
  var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/Ecos.shader");
  var mats=new List<Material>();
  using var br=new BinaryReader(File.OpenRead("Blender/Interior06.bin"));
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
   var mat=new Material(shader);mat.SetTexture("_AO",ao);mat.SetTexture("_Indirecta",rebote);
   int type=k switch {"Neon" or "Frio"=>1,"Roble"=>2,"Azulejo"=>3,"Baldosa"=>4,"Terrazo"=>5,"Papel"=>6,"Cinta"=>8,_=>0};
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
  Agregar();
  var piel=AssetDatabase.LoadAssetAtPath<Material>(dir+"Papel.mat");
  Persona("Nathan",piel,gate.GetComponent<Paseo>(),false);Persona("Sophia",piel,gate.GetComponent<Paseo>(),true);
  AssetDatabase.SaveAssets();
  if(!EditorSceneManager.SaveScene(scene,path))throw new IOException(path);
  EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(path,true)};
  Comprobar();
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
        Caminar(50,7.36f);Caminar(48.1f,7.36f);Caminar(48.1f,10.5f);Caminar(46.7f,10.5f);
        Caminar(46.7f,38.17f);Caminar(55,38.17f);Caminar(55,52);Caminar(58.55f,52);Caminar(51.45f,52);Caminar(55,52);
        Caminar(55,83.8f);Caminar(55,38.17f);Caminar(63.4f,38.17f);Caminar(63.4f,10.5f);Caminar(48.1f,10.5f);
        Caminar(48.1f,7.36f);Caminar(50,7.36f);Caminar(50.5f,1);
        Debug.Log("Anexo recorrido por ambos lados hasta el cine");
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
        cam.GetComponent<EspejoTermal>().Preparar(true);
        cam.Render();
        RenderTexture.active=rt;
        var tex=new Texture2D(1280,720,TextureFormat.RGB24,false);
        tex.ReadPixels(new Rect(0,0,1280,720),0,0);
        Directory.CreateDirectory("Vistas06");File.WriteAllBytes("Vistas06/"+label+".png",tex.EncodeToPNG());
        RenderTexture.active=null;
        UnityEngine.Object.DestroyImmediate(tex);
        }
        umbral.Estado(-1);Foto("Camara",original,original+Vector3.forward);
        umbral.Estado(3);Foto("Vacio",original,original+Vector3.forward);umbral.Estado(6.1f);Foto("Carga",original,original+Vector3.forward);
        umbral.Estado(7.92f);Foto("Blanco",original,original+Vector3.forward);umbral.Estado(10);Foto("Apertura",original,original+Vector3.forward);
        Foto("Termas",new Vector3(51.24f,1.58f,10.2f),new Vector3(55.6f,2.06f,22.4f));
        Foto("Agua",new Vector3(49.55f,1.56f,17.92f),new Vector3(53,0,20));
        Foto("Hotel",new Vector3(54.19f,1.57f,39.58f),new Vector3(55.24f,1.55f,47));
        Foto("Cine",new Vector3(54.66f,1.59f,68.44f),new Vector3(55.29f,3.25f,86));
        Foto("Biblioteca",new Vector3(56.4f,1.56f,51.25f),new Vector3(61.1f,1.23f,52.4f));
        Foto("Arco",new Vector3(22,1.66f,-3.6f),new Vector3(24,2.38f,-1.85f));
        var eco=body.GetComponent<EcoLocal>();eco.Preparar();body.enabled=false;
        body.transform.position=new Vector3(-14,0,11.4f);eco.Avanzar(.1f);
        if(eco.Timbres!=1)throw new Exception("Timbre");
        body.transform.position=new Vector3(-10,0,11.8f);eco.Avanzar(.1f);
        if(!eco.Cerca)throw new Exception("Respuesta");
        body.transform.position=new Vector3(-12.1f,0,14.4f);eco.Avanzar(.8f);
        if(Shader.GetGlobalFloat("_Eco")<.9f)throw new Exception("Eco");
        eco.Avanzar(3);if(Shader.GetGlobalFloat("_Eco")>.1f)throw new Exception("Rearme");
        Debug.Log("Secuencia de centralita comprobada");
        body.transform.position=start;body.enabled=true;
        Foto("Atajo",new Vector3(-11.36f,1.58f,10.48f),new Vector3(-11.97f,1.43f,13.4f));
        Foto("Sala",new Vector3(-4.42f,1.62f,32.55f),new Vector3(.7f,1.61f,25.7f));
        Foto("Deposito",new Vector3(2.5f,1.56f,25.55f),new Vector3(2.24f,1.36f,17));
        Foto("Escalera",new Vector3(16.75f,1.51f,8.47f),new Vector3(8.3f,2.21f,7.69f));
        var gente=UnityEngine.Object.FindObjectsByType<Civil>(FindObjectsSortMode.None);
        if(gente.Length!=2)throw new Exception("Faltan civiles");
        foreach(var c in gente){c.Preparar();c.Avanzar(.01f);}
        Foto("Civiles",new Vector3(-.44f,1.56f,.15f),new Vector3(-.5f,1.08f,5));
        for(int frame=0;frame<1450;frame++){
         foreach(var c in gente)c.Avanzar(.02f);
         Physics.SyncTransforms();
         if(frame==440)Foto("Marcha",new Vector3(4.5f,1.45f,1.18f),new Vector3(4.75f,1.06f,4));
         if(frame==690)foreach(var c in gente){
           Debug.Log(c.name+" paseo "+c.transform.position);
           if(Mathf.Abs(c.transform.position.x)<4)throw new Exception("Civil detenido "+c.name);
         }
        }
        foreach(var c in gente)Debug.Log(c.name+" vuelta "+c.transform.position);
        cam.transform.SetPositionAndRotation(original,rotation);cam.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
        body.enabled=false;body.transform.position=new Vector3(14.4f,.04f,4);body.enabled=true;
        Caminar(14.4f,11.6f);Caminar(1.7f,11.6f);Caminar(1.7f,14.55f);Caminar(9,14.55f);Caminar(9,17);Caminar(5.96f,17);
        Caminar(5.96f,24.9f);Caminar(2.54f,24.9f);Caminar(2.54f,16.56f);
        if(umbral.Destino(body.transform.position,false)!=0)throw new Exception("Marca archivo");
        Caminar(2.54f,24.9f);Caminar(5.96f,24.9f);Caminar(5.96f,27);Caminar(-13,27);
        Caminar(-13,31);Caminar(-13.45f,31);
        if(umbral.Destino(body.transform.position,false)!=1)throw new Exception("Marca sala");
        Caminar(-13,27);Caminar(-5.96f,27);Caminar(-5.96f,17);Caminar(-9,17);Caminar(-9,14.5f);Caminar(-2,14.5f);Caminar(-2,11.55f);
        Caminar(-12.1f,11.55f);Caminar(-12.1f,18.3f);Caminar(-12.1f,11.55f);
        Debug.Log("Circuito completo y marcas accesibles");
 }
 public static void Compilar(){

 Comprobar();
         Directory.CreateDirectory("Build/Palacio06");
        PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth=1600;
        PlayerSettings.defaultScreenHeight=900;
        PlayerSettings.bundleVersion="0.6.0";
        var report=BuildPipeline.BuildPlayer(new[]{path},"Build/Palacio06/Cartografo.exe",BuildTarget.StandaloneWindows64,BuildOptions.None);
        if(report.summary.result!=BuildResult.Succeeded)throw new Exception(report.summary.result.ToString());
    }
}

