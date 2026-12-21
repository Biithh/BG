using UnityEngine;

// La bisagra es el origen local. La malla completa y su colisión comparten este giro.
[RequireComponent(typeof(BoxCollider))]
public sealed class Puerta16 : MonoBehaviour
{
    Quaternion cerrada;
    float angulo, objetivo, inicio, avance=1;
    public bool Abierta => objetivo!=0;
    public bool EnMovimiento => avance<1f;
    public Vector3 Centro => transform.position+cerrada*new Vector3(.64f,1.08f,0);
    public Vector3 Normal => cerrada*Vector3.forward;

    void Awake(){cerrada=transform.rotation;}
    public void Accionar(Vector3 usuario)
    {
        inicio=angulo;
        objetivo=Abierta ? 0f : (Vector3.Dot(usuario-Centro,Normal)>0 ? 90 : -90);
        avance=0;
    }
    public void Avanzar(float dt, Vector3 usuario)
    {
        if(!EnMovimiento)return;
        float t=Mathf.MoveTowards(avance,1,dt/.63f);
        float a=Mathf.SmoothStep(inicio,objetivo,t);
        Quaternion q=cerrada*Quaternion.Euler(0,a,0);
        Vector3 p=Quaternion.Inverse(q)*(usuario-transform.position);
        float x=p.x-Mathf.Clamp(p.x,0,1.28f);
        // No barrer la cápsula al cerrar o si alguien se adelanta a la hoja.
        if(x*x+p.z*p.z<.33f*.33f){
            Vector3 old=transform.InverseTransformPoint(usuario);
            float dx=old.x-Mathf.Clamp(old.x,0,1.28f);
            if(x*x+p.z*p.z<dx*dx+old.z*old.z)return;
        }
        transform.rotation=q;
        angulo=a;avance=t;
    }
    public void Restablecer(){
        avance=1;angulo=inicio=objetivo=0;
        transform.rotation=cerrada;
    }
}
