using UnityEngine;
using System.Collections.Generic;

// El brillo visible y el foco usan la misma envolvente de la reactancia.
public class Fluorescentes19:MonoBehaviour{
    Light[] luces;
    Explorador15 jugador;
    Transform oido;
    Vector3 anterior;
    readonly List<Light> cercanas=new List<Light>();
    readonly Dictionary<Light,AudioSource> fuentes=new Dictionary<Light,AudioSource>();
    AudioClip zumbido,cebador;
    AudioSource chasquido;
    Light fallo,ultimo;
    float nominal,espera,tiempo,caida,duracion,segunda,volumen;
    bool rearmado,prueba;
    static readonly int Param=Shader.PropertyToID("_Fallo20");

    void Start(){
        luces=GetComponentsInChildren<Light>(true);
        jugador=FindFirstObjectByType<Explorador15>();
        oido=jugador.GetComponentInChildren<Camera>().transform;
        prueba=System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-salas17")>=0;
        zumbido=Resources.Load<AudioClip>("Reactancia20");
        cebador=Resources.Load<AudioClip>("Cebador20");
        chasquido=Fuente(transform);
        anterior=Vector3.up*100;
        espera=Random.Range(2.5f,5f);
        LateUpdate();
    }
    AudioSource Fuente(Transform padre){
        var t=new GameObject("Reactancia").transform;
        t.SetParent(padre,false);
        var s=t.gameObject.AddComponent<AudioSource>();
        s.playOnAwake=false;s.spatialBlend=1;s.minDistance=2.5f;s.maxDistance=11;
        s.dopplerLevel=0;s.spread=44;
        return s;
    }
    void ActualizarZona(){
        anterior=oido.position;
        cercanas.Clear();
        foreach(var l in luces){
            float d=(l.transform.position-anterior).sqrMagnitude;
            l.enabled=d<625;
            l.shadows=d<31&&l.type==LightType.Spot?LightShadows.Soft:LightShadows.None;
            if(l.type!=LightType.Spot)continue;
            if(d<100&&anterior.z>=-24.1f){
                cercanas.Add(l);
                if(!fuentes.TryGetValue(l,out var s)){
                    s=Fuente(l.transform);fuentes.Add(l,s);
                    s.clip=zumbido;s.loop=true;s.pitch=Random.Range(.994f,1.006f);
                }
                if(!s.isPlaying){s.volume=0;s.time=Random.Range(0f,zumbido.length*.92f);s.Play();}
            }else if(fuentes.TryGetValue(l,out var lejos)&&lejos.isPlaying)lejos.Stop();
        }
    }
    void Iniciar(Light l){
        fallo=l;ultimo=l;nominal=l.intensity;
        tiempo=0;rearmado=false;
        duracion=Random.Range(.12f,.33f);
        caida=Random.Range(.015f,.14f);
        segunda=Random.value<.32f?Random.Range(.38f,.63f):0;
        chasquido.transform.position=l.transform.position;
        chasquido.pitch=Random.Range(.89f,1.12f);
    }
    void Elegir(){
        Light elegida=null;float mejor=0;
        foreach(var l in cercanas){
            var v=l.transform.position-oido.position;
            if(l==ultimo||v.sqrMagnitude>75||Physics.Raycast(oido.position,v.normalized,v.magnitude-.06f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore))continue;
            float peso=Random.value*(.34f+Mathf.Max(0,Vector3.Dot(v.normalized,oido.forward)));
            if(peso>mejor){mejor=peso;elegida=l;}
        }
        if(elegida)Iniciar(elegida);
        else espera=1;
    }
    void Aplicar(float nivel){
        fallo.intensity=nominal*nivel;
        var p=fallo.transform.position;
        Shader.SetGlobalVector(Param,new Vector4(p.x,p.z,1-nivel,0));
    }
    void Restaurar(){
        if(fallo)fallo.intensity=nominal;
        fallo=null;Shader.SetGlobalVector(Param,Vector4.zero);
    }
    void OnDisable(){
        Restaurar();
        foreach(var s in fuentes.Values)if(s)s.Stop();
        anterior=Vector3.up*100;
    }
    void LateUpdate(){
        if(!jugador||!oido)return;
        if((oido.position-anterior).sqrMagnitude>.16f)ActualizarZona();
        float dt=Time.deltaTime;
        volumen=Mathf.Clamp(jugador.NivelAmbiente,0,3);
        if(!prueba&&!jugador.EnPausa){
            if(!fallo&&(espera-=dt)<=0)Elegir();
            if(fallo){
                tiempo+=dt;
                float t=tiempo;
                if(segunda>0&&t>duracion+segunda){
                    tiempo=t=0;segunda=0;rearmado=false;duracion=.12f;
                }
                if(!rearmado&&t>=duracion){
                    chasquido.PlayOneShot(cebador,.19f*volumen);
                    rearmado=true;
                }
                float brillo=Mathf.Lerp(1,caida,Mathf.SmoothStep(0,1,t/.038f));
                brillo=Mathf.Lerp(brillo,1,Mathf.SmoothStep(0,1,(t-duracion)/.105f));
                Aplicar(brillo);
                if(segunda==0&&t>duracion+.12f){Restaurar();espera=Random.Range(6f,16f);}
            }
        }
        foreach(var l in cercanas){
            var s=fuentes[l];
            float d=(l.transform.position-oido.position).magnitude;
            float nivel=l==fallo?l.intensity/nominal:1;
            float objetivo=.075f*volumen*nivel*Mathf.SmoothStep(1,0,(d-2.7f)/6.7f);
            s.volume=Mathf.MoveTowards(s.volume,objetivo,dt*2.7f);
        }
    }
    public void Comprobar(bool apagar){
        if(!prueba)return;
        if(!apagar){Restaurar();return;}
        ActualizarZona();
        Light foco=null;
        foreach(var l in cercanas)
            if(!foco||(l.transform.position-anterior).sqrMagnitude<(foco.transform.position-anterior).sqrMagnitude)foco=l;
        if(!foco||!zumbido||!cebador)throw new System.Exception("Falta el fluorescente o el audio");
        Iniciar(foco);Aplicar(.015f);
        Debug.Log("REACTANCIA "+foco.transform.position+" intensidad "+nominal+" -> "+foco.intensity+" fuentes "+cercanas.Count+" bucle "+zumbido.length);
    }
}
