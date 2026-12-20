using UnityEngine;
public class Umbral:MonoBehaviour {
 public Transform izquierda,derecha;
 public GameObject campo;
 public AudioClip apertura,cruce;
 public Vector3[] entradas,salidas;
 public Transform[] personas;
 public Transform[] miembros;
 public Vector3[] origen;
 CharacterController cuerpo;
 Paseo paseo;
 AudioSource altavoz;
 float t=-1,flash,espera;
 float[] reloj;
 bool dentro, suspendido;
 int ultimo;
 Transform vista;
 float baseFov;
 Camera cam;
 public void Volumen(float v){if(altavoz)altavoz.volume=.38f*v;}
 public void Enfriar(float dt){espera-=dt;}
 void Start(){
  cam=GetComponentInChildren<Camera>();vista=cam.transform;baseFov=cam.fieldOfView;
  cuerpo=GetComponent<CharacterController>();paseo=GetComponent<Paseo>();
  altavoz=gameObject.AddComponent<AudioSource>();Volumen(PlayerPrefs.GetFloat("Efectos04",.52f));
  reloj=new float[personas.Length];for(int i=0;i<reloj.Length;i++)reloj[i]=-1;
  Estado(-1);
 }
 void LateUpdate(){
  if(EnPaso&&paseo&&!paseo.Pausado){var pos=vista.localPosition;pos.z=.195f*pasoAzul;vista.localPosition=pos;}
  if(!cam||paseo.Pausado||t<0||t>10.9f)return;
  float pulso=Mathf.Clamp01((t-3)/5)*Mathf.Pow(.5f+.5f*Mathf.Cos((t-3.1f)*6.283f),6);
  float choque=t>=8?Mathf.Exp(-(t-8)*4):0;
  cam.fieldOfView=baseFov+(t<8?-4*Mathf.InverseLerp(6,8,t):9*choque);
  float k=t>=8?choque:pulso*.16f;
  vista.localRotation*=Quaternion.Euler(k*1.1f*Mathf.Sin(93*t),0,k*.72f*Mathf.Cos(68*t));
 }
 void OnDisable(){Shader.SetGlobalFloat("_Carga",0);Shader.SetGlobalFloat("_Fase",0);}
 public void Estado(float s){
  t=s;
  float f=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.48f,2.95f,s));
  izquierda.localPosition=Vector3.left*1.31f*f;derecha.localPosition=Vector3.right*1.31f*f;
  campo.SetActive(s<8);
  Shader.SetGlobalFloat("_Fase",s);
  float e=Mathf.InverseLerp(3.1f,7.85f,s);
  float pulsos=Mathf.Pow(.5f+.5f*Mathf.Cos((s-3.1f)*6.283f),6);
  float carga=s<8?e*(.5f+.5f*pulsos)+Mathf.InverseLerp(7.23f,7.96f,s):Mathf.Exp(-(s-8)*3);
  Shader.SetGlobalFloat("_Carga",carga);
  if(s>=8&&s<9)flash=Mathf.Exp(-(s-8)*5);
 }
 public void Reiniciar(){
  CerrarVista();cam.fieldOfView=baseFov;dentro=false;flash=0;espera=0;Estado(-1);suspendido=false;altavoz.Stop();
  for(int i=0;i<reloj.Length;i++){reloj[i]=-1;personas[i].gameObject.SetActive(false);}
 }
 public bool archivo;
 public Vector3 Normal(int i,bool vuelta)=>vuelta||!archivo?Vector3.forward:i==0?Vector3.back:Vector3.left;
 public int Destino(Vector3 p,bool vuelta){
  var lista=vuelta?salidas:entradas;
  for(int i=0;i<lista.Length;i++){
   var d=p-lista[i];
   var n=Normal(i,vuelta);float z=Vector3.Dot(d,n);if(Mathf.Abs(Vector3.Dot(d,Vector3.Cross(Vector3.up,n)))<.49f&&z>-.54f&&z<0&&Mathf.Abs(d.y)<.8f)return i;
  }
  return -1;
 }
 public void Iniciar(){if(t<0){Estado(0);altavoz.PlayOneShot(apertura);}}
 void Update(){
  if(paseo.Pausado){if(altavoz.isPlaying){altavoz.Pause();suspendido=true;}return;}
  if(suspendido){altavoz.UnPause();suspendido=false;}
  float dt=Time.deltaTime;
  flash=Mathf.MoveTowards(flash,0,dt*2);
  if(Input.GetKeyDown(KeyCode.E))Iniciar();
  if(t>=0&&t<11)Estado(t+dt);
  if(t<8)return;
  Enfriar(dt);
  Atravesar(Input.GetKey(KeyCode.S)?-1:Input.GetKey(KeyCode.W)?1:0,dt);
 }
 float pasoAzul;
 Camera otra;
 RenderTexture destino;
 int marca=-1;
 public float Progreso=>pasoAzul;
 public bool EnPaso=>pasoAzul>0;
 void CerrarVista(){
   if(otra){otra.targetTexture=null;otra.enabled=false;}
   if(destino){destino.Release();Destroy(destino);destino=null;}
   pasoAzul=0;marca=-1;
 }
 void OnDestroy(){CerrarVista();if(otra)Destroy(otra.gameObject);}
 public void Atravesar(float avance,float dt){
   int i=Destino(transform.position,dentro);
   if(marca<0){
    if(i<0||espera>0||(dentro&&ultimo!=i)||avance<=0||Vector3.Dot(transform.forward,Normal(i,dentro))<.7f)return;
    marca=i;
    if(!Application.isBatchMode){
      if(!otra){otra=new GameObject("Vista al otro lado").AddComponent<Camera>();otra.CopyFrom(cam);}
      destino=new RenderTexture(Screen.width,Screen.height,24);destino.Create();
      otra.targetTexture=destino;otra.enabled=true;otra.depth=cam.depth-2;
    }
    altavoz.PlayOneShot(cruce,.09f);
   }
   if(Vector3.Dot(transform.forward,Normal(marca,dentro))<.5f||Input.GetKey(KeyCode.A)||Input.GetKey(KeyCode.D))avance=-1;
   pasoAzul=Mathf.Clamp01(pasoAzul+avance*dt*(avance>=0?.42f:.86f));
   if(pasoAzul<=0){CerrarVista();return;}
   Vector3 origenPaso=(dentro?salidas:entradas)[marca];
   Vector3 fin=(dentro?entradas:salidas)[marca];
   var n=Normal(marca,dentro);var hacia=-Normal(marca,!dentro);
   var rotacion=Quaternion.LookRotation(hacia)*Quaternion.Inverse(Quaternion.LookRotation(n));
   var lateral=Vector3.ProjectOnPlane(transform.position-origenPaso,n);lateral.y=0;
   Vector3 salida=fin+rotacion*lateral+Vector3.up*.04f+hacia*(.41f+.82f*pasoAzul);
   if(otra){
     otra.transform.SetPositionAndRotation(salida+Vector3.up*1.61f,rotacion*cam.transform.rotation);
     otra.fieldOfView=cam.fieldOfView+5*(1-pasoAzul);
   }
   if(pasoAzul<1)return;
   cuerpo.enabled=false;transform.SetPositionAndRotation(salida,rotacion*transform.rotation);cuerpo.enabled=true;
   ultimo=marca;dentro=!dentro;espera=.8f;CerrarVista();
 }
 public void Encuentros(float dt){} // Los encuentros con operarios quedan desactivados.
 void OnGUI(){
  if(paseo==null||paseo.Pausado)return;
  if(destino&&pasoAzul>0){
    GUI.depth=50;
    GUI.color=new Color(1,1,1,Mathf.SmoothStep(0,1,pasoAzul));
    GUI.DrawTexture(new Rect(0,0,Screen.width,Screen.height),destino,ScaleMode.StretchToFill,true);
    GUI.color=Color.white;
  }
  if(flash>0){GUI.color=new Color(.91f,.97f,1,flash);GUI.DrawTexture(new Rect(0,0,Screen.width,Screen.height),Texture2D.whiteTexture);GUI.color=Color.white;}
  if(t<0){
   var estilo=new GUIStyle(GUI.skin.label){alignment=TextAnchor.MiddleCenter,fontSize=Mathf.Clamp(Screen.height/46,15,28)};
   GUI.Label(new Rect(0,Screen.height*.84f,Screen.width,50),"[ E ]    Iniciar expedición",estilo);
  }
 }
}
