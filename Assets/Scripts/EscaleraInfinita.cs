using System.Collections;
using UnityEngine;

[DefaultExecutionOrder(230)]
public sealed class EscaleraInfinita : MonoBehaviour
{
    public Transform tramo, entrada, salida;
    public const float Altura = 6.4f;
    Explorador15 jugador;
    int vueltas;
    bool dentro;
    Vector3 Local => jugador.transform.position - transform.position;

    void Start()
    {
        jugador = FindAnyObjectByType<Explorador15>();
        // Misma malla y materiales en todos los pisos. Solo se simulan las colisiones cercanas.
        for(int k=-32;k<=32;k++)
        {
            if(k!=0 && k!=-1)
            {
                var t=Instantiate(tramo,transform,false);
                t.localPosition=Vector3.up*(k*1.6f);
                t.localRotation=Quaternion.Euler(0,-90*k,0);
                if(Mathf.Abs(k)>7) foreach(var c in t.GetComponents<Collider>()) c.enabled=false;
            }
        }
        var args=System.Environment.GetCommandLineArgs();
        int i=System.Array.IndexOf(args,"-infinitas");
        if(i>=0 && i+1<args.Length) StartCoroutine(Probar(args[i+1]));
    }

    void LateUpdate()
    {
        Vector3 p=Local;
        dentro=Mathf.Abs(p.x)<3.41f && Mathf.Abs(p.z)<3.41f;
        if(!dentro)return;
        jugador.limiteCaida=-12;
        // Margen para no alternar al pararse en la frontera entre dos vueltas.
        // La cápsula queda 3 cm sobre el suelo. Permitir ese margen también al bajar.
        if(Mathf.Abs(p.y)>Altura-.10f)
        {
            int sentido=p.y>0 ? 1 : -1;
            vueltas+=sentido;
            jugador.Trasladar(jugador.transform.position-Vector3.up*(sentido*Altura),jugador.transform.eulerAngles.y);
        }
    }

    IEnumerator Probar(string ruta)
    {
        Application.runInBackground=true;
        Mando.Guion=true; // Mantener la física del jugador aunque la ventana pierda el foco.
        System.IO.Directory.CreateDirectory(ruta);
        yield return new WaitForSeconds(2);
        jugador.Panel(false);
        var cuerpo=jugador.GetComponent<CharacterController>();
        IEnumerator Foto(string nombre)
        {
            yield return new WaitForSeconds(.32f);
            ScreenCapture.CaptureScreenshot(ruta+"/"+nombre+".png");
            yield return new WaitForSeconds(.15f);
        }
        var norte=transform.parent.Find("Verticalidad/Vano");
        jugador.Trasladar(norte.position+Vector3.back*2+Vector3.up*.05f,0);
        jugador.Inclinar(0);
        yield return Foto("atrio");
        IEnumerator Andar(Vector3 dir,float metros)
        {
            float falta=metros;
            while(falta>0)
            {
                float d=Mathf.Min(falta,Time.deltaTime*3);
                cuerpo.Move(dir*d-Vector3.up*Time.deltaTime);falta-=d;
                yield return null;
            }
        }
        yield return Andar(Vector3.forward,5);
        yield return Foto("pasillo");
        Debug.Log($"INFINITA atrio {jugador.transform.position.z>norte.position.z+2.7f} {jugador.transform.position}");
        yield return Andar(Vector3.back,5);
        Debug.Log($"INFINITA vuelta atrio {jugador.transform.position.z<norte.position.z-1.6f}");
        jugador.Trasladar(entrada.position+entrada.forward*2+Vector3.up*.05f,90);
        yield return Foto("entrada");
        yield return Andar(Vector3.right,2.956f);
        yield return null;
        Debug.Log($"INFINITA entrada {dentro} {Local}");
        if(!dentro){Application.Quit();yield break;}
        yield return Foto("subida");
        jugador.transform.rotation=Quaternion.Euler(0,45,0);
        jugador.Inclinar(-69);
        yield return Foto("hueco");
        jugador.Inclinar(0);
        int k=0;
        foreach(int paso in new[]{1,-1})
        {
            int tramos=16;
            for(int j=0;j<tramos;j++)
            {
                k+=paso;
                var meta=Quaternion.Euler(0,-90*k,0)*new Vector3(-2.45f,0,-2.45f);
                for(float t=0;t<4;t+=Time.deltaTime)
                {
                    Vector3 d=meta-Local; d.y=0;
                    if(d.magnitude<.035f)break;
                    jugador.transform.rotation=Quaternion.LookRotation(d);
                    cuerpo.Move(Vector3.ClampMagnitude(d,4*Time.deltaTime)+Vector3.down*Time.deltaTime);
                    yield return null;
                }
                yield return new WaitForSeconds(.08f);
                float y=Local.y+vueltas*Altura;
                bool ok=(k%4!=0 || Mathf.Abs(Local.y)<.15f) && Vector3.Distance(Local,new Vector3(meta.x,Local.y,meta.z))<.12f && Mathf.Abs(y-k*1.6f)<.15f;
                Debug.Log($"INFINITA tramo {k} altura {y:F2} vueltas {vueltas} {(ok?"OK":"FALLO")} {Local}");
                if(!ok){yield return Foto("fallo");Application.Quit();yield break;}
                if(k==4 && paso==1){jugador.Inclinar(32);yield return Foto("rellano");jugador.Inclinar(0);}
            }
        }
        jugador.transform.rotation=Quaternion.Euler(0,-90,0);
        yield return Foto("salida");
        yield return Andar(Vector3.left,2.6f);
        yield return new WaitForSeconds(.65f);
        Debug.Log($"INFINITA regreso {(!dentro && Vector3.Distance(jugador.transform.position,entrada.position)<2)}");
        Application.Quit();
    }
}

