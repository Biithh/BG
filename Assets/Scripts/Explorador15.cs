using UnityEngine;

// Jugador de los Backrooms (Revisión 15): mirar con el ratón, WASD, Mayús para ir rápido,
// F para la linterna, R para volver a la entrada y Esc para el menú.
[RequireComponent(typeof(CharacterController))]
public partial class Explorador15 : MonoBehaviour
{
    public Light linterna;
    Puerta15[] puertas;
    Puerta15 enfocada;
    float fuerza;
    const float CercaPuerta=1.2f;       // en planta: al alcance de la mano
    Puerta15 MirarPuerta()
    {
        Transform t=eyes.transform;
        if(Physics.Raycast(t.position,t.forward,out var hit,2.52f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)){
            var door=hit.collider.GetComponent<Puerta15>();
            if(door&&door.Distancia(t.position)<=CercaPuerta)return door;
        }
        // Al cruzar, permitir cerrar mirando al hueco aunque la hoja quede de canto.
        foreach(var p in puertas){
            if(!p.Abierta)continue;
            var delta=p.Centro+Vector3.up*.39f-t.position;
            if(new Vector2(delta.x,delta.z).magnitude>CercaPuerta||Vector3.Dot(delta.normalized,t.forward)<.78f)continue;
            if(!Physics.Raycast(t.position,delta,out var block,delta.magnitude,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)||block.collider.gameObject==p.gameObject)return p;
        }
        return null;
    }
    public AudioSource aire;
    public string[] vistas;
    public Vector3[] origenes, objetivos;
    public Bounds[] aguas;              // piscinas y canales: se vadea y, si cubre, se nada
    public float limiteCaida=-3;        // por debajo de esto se ha caído del mapa
    // Metros de cuerpo bajo la superficie en el punto actual.
    public float Hundido(){
        var p=transform.position; float h=0;
        if(aguas!=null)foreach(var a in aguas)if(p.x>a.min.x&&p.x<a.max.x&&p.z>a.min.z&&p.z<a.max.z&&p.y>a.min.y-.3f&&p.y<a.max.y)h=Mathf.Max(h,a.max.y-p.y);
        return h;
    }
    public const float Cubre=1.22f;
    // Agua: frena al vadear y, donde cubre, se flota con la cabeza fuera.
    public void Caer(ref float velocidad,float dt){
        float h=Hundido();
        if(h>Cubre){
            velocidad*=.55f;
            float meta=Mathf.Clamp((h-1.3f+.035f*Mathf.Sin(Time.time*1.7f))*3f,-1.5f,1.7f);
            drop=Mathf.MoveTowards(drop,meta,(drop<meta?26:14)*dt);
            enAire=false;
        }else{
            if(h>.1f)velocidad*=Mathf.Lerp(.86f,.55f,h/Cubre);
            drop = enAire ? drop - GravedadSalto * dt : body.isGrounded ? -3 : Mathf.Max(-16, drop - 22 * dt);
        }
    }
    CharacterController body;
    Camera eyes;
    // Estamina: pensada para explorar. Correr dura ~18 s seguidos y se recupera
    // en ~8 s al andar (~5 s parado). Si se vacía, hay que recuperar el 25 % para volver a correr.
    const float DrenajeCorrer=1f/18f, RecuperaAndando=1f/8f, RecuperaParado=1f/5f, UmbralCansado=.25f;
    float estamina=1, mostrar;
    // Posturas: 0 de pie, 1 agachado (C), 2 tumbado (Z). Altura de la cápsula, ojos y velocidad.
    static readonly float[] Alturas={1.8f,1.15f,.6f}, Ojos={1.61f,.98f,.4f}, Velocidades={1.9f,1.1f,.65f};
    int postura;
    bool corriendo;
    // Estado que lee el sonido del Nivel 0.
    public int PosturaActual=>postura;
    public bool Corriendo=>corriendo;
    public bool Cansado=>cansado;
    public bool EnPausa=>paused;
    public bool EnPrueba=>prueba;
    public float Estamina=>estamina;
    public float NivelAmbiente=>aire?aire.volume/.026f:1;
    float ojos=1.61f;
    bool CabeDePie(int nueva){
        float subir=Alturas[nueva]-body.height;
        if(subir<=0)return true;
        float r=body.radius*.94f;
        var desde=transform.position+Vector3.up*(body.height-body.radius);
        return !Physics.SphereCast(desde,r,Vector3.up,out _,subir+.02f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
    }
    bool Postura(int nueva){
        if(nueva==postura)return true;
        if(!CabeDePie(nueva))return false;
        postura=nueva;
        body.height=Alturas[nueva];
        body.center=new Vector3(0,Alturas[nueva]*.5f,0);
        body.stepOffset=Mathf.Min(.32f,Alturas[nueva]*.45f);
        return true;
    }
    bool cansado;
    float tilt, drop, cycle, sway, sens=1.8f;
    bool prueba;
    bool paused, bob = true;
    Vector3 start; Quaternion startRot;

    Equipo15 equipo;
    readonly Escaleras escaleras=new Escaleras();
    System.Collections.IEnumerator ProbarEquipo()
    {
        prueba=true;
        bool ok=true;
        if(origenes.Length>0 && System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-moqueta")>=0){
            body.enabled=false;
            transform.position=origenes[0]-Vector3.up*1.55f;
            body.enabled=true;
            Physics.SyncTransforms();
            body.Move(Vector3.down*.14f);
        }
        float inicio=Time.realtimeSinceStartup;
        bool video=System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-videoEquipo")>=0;
        int muestras=video&&System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-detalleDedos")>=0?3:1;
        for(int i=0;i<120*muestras;i++){
            float fotograma=(float)i/muestras;
            if(i==16*muestras||i==80*muestras)equipo.Alternar();
            eyes.transform.localRotation=Quaternion.Euler(82*(1-Mathf.SmoothStep(0,1,(fotograma-26)/14f)+Mathf.SmoothStep(0,1,(fotograma-79)/14f)),0,0);
            if(equipo.Actualizar(1f/(24*muestras),0,Vector3.zero,linterna.enabled)){
                Alternar();
                Debug.Log("EQUIPO15 clic "+i+" luz "+linterna.enabled);
            }
            if(video||i==4||i==25||i==31||i==74||i==115){
                if(fotograma<34||fotograma>38&&fotograma<82||fotograma>86)ok &= linterna.enabled==(fotograma>=35&&fotograma<84);
                var rt=RenderTexture.GetTemporary(1280,720,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
                var anterior=RenderTexture.active;
                eyes.targetTexture=rt;
                eyes.Render();
                RenderTexture.active=rt;
                var tex=new Texture2D(1280,720,TextureFormat.RGB24,false);
                tex.ReadPixels(new Rect(0,0,1280,720),0,0);tex.Apply();
                RenderTexture.active=anterior;eyes.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
                System.IO.File.WriteAllBytes(Application.dataPath+"/Equipo"+i+".png",tex.EncodeToPNG());
                Destroy(tex);
            }
            yield return null;
        }
        Debug.Log("EQUIPO15 segundos "+(Time.realtimeSinceStartup-inicio));
        Debug.Log("EQUIPO15 verificado "+ok+" colliders "+GetComponentsInChildren<Collider>().Length);
        Application.Quit(ok?0:1);
    }

    System.Collections.IEnumerator ProbarMarcha(){
        prueba=true;
        const float dt=1f/24;
        float libre=0,metros=0;
        Quaternion rumbo=transform.rotation;
        for(int j=0;j<72;j++){
            var rot=Quaternion.Euler(0,5*j,0);
            float tramo=Physics.CapsuleCast(transform.position+Vector3.up*.39f,transform.position+Vector3.up*1.48f,
                .31f,rot*Vector3.forward,out var muro,32,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)?muro.distance:32;
            if(tramo>libre){libre=tramo;rumbo=rot;}
        }
        transform.rotation=rumbo;
        Vector3 inicio=transform.position;
        bool ok=true;
        for(int i=0;i<216;i++){
            bool pruebaBaja=System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-apoyo15")>=0;
            if(pruebaBaja){
                if(i==0)Postura(1);
                if(i==64)Postura(2);
                if(i==44)equipo.Alternar();
                if(i==171)equipo.Alternar();
            }else if(i==32)equipo.Alternar();
            bool correr=i>=104&&i<190;
            float v=i<6||i>=190?0:correr?4.5f:Velocidades[0];
            if(pruebaBaja)v=i<15||i>=203?0:Velocidades[postura];
            if(Vector3.Distance(transform.position,inicio)>libre-.6f){
                body.enabled=false;transform.position=inicio;body.enabled=true;
            }
            Vector3 previo=transform.position;
            body.Move((transform.forward*v-Vector3.up*1.1f)*dt);
            Vector3 delta=transform.position-previo;delta.y=0;
            metros+=delta.magnitude;
            AvanzarCiclo(delta.magnitude,false);
            var p=eyes.transform.localPosition;
            p.y=1.61f+(v>0?.018f:0)*Mathf.Sin(cycle*4*Mathf.PI-.65f);
            if(pruebaBaja){
                ojos=Mathf.MoveTowards(ojos,Ojos[postura],dt*2.35f);
                p.y=ojos+.008f*Mathf.Sin(cycle*4*Mathf.PI-.65f);
            }
            eyes.transform.localPosition=p;
            float abajo=1-Mathf.SmoothStep(0,1,(i-39)/18f)+Mathf.SmoothStep(0,1,(i-108)/15f)-Mathf.SmoothStep(0,1,(i-144)/15f);
            eyes.transform.localRotation=Quaternion.Euler(8+75*abajo,0,0);
            if(pruebaBaja){
                tilt=Mathf.Lerp(78,39,Mathf.SmoothStep(0,1,(i-47)/17f));
                MirarAtras(i>=124&&i<151,dt);ElevarMirada();
            }
            if(equipo.Actualizar(dt,cycle,transform.InverseTransformDirection(delta),linterna.enabled))Alternar();
            if(pruebaBaja){if(i>70&&i<170)ok &= linterna.enabled&&postura==2;}else if(i>58)ok &= linterna.enabled;
            if(i%12==0)Debug.Log("MARCHA "+i+" "+linterna.transform.localPosition+" "+linterna.transform.localEulerAngles);
            yield return null;
            var rt=RenderTexture.GetTemporary(1280,720,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var anterior=RenderTexture.active;
            eyes.targetTexture=rt;eyes.Render();RenderTexture.active=rt;
            var tex=new Texture2D(1280,720,TextureFormat.RGB24,false);
            tex.ReadPixels(new Rect(0,0,1280,720),0,0);tex.Apply();
            RenderTexture.active=anterior;eyes.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
            System.IO.File.WriteAllBytes(Application.dataPath+"/Equipo"+i+".png",tex.EncodeToPNG());
            Destroy(tex);
        }
        Debug.Log("MARCHA verificado "+ok+" recorrido "+metros+" libre "+libre+" pasos "+NumeroPaso);
        Application.Quit(ok&&metros>5?0:1);
    }
    // Ocho momentos del paso, de pie y agachado: de lado desde fuera y mirando al suelo.
    System.Collections.IEnumerator ProbarAndar(){
        prueba=true;
        var args=System.Environment.GetCommandLineArgs();
        int donde=System.Array.IndexOf(args,"-rumbo");
        var direccion=Quaternion.Euler(0,donde<0?0:float.Parse(args[donde+1],System.Globalization.CultureInfo.InvariantCulture),0)*Vector3.forward;
        if(origenes.Length>0){
            body.enabled=false;transform.position=origenes[0]-Vector3.up*1.55f;body.enabled=true;
            Physics.SyncTransforms();
        }
        body.Move(Vector3.down*.14f);
        float libre=0;Quaternion rumbo=transform.rotation;
        for(int j=0;j<72;j++){
            var rot=Quaternion.Euler(0,5*j,0);
            float tramo=Physics.SphereCast(transform.position+Vector3.up*1f,.2f,rot*Vector3.right,out var muro,8,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)?muro.distance:8;
            if(tramo>libre){libre=tramo;rumbo=rot;}
        }
        transform.rotation=rumbo;
        if(System.Array.IndexOf(args,"-linterna")>=0)equipo.Alternar();
        for(int p=0;p<2;p++){
            eyes.transform.localPosition=Vector3.up*Ojos[p];
            float maxPierna=0,maxBrazo=0,minBrazo=9;
            for(int k=0;k<8;k++){
                for(int vista=0;vista<2;vista++){
                    eyes.transform.localRotation=Quaternion.Euler(k%2==0?68:85,0,0);
                    var cam=equipo.hombre.Vista(vista==0,Ojos[p]);
                    for(int n=0;n<3;n++)equipo.Actualizar(.5f,k/8f,direccion*Velocidades[p]*.5f,false);
                    if(vista==0){
                        var centro=transform.position+Vector3.up*(p==0?.92f:.62f);
                        cam.transform.position=centro+transform.right*Mathf.Min(2.3f,libre-.1f);
                        cam.transform.rotation=Quaternion.LookRotation(centro-cam.transform.position);
                        foreach(int i in new[]{1,5})maxPierna=Mathf.Max(maxPierna,equipo.hombre.Extension(i));
                    }else foreach(int i in new[]{13,21}){
                        maxBrazo=Mathf.Max(maxBrazo,equipo.hombre.Extension(i));minBrazo=Mathf.Min(minBrazo,equipo.hombre.Extension(i));
                    }
                    if(vista==1)foreach(int i in new[]{1,5})maxPierna=Mathf.Max(maxPierna,equipo.hombre.Extension(i));
                    yield return null;
                    var rt=RenderTexture.GetTemporary(960,540,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
                    var previo=RenderTexture.active;
                    cam.targetTexture=rt;cam.Render();RenderTexture.active=rt;
                    var tex=new Texture2D(960,540,TextureFormat.RGB24,false);
                    tex.ReadPixels(new Rect(0,0,960,540),0,0);tex.Apply();
                    RenderTexture.active=previo;cam.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
                    System.IO.File.WriteAllBytes(Application.dataPath+"/Andar"+p+"_"+vista+"_"+k+".png",tex.EncodeToPNG());Destroy(tex);
                }
            }
            Debug.Log("ANDAR postura "+p+" pierna max "+maxPierna.ToString("F3")+" brazo en primera persona "+minBrazo.ToString("F3")+" a "+maxBrazo.ToString("F3"));
        }
        Application.Quit();
    }
    System.Collections.IEnumerator VerHombre(){
        prueba=true;
        if(origenes.Length>0){
            body.enabled=false;
            transform.position=origenes[0]-Vector3.up*1.55f;
            body.enabled=true;
            Physics.SyncTransforms();
        }
        body.Move(Vector3.down*.14f);
        for(int i=0;i<162;i++){
            if(i==32)equipo.Alternar();
            if(i==77)Postura(1);
            if(i==112)Postura(2);
            ojos=Mathf.MoveTowards(ojos,Ojos[postura],.08f);
            eyes.transform.localPosition=Vector3.up*ojos;
            tilt=i==28||i==70||i==107?84:i==104?52:i==158?68:postura==2?38:4;
            eyes.transform.localRotation=Quaternion.Euler(tilt,0,0);
            if(equipo.Actualizar(1f/24,0,Vector3.zero,linterna.enabled))Alternar();
            if(i==10||i==15||i==28||i==66||i==70||i==72||i==99||i==104||i==107||i==143||i==154||i==158){
                var cam=equipo.hombre.Vista(i!=28&&i!=70&&i!=72&&i!=104&&i!=107&&i!=154&&i!=158,ojos,i==15);
                equipo.Actualizar(0,0,Vector3.zero,linterna.enabled);
                yield return null;
                var rt=RenderTexture.GetTemporary(1280,720,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
                var previo=RenderTexture.active;
                cam.targetTexture=rt;cam.Render();RenderTexture.active=rt;
                var tex=new Texture2D(1280,720,TextureFormat.RGB24,false);
                tex.ReadPixels(new Rect(0,0,1280,720),0,0);tex.Apply();
                RenderTexture.active=previo;cam.targetTexture=null;RenderTexture.ReleaseTemporary(rt);
                System.IO.File.WriteAllBytes(Application.dataPath+"/Equipo"+i+".png",tex.EncodeToPNG());Destroy(tex);
            }
            yield return null;
        }
        Debug.Log("HOMBRE BG: prueba completa. Colisiones "+GetComponentsInChildren<Collider>().Length);
        Application.Quit();
    }
    void Start()
    {
        puertas=FindObjectsByType<Puerta15>(FindObjectsSortMode.None);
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
        var args=System.Environment.GetCommandLineArgs();
        bool captura=System.Array.Exists(args,a=>a=="-equipo15"||a=="-marcha15"||a=="-hombre15"||a=="-andar15");
        prueba=System.Array.IndexOf(args,"-prueba15")>=0 && !captura;
        // Las pruebas automáticas siguen aunque la ventana pierda el foco.
        if(prueba||captura)Application.runInBackground=true;
        if(prueba) StartCoroutine(Verificar());
        else {
            equipo=gameObject.AddComponent<Equipo15>();
            equipo.Preparar(eyes,linterna);
            escaleras.Reiniciar(transform);equipo.escalera=escaleras;
            PrepararTrepar();
            if(System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-equipo15")>=0) StartCoroutine(ProbarEquipo());
            else if(System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-marcha15")>=0) StartCoroutine(ProbarMarcha());
            else if(System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-hombre15")>=0) StartCoroutine(VerHombre());
            else if(System.Array.IndexOf(args,"-andar15")>=0) StartCoroutine(ProbarAndar());
            else Pause(false);
        }
    }
    // Exposición del haz a la distancia de enfoque. La atenuación rápida impide
    // que una pared o la cara de un objeto tapen el detalle al acercarse.
    bool Obstaculo(Vector3 punto,float radio,Vector3 dir,out RaycastHit hit,float largo){
        return equipo?equipo.Obstaculo(punto,radio,dir,out hit,largo):
            Physics.SphereCast(punto,radio,dir,out hit,largo,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
    }
    float Potencia(){
        var t=equipo?linterna.transform:eyes.transform;
        var distancia=Obstaculo(t.position,.061f,t.forward,out RaycastHit hit,7f)?hit.distance+.061f:7f;
        // El centro del haz puede pasar de largo junto a una jamba cercana.
        if(Obstaculo(t.position,.24f,t.forward,out RaycastHit borde,3.8f))
            distancia=Mathf.Min(distancia,(borde.distance+.24f)*1.24f);
        return fuerza*Mathf.Clamp(.12f+.73f*distancia*distancia,.16f,13.4f);
    }
    void Alternar(){
        linterna.enabled=!linterna.enabled;
        if(linterna.enabled)linterna.intensity=Potencia();
    }
    void LateUpdate(){
        if(!prueba&&equipo)equipo.hombre.Vista(Mando.Tecla(KeyCode.V)&&!paused,ojos);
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
        Debug.Log("PRUEBA15 suelo, audio y conmutacion "+ok+" mapas "+LightmapSettings.lightmaps.Length+" sombras "+linterna.shadows);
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
        Debug.Log("PRUEBA15 arco "+arco+" "+transform.position);
        Punto(28.8f,30.95f);
        for(int i=0;i<118;i++) body.Move(new Vector3(0,-.038f,.05f));
        bool subida=transform.position.y>2.32f && transform.position.z>36.15f;
        Debug.Log("PRUEBA15 escalera "+subida+" "+transform.position);
        for(int i=0;i<140;i++) body.Move(new Vector3(0,-.075f,-.05f));
        bool bajada=transform.position.y<.10f && transform.position.z<31.4f;
        Debug.Log("PRUEBA15 regreso "+bajada+" "+transform.position);
        ok &= arco && subida && bajada;
        int pasos=0,bloqueos=0,vistasLejos=0,abiertasLejos=0;
        foreach(var p in puertas)foreach(int lado in new[]{1,-1}){
            var n=p.Normal*lado;
            // Desde 1,7 m, con la hoja a la vista, no debe poder abrirse.
            var punto=p.Centro+n*1.7f;
            Punto(punto.x,punto.z);
            eyes.transform.rotation=Quaternion.LookRotation(-n);
            if(Physics.Raycast(eyes.transform.position,-n,out var frente,2.52f)&&frente.collider.gameObject==p.gameObject){
                vistasLejos++;
                if(MirarPuerta()==p)abiertasLejos++;
            }
            punto=p.Centro+n*1.04f;
            Punto(punto.x,punto.z);
            eyes.transform.rotation=Quaternion.LookRotation(-n);
            bool visto=MirarPuerta()==p;
            for(int j=0;j<20;j++)body.Move(-n*.05f+Vector3.down*.04f);
            bool frena=Vector3.Dot(transform.position-p.Centro,n)>.25f;
            var sonidos=p.GetComponent<HerrajesNivel0>();
            p.Accionar(transform.position);
            bool suena=sonidos.mecanismo.isPlaying;
            for(int j=0;j<12;j++)p.Avanzar(.02f,transform.position);
            suena&=sonidos.giro.isPlaying&&sonidos.giro.clip==sonidos.bisagra;
            for(int j=0;j<60;j++)p.Avanzar(.02f,transform.position);
            Physics.SyncTransforms();
            bool giro=suena&&!p.EnMovimiento&&Vector3.Dot(p.transform.right,n)<-.98f;
            for(int j=0;j<36;j++)body.Move(-n*.04f+Vector3.down*.04f);
            bool cruza=Vector3.Dot(transform.position-p.Centro,n)<-.83f;
            p.Accionar(transform.position);
            for(int j=0;j<60;j++)p.Avanzar(.02f,transform.position);
            // Junto al hueco el jugador aún ocupa el barrido: la hoja para, se puede volver
            // a abrir y, sin nadie en medio, cierra del todo.
            bool protege=p.EnMovimiento&&!p.Abierta&&sonidos.Frenada;
            bool cierra=protege;
            if(protege){
                bloqueos++;
                p.Accionar(transform.position);
                cierra=p.Abierta;
                var lejos=p.Centro-n*50;
                for(int j=0;j<70;j++)p.Avanzar(.02f,lejos);
                p.Accionar(lejos);
                for(int j=0;j<70;j++)p.Avanzar(.02f,lejos);
            } else for(int j=0;j<10;j++)p.Avanzar(.02f,transform.position);
            cierra=(cierra||!protege)&&!p.EnMovimiento&&!p.Abierta&&Vector3.Dot(p.Normal,p.transform.forward)>.999f;
            if(visto&&frena&&giro&&cruza&&cierra)pasos++;
            else Debug.LogWarning("PRUEBA15 puerta "+p.name+" lado "+lado+" detectar, frenar, abrir, cruzar y cerrar "+visto+" "+frena+" "+giro+" "+cruza+" "+cierra);
            p.Restablecer();
        }
        ok &= pasos==puertas.Length*2 && pasos>0 && vistasLejos>0 && abiertasLejos==0;
        Debug.Log("PRUEBA15 puertas "+pasos+"/"+(puertas.Length*2)+" protecciones "+bloqueos);
        Debug.Log("PRUEBA15 desde lejos abren "+abiertasLejos+"/"+vistasLejos);
        Physics.SyncTransforms();
        var dir=System.IO.Path.Combine(Application.dataPath,"../Prueba");
        System.IO.Directory.CreateDirectory(dir);
        body.enabled=false;
        for(int i=0;i<vistas.Length;i++){
            string n=vistas[i];
            eyes.transform.SetPositionAndRotation(origenes[i],Quaternion.LookRotation(objetivos[i]-origenes[i]));
            Puerta15 muestra=null;
            if(n=="Abierta"){
                muestra=MirarPuerta();
                if(!muestra){ok=false;Debug.LogWarning("PRUEBA15 puerta fuera de campo");}
                else{
                    muestra.Accionar(eyes.transform.position);
                    for(int j=0;j<45;j++)muestra.Avanzar(.02f,eyes.transform.position);
                    Physics.SyncTransforms();
                }
            }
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
            if(visibles<5){ok=false;Debug.LogWarning("PRUEBA15 sin imagen "+n);}
            if(n.EndsWith("F"))Debug.Log("PRUEBA15 luz "+n+" "+linterna.intensity);
            if(tex){
                System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir,n+".png"),tex.EncodeToPNG());
                Destroy(tex);
            }else ok=false;
            if(n.EndsWith("F"))Alternar();
            if(muestra){muestra.Restablecer();Physics.SyncTransforms();}
        }
        Debug.Log("PRUEBA15 capturas "+vistas.Length+" resultado "+ok);
        Application.Quit(ok?0:1);
    }
    void Pause(bool state)
    {
        paused = state;
        Cursor.lockState = state || Mando.Guion ? CursorLockMode.None : CursorLockMode.Locked;
        Cursor.visible = state;
    }
    void OnApplicationFocus(bool focus) { if (!focus && !prueba && !Mando.Guion) Pause(true); }

    void ResetPosition()
    {
        CancelarTrepar();
        escaleras.Reiniciar(transform);
        body.enabled = false; transform.SetPositionAndRotation(start, startRot); body.enabled = true;
        foreach(var door in puertas)door.Restablecer();
        if(equipo){equipo.Reiniciar();linterna.enabled=false;}
        enfocada=null;
        hombro = tilt = drop = cycle = sway = 0; estamina=1; cansado=false; postura=0; body.height=Alturas[0]; body.center=new Vector3(0,.9f,0); body.stepOffset=.32f; ojos=Ojos[0]; Pause(false);
    }

    public int NumeroPaso {get; private set;}
    // Media vuelta es un paso. De pie y agachado, la longitud es la de la animación.
    void AvanzarCiclo(float metros,bool atras){
        float largo=postura==0?equipo.hombre.MetrosPorVuelta(equipo.Carrera)*.5f:
            postura==1?HombreBG.ZancadaAgachado*.5f:.62f;
        largo=Mathf.Lerp(largo,Escaleras.Vuelta*(corriendo?1:.5f),escaleras.Peso);
        float siguiente=cycle+(atras?-metros:metros)/(2*largo);
        // En las escaleras los brazos, el cabeceo y los pasos suenan al compás de los peldaños.
        if(!atras)siguiente+=(Mathf.Repeat(escaleras.Fase-siguiente+.5f,1)-.5f)*escaleras.Peso;
        if(Mathf.FloorToInt(2*siguiente)!=Mathf.FloorToInt(2*cycle)) NumeroPaso++;
        cycle=Mathf.Repeat(siguiente,1);
    }
    float hombro;
    void ElevarMirada(){
        if(hombro<=0)return;
        float alto=.132f*Mathf.SmoothStep(0,1,hombro);
        if(equipo.Obstaculo(eyes.transform.position,.065f,transform.up,out var techo,alto))
            alto=Mathf.Max(0,techo.distance-.01f);
        eyes.transform.localPosition+=Vector3.up*alto;
    }
    void MirarAtras(bool mirar,float dt){
        hombro=Mathf.MoveTowards(hombro,mirar?1:0,dt*2.7f);
        float f=Mathf.SmoothStep(0,1,hombro);
        var pos=eyes.transform.localPosition;
        pos.x=0;
        float lado=.286f*f;
        if(lado>0 && equipo.Obstaculo(transform.TransformPoint(pos),.08f,-transform.right,out var pared,lado))
            lado=Mathf.Max(0,pared.distance-.025f);
        pos.x=-lado;
        eyes.transform.localPosition=pos;
        eyes.transform.localRotation=Quaternion.Euler(Mathf.Lerp(tilt,20,f),-186*f,0);
    }
    void Update()
    {
        if(prueba)return;
        if (Mando.Pulsada(KeyCode.Escape)) Pause(!paused);
        if (paused) return;
        if(Mando.Pulsada(KeyCode.F)&&!Trepando) equipo.Alternar();
        if (Mando.Pulsada(KeyCode.R) || transform.position.y < limiteCaida) ResetPosition();
        if(!Trepando){
            transform.Rotate(0, Mando.Eje("Mouse X") * sens, 0);
            tilt = Mathf.Clamp(tilt - Mando.Eje("Mouse Y") * sens, -85, 85);
            MirarAtras(postura==2 && Mando.Tecla(KeyCode.LeftAlt),Time.deltaTime);
        }
        enfocada=Trepando?null:MirarPuerta();
        if(enfocada&&Mando.Pulsada(KeyCode.E))enfocada.Accionar(transform.position);
        bool sync=false;
        foreach(var door in puertas)if(door.EnMovimiento){door.Avanzar(Mathf.Min(Time.deltaTime,.045f),transform.position);sync=true;}
        if(sync)Physics.SyncTransforms();
        var dir = new Vector3((Mando.Tecla(KeyCode.D) ? 1 : 0) - (Mando.Tecla(KeyCode.A) ? 1 : 0), 0,
                              (Mando.Tecla(KeyCode.W) ? 1 : 0) - (Mando.Tecla(KeyCode.S) ? 1 : 0));
        float dt = Mathf.Min(Time.deltaTime, .05f);
        bool mueve=dir.sqrMagnitude>0;
        if(Mando.Pulsada(KeyCode.Space))Saltar();
        if(Trepando){AvanzarTrepa(dt);return;}
        // C alterna agacharse; Z alterna tumbarse. Al levantarse, si hay techo encima,
        // se queda en la postura más alta que quepa. Correr desde el suelo intenta levantarse.
        if(!Saltando){
            if(Mando.Pulsada(KeyCode.C))Postura(postura==1?0:1);
            if(Mando.Pulsada(KeyCode.Z)){if(postura==2){if(!Postura(0))Postura(1);}else Postura(2);}
            if(postura>0&&Mando.Pulsada(KeyCode.LeftShift)&&mueve){if(!Postura(0))Postura(1);}
        }
        if(cansado&&estamina>=UmbralCansado)cansado=false;
        bool corre=corriendo=postura==0&&Mando.Tecla(KeyCode.LeftShift)&&mueve&&!cansado&&body.isGrounded;
        if(corre){estamina=Mathf.Max(0,estamina-DrenajeCorrer*dt);if(estamina<=0)cansado=true;}
        else estamina=Mathf.Min(1,estamina+(mueve?RecuperaAndando:RecuperaParado)*dt);
        // Al acercarse al agotamiento la carrera pierde fuerza poco a poco.
        float speed = corre ? Mathf.Lerp(Velocidades[0],4.5f,Mathf.Clamp01(estamina/.15f)) : Velocidades[postura];
        mostrar=Mathf.MoveTowards(mostrar,(estamina<.999f||corre)?1:0,dt*(estamina<.999f||corre?4:.8f));
        Vector3 old = transform.position;
        // En las escaleras se va al ritmo de los peldaños.
        if(!enAire)speed=Mathf.Lerp(speed,Mathf.Min(speed,corre?1.6f:escaleras.Sube?.72f:.82f),escaleras.Peso);
        AvanzarSalto(dt,mueve?speed:0);
        // En el aire se conserva el impulso del despegue.
        if(enAire)speed=Mathf.Max(speed,velocidadSalto);
        if(postura>0&&Hundido()>.75f)Postura(0);             // con el agua al pecho no se gatea
        Caer(ref speed,dt);
        body.Move((transform.TransformDirection(dir.normalized) * speed + Vector3.up * drop) * dt);
        TrasMover();
        Vector3 d = transform.position - old; d.y = 0;
        var rumboLocal=transform.InverseTransformDirection(d);
        escaleras.Avanzar(transform,d,cycle,postura==0&&!enAire&&Hundido()<.3f,corre,equipo.hombre.Retro,dt);
        AvanzarCiclo(d.magnitude,postura<2&&rumboLocal.z<-.3f*rumboLocal.magnitude);
        sway = Mathf.Lerp(sway, bob && d.sqrMagnitude > 1e-6f ? (postura==2?.008f:.018f) : 0, dt * 10);
        // Bajar o subir los ojos de forma suave al cambiar de postura.
        ojos = Mathf.MoveTowards(ojos, Ojos[postura], dt * 3.2f);
        eyes.transform.localPosition-=asientoPuesto;
        var p = eyes.transform.localPosition; p.z = 0; if(hombro>0)p.y=ojos;
        p.y = Mathf.MoveTowards(p.y + old.y - transform.position.y, ojos + sway * Mathf.Sin(cycle * 4*Mathf.PI-.65f), dt * 1.9f);
        p.y = Mathf.Clamp(p.y, ojos - .19f, ojos + .15f);
        eyes.transform.localPosition = p;
        if(escaleras.Peso>0){
            // Los ojos suben con la cadera, sin el tirón de cada peldaño, y cabecean al empujar.
            var ojo=eyes.transform.localPosition;
            float empuje=bob&&d.sqrMagnitude>1e-6f?.014f*Mathf.Sin(cycle*4*Mathf.PI-.9f):0;
            ojo.y=Mathf.Lerp(ojo.y,ojos+escaleras.Cuerpo-transform.position.y+empuje,escaleras.Peso);
            eyes.transform.localPosition=ojo;
        }
        ElevarMirada();
        CamaraSalto();
        if(equipo.Actualizar(dt,cycle,transform.InverseTransformDirection(d),linterna.enabled)) Alternar();
    }

    void OnGUI()
    {
        if(prueba)return;
        if(!paused){
            if(mostrar>.01f){
                var c=GUI.color;
                float w=110,x=Screen.width*.5f-w*.5f,y=Screen.height-34;
                GUI.color=new Color(0,0,0,.45f*mostrar);GUI.DrawTexture(new Rect(x-1,y-1,w+2,6),Texture2D.whiteTexture);
                GUI.color=cansado?new Color(.9f,.45f,.3f,.8f*mostrar):new Color(.92f,.9f,.8f,.7f*mostrar);
                GUI.DrawTexture(new Rect(x,y,w*estamina,4),Texture2D.whiteTexture);
                GUI.color=c;
            }
            if(enfocada)GUI.Box(new Rect(Screen.width*.5f-72,Screen.height*.72f,144,26),enfocada.Abierta?"E   Cerrar puerta":"E   Abrir puerta");
            return;
        }
        GUILayout.BeginArea(new Rect(Screen.width / 2 - 173, Screen.height / 2 - 216, 346, 432), GUI.skin.box);
        GUILayout.Space(12);
        GUILayout.Label("CARTÓGRAFO    /    Backrooms");
        GUILayout.Space(8);
        GUILayout.Label("Alt izquierdo   Mirar por encima del hombro al estar tumbado");
        GUILayout.Label("WASD   Andar        Mayús   Correr (estamina)       R   Volver");
        GUILayout.Label("C   Agacharse        Z   Tumbarse");
        GUILayout.Label("Espacio   Saltar o subirse a lo que hay delante");
        GUILayout.Label("E   Abrir o cerrar puerta");
        GUILayout.Label("F   Linterna    " + Mathf.RoundToInt(fuerza*100)+" %       V   Ver personaje");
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
