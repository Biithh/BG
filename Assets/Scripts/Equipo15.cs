using UnityEngine;
using System.IO;
using System.Collections.Generic;

// Mallas locales de Extraccion15.blend. Las piezas no participan en la física.
public sealed class Equipo15 : MonoBehaviour
{
    readonly List<Object> recursos = new List<Object>();
    public HombreBG hombre;
    Vector3 avanceI,avanceD;
    Transform izquierda, derecha, cintura, tubo, mano, boton, vista;
    AudioClip encender, apagar;
    AudioSource sonido;
    float tiempo, paso, escala = 1;
    bool sacar;
    const float Contacto = .20f, Clic = .8f;
    static float Curva(float a,float b,float t) => Mathf.SmoothStep(0,1,Mathf.InverseLerp(a,b,t));

    Transform Pieza(BinaryReader r,string nombre,Transform padre,Shader shader)
    {
        Transform nodo=new GameObject(nombre).transform;
        nodo.SetParent(padre,false);
        int grupos=r.ReadInt32();
        for(int i=0;i<grupos;i++){
            var mat=new Material(shader);
            recursos.Add(mat);
            var color=new Color(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
            mat.SetColor("_BaseColor",color.gamma);
            mat.SetFloat("_Metallic",r.ReadSingle());
            mat.SetFloat("_Smoothness",1-r.ReadSingle());
            int n=r.ReadInt32(), nt=r.ReadInt32();
            var pos=new Vector3[n]; var norm=new Vector3[n]; var indices=new int[nt];
            for(int j=0;j<n;j++){
                pos[j]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                norm[j]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
            }
            for(int j=0;j<nt;j++)indices[j]=r.ReadInt32();
            if(nombre=="Cinturón"){
                var fundaTri=new List<int>();
                for(int j=0;j<nt;j+=3){
                    Vector3 centro=pos[indices[j]];
                    if(centro.y<.86f && centro.z>0){
                        fundaTri.Add(indices[j]);fundaTri.Add(indices[j+1]);fundaTri.Add(indices[j+2]);
                    }
                }
                if(fundaTri.Count==0)continue;
                indices=fundaTri.ToArray();
            }
            if(nombre=="Mano derecha"||nombre=="Mano de apoyo")mat.SetFloat("_Manga",1);
            if(nombre=="Mano de apoyo"){
                mat.SetFloat("_Tipo",2);
                if(color.r>.08f)mat.SetColor("_BaseColor",new Color(.037f,.052f,.042f).gamma);
            }
            if(nombre=="Linterna de mano")mat.SetFloat("_Tipo",4);
            if(nombre=="Cinturón")mat.SetFloat("_Tipo",5);
            if(nombre=="Mano derecha")mat.SetFloat("_Tipo",1);
            var mesh=new Mesh {name=nombre+" "+i};
            recursos.Add(mesh);
            if(n>65535)mesh.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.vertices=pos;mesh.normals=norm;mesh.triangles=indices;
            if(nombre.StartsWith("Bota")) mesh.bounds=new Bounds(new Vector3(0,.5f,0),new Vector3(1,1.35f,1.8f));
            mesh.UploadMeshData(true);
            var go=new GameObject(mesh.name);
            go.transform.SetParent(nodo,false);
            go.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial=mat;
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        }
        return nodo;
    }

    // Cinco poses por dedo exportadas de las claves de forma de Mano15.blend.
    sealed class Dedo
    {
        readonly Vector3[][] poses = new Vector3[5][];
        readonly Vector3[] puntos;
        public readonly Mesh malla;
        float anterior=-1;
        public Dedo(BinaryReader r, Transform palma, Material material, string nombre)
        {
            int n=r.ReadInt32();
            var indices=new int[r.ReadInt32()];
            for(int i=0;i<indices.Length;i++)indices[i]=r.ReadInt32();
            puntos=new Vector3[n];
            for(int k=0;k<poses.Length;k++){
                poses[k]=new Vector3[n];
                for(int i=0;i<n;i++)
                    poses[k][i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
            }
            malla=new Mesh {name=nombre};
            malla.MarkDynamic();
            malla.vertices=poses[0];
            var patron=new Vector2[n];
            for(int i=0;i<n;i++)
                patron[i]=new Vector2((i%16)/16f,(float)(i/16)/(n/16-1));
            malla.uv=patron;
            malla.triangles=indices;
            var pieza=new GameObject(nombre);
            pieza.transform.SetParent(palma,false);
            pieza.AddComponent<MeshFilter>().sharedMesh=malla;
            var mr=pieza.AddComponent<MeshRenderer>();
            mr.sharedMaterial=material;
            mr.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        }
        public void Posar(float pose)
        {
            if(Mathf.Approximately(anterior,pose))return;
            anterior=pose;
            int k=Mathf.Min(3,(int)pose);
            for(int i=0;i<puntos.Length;i++)
                puntos[i]=Vector3.LerpUnclamped(poses[k][i],poses[k+1][i],pose-k);
            malla.vertices=puntos;
            malla.RecalculateNormals();
            malla.RecalculateBounds();
        }
    }
    readonly Dedo[] dedos=new Dedo[5];
    void CrearDedos(Shader shader)
    {
        var tejido=new Material(shader);
        recursos.Add(tejido);
        tejido.SetColor("_BaseColor",new Color(.041f,.047f,.051f).gamma);
        tejido.SetFloat("_Smoothness",.38f);
        tejido.SetFloat("_Tipo",3);
        string[] nombres={"Índice","Medio","Anular","Meñique","Pulgar"};
        using(var r=new BinaryReader(new MemoryStream(Resources.Load<TextAsset>("Dedos15").bytes))){
            for(int j=0;j<dedos.Length;j++){
                dedos[j]=new Dedo(r,mano,tejido,nombres[j]);
                recursos.Add(dedos[j].malla);
            }
        }
    }
    float Articular()
    {
        for(int j=0;j<4;j++){
            float inicio=.146f+.014f*j;
            dedos[j].Posar(4*Curva(inicio,inicio+.145f,tiempo));
        }
        // El pulgar se separa del mango, toca el pulsador y lo hunde 4 mm.
        float distancia=Mathf.Abs(tiempo-Clic);
        float presion=1-Curva(.01f,.067f,distancia);
        float elevar=1-Curva(.114f,.199f,distancia);
        float tocar=1-Curva(.076f,.114f,distancia);
        dedos[4].Posar(Curva(.16f,.34f,tiempo)+elevar+tocar+presion);
        boton.localPosition=new Vector3(.00134f,-.00377f,0)*presion;
        return 1-Curva(.065f,.2f,distancia);
    }

    public void Preparar(Camera ojos,Light linterna)
    {
        vista=ojos.transform;
        var shader=Resources.Load<Shader>("EquipoLuz15");
        using(var r=new BinaryReader(new MemoryStream(Resources.Load<TextAsset>("EquipoAjustado").bytes))){
            izquierda=Pieza(r,"Bota izquierda",transform,shader);
            derecha=Pieza(r,"Bota derecha",transform,shader);
            cintura=Pieza(r,"Cinturón",transform,shader);
            tubo=Pieza(r,"Linterna de mano",transform,shader);
            mano=Pieza(r,"Mano derecha",transform,shader);
            boton=Pieza(r,"Interruptor",tubo,shader);
        }
        using(var r=new BinaryReader(new MemoryStream(Resources.Load<TextAsset>("Apoyo15").bytes)))
            apoyoI=Pieza(r,"Mano de apoyo",transform,shader);
        apoyoD=Instantiate(apoyoI,transform,false);
        apoyoD.localScale=new Vector3(-1,1,1);
        CrearDedos(shader);
        encender=Resources.Load<AudioClip>("Encender15");
        apagar=Resources.Load<AudioClip>("Apagar15");
        sonido=tubo.gameObject.AddComponent<AudioSource>();
        sonido.playOnAwake=false;
        sonido.spatialBlend=0;
        foco=linterna;
        cinturon=cintura.GetComponentsInChildren<Renderer>();
        botasI=izquierda.GetComponentsInChildren<Renderer>();
        botasD=derecha.GetComponentsInChildren<Renderer>();
        izquierda.gameObject.SetActive(false);
        derecha.gameObject.SetActive(false);
        hombre=gameObject.AddComponent<HombreBG>();
        hombre.Crear(this,ojos);
        Actualizar(0,0,Vector3.zero,false);
    }

    public void Alternar() => sacar=!sacar;
    Light foco;
    Vector3 rumbo=Vector3.forward;
    float carrera;
    readonly MaterialPropertyBlock pose=new MaterialPropertyBlock();
    Renderer[] botasI,botasD,cinturon;
    Vector3 funda;
    static readonly int Pie=Shader.PropertyToID("_Pie");
    static readonly int Rodilla=Shader.PropertyToID("_Rodilla");

    Transform apoyoI,apoyoD;
    float bajo,suelo;
    sealed class ContactoMano {
        public Vector3 punto;
        public bool fijo;
    }
    readonly ContactoMano anclaI=new ContactoMano(),anclaD=new ContactoMano();

    void Apoyar(Transform brazo,ContactoMano ancla,float lado,float ciclo,float intensidad,float vaiven){
        float u=Mathf.Repeat(ciclo,1);
        float retorno=Mathf.Clamp01((u-.61f)/.39f);
        float arco=Mathf.Sin(Mathf.PI*retorno);
        float alcance=u<.61f?.19f-u*.62f:-.1882f+.3782f*Curva(0,1,retorno);
        var baseMano=new Vector3(lado*(.212f+.04f*arco*intensidad),0,.365f);
        Vector3 objetivo=baseMano+rumbo*(alcance*intensidad);
        objetivo.x=lado*Mathf.Clamp(lado*objetivo.x,.135f,.39f);
        Vector3 radio=transform.TransformDirection(objetivo);
        if(Obstaculo(transform.position+Vector3.up*.12f,.048f,radio.normalized,out var pared,radio.magnitude+.095f))
            objetivo*=Mathf.Clamp((pared.distance-.095f)/radio.magnitude,.24f,1);
        Vector3 mundo=transform.TransformPoint(objetivo);
        bool plantar=suelo>.96f && retorno<=0 && intensidad>.35f;
        if(!plantar||!ancla.fijo || (ancla.punto-mundo).sqrMagnitude>.0225f)ancla.punto=mundo;
        ancla.fijo=plantar;
        var apoyo=transform.InverseTransformPoint(ancla.punto);
        Vector3 normal=Vector3.up;
        if(Obstaculo(ancla.punto+Vector3.up*.26f,.015f,Vector3.down,out var piso,.56f)){
            apoyo.y=Mathf.Clamp(piso.point.y-transform.position.y,-.12f,.19f);
            normal=transform.InverseTransformDirection(piso.normal);
        }
        apoyo.y+=.003f+.073f*arco*intensidad;
        var agachado=new Vector3(lado*.289f,.537f+.056f*vaiven,.25f+.105f*vaiven);
        var libre=Vector3.Lerp(new Vector3(lado*.318f,.84f,.028f+.115f*vaiven),agachado,bajo);
        brazo.localPosition=Vector3.Lerp(libre,apoyo,suelo);
        var giro=Quaternion.FromToRotation(Vector3.up,normal)*Quaternion.Euler(-9*arco*intensidad,-lado*9,0);
        brazo.localRotation=Quaternion.Slerp(Quaternion.Euler(17+10*bajo+7*vaiven,-lado*14,lado*13),giro,suelo);
    }

    public void Reiniciar(){
        anclaI.fijo=anclaD.fijo=false;
        tiempo=paso=carrera=0;escala=1;sacar=false;sonido.Stop();
        rumbo=Vector3.forward;
    }

    // Apoyo lineal respecto al suelo y vuelta del pie con flexión de rodilla.
    void Pierna(Transform t,Renderer[] piezas,float fase,float altura){
        t.localScale=Vector3.one;
        float apoyo=.5f-.105f*carrera;
        float vuelo=Mathf.Clamp01((fase-apoyo)/(1-apoyo));
        float arco=Mathf.Sin(Mathf.PI*vuelo);
        float avance=fase<apoyo?1-2*fase/apoyo:2*Curva(0,1,vuelo)-1;
        float distancia=Mathf.Lerp(.74f,.95f,carrera)*apoyo;
        float z=avance*distancia*paso*(1-.4f*bajo);
        float subir=arco*(.092f+.108f*carrera)*paso;
        float punta=arco*(.19f+.28f*carrera)*Mathf.Cos(Mathf.PI*vuelo)*paso;
        float lateral=rumbo.x*z*.44f;
        if(t==izquierda)lateral=Mathf.Min(lateral,.066f);
        else lateral=Mathf.Max(lateral,-.066f);
        var pie=new Vector4(lateral,subir,z*rumbo.z,punta);
        var rodilla=new Vector4(lateral*.44f,subir*.4f,pie.z*.49f+subir*.92f,0);
        if(t==derecha)funda=Vector3.Lerp(new Vector3(rodilla.x,rodilla.y,rodilla.z)*.68f+new Vector3(.046f+.037f*bajo,.012f+.069f*bajo,-.012f+.076f*bajo),
            new Vector3(.071f,0,-.17f),suelo);
        pose.Clear();
        float impulso=.5f*(1+Mathf.Cos(fase*Mathf.PI*2))*Mathf.Clamp01(paso*3.85f);
        pose.SetVector("_Postura",new Vector4(bajo,suelo,t==derecha?1:-1,impulso));
        if(t==izquierda)avanceI=pie;else avanceD=pie;
        pose.SetVector(Pie,pie*(1-suelo));
        pose.SetVector(Rodilla,rodilla*(1-suelo));
        foreach(var pieza in piezas)pieza.SetPropertyBlock(pose);
    }

    readonly RaycastHit[] impactos=new RaycastHit[16];
    public bool Obstaculo(Vector3 inicio,float radio,Vector3 direccion,out RaycastHit cerca,float alcance){
        int n=Physics.SphereCastNonAlloc(inicio,radio,direccion,impactos,alcance,
            Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
        cerca=default;
        bool hay=false;
        for(int i=0;i<n;i++){
            var h=impactos[i];
            if(h.collider.transform.IsChildOf(transform)||h.distance>alcance)continue;
            cerca=h;alcance=h.distance;hay=true;
        }
        return hay;
    }

    void SeguirLente(){
        // El extremo del reflector está a 11,1 cm del centro de la empuñadura.
        var origen=tubo.TransformPoint(Vector3.forward*.113f);
        var v=origen-vista.position;
        if(Obstaculo(vista.position,.025f,v.normalized,out var pared,v.magnitude))
            origen=vista.position+v.normalized*Mathf.Max(0,pared.distance-.015f);
        foco.transform.SetPositionAndRotation(origen,tubo.rotation);
    }

    public bool Actualizar(float dt,float ciclo,Vector3 movimiento,bool luz)
    {
        bajo=1-Curva(1.02f,1.56f,vista.localPosition.y);
        suelo=1-Curva(.55f,.945f,vista.localPosition.y);
        float altura=Mathf.Lerp(1,.61f,bajo);
        float velocidad=movimiento.magnitude/Mathf.Max(dt,.0001f);
        if(velocidad>.05f)
            rumbo=Vector3.Lerp(rumbo,movimiento.normalized,1-Mathf.Exp(-16*dt));
        paso=Mathf.MoveTowards(paso,Mathf.Clamp01(velocidad/2.5f),dt*6);
        carrera=Mathf.MoveTowards(carrera,Curva(2.75f,4.45f,velocidad),dt*4);
        float a=ciclo*2*Mathf.PI;
        float fase=Mathf.Cos(a-.32f)*paso;
        float vertical=Mathf.Sin(2*a-.65f)*paso;
        Pierna(izquierda,botasI,ciclo,altura);
        Pierna(derecha,botasD,Mathf.Repeat(ciclo+.5f,1),altura);
        pose.Clear();
        // El cinturón sigue el mismo ajuste de cámara que la chaqueta en primera persona.
        float ajusteFunda=(1-suelo)*Mathf.Lerp(.157f,.07f,bajo);
        pose.SetVector("_Funda",new Vector4(funda.x,funda.y,funda.z,1-suelo));
        pose.SetFloat("_AjusteFunda",ajusteFunda);
        foreach(var pieza in cinturon)pieza.SetPropertyBlock(pose);
        var cadera=new Vector3(.012f*Mathf.Sin(a)*paso,.008f*vertical-.396f*bajo,-.066f*bajo);
        cintura.localRotation=Quaternion.Euler(90*suelo,4*fase,0);
        var pivote=Vector3.up*.94f;
        cintura.localPosition=Vector3.Lerp(cadera+pivote,new Vector3(.024f*Mathf.Sin(a)*paso,.112f,-.48f),suelo)-cintura.localRotation*pivote;
        cintura.localScale=new Vector3(1,1,1-.42f*suelo);
        float arrastre=Mathf.Clamp01(paso*3.85f);
        Shader.SetGlobalFloat("_FlexionBG",.375f*(1-suelo));
        Apoyar(apoyoI,anclaI,-1,ciclo*2,arrastre,-fase);
        Apoyar(apoyoD,anclaD,1,ciclo*2+.5f,arrastre,fase);
        bool visible=true;
        float previo=tiempo;
        tiempo=Mathf.MoveTowards(tiempo,sacar?1:0,dt);
        // No adelantar la depresión completa al fotograma anterior al clic.
        if(sacar && tiempo<Clic && tiempo>Clic-.016f && previo<Clic-.016f)tiempo=Clic-.016f;
        if(!sacar && tiempo>Clic && tiempo<Clic+.016f && previo>Clic+.016f)tiempo=Clic+.016f;
        bool activar=tiempo>Clic || (tiempo==Clic && sacar);
        if(activar!=luz){
            sonido.PlayOneShot(activar?encender:apagar,.78f);
            tiempo=Clic;
        }
        float gesto=Articular();
        float agarre=Curva(0,Contacto,tiempo);
        float t=Curva(.32f,.702f,tiempo);
        var origen=cintura.localPosition+cintura.localRotation*(Vector3.Scale(new Vector3(.18f,.833f,.14f)+funda,cintura.localScale));
        var rot=Quaternion.Euler(65-45*suelo,-5,0);
        origen+=cintura.localRotation*new Vector3(0,0,-.038f*(1-suelo));
        float limite=1;
        if(Obstaculo(vista.position,.088f,vista.forward,out var hit,.59f))
            limite=Mathf.Clamp(hit.distance/.54f,.39f,1);
        escala=Mathf.MoveTowards(escala,limite,dt*7);
        // El brazo derecho avanza con la pierna izquierda. El codo absorbe el impacto.
        float amplitud=(1-gesto*.74f)*(1+carrera*1.1f);
        float balanceo=Mathf.Sin(a-.46f)*paso;
        var oscilar=new Vector3(.012f*balanceo-.009f*paso*rumbo.x,
            .011f*vertical+.005f*fase-.009f*carrera,.021f*fase)*amplitud;
        var destino=vista.localPosition+vista.localRotation*((new Vector3(.182f-.041f*gesto,
            -.135f+.052f*gesto,.397f-.074f*gesto)+oscilar)*escala);
        float inclinacion=Mathf.DeltaAngle(0,vista.localEulerAngles.x);
        var mirar=Quaternion.Euler(Mathf.Clamp(inclinacion,-35,54),0,0);
        float esfuerzo=Mathf.Sin(4*Mathf.PI*ciclo)*arrastre;
        var enSuelo=new Vector3(.168f+.014f*esfuerzo,.216f+.013f*esfuerzo,.332f+.032f*esfuerzo);
        enSuelo.y=Mathf.Max(.133f,enSuelo.y-.001f*inclinacion);
        destino=Vector3.Lerp(destino,vista.localPosition+(enSuelo-vista.localPosition)*escala,suelo);
        var arco=new Vector3(.062f,.053f,.071f)*(4*t*(1-t));
        tubo.localPosition=Vector3.Lerp(origen,destino,t)+arco;
        retrocesoFunda=ajusteFunda*(1-t);
        var muneca=Quaternion.Euler(-1+9*gesto+amplitud*(1.15f*vertical-.64f*fase),
            -2.4f-18*gesto+amplitud*1.44f*balanceo,amplitud*(2.45f*fase+balanceo));
        var apuntar=Quaternion.Slerp(vista.localRotation,mirar,suelo);
        tubo.localRotation=Quaternion.Slerp(rot,apuntar*muneca,t);
        tubo.localScale=Vector3.one*Mathf.Lerp(1,escala,t);
        tubo.gameObject.SetActive(visible||t>.18f);
        apoyoD.gameObject.SetActive(agarre<.01f);
        mano.gameObject.SetActive(!apoyoD.gameObject.activeSelf && agarre>.01f);
        var reposo=new Vector3(.318f+.022f*balanceo,(.746f+.18f*carrera+.036f*vertical)*altura,
            .045f+.168f*fase+.115f*carrera);
        var giro=Quaternion.Slerp(Quaternion.Euler(66-24*fase-35*carrera,-9,12-6*balanceo),Quaternion.Euler(12,0,45),suelo);
        reposo=apoyoD.localPosition;
        mano.localPosition=Vector3.Lerp(reposo,tubo.localPosition,agarre);
        mano.localRotation=Quaternion.Slerp(giro,tubo.localRotation,agarre);
        mano.localScale=tubo.localScale;
        hombre.Posar(bajo,suelo,ciclo,paso,avanceI,avanceD,mano,apoyoI,apoyoD,agarre>.01f);
        tuboBase=tubo.localPosition;manoBase=mano.localPosition;
        AjustarVista(hombre.Completo);
        SeguirLente();
        return activar!=luz;
    }
    Vector3 tuboBase,manoBase;
    float retrocesoFunda;
    public void AjustarVista(bool externa){
        if(!hombre)return;
        float offset=externa?0:retrocesoFunda;
        tubo.localPosition=tuboBase;mano.localPosition=manoBase;
        if(!externa && offset>0){
            tubo.localPosition-=Vector3.forward*offset;
            if(mano.gameObject.activeSelf)mano.localPosition-=Vector3.forward*offset;
        }
    }
    void OnDestroy(){foreach(var r in recursos)Destroy(r);}
}

