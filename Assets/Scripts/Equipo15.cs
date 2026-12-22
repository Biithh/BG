using UnityEngine;
using System.IO;
using System.Collections.Generic;

// Mallas locales de Extraccion15.blend. Las piezas no participan en la física.
public sealed partial class Equipo15 : MonoBehaviour
{
    readonly List<Object> recursos = new List<Object>();
    public HombreBG hombre;
    Vector3 avanceI,avanceD;
    Transform izquierda, derecha, cintura, tubo, mano, boton, vista;
    AudioClip encender, apagar;
    AudioSource sonido;
    float tiempo, paso, escala = 1;
    bool sacar;
    const float Contacto = .255f, Clic = .8f;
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
            if(nombre=="Mano derecha"||nombre=="Mano izquierda"){
                mat.SetFloat("_Manga",1);
                mat.SetFloat("_Tipo",1);
                mat.SetFloat("_Panel",i);
                (nombre=="Mano derecha"?derechos:izquierdos).Add(mat);
            }
            if(nombre=="Linterna de mano")mat.SetFloat("_Tipo",4);
            if(nombre=="Cinturón")mat.SetFloat("_Tipo",5);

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
    readonly List<Material> derechos=new List<Material>(), izquierdos=new List<Material>();
    sealed class Dedo
    {
        readonly Vector3[][] poses = new Vector3[5][];
        readonly Vector3[] puntos;
        public readonly Mesh malla;
        float anterior=-1, anteriorLibre=-1, anteriorApoyo=-1;
        readonly Vector3[] baseAnillo, extendido, descansado;
        readonly Quaternion[] giroLibre, giroApoyo;
        const int Lados=16;
        // Transportar la sección de cada falange sin aplastarla al extender la mano.
        void PrepararArco(Vector3[] eje,Quaternion[] giros,int dedo,bool plano){
            bool pulgar=dedo==4;
            float ancho=dedo-1.5f;
            float largo=dedo==3?.074f:dedo==1?.094f:.086f;
            for(int j=0;j<eje.Length;j++){
                float u=(float)j/(eje.Length-1);
                float y=-.004f-ancho*(.021f+.009f*u);
                float flexion=(plano?.009f:.024f+.004f*dedo)*u*u;
                eje[j]=pulgar?
                    new Vector3(.033f-(plano?.004f:.016f)*u,.014f+.055f*u-.006f*u*u,-.05f+.082f*u):
                    new Vector3(.041f-flexion,y,-.009f+largo*u-(plano?0:.013f*u*u*u));
            }
            for(int j=0;j<eje.Length;j++){
                int a=Mathf.Max(0,j-1),b=Mathf.Min(eje.Length-1,j+1);
                giros[j]=Quaternion.FromToRotation(baseAnillo[b]-baseAnillo[a],eje[b]-eje[a]);
            }
        }
        public Dedo(BinaryReader r, Transform palma, Material material, string nombre,int dedo)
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
            int anillos=n/Lados;
            baseAnillo=new Vector3[anillos];
            extendido=new Vector3[anillos];descansado=new Vector3[anillos];
            giroLibre=new Quaternion[anillos];giroApoyo=new Quaternion[anillos];
            for(int j=0;j<n;j++)baseAnillo[j/Lados]+=poses[0][j]/Lados;
            // Variar el alcance de las yemas sin mover la base ni el contacto del pulgar.
            if(dedo<4){
                float largo=dedo==3?-.0065f:dedo==1?.003f:dedo==2?-.001f:0;
                for(int k=1;k<poses.Length;k++){
                    for(int i=0;i<n;i++){
                        float u=(float)(i/Lados)/(anillos-1);
                        float ang=largo*Curva(.52f,1,u)*k*.25f/.031f;
                        poses[k][i]=Quaternion.Euler(0,0,-ang*Mathf.Rad2Deg)*poses[k][i];
                    }
                }
            }
            PrepararArco(extendido,giroApoyo,dedo,true);
            PrepararArco(descansado,giroLibre,dedo,false);
            malla=new Mesh {name=nombre};
            malla.MarkDynamic();
            malla.vertices=poses[0];
            // Coordenadas circulares para que el tejido no tenga una costura UV abierta.
            var patron=new Vector2[n];
            var dorsal=new Vector2[n];
            for(int i=0;i<n;i++){
                float ang=2*Mathf.PI*(i%Lados)/Lados;
                patron[i]=new Vector2(Mathf.Cos(ang),Mathf.Sin(ang));
                dorsal[i]=new Vector2(dedo,(float)(i/Lados)/(anillos-1));
            }
            malla.uv=patron;malla.uv2=dorsal;
            malla.triangles=indices;
            var pieza=new GameObject(nombre);
            pieza.transform.SetParent(palma,false);
            pieza.AddComponent<MeshFilter>().sharedMesh=malla;
            var mr=pieza.AddComponent<MeshRenderer>();
            mr.sharedMaterial=material;
            mr.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        }
        public void Posar(float pose,float libre,float apoyo)
        {
            if(libre==0)apoyo=0;
            if(anterior==pose&&anteriorLibre==libre&&anteriorApoyo==apoyo)return;
            anterior=pose;anteriorLibre=libre;anteriorApoyo=apoyo;
            int k=Mathf.Min(3,(int)pose);
            Vector3 anteriorEje=default, posicion=default;
            for(int j=0;j<baseAnillo.Length;j++){
                Vector3 centro=Vector3.Lerp(descansado[j],extendido[j],apoyo);
                // Interpolar las direcciones de las falanges mantiene la longitud a mitad del giro.
                if(j==0)posicion=Vector3.Lerp(baseAnillo[0],centro,libre);
                else posicion+=Vector3.Slerp(baseAnillo[j]-baseAnillo[j-1],centro-anteriorEje,libre);
                anteriorEje=centro;
                var giro=Quaternion.Slerp(Quaternion.identity,Quaternion.Slerp(giroLibre[j],giroApoyo[j],apoyo),libre);
                for(int i=j*Lados;i<(j+1)*Lados;i++){
                    var v=Vector3.LerpUnclamped(poses[k][i],poses[k+1][i],pose-k);
                    var radio=poses[0][i]-baseAnillo[j];
                    puntos[i]=v+(posicion-baseAnillo[j])+(giro*radio-radio);
                }
            }
            malla.vertices=puntos;
            malla.RecalculateNormals();
            malla.RecalculateBounds();
        }
    }
    readonly Dedo[] dedos=new Dedo[5], dedosI=new Dedo[5];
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
                long origen=r.BaseStream.Position;
                dedosI[j]=new Dedo(r,manoI,tejido,nombres[j],j);
                recursos.Add(dedosI[j].malla);
                r.BaseStream.Position=origen;
                dedos[j]=new Dedo(r,mano,tejido,nombres[j],j);
                recursos.Add(dedos[j].malla);
            }
        }
    }
    float Articular()
    {
        // El índice guía la aproximación. Los otros dedos envuelven el tubo en cascada.
        // Corriendo, las manos libres van en un puño suelto.
        float puno=.7f*carrera*hombre.PesoMarcha;
        // Palma plana al apoyarse en el borde.
        float planoI=trepa!=null?Mathf.Max(suelo,trepa.peso*trepa.apoyoI):suelo;
        for(int j=0;j<5;j++)dedosI[j].Posar(4*puno,1-puno,planoI);
        for(int j=0;j<4;j++){
            float inicio=.045f+.009f*j;
            float cerrar=.195f+.010f*j;
            dedos[j].Posar(4*Mathf.Max(puno,Curva(cerrar,cerrar+.134f,tiempo)),Mathf.Min(1-puno,1-Curva(inicio,cerrar,tiempo)),suelo);
        }
        // El pulgar se separa del mango, toca el pulsador y lo hunde 4 mm.
        float distancia=Mathf.Abs(tiempo-Clic);
        float presion=1-Curva(.01f,.067f,distancia);
        float elevar=1-Curva(.114f,.199f,distancia);
        float tocar=1-Curva(.076f,.114f,distancia);
        dedos[4].Posar(Mathf.Max(puno*(1-tiempo),Curva(.213f,.366f,tiempo)+elevar+tocar+presion),Mathf.Min(1-puno*(1-tiempo),1-Curva(.055f,.213f,tiempo)),suelo);
        boton.localPosition=new Vector3(.00134f,-.00377f,0)*presion;
        return 1-Curva(.065f,.2f,distancia);
    }

    public void Preparar(Camera ojos,Light linterna)
    {
        vista=ojos.transform;
        pose=new MaterialPropertyBlock();
        var shader=Resources.Load<Shader>("EquipoLuz15");
        using(var r=new BinaryReader(new MemoryStream(Resources.Load<TextAsset>("EquipoAjustado").bytes))){
            izquierda=Pieza(r,"Bota izquierda",transform,shader);
            derecha=Pieza(r,"Bota derecha",transform,shader);
            cintura=Pieza(r,"Cinturón",transform,shader);
            tubo=Pieza(r,"Linterna de mano",transform,shader);
            long origen=r.BaseStream.Position;
            mano=Pieza(r,"Mano derecha",transform,shader);
            apoyoI=new GameObject("Apoyo izquierdo").transform;
            apoyoI.SetParent(transform,false);
            apoyoI.localScale=new Vector3(-1,1,1);
            apoyoD=new GameObject("Objetivo derecho").transform;
            apoyoD.SetParent(transform,false);
            r.BaseStream.Position=origen;
            manoI=Pieza(r,"Mano izquierda",apoyoI,shader);
            boton=Pieza(r,"Interruptor",tubo,shader);
        }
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
    float carrera,andando,giroCadera;
    public float Carrera=>carrera;
    public Escaleras escalera;             // la lleva el jugador
    const float CaderaMaxima=65; // lo más que giran las caderas al ir de lado (grados)
    MaterialPropertyBlock pose; // se crea en Preparar: el editor no admite crearlo en el campo
    Renderer[] botasI,botasD,cinturon;
    static readonly Vector3 funda=new Vector3(.046f,.012f,-.012f);
    static readonly int Pie=Shader.PropertyToID("_Pie");
    static readonly int Rodilla=Shader.PropertyToID("_Rodilla");

    Transform apoyoI,apoyoD,manoI;
    static readonly Vector3 PalmaLibre=new Vector3(.042f,-.004f,-.028f);
    static readonly Quaternion PalmaAbajo=Quaternion.Euler(0,0,90);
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
        // Sin apoyarse, el brazo cuelga: palma hacia el muslo y dedos hacia abajo.
        // El punto que se calcula es la muñeca; las manos quedan a los lados del cuerpo.
        float quieto=1-Mathf.Clamp01(paso*1.6f);
        // El brazo oscila y dobla más el codo al ir hacia delante.
        float delante=Mathf.Max(0,vaiven), detras=Mathf.Max(0,-vaiven);
        var muneca=new Vector3(lado*(lado<0?.285f:.305f)-lado*.03f*delante,
            (lado<0?.915f:.905f)+.07f*delante+.025f*detras,.035f+.15f*vaiven-hombre.Retro);
        var colgar=Quaternion.LookRotation(new Vector3(-lado*.05f,-1,.2f+.55f*vaiven),new Vector3(lado,0,.3f));
        var bajoMuneca=Vector3.Lerp(new Vector3(lado*.29f,.58f,-.09f+.12f*vaiven),new Vector3(lado*.31f,.50f,.02f),quieto);
        var bajoGiro=Quaternion.LookRotation(new Vector3(0,-1,.55f),new Vector3(lado,0,.2f));
        if(lado<0){
            // Quieto y agachado, el antebrazo izquierdo descansa sobre la rodilla.
            bajoMuneca=Vector3.Lerp(bajoMuneca,hombre.Punto(2)+new Vector3(-.035f,.095f,-.035f),quieto);
            bajoGiro=Quaternion.Slerp(bajoGiro,Quaternion.LookRotation(new Vector3(.35f,-.45f,.8f),new Vector3(-.2f,1,.4f)),quieto);
        }
        muneca=Vector3.Lerp(muneca,bajoMuneca,bajo);
        var reposo=Quaternion.Slerp(colgar,bajoGiro,bajo);
        // Andando o corriendo, el guante va donde la animación pone la mano.
        float marcha=hombre.PesoMarcha;
        if(marcha>0){
            hombre.ManoMarcha((int)lado,out var manoAccion,out var giroAccion);
            muneca=Vector3.Lerp(muneca,manoAccion,marcha);
            reposo=Quaternion.Slerp(reposo,giroAccion,marcha);
        }
        var libre=muneca-reposo*new Vector3(0,.028f,-.056f);
        brazo.localPosition=Vector3.Lerp(libre,apoyo,suelo)+Vector3.up*(hombre.Desfase*(1-suelo));
        var giro=Quaternion.FromToRotation(Vector3.up,normal)*Quaternion.Euler(-9*arco*intensidad,-lado*9,0);
        brazo.localRotation=Quaternion.Slerp(reposo,giro,suelo);
    }

    public void Reiniciar(){
        anclaI.fijo=anclaD.fijo=false;
        tiempo=paso=carrera=andando=giroCadera=0;escala=1;sacar=false;sonido.Stop();trepa=null;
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
        // Trepando la cámara sube y baja sin que eso signifique agacharse o tumbarse.
        if(trepa!=null){bajo=trepa.bajo;suelo=0;}
        float altura=Mathf.Lerp(1,.61f,bajo);
        float velocidad=movimiento.magnitude/Mathf.Max(dt,.0001f);
        if(velocidad>.05f)
            rumbo=Vector3.Lerp(rumbo,movimiento.normalized,1-Mathf.Exp(-16*dt));
        paso=Mathf.MoveTowards(paso,Mathf.Clamp01(velocidad/2.5f),dt*6);
        carrera=Mathf.MoveTowards(carrera,Curva(2.1f,4.3f,velocidad),dt*4);
        andando=Mathf.MoveTowards(andando,Mathf.Clamp01(velocidad/Mathf.Lerp(1.3f,.9f,bajo)),dt*5);
        // Hacia atrás la vuelta se recorre al revés: caderas y pies toman el rumbo opuesto.
        float angulo=Mathf.Atan2(rumbo.x,rumbo.z)*Mathf.Rad2Deg;
        if(rumbo.z<-.3f*rumbo.magnitude)angulo=Mathf.DeltaAngle(180,angulo);
        float giroPedido=Mathf.Clamp(angulo,-CaderaMaxima,CaderaMaxima);
        giroCadera=andando>0?Mathf.MoveTowards(giroCadera,giroPedido,360*dt):giroPedido;
        float a=ciclo*2*Mathf.PI;
        float fase=Mathf.Cos(a-.32f)*paso;
        float vertical=Mathf.Sin(2*a-.65f)*paso;
        Pierna(izquierda,botasI,ciclo,altura);
        Pierna(derecha,botasD,Mathf.Repeat(ciclo+.5f,1),altura);
        hombre.PosarCuerpo(bajo,suelo,ciclo,paso,carrera,avanceI,avanceD,
            Curva(0,1,andando)*(1-suelo),angulo,giroCadera);
        // La funda va cosida al muslo derecho en cualquier postura.
        hombre.Seguir(5,cintura,1);
        cintura.localScale=Vector3.one;
        pose.Clear();
        pose.SetVector("_Funda",new Vector4(funda.x,funda.y,funda.z,0));
        pose.SetFloat("_AjusteFunda",0);
        foreach(var pieza in cinturon)pieza.SetPropertyBlock(pose);
        float arrastre=Mathf.Clamp01(paso*3.85f);
        Shader.SetGlobalFloat("_FlexionBG",.375f*(1-suelo));
        Apoyar(apoyoI,anclaI,-1,ciclo*2,arrastre,-fase);
        Apoyar(apoyoD,anclaD,1,ciclo*2+.5f,arrastre,fase);
        if(trepa!=null){TreparMano(apoyoI,15,-1);TreparMano(apoyoD,23,1);}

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
        float t=Curva(.36f,.718f,tiempo);
        var origen=cintura.localPosition+cintura.localRotation*(new Vector3(.18f,.833f,.102f)+funda);
        var rot=cintura.localRotation*Quaternion.Euler(65,-5,0);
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
        var muneca=Quaternion.Euler(-1+9*gesto+amplitud*(1.15f*vertical-.64f*fase),
            -2.4f-18*gesto+amplitud*1.44f*balanceo,amplitud*(2.45f*fase+balanceo));
        var apuntar=Quaternion.Slerp(vista.localRotation,mirar,suelo);
        tubo.localRotation=Quaternion.Slerp(rot,apuntar*muneca,t);
        tubo.localScale=Vector3.one*Mathf.Lerp(1,escala,t);
        if(trepa!=null)TreparLinterna();

        // Una sola palma y cinco dedos por lado, también al invertir el gesto.
        float libre=1-agarre;
        float alturaPalma=Mathf.Lerp(.022f,.020f,suelo);
        manoI.localRotation=PalmaAbajo;
        manoI.localPosition=Vector3.up*alturaPalma-PalmaAbajo*PalmaLibre;
        var inicio=apoyoD.localPosition+apoyoD.localRotation*Vector3.up*alturaPalma;
        var giroInicial=apoyoD.localRotation*PalmaAbajo;
        var centro=Vector3.Lerp(inicio,tubo.localPosition+tubo.localRotation*PalmaLibre*tubo.localScale.x,agarre);
        centro+=new Vector3(.021f,.032f,.018f)*(4*agarre*libre);
        mano.localRotation=Quaternion.Slerp(giroInicial,tubo.localRotation,Curva(0,.224f,tiempo));
        mano.localPosition=centro-mano.localRotation*PalmaLibre*tubo.localScale.x;
        mano.localScale=tubo.localScale;
        // Con la mano colgando se ve el brazo articulado del cuerpo, no la manga recta del guante.
        foreach(var m in derechos){m.SetFloat("_Libre",libre);m.SetFloat("_SinManga",suelo<.5f&&libre>.5f?1:0);}
        foreach(var m in izquierdos){m.SetFloat("_Libre",1);m.SetFloat("_SinManga",suelo<.5f?1:0);}
        hombre.PosarBrazos(mano,apoyoI,libre,carrera);
        if(trepa!=null){
            // Se ve el brazo articulado del cuerpo, no la manga recta del guante.
            if(trepa.peso>.5f)foreach(var m in derechos)m.SetFloat("_SinManga",1);
            hombre.PosarClip(trepa,mano,agarre>.5f);
            hombre.Seguir(5,cintura,1);
            // La linterna enfundada va con la funda, que acaba de moverse con la cadera.
            if(t<1){
                var corregir=(cintura.localPosition+cintura.localRotation*(new Vector3(.18f,.833f,.102f)+funda)-origen)*(1-t);
                tubo.localPosition+=corregir;
                tubo.localRotation=Quaternion.Slerp(cintura.localRotation*Quaternion.Euler(65,-5,0),apuntar*muneca,t);
                mano.localPosition+=corregir*agarre;
            }
        }else hombre.PosarClip(null,null,false);
        SeguirLente();
        return activar!=luz;
    }
    void OnDestroy(){foreach(var r in recursos)Destroy(r);}
}

