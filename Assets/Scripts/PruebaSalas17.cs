using UnityEngine;
using System.Collections;
public class PruebaSalas17:MonoBehaviour{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Iniciar(){
        if(System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-salas17")>=0)new GameObject("PruebaSalas").AddComponent<PruebaSalas17>();
    }
    IEnumerator Start(){
        yield return new WaitForSecondsRealtime(1);
        var ex=FindFirstObjectByType<Explorador15>();var c=ex.GetComponent<CharacterController>();var cam=ex.GetComponentInChildren<Camera>();
        ex.enabled=false;Time.timeScale=1;
        Debug.Log("GALERIAS jugador "+ex.transform.position+" mesa "+FindFirstObjectByType<Tablero>().origen);
        void Ir(float x,float z){
            c.enabled=false;ex.transform.position=new Vector3(x,.05f,z);c.enabled=true;Physics.SyncTransforms();c.Move(Vector3.down*.14f);
        }
        void Andar(float x,float z){
            Vector3 p=new Vector3(x,0,z);
            for(int j=0;j<600;j++){
                var d=p-ex.transform.position;d.y=0;
                if(d.magnitude<.055f)break;
                c.Move(d.normalized*.05f-Vector3.up*.015f);
            }
            if(Vector3.Distance(ex.transform.position,p)>.14f)Debug.LogError("GALERIAS bloqueo "+ex.transform.position+" hacia "+p);
        }
        Andar(36,-16);Andar(34,-16);Andar(34,-8);Andar(36,-8);Andar(36,3);Andar(36,16);Andar(36,3);
        Andar(36,-3);Andar(36,-8);Andar(34,-8);Andar(34,-16);Andar(36,-16);Andar(36,-30);
        Ir(27,-19);Andar(22,-19);Andar(22,-5);Andar(26,-5);
        Ir(49,-19);Andar(53.5f,-19);Andar(53.5f,-22);Andar(59.5f,-22);Andar(59.5f,-5);Andar(49,-5);
        foreach(var (n,x,z,dx,dz) in new[]{("Vestibulo",36f,-22.7f,3.8f,9f),("Columnas",12,-22.3f,0,10),("Salon",53,-22,7,10),("Cruce",33.4f,-8.4f,11,-4),("Puerta",36,-25.3f,0,10),("Salida",36,-2,0,10),("Norte",36,5,0,10),("Nave",30,22,10,9),("Pasillo",7,47,10,0),("Tubo",12.25f,-18.75f,0,1),("Archivo",21,29,-5,0),("Fondo",55,50,10,3),("Galeria",35,38,0,-10),("Escalera",28.8f,29,0,10),("Detalle",12.25f,-18.75f,0,1),("Fallo",12.25f,-18.75f,0,1)}){
            Ir(x,z);ex.transform.rotation=Quaternion.LookRotation(new Vector3(dx,0,dz));cam.transform.localRotation=Quaternion.Euler(n=="Tubo"||n=="Detalle"||n=="Fallo"?-89:1,0,0);
            if(n=="Detalle")cam.fieldOfView=25;
            if(n=="Galeria"){c.enabled=false;ex.transform.position+=Vector3.up*2.4f;c.enabled=true;}
            ex.GetComponent<Equipo15>().Actualizar(1f/60,0,Vector3.zero,false);
            if(n=="Fallo")FindFirstObjectByType<Fluorescentes19>().Comprobar(true);
            yield return null;yield return null;
            var rt=RenderTexture.GetTemporary(1280,720,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var anterior=RenderTexture.active;cam.targetTexture=rt;cam.Render();RenderTexture.active=rt;
            var tex=new Texture2D(1280,720,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,1280,720),0,0);tex.Apply();
            RenderTexture.active=anterior;cam.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
            System.IO.File.WriteAllBytes(Application.dataPath+"/"+n+".png",tex.EncodeToPNG());Destroy(tex);
        }
        FindFirstObjectByType<Fluorescentes19>().Comprobar(false);
        Debug.Log("GALERIAS fin");Application.Quit();
    }
}

