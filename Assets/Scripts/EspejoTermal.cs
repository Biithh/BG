using UnityEngine;
[DefaultExecutionOrder(900)]
public sealed class EspejoTermal:MonoBehaviour{
 Camera vista,reflejo;
 RenderTexture rt;
 public void Preparar(bool manual){
  if(!vista)vista=GetComponent<Camera>();
  Vector3 p=transform.position;
  bool pista=(gameObject.scene.name=="Salas08"||gameObject.scene.name=="Nocturno09")&&p.x>62&&p.z>66&&p.z<87;
  bool cerca=pista||p.x>39&&p.x<69&&p.z>3&&p.z<48;
  if(!cerca){if(reflejo)reflejo.enabled=false;return;}
  if(!reflejo){
   var go=new GameObject("Reflejo del tragaluz"){hideFlags=HideFlags.HideAndDontSave};
   reflejo=go.AddComponent<Camera>();
   int w=gameObject.scene.name=="Nocturno09"?1536:1024;
   rt=new RenderTexture(w,w*9/16,24,RenderTextureFormat.ARGB32){antiAliasing=2,wrapMode=TextureWrapMode.Clamp};
   rt.Create();
  }
  reflejo.enabled=!manual;
  reflejo.clearFlags=CameraClearFlags.SolidColor;reflejo.backgroundColor=new Color(.49f,.65f,.7f);
  reflejo.fieldOfView=vista.fieldOfView;reflejo.nearClipPlane=.04f;reflejo.farClipPlane=65;
  reflejo.cullingMask=1<<(pista?27:28);reflejo.targetTexture=rt;reflejo.aspect=vista.aspect;
  reflejo.depth=vista.depth-5;reflejo.allowHDR=false;reflejo.useOcclusionCulling=false;
  p.y=(pista?0:-.29f)-p.y;
  var forward=Vector3.Reflect(transform.forward,Vector3.up);
  var up=-Vector3.Reflect(transform.up,Vector3.up);
  reflejo.transform.SetPositionAndRotation(p,Quaternion.LookRotation(forward,up));
  Shader.SetGlobalTexture("_Espejo",rt);
  if(manual)reflejo.Render();
  Shader.SetGlobalTexture("_Espejo",rt);
 }
 void LateUpdate(){Preparar(true);}
 void OnDisable(){
  if(reflejo){reflejo.targetTexture=null;reflejo.enabled=false;if(Application.isPlaying)Destroy(reflejo.gameObject);else DestroyImmediate(reflejo.gameObject);}
  if(rt){rt.Release();if(Application.isPlaying)Destroy(rt);else DestroyImmediate(rt);}
 }
}



