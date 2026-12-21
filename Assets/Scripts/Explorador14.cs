using UnityEngine;

// Jugador de los Backrooms (Revisión 14): mirar con el ratón, WASD, Mayús para ir rápido,
// F para la linterna, R para volver a la entrada y Esc para el menú.
[RequireComponent(typeof(CharacterController))]
public class Explorador14 : MonoBehaviour
{
    public Light linterna;
    public AudioSource aire;
    public string[] vistas;
    public Vector3[] origenes, objetivos;
    CharacterController body;
    Camera eyes;
    float tilt, drop, cycle, sway, sens=1.8f;
    bool prueba;
    bool paused, bob = true;
    Vector3 start; Quaternion startRot;

    void Start()
    {
        body = GetComponent<CharacterController>();
        eyes = GetComponentInChildren<Camera>();
        start = transform.position; startRot = transform.rotation;
        sens=PlayerPrefs.GetFloat("Sens13",1.8f);
        aire.volume=PlayerPrefs.GetFloat("Aire14",.026f);
        linterna.enabled=false;
        var opt=linterna.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalLightData>();
        if(!opt) opt=linterna.gameObject.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalLightData>();
        opt.usePipelineSettings=false;
        prueba=System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-prueba14")>=0;
        if(prueba) StartCoroutine(Verificar());
        else Pause(false);
    }
    // Exposición del haz a la distancia de enfoque. La atenuación rápida impide
    // que una pared o la cara de un objeto tapen el detalle al acercarse.
    float Potencia(){
        var t=eyes.transform;
        var distancia=Physics.SphereCast(t.position,.061f,t.forward,out RaycastHit hit,5.3f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)?hit.distance+.061f:5.3f;
        return Mathf.Clamp(.17f+.63f*distancia*distancia,.16f,6.45f);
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
    System.Collections.IEnumerator Verificar(){
        yield return null;
        bool ok=!linterna.enabled && GetComponentsInChildren<AudioSource>().Length==1;
        Alternar(); ok &= linterna.enabled;
        Alternar(); ok &= !linterna.enabled;
        for(int i=0;i<32;i++) body.Move(Vector3.down*.025f);
        ok &= body.isGrounded;
        Debug.Log("PRUEBA14 suelo, audio y conmutacion "+ok+" mapas "+LightmapSettings.lightmaps.Length+" sombras "+linterna.shadows);
        ok &= LightmapSettings.lightmaps.Length>0;
        // Recorrer el hueco del arco, la escalera y la galería con la cápsula del jugador.
        void Punto(float x,float z){
            body.enabled=false;
            transform.position=new Vector3(x,.065f,z);
            body.enabled=true;
            Physics.SyncTransforms();
            body.Move(Vector3.down*.11f);
        }
        Punto(14.25f,33);
        for(int i=0;i<80;i++) body.Move(new Vector3(-.053f,-.044f,0));
        bool arco=transform.position.x<11.4f;
        Debug.Log("PRUEBA14 arco "+arco+" "+transform.position);
        Punto(28.8f,30.95f);
        for(int i=0;i<118;i++) body.Move(new Vector3(0,-.038f,.05f));
        bool subida=transform.position.y>2.32f && transform.position.z>36.15f;
        Debug.Log("PRUEBA14 escalera "+subida+" "+transform.position);
        for(int i=0;i<140;i++) body.Move(new Vector3(0,-.075f,-.05f));
        bool bajada=transform.position.y<.10f && transform.position.z<31.4f;
        Debug.Log("PRUEBA14 regreso "+bajada+" "+transform.position);
        ok &= arco && subida && bajada;
        var dir=System.IO.Path.Combine(Application.dataPath,"../Prueba");
        System.IO.Directory.CreateDirectory(dir);
        body.enabled=false;
        for(int i=0;i<vistas.Length;i++){
            string n=vistas[i];
            eyes.transform.SetPositionAndRotation(origenes[i],Quaternion.LookRotation(objetivos[i]-origenes[i]));
            if(n.EndsWith("F"))Alternar();
            yield return null;yield return null;
            yield return new WaitForEndOfFrame();
            var rt=RenderTexture.GetTemporary(1600,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var anterior=RenderTexture.active;
            eyes.targetTexture=rt;
            eyes.Render();
            RenderTexture.active=rt;
            var tex=new Texture2D(1600,900,TextureFormat.RGB24,false);
            tex.ReadPixels(new Rect(0,0,1600,900),0,0);tex.Apply();
            RenderTexture.active=anterior;eyes.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
            int visibles=0;
            for(int y=15;y<900;y+=30)for(int x=15;x<1600;x+=30)if(tex.GetPixel(x,y).maxColorComponent>.017f)visibles++;
            if(visibles<5){ok=false;Debug.LogWarning("PRUEBA14 sin imagen "+n);}
            if(n.EndsWith("F"))Debug.Log("PRUEBA14 luz "+n+" "+linterna.intensity);
            if(tex){
                System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir,n+".png"),tex.EncodeToPNG());
                Destroy(tex);
            }else ok=false;
            if(n.EndsWith("F"))Alternar();
        }
        Debug.Log("PRUEBA14 capturas "+vistas.Length+" resultado "+ok);
        Application.Quit(ok?0:1);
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
        tilt = drop = cycle = sway = 0; Pause(false);
    }

    void Update()
    {
        if(prueba)return;
        if (Input.GetKeyDown(KeyCode.Escape)) Pause(!paused);
        if (paused) return;
        if(Input.GetKeyDown(KeyCode.F)) Alternar();
        if (Input.GetKeyDown(KeyCode.R) || transform.position.y < -3) ResetPosition();
        transform.Rotate(0, Input.GetAxisRaw("Mouse X") * sens, 0);
        tilt = Mathf.Clamp(tilt - Input.GetAxisRaw("Mouse Y") * sens, -85, 85);
        eyes.transform.localRotation = Quaternion.Euler(tilt, 0, 0);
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
        if (!paused) return;
        GUILayout.BeginArea(new Rect(Screen.width / 2 - 173, Screen.height / 2 - 182, 346, 364), GUI.skin.box);
        GUILayout.Space(12);
        GUILayout.Label("CARTÓGRAFO    /    Backrooms");
        GUILayout.Space(8);
        GUILayout.Label("WASD   Andar        Mayús   Acelerar        R   Volver");
        GUILayout.Label("F   Linterna");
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
