using UnityEngine;
using System.Collections.Generic;
public class Civil : MonoBehaviour {
 public Transform[] huesos;
 public Paseo visitante;
 public bool lectora;
 Dictionary<string,Transform> rig;
 Vector3 reposo, inicio;
 static readonly int[] lados={-1,1};
 float tiempo, fase, marcha, velocidad, espera;
 bool vuelta;
 public void Preparar(){
  rig=new Dictionary<string,Transform>();
  foreach(var b in huesos)rig[b.name]=b;
  inicio=transform.position;reposo=rig["Hips"].localPosition;
  espera=lectora?3.7f:9;
  tiempo=lectora?1.6f:0;
 }
 void Start(){Preparar();}
 void Update(){if(!visitante.Pausado)Avanzar(Mathf.Min(Time.deltaTime,.05f));}
 public void Avanzar(float dt){
  tiempo+=dt;
  var fin=lectora?new Vector3(6.88f,0,3.52f):new Vector3(-6.48f,0,3.12f);
  var d=(vuelta?inicio:fin)-transform.position;
  float dist=d.magnitude;
  var dir=d.normalized;
  bool quieto=espera>0;
  if(quieto)espera-=dt;
  float mirando=vuelta?(lectora?90:-94):(lectora?-88:15);
  Quaternion objetivo=quieto?Quaternion.Euler(0,mirando,0):dist>.02f?Quaternion.LookRotation(dir):transform.rotation;
  float ang=Quaternion.Angle(transform.rotation,objetivo);
  float giro=Mathf.Min(ang,dt*Mathf.Min(114,12+ang*4));
  transform.rotation=Quaternion.RotateTowards(transform.rotation,objetivo,giro);
  float v=quieto||ang>25?0:Mathf.Min(lectora?.99f:1.13f,Mathf.Sqrt(dist*2.7f));
  var delta=visitante.transform.position-transform.position;
  if(Vector3.Dot(delta,dir)>0 && delta.magnitude<1.38f)v*=Mathf.InverseLerp(.93f,1.38f,delta.magnitude);
  velocidad=Mathf.MoveTowards(velocidad,v,dt*2.3f);
  float paso=Mathf.Min(velocidad*dt,dist);
  if(paso>0 && !Physics.CapsuleCast(transform.position+Vector3.up*.33f,transform.position+Vector3.up*1.52f,.29f,dir,paso+.10f)){
    transform.position+=dir*paso;
  }else{paso=0;velocidad=0;}
  if(!quieto&&dist<.027f){vuelta=!vuelta;espera=lectora?6.6f:10.7f;velocidad=0;}
  float giroPaso=giro*.006f;
  fase+=(paso+giroPaso)*Mathf.PI*2/(lectora?1.005f:1.15f);
  marcha=Mathf.MoveTowards(marcha,Mathf.Clamp01(velocidad*1.15f+giroPaso*85),dt*4);
  float onda=Mathf.Sin(fase), vaiven=Mathf.Cos(fase);
  float respiro=Mathf.Sin(tiempo*1.54f),peso=Mathf.Sin(tiempo*.82f);
  void Rot(string key,float a,float b,float c){rig[key].localRotation=Quaternion.Euler(a,b,c);}
  rig["Hips"].localPosition=reposo+new Vector3(.021f*onda*marcha+.012f*peso*(1-marcha),-.031f*marcha*vaiven*vaiven,0);
  Rot("Hips",0,4*vaiven*marcha,1.4f*onda*marcha);
  Rot("Spine",2*marcha+.65f*respiro,-8*vaiven*marcha,-1.7f*onda*marcha-.7f*peso);
  Rot("Neck",2*respiro,7*Mathf.Sin(tiempo*.71f)-3,1.3f*peso);
  float mirada=Vector3.SignedAngle(transform.forward,new Vector3(delta.x,0,delta.z),Vector3.up);
  Rot("Head",1.3f*peso,Mathf.Clamp(mirada,-29,29)*Mathf.Clamp01(3.6f-delta.magnitude)*Mathf.InverseLerp(135,70,Mathf.Abs(mirada)),0);
  foreach(int s in lados){
    string lado=s<0?"Left":"Right";
    float u=Mathf.Repeat(fase/(2*Mathf.PI)+(s<0?.5f:0),1);
    float swing=Mathf.Clamp01(2*u-1);
    float lift=Mathf.Sin(Mathf.PI*swing);
    float reach=u<.5f?1-4*u:Mathf.SmoothStep(-1,1,swing);
    float knee=marcha*(3+41*lift*lift+5*Mathf.Max(0,Mathf.Sin(u*4*Mathf.PI)));
    float thigh=-(lectora?18.4f:19.8f)*reach*marcha-knee*.49f;
    Rot(lado+"UpLeg",thigh,0,-1.4f*onda*marcha);
    Rot(lado+"Leg",knee,0,0);
    Rot(lado+"Foot",-thigh-knee+12*lift*marcha,0,0);
    Rot(lado+"Arm",15*vaiven*s*marcha+1.6f*respiro,-2*s,2*s*marcha);
    Rot(lado+"ForeArm",-marcha*(7+5*vaiven*s)-1.4f*peso,0,0);
  }
  Shader.SetGlobalVector(lectora?"_PersonaB":"_PersonaA",transform.position);
 }
}