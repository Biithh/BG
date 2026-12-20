using UnityEngine;

[RequireComponent(typeof(CharacterController))]
public class Paseo : MonoBehaviour
{
    CharacterController body;
    Camera eyes;
    AudioSource steps, hum, fan;
    readonly AudioClip[] rubber = new AudioClip[6];
    AudioReverbFilter room;
    float air;
    Umbral gate;
    float pasos,ambiente;
    readonly System.Collections.Generic.List<AudioSource> focos=new();
    readonly System.Collections.Generic.List<float> ganancias=new();
    void Volumen(){
        for(int j=0;j<focos.Count;j++)focos[j].volume=ganancias[j]*.32f*ambiente;
        steps.volume=.105f*pasos;
        if(gate)gate.Volumen(ambiente);
    }
    AudioClip[] sounds = new AudioClip[6];
    float cycle, tilt, drop, stride, sway, sens = 1.8f;
    public bool Pausado=>paused;
    bool paused, bob = true;
    int sample;
    Vector3 start;
    AudioSource Sound(string sound, float volume) {
        var a = gameObject.AddComponent<AudioSource>();
        a.playOnAwake=false;
        a.volume=volume;
        if(sound!=null) {
            a.clip=Resources.Load<AudioClip>("Audio/"+sound);
            a.loop=true;
            a.Play();
        }
        return a;
    }
    void LocalSound(string clip, Vector3 position, float gain, float range) {
        var anchor=new GameObject(clip);
        anchor.transform.position=position;
        var source=anchor.AddComponent<AudioSource>();
        source.clip=Resources.Load<AudioClip>("Audio/"+clip);
        source.loop=true;
        focos.Add(source);ganancias.Add(gain);source.volume=gain*.32f*ambiente;
        source.spatialBlend=1;
        source.dopplerLevel=0;
        source.rolloffMode=AudioRolloffMode.Linear;
        source.minDistance=1;
        source.maxDistance=range;
        source.time=Random.value*source.clip.length*.95f;
        source.Play();
    }
    void Start() {
        start=transform.position;
        body=GetComponent<CharacterController>();
        eyes=GetComponentInChildren<Camera>();
        steps=Sound(null,0);
        gate=GetComponent<Umbral>();
        pasos=PlayerPrefs.GetFloat("Pasos04",0);
        ambiente=PlayerPrefs.GetFloat("Efectos04",.52f);
        hum=Sound("Red",.048f*ambiente);
        room=gameObject.AddComponent<AudioReverbFilter>();
        room.reverbPreset=AudioReverbPreset.User;
        room.dryLevel=0;
        room.roomHF=-1600;
        room.reverbDelay=.026f;
        LocalSound("Balasto",new Vector3(9.6f,2.55f,0),.21f,5.5f);
        LocalSound("Balasto",new Vector3(-4,5.25f,8),.16f,6);
        LocalSound("Conducto",new Vector3(-12,2.34f,11.4f),.27f,6);
        LocalSound("Conducto",new Vector3(9,2.34f,14.6f),.24f,6);
        for(int i=0;i<6;i++) rubber[i]=Resources.Load<AudioClip>("Audio/Liso"+i);
        if(gameObject.scene.name=="Cartografo"||GetComponent<Umbral>()){
            LocalSound("Balasto",new Vector3(26,3.5f,-3.6f),.16f,6);
            LocalSound("Conducto",new Vector3(51,3.3f,0),.21f,9);
            LocalSound("Balasto",new Vector3(40,3.5f,-3),.12f,6);
        }
        fan=Sound("Aire",.019f*ambiente);
        for(int i=0;i<6;i++) sounds[i]=Resources.Load<AudioClip>("Audio/Tejido"+i);
        if(Application.isBatchMode) {
            enabled=false;
            StartCoroutine(Prueba());
            return;
        }
        Volumen();Pause(false);
    }
    System.Collections.IEnumerator Prueba() {
        yield return null;
        body.Move(Vector3.down*.1f);
        bool ok=body.isGrounded && sounds[5] && rubber[5] && fan.clip && hum.clip;
        var gate=GetComponent<Umbral>();
        if(gate&&(gate.archivo||gameObject.scene.name=="Induccion")){
            Application.targetFrameRate=60;
            ok &= gate.campo.activeSelf && gate.apertura && gate.apertura.length>10;
            gate.Iniciar();
            yield return new WaitForSeconds(3.35f);
            ok &= gate.campo.activeSelf && gate.izquierda.localPosition.x< -1.28f && gate.derecha.localPosition.x>1.28f;
            Debug.Log("Hojas abiertas y paso retenido "+ok);
            yield return new WaitForSeconds(5.1f);
            ok &= !gate.campo.activeSelf;
            for(int j=0;j<210;j++)body.Move(new Vector3(0,-.05f,.04f));
            ok &= transform.position.z> -11 && body.isGrounded;
            Debug.Log("Paso tras la descarga "+transform.position+" "+ok);
            if(gate.archivo){
                var persona=GameObject.Find("Sophia");
                var piel=persona.GetComponent<SkinnedMeshRenderer>();
                var m=new Mesh();float min=10,max=-10;
                bool graficos=SystemInfo.graphicsDeviceType!=UnityEngine.Rendering.GraphicsDeviceType.Null;
                var rt=graficos?RenderTexture.GetTemporary(960,540,24):null;
                var pos=eyes.transform.position;var rot=eyes.transform.rotation;
                for(int f=0;f<10;f++){
                    yield return new WaitForSeconds(.097f);
                    var pie=System.Array.Find(piel.bones,b=>b.name=="RightFoot");
                    float z=persona.transform.InverseTransformPoint(pie.position).z;
                    min=Mathf.Min(min,z);max=Mathf.Max(max,z);
                    piel.BakeMesh(m);
                    Debug.Log("Marcha "+f+" "+persona.transform.position+" pie "+z+" suelo "+m.bounds.min.y);
                    ok &= m.bounds.min.y>-.035f && m.bounds.min.y<.03f;
                    if(graficos){
                      var centro=persona.transform.position+Vector3.up*.99f;
                      eyes.transform.SetPositionAndRotation(centro+new Vector3(.78f,.36f,-2.16f),Quaternion.LookRotation(new Vector3(-.78f,-.36f,2.16f)));
                      eyes.targetTexture=rt;eyes.Render();RenderTexture.active=rt;
                      var foto=new Texture2D(960,540,TextureFormat.RGB24,false);
                      foto.ReadPixels(new Rect(0,0,960,540),0,0);foto.Apply();
                      var ruta=System.IO.Path.Combine(Application.dataPath,"..","Prueba");
                      System.IO.Directory.CreateDirectory(ruta);
                      System.IO.File.WriteAllBytes(System.IO.Path.Combine(ruta,"Paso"+f+".png"),foto.EncodeToPNG());
                      RenderTexture.active=null;eyes.targetTexture=null;Destroy(foto);
                    }
                }
                if(graficos&&eyes.GetComponent<EspejoTermal>()){
                    for(int f=0;f<2;f++){
                      eyes.transform.SetPositionAndRotation(new Vector3(51.24f,1.58f,10.2f),Quaternion.LookRotation(new Vector3(4.36f,.48f,12.2f)));
                      yield return new WaitForSeconds(.45f);
                      eyes.targetTexture=rt;eyes.Render();RenderTexture.active=rt;
                      var foto=new Texture2D(960,540,TextureFormat.RGB24,false);
                      foto.ReadPixels(new Rect(0,0,960,540),0,0);foto.Apply();
                      var ruta=System.IO.Path.Combine(Application.dataPath,"..","Prueba");
                      System.IO.Directory.CreateDirectory(ruta);
                      System.IO.File.WriteAllBytes(System.IO.Path.Combine(ruta,"Termas"+f+".png"),foto.EncodeToPNG());
                      RenderTexture.active=null;eyes.targetTexture=null;Destroy(foto);

                    }
                }
                if(graficos&&(gameObject.scene.name=="Salas08"||gameObject.scene.name=="Nocturno09")){
                    var puntos=new[]{new Vector3(49.52f,1.58f,16.33f),new Vector3(54.45f,1.56f,42.34f),new Vector3(54.36f,1.57f,69.28f),new Vector3(70.35f,1.56f,71.88f)};
                    var mirar=new[]{new Vector3(55.1f,2.1f,23.73f),new Vector3(55.58f,1.54f,47.76f),new Vector3(57,2.7f,82),new Vector3(76,1.18f,74.62f)};
                    var nombres=new[]{"Piscina","Hotel","Cine","Bolera"};
                    var destino=RenderTexture.GetTemporary(1600,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,4);
                    var foto=new Texture2D(1600,900,TextureFormat.RGB24,false);
                    for(int j=0;j<4;j++){
                       eyes.transform.SetPositionAndRotation(puntos[j],Quaternion.LookRotation(mirar[j]-puntos[j]));
                       eyes.targetTexture=destino;
                       var espejo=eyes.GetComponent<EspejoTermal>();
                       double t=0;
                       for(int paso=0;paso<14;paso++){
                          if(paso==2)t=Time.realtimeSinceStartupAsDouble;
                          espejo.Preparar(true);eyes.Render();
                          RenderTexture.active=destino;
                          foto.ReadPixels(new Rect(0,0,1600,900),0,0,false);RenderTexture.active=null;
                       }
                       Debug.Log("Captura 1600x900 con lectura "+nombres[j]+" ms "+((Time.realtimeSinceStartupAsDouble-t)*1000/12));
                       foto.Apply();
                       System.IO.File.WriteAllBytes(System.IO.Path.Combine(Application.dataPath,"..","Prueba",nombres[j]+".png"),foto.EncodeToPNG());
                       eyes.targetTexture=null;
                    }
                    Destroy(foto);RenderTexture.ReleaseTemporary(destino);
                }
                eyes.transform.SetPositionAndRotation(pos,rot);if(rt)RenderTexture.ReleaseTemporary(rt);Destroy(m);
                ok &= max-min>.25f;
            }
            for(int j=0;j<2;j++){
                body.enabled=false;transform.SetPositionAndRotation(gate.entradas[j]+Vector3.up*.04f-gate.Normal(j,false)*.41f,Quaternion.LookRotation(gate.Normal(j,false)));body.enabled=true;
                gate.Atravesar(1,1);ok &= gate.Progreso>.4f && gate.Progreso<.5f;
                gate.Atravesar(0,.6f);ok &= gate.Progreso>.4f;
                gate.Atravesar(-1,1);ok &= !gate.EnPaso;
                gate.Atravesar(1,2.5f);ok &= Vector3.Distance(transform.position,gate.salidas[j])<1.4f;
                body.enabled=false;transform.SetPositionAndRotation(gate.salidas[j]+new Vector3(0,.04f,-.41f),Quaternion.identity);body.enabled=true;
                gate.Enfriar(1);gate.Atravesar(1,2.5f);gate.Enfriar(1);ok &= Vector3.Distance(transform.position,gate.entradas[j])<1.4f;
                Debug.Log("Marca reversible "+j+" "+ok);
            }
        }
        Debug.Log("Cartografo prueba de arranque "+ok);
        Application.Quit(ok ? 0 : 1);
    }
    void Pause(bool state) {
        paused=state;
        Cursor.lockState=state?CursorLockMode.None:CursorLockMode.Locked;
        Cursor.visible=state;
    }
    void OnApplicationFocus(bool focus) { if(!focus) Pause(true); }
    void ResetPosition() {
        body.enabled=false;
        transform.SetPositionAndRotation(start, Quaternion.identity);
        body.enabled=true;
        cycle=tilt=drop=stride=sway=air=0;
        steps.Stop();
        GetComponent<Umbral>()?.Reiniciar();
        eyes.transform.localRotation=Quaternion.identity;
        eyes.transform.localPosition=Vector3.up*1.61f;
        Pause(false);
    }
    void Update() {
        if(Input.GetKeyDown(KeyCode.Escape)) Pause(!paused);
        if(paused)return;
        bool salas=(gameObject.scene.name=="Salas08"||gameObject.scene.name=="Nocturno09");
        if(salas&&(Input.GetKeyDown(KeyCode.F8)||Input.GetKeyDown(KeyCode.F9))){
            ResetPosition();gate.Estado(11);body.enabled=false;
            transform.SetPositionAndRotation(new Vector3(55,.04f,Input.GetKeyDown(KeyCode.F8)?42.34f:68.46f),Quaternion.identity);
            body.enabled=true;
        }
        if(Input.GetKeyDown(KeyCode.F7)&&(salas||gameObject.scene.name=="Orbita07")){
            ResetPosition();gate.Estado(11);
            body.enabled=false;transform.SetPositionAndRotation(new Vector3(63.96f,.04f,70.5f),Quaternion.Euler(0,90,0));body.enabled=true;
        }
        if(Input.GetKeyDown(KeyCode.F6)&&eyes.GetComponent<EspejoTermal>()){
            ResetPosition();gate.Estado(11);
            body.enabled=false;transform.SetPositionAndRotation(new Vector3(48.1f,.04f,7.36f),Quaternion.identity);body.enabled=true;
        }
        if(Input.GetKeyDown(KeyCode.R)||transform.position.y < -2) ResetPosition();
        transform.Rotate(0,Input.GetAxisRaw("Mouse X")*sens,0);
        tilt=Mathf.Clamp(tilt-Input.GetAxisRaw("Mouse Y")*sens,-85,85);
        eyes.transform.localRotation=Quaternion.Euler(tilt,0,0);
        var dir = new Vector3((Input.GetKey(KeyCode.D)?1:0)-(Input.GetKey(KeyCode.A)?1:0),0,
            (Input.GetKey(KeyCode.W)?1:0)-(Input.GetKey(KeyCode.S)?1:0));
        float dt=Mathf.Min(Time.deltaTime,.05f);
        float speed=Input.GetKey(KeyCode.LeftShift)?4.5f:2.72f;
        Vector3 old=transform.position;
        drop=body.isGrounded?-3:Mathf.Max(-16,drop-22*dt);
        if(gate&&gate.EnPaso)dir=Vector3.zero;
        body.Move((transform.TransformDirection(dir.normalized)*speed+Vector3.up*drop)*dt);
        Vector3 d=transform.position-old;
        d.y=0;
        Vector3 here=transform.position;
        float tech=here.z>16?0:Mathf.SmoothStep(0,1,Mathf.InverseLerp(8,11,here.z));
        float nave=Mathf.Min(8-Mathf.Abs(here.x),6-Mathf.Abs(here.z));
        float gallery=2-Mathf.Abs(here.z-8);
        float open=Mathf.SmoothStep(0,1,Mathf.InverseLerp(-1,1,Mathf.Max(nave,gallery)));
        float tile=here.z>16?0:Mathf.SmoothStep(0,1,Mathf.InverseLerp(17,21,here.x));
        open=Mathf.Max(open,tile*.83f);
        air=Mathf.Lerp(air,open,1-Mathf.Exp(-dt*3));
        bool anexo=here.x>44&&here.x<67&&here.z>9;
        if(anexo){tile=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(37,40,here.z));air=Mathf.Lerp(air,here.z<39?1:here.z<67?.04f:.55f,dt*14);}
        room.roomHF=-1600+tile*1150;
        room.decayTime=.44f+air*1.35f+tech*.35f;
        room.room=-3550+air*520+tech*230;
        hum.volume=(.048f-.022f*tech-.015f*air)*ambiente;
        fan.volume=(.019f+tech*.058f)*ambiente;
        stride+=d.magnitude;
        cycle=(cycle+d.magnitude)%1.35f;
        // Dos apoyos por ciclo de balanceo.
        if(stride>=(speed>3?1.19f:.91f) && body.isGrounded && d.sqrMagnitude>.000001f) {
            stride=0;
            sample=(sample+Random.Range(1,6))%6;
            steps.pitch=Random.Range(.94f,1.055f);
            if(pasos>0)steps.PlayOneShot((anexo&&here.z<39) || here.z<=16 && (here.z>=10 || here.x>18 || here.z< -12) ? rubber[sample] : sounds[sample],speed>3 ? .88f : .65f);
        }
        sway=Mathf.Lerp(sway,bob && d.sqrMagnitude>.000001f ? .018f : 0,dt*10);
        var p=eyes.transform.localPosition;
        p.z=0;
        p.y=Mathf.MoveTowards(p.y+old.y-transform.position.y,1.61f+sway*Mathf.Sin(cycle*4.6542f),dt*1.9f);
        p.y=Mathf.Clamp(p.y,1.42f,1.76f);
        eyes.transform.localPosition=p;
    }
    void OnGUI() {
        if(!paused)return;
        GUILayout.BeginArea(new Rect(Screen.width/2-160,Screen.height/2-196,320,392),GUI.skin.box);
        GUILayout.Space(14);
        GUILayout.Label("CARTÓGRAFO    /    El edificio sin fachada");
        GUILayout.Space(12);
        GUILayout.Label("WASD   Andar        Mayús   Acelerar");
        GUILayout.Label("Sensibilidad del ratón");
        sens=GUILayout.HorizontalSlider(sens,.4f,5);
        bob=GUILayout.Toggle(bob," Movimiento de cámara al andar");
        GUILayout.Label(pasos==0?"Pasos apagados":"Pasos   "+Mathf.RoundToInt(pasos*100)+" %");
        float a=GUILayout.HorizontalSlider(pasos,0,1);
        GUILayout.Label("Ambiente y efectos   "+Mathf.RoundToInt(ambiente*100)+" %");
        float b=GUILayout.HorizontalSlider(ambiente,0,1);
        if(a!=pasos||b!=ambiente){
            pasos=a<.025f?0:a;ambiente=b<.025f?0:b;
            PlayerPrefs.SetFloat("Pasos04",pasos);PlayerPrefs.SetFloat("Efectos04",ambiente);
            Volumen();
        }
        GUILayout.Space(10);
        if(GUILayout.Button("Continuar",GUILayout.Height(32))) Pause(false);
        if(GUILayout.Button("Volver a la entrada",GUILayout.Height(32))) ResetPosition();
        if(GUILayout.Button("Salir",GUILayout.Height(32))) {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying=false;
#else
            Application.Quit();
#endif
        }
        GUILayout.EndArea();
    }
}












