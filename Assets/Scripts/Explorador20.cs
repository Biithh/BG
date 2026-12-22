using UnityEngine;

// Jugador de los Backrooms (Revisión 20): mirar con el ratón, WASD, Mayús para ir rápido,
// F para la linterna, R para volver a la entrada y Esc para el menú.
[RequireComponent(typeof(CharacterController))]
public class Explorador20 : MonoBehaviour
{
    public Light linterna;
    Puerta17[] puertas;
    Puerta17 enfocada;
    float fuerza;
    Puerta17 MirarPuerta()
    {
        Transform t=eyes.transform;
        if(Physics.Raycast(t.position,t.forward,out var hit,2.52f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)){
            var door=hit.collider.GetComponent<Puerta17>();
            if(door)return door;
        }
        // Al cruzar, permitir cerrar mirando al hueco aunque la hoja quede de canto.
        foreach(var p in puertas){
            if(!p.Abierta)continue;
            var delta=p.Centro+Vector3.up*.39f-t.position;
            if(delta.sqrMagnitude>4f||Vector3.Dot(delta.normalized,t.forward)<.78f)continue;
            if(!Physics.Raycast(t.position,delta,out var block,delta.magnitude,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)||block.collider.gameObject==p.gameObject)return p;
        }
        return null;
    }
    public AudioSource aire;
    public string[] destinos; public int[] largos; public Vector3[] pasos;
    CharacterController body;
    Camera eyes;
    float tilt, drop, cycle, sway, sens=1.8f;
    bool prueba;
    bool paused, bob = true;
    Vector3 start; Quaternion startRot;

    void Start()
    {
        puertas=FindObjectsByType<Puerta17>(FindObjectsSortMode.None);
        fuerza=Mathf.Clamp(PlayerPrefs.GetFloat("Haz15",1),.6f,1.65f);
        body = GetComponent<CharacterController>();
        eyes = GetComponentInChildren<Camera>();
        start = transform.position; startRot = transform.rotation;
        sens=PlayerPrefs.GetFloat("Sens13",1.8f);
        aire.volume=PlayerPrefs.GetFloat("Aire14",.026f);
        linterna.enabled=false;
        var opt=linterna.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalLightData>();
        if(!opt) opt=linterna.gameObject.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalLightData>();
        opt.usePipelineSettings=false;
        prueba=System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-prueba20")>=0;
        if(prueba) StartCoroutine(Verificar());
        else Pause(false);
    }
    // Exposición del haz a la distancia de enfoque. La atenuación rápida impide
    // que una pared o la cara de un objeto tapen el detalle al acercarse.
    float Potencia(){
        var t=eyes.transform;
        var distancia=Physics.SphereCast(t.position,.061f,t.forward,out RaycastHit hit,7f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)?hit.distance+.061f:7f;
        // El centro del haz puede pasar de largo junto a una jamba cercana.
        if(Physics.SphereCast(t.position,.24f,t.forward,out RaycastHit borde,3.8f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore))
            distancia=Mathf.Min(distancia,(borde.distance+.24f)*1.24f);
        return fuerza*Mathf.Clamp(.12f+.73f*distancia*distancia,.16f,13.4f);
    }
    void Alternar(){
        linterna.enabled=!linterna.enabled;
        if(linterna.enabled)linterna.intensity=Potencia();
    }
    void LateUpdate(){
        if(!linterna.enabled||paused)return;
        float potencia=Potencia();
        linterna.intensity=prueba?potencia:Mathf.Lerp(linterna.intensity,potencia,1-Mathf.Exp(-Time.deltaTime*(potencia<linterna.intensity?30:8)));
    }
    // Prueba automática (-prueba20): recorre andando, con la cápsula y las colisiones reales, el camino a cada sitio.
    System.Collections.IEnumerator Verificar(){
        yield return null;
        int i0=0,bien=0;float peor=0;string donde="";QualitySettings.vSyncCount=0;Application.targetFrameRate=-1;
        for(int r=0;r<destinos.Length;r++){
            foreach(var d in puertas)d.Restablecer();
            body.enabled=false;transform.position=start;body.enabled=true;Physics.SyncTransforms();
            int atasco=-1;float menor=99,mayor=-99;
            for(int k=1;k<largos[r]&&atasco<0;k++){
                var meta=pasos[i0+k];int n=0;
                while(true){
                    var d=meta-transform.position;d.y=0;
                    if(d.magnitude<.3f)break;
                    // abre las puertas al acercarse, desde donde está, como haría quien juega
                    foreach(var q in puertas){
                        if(!q.Abierta&&!q.EnMovimiento&&(q.Centro-transform.position-Vector3.up).magnitude<1.75f)q.Accionar(transform.position);
                        if(q.EnMovimiento){q.Avanzar(.022f,transform.position);Physics.SyncTransforms();}
                    }
                    body.Move(d.normalized*Mathf.Min(.06f,d.magnitude)+Vector3.down*.06f);
                    if(++n>160){atasco=k;break;}
                }
                menor=Mathf.Min(menor,transform.position.y);mayor=Mathf.Max(mayor,transform.position.y);
            }
            float dif=Mathf.Abs(transform.position.y-pasos[i0+largos[r]-1].y);
            bool ok=atasco<0&&dif<.4f;if(ok)bien++;
            Debug.Log("PRUEBA20 "+destinos[r]+" "+(ok?"llega":"NO LLEGA")+" en "+transform.position+" alturas "+menor.ToString("F1")+" a "+mayor.ToString("F1")+(atasco>=0?" atasco junto a "+pasos[i0+atasco]:""));
            i0+=largos[r];
            yield return null;yield return null;
            float t0=Time.realtimeSinceStartup;for(int j=0;j<40;j++)yield return null;
            float ms=(Time.realtimeSinceStartup-t0)*25;if(ms>peor){peor=ms;donde=destinos[r];}
        }
        Debug.Log("PRUEBA20 recorridos "+bien+"/"+destinos.Length+" fotograma más lento "+peor.ToString("F2")+" ms en "+donde+" mapas de luz "+LightmapSettings.lightmaps.Length);
        Application.Quit(bien==destinos.Length?0:1);
    }
    void Pause(bool state)
    {
        paused = state;
        Cursor.lockState = state ? CursorLockMode.None : CursorLockMode.Locked;
        Cursor.visible = state;
    }
    void OnApplicationFocus(bool focus) { if (!focus && !prueba) Pause(true); }

    void ResetPosition()
    {
        body.enabled = false; transform.SetPositionAndRotation(start, startRot); body.enabled = true;
        foreach(var door in puertas)door.Restablecer();
        enfocada=null;
        tilt = drop = cycle = sway = 0; Pause(false);
    }

    void Update()
    {
        if(prueba)return;
        if (Input.GetKeyDown(KeyCode.Escape)) Pause(!paused);
        if (paused) return;
        if(Input.GetKeyDown(KeyCode.F)) Alternar();
        if (Input.GetKeyDown(KeyCode.R) || transform.position.y < -9) ResetPosition();
        transform.Rotate(0, Input.GetAxisRaw("Mouse X") * sens, 0);
        tilt = Mathf.Clamp(tilt - Input.GetAxisRaw("Mouse Y") * sens, -85, 85);
        eyes.transform.localRotation = Quaternion.Euler(tilt, 0, 0);
        enfocada=MirarPuerta();
        if(enfocada&&Input.GetKeyDown(KeyCode.E))enfocada.Accionar(transform.position);
        bool sync=false;
        foreach(var door in puertas)if(door.EnMovimiento){door.Avanzar(Mathf.Min(Time.deltaTime,.045f),transform.position);sync=true;}
        if(sync)Physics.SyncTransforms();
        var dir = new Vector3((Input.GetKey(KeyCode.D) ? 1 : 0) - (Input.GetKey(KeyCode.A) ? 1 : 0), 0,
                              (Input.GetKey(KeyCode.W) ? 1 : 0) - (Input.GetKey(KeyCode.S) ? 1 : 0));
        float dt = Mathf.Min(Time.deltaTime, .05f);
        float speed = Input.GetKey(KeyCode.LeftShift) ? 4.5f : 2.72f;
        Vector3 old = transform.position;
        drop = body.isGrounded ? -3 : Mathf.Max(-16, drop - 22 * dt);
        body.Move((transform.TransformDirection(dir.normalized) * speed + Vector3.up * drop) * dt);
        Vector3 d = transform.position - old; d.y = 0;
        cycle=(cycle+d.magnitude)%1.35f;
        sway = Mathf.Lerp(sway, bob && d.sqrMagnitude > 1e-6f ? .018f : 0, dt * 10);
        var p = eyes.transform.localPosition; p.z = 0;
        p.y = Mathf.MoveTowards(p.y + old.y - transform.position.y, 1.61f + sway * Mathf.Sin(cycle * 4.6542f), dt * 1.9f);
        p.y = Mathf.Clamp(p.y, 1.42f, 1.76f);
        eyes.transform.localPosition = p;
    }

    void OnGUI()
    {
        if(prueba)return;
        if(!paused){
            if(enfocada)GUI.Box(new Rect(Screen.width*.5f-72,Screen.height*.72f,144,26),enfocada.Abierta?"E   Cerrar puerta":"E   Abrir puerta");
            return;
        }
        GUILayout.BeginArea(new Rect(Screen.width / 2 - 173, Screen.height / 2 - 204, 346, 408), GUI.skin.box);
        GUILayout.Space(12);
        GUILayout.Label("CARTÓGRAFO    /    Backrooms");
        GUILayout.Space(8);
        GUILayout.Label("WASD   Andar        Mayús   Acelerar        R   Volver");
        GUILayout.Label("E   Abrir o cerrar puerta");
        GUILayout.Label("F   Linterna    " + Mathf.RoundToInt(fuerza*100)+" %");
        fuerza=GUILayout.HorizontalSlider(fuerza,.6f,1.65f);
        PlayerPrefs.SetFloat("Haz15",fuerza);
        GUILayout.Label("Sensibilidad del ratón");
        sens = GUILayout.HorizontalSlider(sens, .4f, 5);
        bob = GUILayout.Toggle(bob, " Movimiento de cámara al andar");
        GUILayout.Label("Ambiente   " + Mathf.RoundToInt(aire.volume*1000) + " %");
        aire.volume=GUILayout.HorizontalSlider(aire.volume,0,.1f);
        PlayerPrefs.SetFloat("Sens13",sens);PlayerPrefs.SetFloat("Aire14",aire.volume);
        GUILayout.Space(8);
        if (GUILayout.Button("Continuar", GUILayout.Height(30))) Pause(false);
        if (GUILayout.Button("Volver a la entrada", GUILayout.Height(30))) ResetPosition();
        if (GUILayout.Button("Salir", GUILayout.Height(30)))
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
        GUILayout.EndArea();
    }
}
