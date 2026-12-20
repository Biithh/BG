using UnityEngine;
using UnityEditor;
using System.Collections.Generic;
using System;
using UnityEngine.Rendering;
using V=UnityEngine.Vector3;

public static class Sector {
 static Material mat;
 static GameObject grupo;
 static List<V> puntos=new(),normales=new();
 static List<Color32> colores=new();
 static List<int> indices=new();
 static Mesh cubo,bola,tubo;
 static int num;
 const string dir="Assets/Interior03/";
 static void Inicio(string name){grupo=new GameObject(name);}
 static Transform Fin(){
 var m=new Mesh{name=grupo.name,indexFormat=IndexFormat.UInt32};
 m.SetVertices(puntos);m.SetNormals(normales);m.SetColors(colores);m.SetTriangles(indices,0);
 grupo.AddComponent<MeshFilter>().sharedMesh=m;grupo.AddComponent<MeshRenderer>().sharedMaterial=mat;
 AssetDatabase.CreateAsset(m,dir+"Sector"+num++ +".asset");
 puntos.Clear();normales.Clear();colores.Clear();indices.Clear();return grupo.transform;
 }
 static void Pieza(Mesh mesh,int color,V p,V s,int modo=0,float rz=0,float rx=0){
 int start=puntos.Count;
 var q=Quaternion.Euler(rx,0,rz);
 var c=new Color32((byte)(color>>16),(byte)(color>>8),(byte)color,(byte)modo);
 foreach(var v in mesh.vertices){puntos.Add(p+q*V.Scale(v,s));colores.Add(c);}
 foreach(var v in mesh.normals)normales.Add(q*new V(v.x/s.x,v.y/s.y,v.z/s.z).normalized);
 foreach(int i in mesh.triangles)indices.Add(i+start);
 }
 static void Caja(int c,float x,float y,float z,float w,float h,float d,int mode=0,bool solid=false,float angle=0){
 Pieza(cubo,c,new V(x,y,z),new V(w,h,d),mode,angle);
 if(solid)Bloque(x,y,z,w,h,d);
 }
 static void Bloque(float x,float y,float z,float w,float h,float d){
 var b=grupo.AddComponent<BoxCollider>();b.center=new V(x,y,z);b.size=new V(w,h,d);
 }
 static void Redondo(int c,float x,float y,float z,float r,float largo,float rx=90,int modo=0){
 Pieza(tubo,c,new V(x,y,z),new V(r,largo/2,r),modo,0,rx);
 }
 static Mesh Forma(PrimitiveType t){var g=GameObject.CreatePrimitive(t);var m=g.GetComponent<MeshFilter>().sharedMesh;UnityEngine.Object.DestroyImmediate(g);return m;}
 public static void Crear(Umbral u){
 num=0;cubo=Forma(PrimitiveType.Cube);bola=Forma(PrimitiveType.Sphere);tubo=Forma(PrimitiveType.Cylinder);
 mat=new Material(AssetDatabase.LoadAssetAtPath<Shader>("Assets/Camara.shader"));
 mat.mainTexture=Resources.Load<Texture2D>("Textures/Papel");AssetDatabase.CreateAsset(mat,dir+"Sala.mat");
 Laboratorio(u);Mapa(u);Otros(u);Accidentes(u);
 }
 const int acero=0x9ca9aa,negro=0x22292c,gris=0x47535d,luz=0x96edff;
 static void Laboratorio(Umbral u){
 Inicio("Cámara de inducción");
 Caja(0x697077,0,-.11f,-16.1f,10,.22f,8.2f,0,true);
 Caja(gris,0,4.55f,-16.1f,10,.2f,8.2f,0,true);
 Caja(gris,0,2.25f,-20.2f,10,4.5f,.2f,0,true);
 Caja(gris,0,3.68f,-12.35f,10,1.86f,.58f,0,true);
 for(int j=0;j<9;j++){
 Caja(negro,0,.002f,-12.2f-j,10,.003f,.012f);
 Caja(negro,j-4,.002f,-16.1f,.012f,.003f,8);
 }
 foreach(int s in new[]{-1,1}){
 Caja(gris,s*5,2.2f,-16,.2f,4.5f,8.4f,0,true);
 Caja(negro,s*3.1f,1.39f,-12.34f,3.8f,2.78f,.37f,0,true);
 for(int i=0;i<5;i++){
 float x=s*(1.71f+i*.73f);
 for(int j=0;j<4;j++){
 float y=.53f+j*1.08f;
 Caja(j%2==0?0x667580:0x76848c,x,y,-12.8f,.711f,1.056f,.23f);
 foreach(int a in new[]{-1,1})foreach(int b in new[]{-1,1})
 Redondo(negro,x+a*.29f,y+b*.438f,-12.935f,.039f,.05f);
 }
 Redondo(gris,s*(.63f+i*.64f),4.12f,-16.3f,.21f,7.8f);
 for(int j=0;j<5;j++)Redondo(negro,s*(.63f+i*.64f),4.12f,-13.7f-j*1.43f,.25f,.062f);
 }
 Caja(negro,s*1.33f,1.43f,-12.94f,.31f,2.86f,.37f);
 Caja(acero,s*1.33f,1.43f,-13.14f,.22f,2.86f,.04f);
 Caja(luz,s*1.31f,1.46f,-13.17f,.035f,2.6f,.024f,4);
 Caja(negro,s*2.35f,1.55f,-13.04f,.39f,3.1f,.23f);
 for(int j=0;j<13;j++)Caja(j<3?0xff9632:0x384554,s*2.35f,.48f+.18f*j,-13.17f,.23f,.093f,.03f,j<3?2:8);
 for(int j=0;j<3;j++){
 Caja(negro,s*3.36f,3.91f,-14.5f-j*2.16f,.45f,.13f,1.7f);
 Caja(luz,s*3.36f,3.825f,-14.5f-j*2.16f,.23f,.05f,1.52f,2);
 }
 Caja(0xceb359,s*1.62f,.007f,-16.32f,.048f,.01f,6.65f);
 for(int j=0;j<4;j++)Redondo(acero,s*4.74f,.38f+j*.23f,-16.3f,.113f,7.7f);
 Caja(negro,s*3.73f,.52f,-14.63f,1.81f,1.04f,.89f,0,true);
 Caja(acero,s*3.73f,1.06f,-14.63f,1.91f,.07f,.99f);
 Caja(negro,s*3.73f,1.45f,-14.56f,.92f,.64f,.52f);
 Caja(0x123539,s*3.73f,1.45f,-14.83f,.78f,.47f,.03f,2);
 for(int i=0;i<34;i++)Caja(0x5ca993,s*3.73f-.356f+i*.021f,1.44f+.048f*Mathf.Sin(i*.53f),-14.85f,.016f,.007f,.005f,2);
 }
 Caja(negro,0,3.34f,-12.86f,4.16f,.95f,.48f);
 for(int j=0;j<31;j++)Caja(acero,0,2.94f+j*.026f,-13.11f,3.92f,.012f,.04f);
 Caja(luz,0,2.83f,-13.16f,2.67f,.04f,.032f,4);
 for(int i=-5;i<=5;i++)Caja(negro,i*.186f,.009f,-13.32f,.082f,.012f,.39f);
 Fin();
 for(int s=-1;s<=1;s+=2){
 Inicio("Compuerta "+s);
 Caja(negro,s*.62f,1.39f,-12.69f,1.24f,2.78f,.14f);
 for(int j=0;j<4;j++){
 float y=.347f+j*.695f;
 Caja(0x9aa9ae,s*.63f,y,-12.792f,1.2f,.679f,.077f);
 for(int k=0;k<4;k++)Redondo(gris,s*(.115f+.33f*k),y-.265f,-12.842f,.035f,.023f);
 }
 Caja(gris,s*.078f,1.39f,-12.85f,.11f,2.78f,.066f);
 for(int j=0;j<3;j++)Caja(negro,s*.97f,.46f+j*.9f,-12.867f,.46f,.104f,.072f);
 Redondo(negro,s*.59f,1.39f,-12.9f,.59f,.07f,90);
 Redondo(acero,s*.59f,1.39f,-12.945f,.483f,.03f,90);
 Redondo(gris,s*.59f,1.39f,-12.967f,.40f,.032f,90);
 var tr=Fin();if(s<0)u.izquierda=tr;else u.derecha=tr;
 }
 Inicio("Membrana");Caja(0,0,1.39f,-12.3f,2.43f,2.78f,.041f,3,true);Bloque(0,1.4f,-13.02f,2.5f,2.8f,.11f);u.campo=Fin().gameObject;
 }

 static void Cinta(float x,float z){
 for(int s=-1;s<=1;s+=2)Caja(0x2353ae,x+.56f*s,1.06f,z-.113f,.048f,2.08f,.012f,0,false,s*.24f);
 Caja(0x2353ae,x,2.05f,z-.121f,1.32f,.048f,.014f,0,false,-.64f);
 }
 static void Mapa(Umbral u){
 const int W=40,H=36;
 var rng=new System.Random(71269);
 var este=new bool[W,H];var norte=new bool[W,H];
 var vistos=new bool[W,H];var pila=new Stack<int>();
 // Evitar que el árbol de rutas corte los dos pasos anómalos.
 bool reservado(int x,int y)=>(x==21&&y==2)||(x==14&&y==11);
 vistos[21,0]=true;pila.Push(21);
 int total=1;
 while(pila.Count>0){
 int a=pila.Peek(),x=a%W,y=a/W;
 var opciones=new List<int>();
 if(x>0&&!vistos[x-1,y])opciones.Add(a-1);
 if(x<W-1&&!vistos[x+1,y])opciones.Add(a+1);
 if(y>0&&!vistos[x,y-1]&&!reservado(x,y-1))opciones.Add(a-W);
 if(y<H-1&&!vistos[x,y+1]&&!reservado(x,y))opciones.Add(a+W);
 if(opciones.Count==0){pila.Pop();continue;}
 int b=opciones[rng.Next(opciones.Count)];
 if(x==b%W)norte[x,Math.Min(y,b/W)]=true;else este[Math.Min(x,b%W),y]=true;
 vistos[b%W,b/W]=true;pila.Push(b);total++;
 }
 if(total!=W*H)throw new Exception("Sector aislado");
 Debug.Log("Celdas conectadas "+total);
 for(int x=0;x<W;x++)for(int y=0;y<H;y++){
 bool hall=(x%9<3&&y%7<3);
 if(x<W-1&&(hall||rng.Next(100)<14))este[x,y]=true;
 if(y<H-1&&!reservado(x,y)&&(hall||rng.Next(100)<14))norte[x,y]=true;
 }
 norte[21,0]=norte[21,1]=true;
 u.entradas=new[]{new V(9,0,34),new V(-33,0,88)};
 u.salidas=new[]{new V(220,0,5),new V(260,0,5)};
 for(int a=0;a<W;a+=5)for(int b=0;b<H;b+=4){
 Inicio("Tramo "+a+" / "+b);
 float cx=(a-20)*6+15,cz=16+b*6+12;
 Caja(0x997e55,cx,-.1f,cz,30,.2f,24,5,true);
 Caja(0xb9b59f,cx,3.09f,cz,30,.18f,24,6);
 void muro(float x,float z,bool ancho){
 float w=ancho?6:.2f,d=ancho?.2f:6;
 Caja(b%12==8?0xb7c0af:0xfff1cc,x,1.5f,z,w,3,d,1,true);
 Caja(0x795b3b,x,.07f,z,w+.023f,.14f,d+.023f);
 }
 for(int x=a;x<a+5;x++)for(int y=b;y<b+4;y++){
 float X=(x-20)*6+3,Z=19+y*6;
 if(!este[x,y])muro(X+3,Z,false);
 if(x==0)muro(X-3,Z,false);
 if(!norte[x,y])muro(X,Z+3,true);
 if(y==0){
 if(Mathf.Abs(X)==9){
 foreach(int s in new[]{-1,1})Caja(0xefdca6,X+s*2,1.5f,16.015f,2,3,.16f,1,true);
 Caja(0xefdca6,X,2.77f,16.015f,2,.46f,.16f,1,true);
 }else muro(X,16,true);
 }
 Caja(0x544d40,X,2.96f,Z,1.29f,.08f,.69f);
 Caja(0xffffff,X,2.91f,Z,1.15f,.03f,.56f,7);
 for(int j=-1;j<2;j++)Caja(0x958d77,X+j*.29f,2.89f,Z,.014f,.02f,.56f);
 if(reservado(x,y))Cinta(X,Z+3);
 if((x+y)%5==0){
 Caja(0xfaf0cf,X+1.6f,1.5f,Z+1.45f,.68f,3,.68f,1,true);
 Caja(0x57412a,X+1.6f,.08f,Z+1.45f,.71f,.16f,.71f);
 }
 if(x%8==4&&y%5==1) {
 Caja(0xdac9a7,X-1.6f,1.12f,Z, .24f,2.24f,3.35f,1,true);
 Caja(gris,X-1.6f,2.255f,Z,.29f,.03f,3.4f);
 }
 if(y%9==5)Caja(0xd2c29f,X,2.77f,Z+2,6,.46f,.59f,1);
 }
 Fin();
 }
 }
 static void Otros(Umbral u){
 for(int j=0;j<2;j++){
 float x=u.salidas[j].x;
 Inicio(j==0?"Garaje":"Muebles de exposición");
 float w=j==0?5:12;
 Caja(0x988e82,x,-.1f,0,w*2,.2f,10,5,true);
 Caja(0xc8c3ad,x,3.3f,0,w*2,.2f,10,6);
 for(int s=-1;s<=1;s+=2){
 Caja(0xc6bda8,x,1.6f,5*s,w*2,3.2f,.2f,0,true);
 Caja(0xd2c8a9,x+w*s,1.6f,0,.2f,3.2f,10,0,true);
 Caja(0xffe399,x+s*2,3.13f,0,.24f,.05f,2.2f,2);
 }
 Cinta(x,5);
 if(j==0){
 for(int i=0;i<13;i++)Caja(0x738281,x, .117f+i*.239f,-4.85f,6,.228f,.08f);
 foreach(int s in new[]{-1,1}){
 Caja(negro,x+s*3.1f,1.55f,-4.8f,.12f,3.1f,.12f);
 Caja(negro,x+s*3.1f,3,-2,.12f,.1f,5.6f);
 for(int i=0;i<4;i++)Redondo(negro,x+s*4,.125f+i*.25f,-2,.79f,.24f,0);
 }
 Caja(0xa43925,x-4,.55f,1,1.1f,1.1f,2.5f,0,true);
 for(int i=0;i<6;i++)Caja(acero,x-3.43f,.16f+i*.16f,1,.045f,.035f,2.24f);
 Caja(0x916440,x-4,1.15f,1,1.22f,.1f,2.62f);
 Bloque(x-4,.5f,-2,.8f,1,.8f);Bloque(x+4,.5f,-2,.8f,1,.8f);
 }else{
 for(int i=-2;i<=2;i++)for(int k=-1;k<=1;k+=2){
 float a=x+4.4f*i,b=k*2.35f;
 int c=i%2==0?0x9d5736:0x637b69;
 Caja(0x694a32,a,.14f,b,2.7f,.17f,1.1f);
 Caja(c,a,.37f,b,2.8f,.38f,1.18f);
 for(int l=-1;l<=1;l++)Caja(c,a+l*.86f,.77f,b+k*.42f,.846f,.72f,.28f);
 for(int s=-1;s<=1;s+=2)Caja(c,a+1.31f*s,.65f,b,.21f,.54f,1.19f);
 Bloque(a,.53f,b,2.8f,1.06f,1.18f);
 Caja(0xffe9ad,a,3.12f,b,1.34f,.08f,.41f,2);
 }
 }
 Fin();
 }
 }

 static void Accidentes(Umbral u){
 u.origen=new[]{new V(9,0,30.4f),new V(-33,0,84.4f),new V(-8,0,9.3f)};
 u.personas=new Transform[3];u.miembros=new Transform[12];
 for(int i=0;i<3;i++){
 int traje=i==0?0xc57932:i==1?0x65849a:0xb5aa78;
 void Oval(int c,float x,float y,float z,float w,float h,float d){Pieza(bola,c,new V(x,y,z),new V(w,h,d));}
 Inicio("Operario "+(i+1));
 Oval(traje,0,1.22f,0,.49f,.65f,.31f);
 Oval(traje,0,.98f,0,.42f,.31f,.29f);
 Oval(negro,0,1.05f,0,.47f,.114f,.323f);
 Oval(traje,0,1.614f,0,.32f,.368f,.335f);
 Oval(negro,0,1.632f,.084f,.297f,.228f,.249f);
 Oval(0x263e48,0,1.645f,.104f,.267f,.18f,.226f);
 Oval(0x8db1af,-.041f,1.694f,.192f,.091f,.016f,.035f);
 for(int s=-1;s<=1;s+=2){
 Redondo(gris,s*.094f,1.55f,.169f,.084f,.091f);
 Redondo(negro,s*.094f,1.55f,.22f,.072f,.016f);
 Redondo(gris,s*.088f,1.26f,-.2f,.143f,.37f,0);
 }
 Caja(negro,0,1.26f,-.15f,.31f,.46f,.11f);
 Caja(0xf0dda9,0,1.33f,-.28f,.22f,.053f,.012f);
 var root=Fin();root.position=u.origen[i];u.personas[i]=root;
 for(int m=0;m<4;m++){
 bool brazo=m<2;float w=brazo?.148f:.196f;
 Inicio(brazo?"Brazo":"Pierna");
 Oval(traje,0,-.17f,0,w,.46f,w);
 Oval(traje,0,brazo?-.464f:-.59f,0,w*.95f,brazo?.34f:.48f,w);
 Redondo(0xc9bd91,0,brazo?-.47f:-.67f,0,w,.045f,0);
 Oval(negro,0,brazo?-.64f:-.84f,brazo?.038f:.06f,w*.9f,.19f,brazo?.14f:.29f);
 var part=Fin();part.SetParent(root,false);part.localPosition=new V((m%2==0?-1:1)*(brazo?.241f:.107f),brazo?1.4f:.94f,0);
 u.miembros[4*i+m]=part;
 }
 root.gameObject.SetActive(false);
 }
 }
 public static void Detalles(){
 mat=AssetDatabase.LoadAssetAtPath<Material>(dir+"Sala.mat");num=200;
 cubo=Forma(PrimitiveType.Cube);bola=Forma(PrimitiveType.Sphere);tubo=Forma(PrimitiveType.Cylinder);
 Inicio("Tapicería y exposición");
 void Cojin(int c,float x,float y,float z,float w,float h,float d){
 // Superelipsoide con costura perimetral
 int first=puntos.Count;
 float curva(float v)=>Mathf.Sign(v)*Mathf.Pow(Mathf.Abs(v),.32f);
 for(int j=0;j<=16;j++)for(int i=0;i<=32;i++){
 float a=i*Mathf.PI/16,b=j*Mathf.PI/16-Mathf.PI/2;
 V q=new V(curva(Mathf.Cos(b)*Mathf.Cos(a)),curva(Mathf.Sin(b)),curva(Mathf.Cos(b)*Mathf.Sin(a)));
 puntos.Add(new V(x+w*q.x/2,y+h*q.y/2,z+d*q.z/2));
 float deriv(float v)=>Mathf.Sign(v)*Mathf.Pow(Mathf.Abs(v),5.25f);
 normales.Add(new V(deriv(q.x)/w,deriv(q.y)/h,deriv(q.z)/d).normalized);
 colores.Add(new Color32((byte)(c>>16),(byte)(c>>8),(byte)c,9));
 if(i<32&&j<16){int u=first+j*33+i;indices.AddRange(new[]{u,u+33,u+1,u+1,u+33,u+34});}
 }
 }
 for(int i=-2;i<=2;i++)for(int k=-1;k<=1;k+=2){
 float a=260+4.4f*i,b=k*2.35f;
 int c=i%2==0?0xaf6841:0x738b78;
 for(int l=-1;l<=1;l++){
 Cojin(c,a+l*.8f,.55f,b-k*.13f,.795f,.235f,.924f);
 Cojin(c,a+l*.852f,.866f,b+k*.373f,.86f,.739f,.49f);
 }
 foreach(int s in new[]{-1,1})Cojin(c,a+s*1.31f,.90f,b,.27f,.185f,1.22f);
 Caja(0xede4c9,a+1.3f,.79f,b-.61f*k,.16f,.201f,.012f);
 for(int j=0;j<4;j++)Caja(0x393834,a+1.3f,.84f-j*.023f,b-.62f*k,.114f,.006f,.009f);
 }
 for(int i=-2;i<=2;i++) {
 Caja(0x71533e,260+i*4.3f,1,-4.65f,3.8f,2,.4f,0,true);
 for(int j=0;j<6;j++)Caja(0xb59065,260+i*4.3f,.12f+j*.347f,-4.31f,3.8f,.053f,.64f);
 }
 Fin();
 Inicio("Herramientas");
 for(int s=-1;s<=1;s+=2){
 for(int i=0;i<4;i++){
 Redondo(0x252327,220+s*4,.125f+i*.25f,-2,.85f,.206f,0);
 Redondo(0x383635,220+s*4,.125f+i*.25f,-2,.866f,.095f,0);
 }
 }
 for(int j=0;j<10;j++){
 float x=218.6f+j*.309f;
 Caja(gris,x,1.52f,-4.79f,.092f,.19f,.05f);
 foreach(float y in new[]{1.45f,1.59f})Redondo(acero,x,y,-4.753f,.03f,.032f);
 }
 Caja(negro,220,1.135f,-4.68f,.57f,.061f,.09f);
 Caja(0x714833,224.36f,.84f,1.72f,.97f,1.68f,3.42f,0,true);
 for(int i=0;i<5;i++){
 Caja(0xa28662,223.81f,.16f+i*.34f,1.72f,.23f,.04f,3.45f);
 for(int j=0;j<5;j++){
 Caja(j%2==1?0x9d763e:0xae925c,223.7f,.32f+i*.34f,.45f+j*.59f,.42f,.26f,.51f);
 Caja(0xe4ddbb,223.485f,.32f+i*.34f,.45f+j*.59f,.014f,.085f,.19f);
 }
 }
 Fin();
 }
}