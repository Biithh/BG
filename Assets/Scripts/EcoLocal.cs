using UnityEngine;
public class EcoLocal : MonoBehaviour {
 Paseo player;
 AudioSource bell;
 float age,delay,eco;
 int count;
 bool atendido;
 Vector3 tel=new Vector3(-10,1.43f,12.71f);
 public int Timbres=>count;
 public bool Cerca=>atendido;
 public void Preparar(){
  player=GetComponent<Paseo>();
  bell=new GameObject("Centralita 203").AddComponent<AudioSource>();bell.transform.position=tel;
  bell.spatialBlend=1;bell.minDistance=1.6f;bell.maxDistance=15;bell.dopplerLevel=0;bell.rolloffMode=AudioRolloffMode.Linear;
  const int hz=24000;var samples=new float[hz*2];
  for(int i=0;i<samples.Length;i++){
   float t=i/(float)hz;
   for(int j=0;j<10;j++){
    float s=t-.063f*j-(j>=5?.31f:0);
    if(s<0)continue;
    float f=(j%2==0?811:902)*6.283185f*s;
    samples[i]+=.15f*Mathf.Min(1,s*200)*Mathf.Exp(-6*s)*(Mathf.Sin(f)+.38f*Mathf.Sin(1.63f*f)+.19f*Mathf.Sin(2.24f*f));
   }
  }
  bell.clip=AudioClip.Create("Timbre de latón",samples.Length,1,hz,false);bell.clip.SetData(samples,0);
 }
 void OnDisable(){Shader.SetGlobalFloat("_Eco",0);}
 void Start(){Preparar();}
 bool pausa;
 void Update(){
  if(player.Pausado){if(bell.isPlaying){bell.Pause();pausa=true;}return;}
  if(pausa){bell.UnPause();pausa=false;}
  Avanzar(Time.deltaTime,Input.GetKeyDown(KeyCode.R));
 }
 public void Avanzar(float dt,bool reset=false){
  if(reset||transform.position.z< -15){atendido=false;count=0;age=delay=eco=0;bell.Stop();Shader.SetGlobalFloat("_Eco",0);return;}

  bell.volume=.29f*PlayerPrefs.GetFloat("Efectos04",.52f);
  if(!atendido){
   float d=Vector3.Distance(transform.position+Vector3.up*1.5f,tel);
   if(d<11&&transform.position.z>10&&count<3){
    delay-=dt;
    if(delay<=0){if(Application.isPlaying)bell.Play();delay=7.4f;count++;}
   }
   if(d<1.6f&&count>0){atendido=true;bell.Stop();}
  }else if(transform.position.z>13&&transform.position.x< -6){
   age+=dt;
   eco=Mathf.SmoothStep(0,1,Mathf.Clamp01(age*2))*Mathf.SmoothStep(1,0,Mathf.Clamp01((age-2)*1.3f));
   Shader.SetGlobalFloat("_Eco",eco);
  }else Shader.SetGlobalFloat("_Eco",0);
 }
}