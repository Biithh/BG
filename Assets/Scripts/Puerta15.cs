using UnityEngine;

// La bisagra es el origen local. La malla completa y su colisión comparten este giro.
[RequireComponent(typeof(BoxCollider))]
public sealed class Puerta15 : MonoBehaviour
{
    public float sentido;               // 0: se abre alejándose de quien la abre; ±90: siempre hacia ese lado
    Quaternion cerrada;
    HerrajesNivel0 herrajes;
    float tiempo;
    float angulo, objetivo, inicio, avance=1;
    public bool Abierta => objetivo!=0;
    public bool EnMovimiento => avance<1f;
    public Vector3 Centro => transform.position+cerrada*new Vector3(.64f,1.08f,0);
    public Vector3 Normal => cerrada*Vector3.forward;
    // Del usuario a la hoja (donde esté ahora), en planta.
    public float Distancia(Vector3 usuario){
        Vector3 p=transform.InverseTransformPoint(usuario);
        float x=p.x-Mathf.Clamp(p.x,0,1.28f);
        return Mathf.Sqrt(x*x+p.z*p.z);
    }

    void Awake(){cerrada=transform.rotation;herrajes=GetComponent<HerrajesNivel0>();}
    public void Accionar(Vector3 usuario)
    {
        // Frenada por el cuerpo sí se puede invertir: si no, en un cuarto estrecho te encierra.
        if (herrajes && EnMovimiento && !herrajes.Frenada) return;
        inicio=angulo;
        objetivo=Abierta ? 0f : sentido!=0 ? sentido : (Vector3.Dot(usuario-Centro,Normal)>0 ? 90 : -90);
        avance=0;tiempo=0;
        if (herrajes) herrajes.Iniciar(Abierta);
    }
    public void Avanzar(float dt, Vector3 usuario)
    {
        if(!EnMovimiento)return;
        float t=herrajes ? herrajes.Progreso(tiempo+dt,Abierta) : Mathf.MoveTowards(avance,1,dt/.63f);
        float a=herrajes && !Abierta ? Mathf.Lerp(inicio,objetivo,t*t*(2-t)) : Mathf.SmoothStep(inicio,objetivo,t);
        Quaternion q=cerrada*Quaternion.Euler(0,a,0);
        Vector3 p=Quaternion.Inverse(q)*(usuario-transform.position);
        float x=p.x-Mathf.Clamp(p.x,0,1.28f);
        // No barrer la cápsula al cerrar o si alguien se adelanta a la hoja.
        if(x*x+p.z*p.z<.33f*.33f){
            Vector3 old=transform.InverseTransformPoint(usuario);
            float dx=old.x-Mathf.Clamp(old.x,0,1.28f);
            if(x*x+p.z*p.z<dx*dx+old.z*old.z){
                if (herrajes) herrajes.Bloquear();
                return;
            }
        }
        transform.rotation=q;
        angulo=a;avance=t;tiempo+=dt;
        if (herrajes) herrajes.Animar(tiempo,t,Abierta);
    }
    public void Restablecer(){
        if (herrajes) herrajes.Reiniciar();
        tiempo=0;avance=1;angulo=inicio=objetivo=0;
        transform.rotation=cerrada;
    }
}


