using UnityEngine;
using System.IO;
using System.Collections.Generic;

// Huesos del personaje en el espacio local del controlador. Los puntos de contacto
// de la animación existente mandan sobre las muñecas y los tobillos.
[DefaultExecutionOrder(300)]
public sealed partial class HombreBG : MonoBehaviour
{
    readonly Transform[] hueso=new Transform[24];
    readonly Vector3[] basePos=new Vector3[24];
    readonly Vector3[] pos=new Vector3[24];
    Material material;
    Mesh malla;
    Camera tercera,ojos;
    Equipo15 equipo;
    public bool Completo {get; private set;}
    static Vector3 Leer(BinaryReader r)=>new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());

    // Andar y correr son las acciones walk y run del modelo; el andar agachado se construye a partir
    // de walk en Blender/marchas.py. Las tres llegan por Blender/exportar_marcha.py.
    const float CuelloZ=-.04f;      // donde queda el cuello del cuerpo parado, respecto al jugador
    const float CuelloBajoZ=-.225f; // lo mismo, agachado
    const float ZancadaAndando=1.65f; // metros por vuelta al andar en el juego
    public const float ZancadaAgachado=1.16f;
    static readonly int[] Padre={-1,0,1,2,3,0,5,6,7,0,9,10,11,12,13,14,11,16,17,17,11,20,21,22};
    // Cuánto de lo que giran las caderas sigue cada hueso: la cabeza se queda mirando al frente.
    static readonly float[] Reparto={1,1,1,1,1,1,1,1,1,.75f,.5f,.28f,.28f,.28f,.28f,.28f,.12f,0,0,0,.28f,.28f,.28f,.28f};
    sealed class Clip{
        public readonly float metros;public readonly int n;
        public readonly Vector3[] p;public readonly Quaternion[] q;
        public Clip(BinaryReader r,float cuelloZ){
            r.ReadSingle();metros=r.ReadSingle();n=r.ReadInt32();
            p=new Vector3[n*24];q=new Quaternion[n*24];
            for(int i=0;i<p.Length;i++){p[i]=Leer(r);q[i]=new Quaternion(r.ReadSingle(),r.ReadSingle(),r.ReadSingle(),r.ReadSingle());}
            // Cadera sin desvío lateral y cuello sobre el del cuerpo parado.
            float x=0,z=0;
            for(int k=0;k<n;k++){x+=p[k*24].x;z+=p[k*24+16].z;}
            var desvio=new Vector3(x/n,0,z/n-cuelloZ);
            for(int i=0;i<p.Length;i++)p[i]-=desvio;
        }
    }
    Clip andar,correr,agachado;
    readonly Vector3[] mPos=new Vector3[24],antes=new Vector3[24];
    readonly Quaternion[] mGiro=new Quaternion[24];
    // Cuánto manda la animación sobre la pose quieta (0 parado o tumbado).
    public float PesoMarcha {get; private set;}
    public float MetrosPorVuelta(float carrera)=>Mathf.Lerp(ZancadaAndando,correr.metros,carrera);

    void Tomar(Clip c,float fase,float peso){
        float f=Mathf.Repeat(fase,1)*c.n;
        int k=(int)f%c.n,s=(k+1)%c.n;float t=f-(int)f;
        for(int i=0;i<24;i++){
            var p=Vector3.Lerp(c.p[k*24+i],c.p[s*24+i],t);
            var q=Quaternion.Slerp(c.q[k*24+i],c.q[s*24+i],t);
            if(peso>=1){mPos[i]=p;mGiro[i]=q;continue;}
            mPos[i]=Vector3.Lerp(mPos[i],p,peso);
            mGiro[i]=Quaternion.Slerp(mGiro[i],q,peso);
        }
    }

    // Pose de la acción en esta fase, con la zancada del juego. De lado o en diagonal las caderas
    // giran hacia donde se va (grados, positivo a la derecha) y el pecho y la cabeza miran al frente.
    // Andando hacia atrás la vuelta se recorre al revés y el rumbo que llega es el opuesto.
    void PrepararMarcha(float fase,float carrera,float bajo,float rumbo,float giroCadera){
        Tomar(andar,fase,1);
        if(carrera>0)Tomar(correr,fase,carrera);
        if(bajo>0)Tomar(agachado,fase,bajo);
        float escala=Mathf.Lerp(MetrosPorVuelta(carrera)/Mathf.Lerp(andar.metros,correr.metros,carrera),
            ZancadaAgachado/agachado.metros,bajo);
        System.Array.Copy(mPos,antes,24);
        for(int i=0;i<24;i++){
            int j=Padre[i];
            if(j>=0)mPos[i]=mPos[j]+Quaternion.Euler(0,giroCadera*Reparto[j],0)*(antes[i]-antes[j]);
            mGiro[i]=Quaternion.Euler(0,giroCadera*Reparto[i],0)*mGiro[i];
        }
        // Los pies avanzan hacia el rumbo aunque las caderas no lleguen a girar del todo.
        var frenteCadera=Quaternion.Euler(0,giroCadera,0)*Vector3.forward;
        var frente=Quaternion.Euler(0,rumbo,0)*Vector3.forward;
        Vector3 tobilloI=default,tobilloD=default;
        float bajar=0;
        for(int lado=0;lado<2;lado++){
            int k=lado==0?1:5;
            var d=mPos[k+2]-mPos[0];d.y=0;
            float aLoLargo=Vector3.Dot(d,frenteCadera);
            var a=mPos[0]+(d-frenteCadera*aLoLargo)+frente*(aLoLargo*escala);
            a.y=mPos[k+2].y;
            if(lado==0)tobilloI=a;else tobilloD=a;
            // Con la zancada más larga la cadera baja lo justo para que la pierna llegue.
            float largo=((basePos[k+1]-basePos[k]).magnitude+(basePos[k+2]-basePos[k+1]).magnitude)*.99f;
            var cadera=mPos[k];
            float h=new Vector2(a.x-cadera.x,a.z-cadera.z).magnitude,alto=cadera.y-a.y;
            if(h*h+alto*alto>largo*largo)bajar=Mathf.Max(bajar,alto-Mathf.Sqrt(Mathf.Max(0,largo*largo-h*h)));
        }
        for(int i=0;i<24;i++)mPos[i].y-=bajar;
        for(int lado=0;lado<2;lado++){
            int k=lado==0?1:5;
            var cadera=mPos[k];var fin=lado==0?tobilloI:tobilloD;
            var eje=fin-cadera;float largo=Mathf.Max(.001f,eje.magnitude);
            float a=(basePos[k+1]-basePos[k]).magnitude,b=(basePos[k+2]-basePos[k+1]).magnitude;
            pedidoMarcha[k]=largo/(a+b);
            float tope=(a+b)*.995f;
            if(largo>tope){eje*=tope/largo;largo=tope;fin=cadera+eje;}
            float x=(a*a-b*b+largo*largo)/(2*largo),y=Mathf.Sqrt(Mathf.Max(0,a*a-x*x));
            // La rodilla apunta hacia donde apuntaba en la animación, ya girada con la cadera.
            var polo=mPos[k+1]-cadera+frenteCadera*.02f;
            var rodilla=cadera+eje.normalized*x+Vector3.ProjectOnPlane(polo,eje).normalized*y;
            mGiro[k]=Quaternion.FromToRotation(mGiro[k]*(basePos[k+1]-basePos[k]),rodilla-cadera)*mGiro[k];
            mGiro[k+1]=Quaternion.FromToRotation(mGiro[k+1]*(basePos[k+2]-basePos[k+1]),fin-rodilla)*mGiro[k+1];
            mPos[k+1]=rodilla;mPos[k+2]=fin;
            mPos[k+3]=fin+mGiro[k+2]*(basePos[k+3]-basePos[k+2]);
        }
    }

    // Muñeca y orientación de la mano en la animación, para colocar el guante.
    public void ManoMarcha(int lado,out Vector3 muneca,out Quaternion giro){
        int i=lado<0?15:23;
        muneca=mPos[i]+modelo.localPosition;
        var dedos=(basePos[i]-basePos[i-1]).normalized;
        var dorso=Vector3.ProjectOnPlane(new Vector3(lado,0,0),dedos).normalized;
        giro=Quaternion.LookRotation(mGiro[i]*dedos,mGiro[i]*dorso);
    }

    public void Crear(Equipo15 controlador,Camera cam)
    {
        equipo=controlador;ojos=cam;
        modelo=new GameObject("Explorador | BG").transform;
        modelo.SetParent(transform,false);
        var skin=modelo.gameObject.AddComponent<SkinnedMeshRenderer>();
        var datos=Resources.Load<TextAsset>("Explorador/Hombre");
        using(var r=new BinaryReader(new MemoryStream(datos.bytes))){
            var bind=new Matrix4x4[24];
            string[] nombres={"Pelvis","Muslo I","Rodilla I","Tobillo I","Punta I","Muslo D","Rodilla D","Tobillo D","Punta D","Lumbar","Dorsal","Pecho","Clavícula I","Hombro I","Codo I","Muñeca I","Cuello","Cabeza","Coronilla","Frente","Clavícula D","Hombro D","Codo D","Muñeca D"};
            for(int i=0;i<24;i++){
                var t=hueso[i]=new GameObject(nombres[i]).transform;
                t.SetParent(modelo,false);
                t.localPosition=basePos[i]=Leer(r);
                bind[i]=Matrix4x4.Translate(-basePos[i]);
            }
            int n=r.ReadInt32(),ntri=r.ReadInt32();
            var v=new Vector3[n];var norm=new Vector3[n];var uv=new Vector2[n];
            var pesos=new BoneWeight[n];var original=new List<Vector4>(n);
            for(int i=0;i<n;i++){
                v[i]=Leer(r);norm[i]=Leer(r);uv[i]=new Vector2(r.ReadSingle(),r.ReadSingle());
                var p=new BoneWeight{boneIndex0=r.ReadByte(),boneIndex1=r.ReadByte(),boneIndex2=r.ReadByte(),boneIndex3=r.ReadByte(),
                    weight0=r.ReadSingle(),weight1=r.ReadSingle(),weight2=r.ReadSingle(),weight3=r.ReadSingle()};
                pesos[i]=p;
                var j=p.boneIndex0;
                original.Add(new Vector4(v[i].x,v[i].y,v[i].z,(j>=13&&j<=15)||j>=21?1:0));
            }
            var tri=new int[ntri];for(int i=0;i<ntri;i++)tri[i]=r.ReadInt32();
            malla=new Mesh{name="Explorador 4K",indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};
            malla.vertices=v;malla.normals=norm;malla.uv=uv;malla.SetUVs(1,original);
            malla.triangles=tri;malla.bindposes=bind;malla.boneWeights=pesos;malla.RecalculateTangents();
        }
        using(var r=new BinaryReader(new MemoryStream(Resources.Load<TextAsset>("Explorador/Marcha").bytes))){
            andar=new Clip(r,CuelloZ);correr=new Clip(r,CuelloZ);agachado=new Clip(r,CuelloBajoZ);
        }
        for(int i=0;i<24;i++)mGiro[i]=Quaternion.identity;
        material=new Material(Resources.Load<Shader>("Explorador/Piel"));
        foreach(var n in new[]{"Color","Relieve","Superficie"})
            material.SetTexture(n=="Color"?"_BaseMap":"_"+n,Resources.Load<Texture2D>("Explorador/"+n));
        skin.sharedMesh=malla;skin.sharedMaterial=material;skin.bones=hueso;
        skin.rootBone=modelo;skin.localBounds=new Bounds(Vector3.up*.92f,new Vector3(3,2.7f,3.8f));
        skin.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        tercera=new GameObject("Vista del explorador").AddComponent<Camera>();
        tercera.CopyFrom(ojos);tercera.enabled=false;tercera.fieldOfView=47;
        tercera.transform.SetParent(transform,false);
    }

    void Articular(int i,int siguiente,Quaternion giro){
        var v=basePos[siguiente]-basePos[i];
        var objetivo=pos[siguiente]-pos[i];
        hueso[i].localRotation=Quaternion.FromToRotation(giro*v,objetivo)*giro;
    }
    // Cinemática inversa de dos huesos. Con animacion>0 conserva la torsión de la acción.
    void Doblar(int i,Vector3 fin,Vector3 polo,float animacion=0){
        var eje=fin-pos[i];float largo=Mathf.Max(.001f,eje.magnitude);
        var a=(basePos[i+1]-basePos[i]).magnitude;
        var b=(basePos[i+2]-basePos[i+1]).magnitude;
        pedido[i]=largo/(a+b);
        // Nunca estirar la malla: si el objetivo no se alcanza, la extremidad se queda corta.
        float tope=(a+b)*.995f;
        if(largo>tope){eje*=tope/largo;largo=tope;fin=pos[i]+eje;}
        var x=(a*a-b*b+largo*largo)/(2*largo);
        var y=Mathf.Sqrt(Mathf.Max(0,a*a-x*x));
        pos[i+1]=pos[i]+eje.normalized*x+Vector3.ProjectOnPlane(polo,eje).normalized*y;
        pos[i+2]=fin;
        Articular(i,i+1,Quaternion.Slerp(Quaternion.identity,mGiro[i],animacion));
        Articular(i+1,i+2,Quaternion.Slerp(Quaternion.identity,mGiro[i+1],animacion));
        hueso[i+2].localRotation=Quaternion.Slerp(hueso[i+1].localRotation,mGiro[i+2],animacion);
    }

    float atras, sueloActual, bajoActual;
    Transform modelo;
    readonly float[] pedido=new float[24],pedidoMarcha=new float[24];
    // Cuánto se retira el cuerpo entero de los ojos en primera persona (de pie).
    public float Retro {get; private set;}
    public Vector3 Punto(int i)=>pos[i]+modelo.localPosition;
    // Distancia pedida cadera-tobillo u hombro-muñeca respecto a la longitud real: 1 es bloqueado.
    public float Extension(int i)=>(i==1||i==5)?Mathf.Lerp(pedido[i],pedidoMarcha[i],PesoMarcha):pedido[i];
    // Mueve una pieza rígida (la funda) cosida entre la pelvis y el muslo.
    public void Seguir(int i,Transform t,float peso){
        var giro=Quaternion.Slerp(hueso[0].localRotation,hueso[i].localRotation,peso);
        t.localRotation=giro;
        t.localPosition=pos[i]-giro*basePos[i]+modelo.localPosition;
    }
    static float Suave(float a,float b,float t)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(a,b,t));

    // Paso de talón a puntera. Devuelve cuánto se desplaza el tobillo y la inclinación del pie
    // (positiva: puntera abajo), y si el pie está apoyado.
    Vector3 Rodar(int k,float u,float apoyo,float bajo,out float inclina,out bool apoyado){
        float punta=Mathf.Lerp(34,46,bajo), talon=Mathf.Lerp(-18,-8,bajo);
        var dedos=basePos[k+3]-basePos[k+2];
        var tacon=new Vector3(0,dedos.y,-.055f);
        apoyado=u<apoyo;
        if(apoyado){
            float q=u/apoyo;
            inclina=talon*(1-Suave(0,.22f,q))+punta*Suave(.55f,1,q);
            var eje=inclina>0?dedos:tacon;
            return eje-Quaternion.Euler(inclina,0,0)*eje;
        }
        float t=Suave(0,.9f,(u-apoyo)/(1-apoyo));
        inclina=Mathf.Lerp(punta,talon,t);
        return Vector3.Lerp(dedos-Quaternion.Euler(punta,0,0)*dedos,tacon-Quaternion.Euler(talon,0,0)*tacon,t);
    }

    // Tronco, cabeza y piernas. Los brazos van aparte porque dependen de las manos.
    public void PosarCuerpo(float bajo,float suelo,float fase,float paso,float carrera,Vector3 pieI,Vector3 pieD,
        float marcha,float rumbo,float giroCadera)
    {
        PesoMarcha=marcha;
        float a=fase*2*Mathf.PI;
        float giro=Mathf.Cos(a)*paso;
        float quieto=1-Mathf.Clamp01(paso*1.6f);
        float enPie=(1-bajo)*(1-suelo);
        float anda=paso*(1-suelo);
        sueloActual=suelo;bajoActual=bajo;
        // De pie se retira el cuerpo entero, así brazos y piernas conservan su longitud.
        // Agachado solo se retira el tronco.
        Retro=Completo?0:.26f*enPie;
        atras=Completo?0:.15f*bajo*(1-suelo);
        modelo.localPosition=Vector3.back*Retro;

        float respira=Mathf.Sin(Time.time*1.5f)*(1-paso)*enPie;
        float altoAgachado=Mathf.Lerp(.57f,.50f,quieto);
        var centro=new Vector3(
            -.022f*Mathf.Sin(a)*anda*(1+bajo)+.022f*quieto*enPie,
            Mathf.Lerp(.962f,altoAgachado,bajo)-.024f*paso*(1-bajo)-.017f*paso*Mathf.Cos(2*a)*(1+.7f*bajo),
            -.043f-.15f*bajo);
        centro=Vector3.Lerp(centro,new Vector3(.021f*giro,.19f,-.45f),suelo)-Vector3.forward*atras;

        // La cadera avanza con la pierna de delante y el pecho gira al revés.
        float inclina=Mathf.Lerp(Mathf.Lerp(2,17,bajo),73,suelo);
        float vaivenCadera=-3.5f*Mathf.Sin(a)*anda+2.8f*quieto*enPie;
        float adelante=(3*paso+4*carrera)*(1-suelo);
        var cadera=Quaternion.Euler(inclina+adelante*.3f,Mathf.Lerp(6*giro,7*giro,suelo),vaivenCadera);
        var pecho=Quaternion.Euler(inclina+adelante+.9f*respira,Mathf.Lerp(-7*giro,7*giro,suelo),
            2*Mathf.Sin(a)*anda-2.2f*quieto*enPie);
        pos[0]=centro;hueso[0].localRotation=cadera;
        for(int i=1;i<9;i++){pos[i]=centro+cadera*(basePos[i]-basePos[0]);hueso[i].localRotation=cadera;}
        int anterior=0;var previo=cadera;
        for(int i=9;i<12;i++){
            pos[i]=pos[anterior]+previo*(basePos[i]-basePos[anterior]);
            previo=Quaternion.Slerp(cadera,pecho,(i-8)/3f);
            hueso[i].localRotation=previo;anterior=i;
        }
        for(int i=12;i<24;i++){
            pos[i]=pos[11]+pecho*(basePos[i]-basePos[11])+Vector3.up*(.004f*respira);
            hueso[i].localRotation=pecho;
        }
        float tilt=Mathf.Clamp(Mathf.DeltaAngle(0,ojos.transform.localEulerAngles.x),-38,42);
        var cabeza=Quaternion.Euler(tilt*.52f+suelo*13,0,0);
        for(int i=16;i<20;i++){
            pos[i]=pos[16]+cabeza*(basePos[i]-basePos[16]);
            hueso[i].localRotation=cabeza;
        }

        float apoyo=.5f-.105f*carrera;
        for(int lado=0;lado<2;lado++){
            float signo=lado==0?-1:1;
            int k=lado==0?1:5;
            Vector3 offset=lado==0?pieI:pieD;
            // Zancada algo más corta de pie para que la rodilla nunca quede bloqueada.
            offset.z*=Mathf.Lerp(.84f,1,bajo);
            offset.y*=1+.8f*bajo;
            float impulso=(.5f+.5f*signo*giro)*suelo;
            var tobillo=basePos[k+2]+offset+new Vector3(-signo*.028f,0,-.076f-signo*.028f*quieto);
            // De pie y quieto el peso va en la derecha y la izquierda descansa, algo flexionada.
            if(lado==0)tobillo+=new Vector3(-.018f,0,.045f)*(quieto*enPie);
            var rueda=Rodar(k,Mathf.Repeat(fase+.5f*lado,1),apoyo,bajo,out float punta,out bool apoyado);
            punta*=anda;
            tobillo+=rueda*anda;
            // Agachado y quieto: pie izquierdo plantado delante, rodilla derecha abajo.
            var rodillaAbajo=lado==1?bajo*quieto*(1-suelo):0;
            var plantado=lado==0?new Vector3(-.19f,.151f,.07f):new Vector3(.17f,.205f,-.50f);
            tobillo=Vector3.Lerp(tobillo,plantado,bajo*quieto);
            var tumbado=new Vector3(signo*(.19f+.15f*impulso),.13f,-1.29f+.24f*impulso);
            float abre=Mathf.Lerp(.12f,Mathf.Lerp(.42f,.6f,paso),bajo);
            var polo=Vector3.Lerp(new Vector3(signo*abre,0,1),new Vector3(signo*.12f,-.75f,1),rodillaAbajo);
            Doblar(k,Vector3.Lerp(tobillo,tumbado,suelo),Vector3.Lerp(polo,new Vector3(signo,-.24f,0),suelo));
            var pie=Quaternion.Euler(Mathf.Lerp(55*rodillaAbajo+punta,44,suelo),signo*Mathf.Lerp(8+6*bajo,38,suelo),0);
            hueso[k+2].localRotation=pie;
            // Al despegar el talón los dedos se doblan y siguen en el suelo.
            var dedos=apoyado&&punta>0?pie*Quaternion.Euler(-punta,0,0):pie;
            hueso[k+3].localRotation=dedos;
            pos[k+3]=pos[k+2]+pie*(basePos[k+3]-basePos[k+2]);
        }
        // Agachado, los hombros quedan fuera del encuadre al mirar abajo.
        var mas=Completo?Vector3.zero:new Vector3(0,-.03f,-.065f)*(bajo*(1-suelo));
        for(int lado=0;lado<2;lado++){pos[lado==0?12:20]+=mas*.5f;pos[lado==0?13:21]+=mas;}
        if(marcha>0){
            PrepararMarcha(fase,carrera,bajo,rumbo,giroCadera);
            // En la acción se desplaza el brazo entero, para que la mano siga al alcance del hombro.
            for(int h=12;h<24;h+=8){mPos[h]+=mas*.5f;for(int i=h+1;i<h+4;i++)mPos[i]+=mas;}
            var cuelloAntes=pos[16];
            for(int i=0;i<24;i++){
                if(i>=16&&i<20)continue;  // cabeza y cuello siguen a la cámara
                pos[i]=Vector3.Lerp(pos[i],mPos[i],marcha);
                hueso[i].localRotation=Quaternion.Slerp(hueso[i].localRotation,mGiro[i],marcha);
            }
            var avanceCuello=Vector3.Lerp(cuelloAntes,mPos[16],marcha)-cuelloAntes;
            for(int i=16;i<20;i++)pos[i]+=avanceCuello;
        }
        Escalonar(equipo.escalera,carrera);
        for(int i=0;i<24;i++)hueso[i].localPosition=pos[i];
        material.SetFloat("_Suelo",suelo);
        cuello=pos[16]+modelo.localPosition;
        // Al mirar atrás tumbado se ve la mochila: se conserva entera.
        material.SetFloat("_Gira",Mathf.Abs(Mathf.DeltaAngle(0,ojos.transform.localEulerAngles.y))>60?1:0);
    }

    public void PosarBrazos(Transform manoD,Transform apoyoI,float libre,float carrera)
    {
        // El brazo que sujeta la linterna adelanta el hombro para no quedar estirado.
        float hundido=Completo?0:bajoActual*(1-sueloActual);
        // Corriendo se adelanta menos: el torso gira y el hombro entraba en el encuadre.
        var avance=(Vector3.forward*(Retro*(1-.4f*PesoMarcha*carrera)+atras+.065f*hundido)+Vector3.up*(.03f*hundido))*(1-libre);
        pos[21]+=avance;
        for(int lado=0;lado<2;lado++){
            float signo=lado==0?-1:1;
            int brazo=lado==0?13:21;
            var munecaD=Vector3.Lerp(new Vector3(.045f,-.024f,-.064f),new Vector3(.042f,-.004f,-.084f),libre);
            var fin=transform.InverseTransformPoint(lado==0?apoyoI.TransformPoint(new Vector3(0,.028f,-.056f)):manoD.TransformPoint(munecaD))-modelo.localPosition;
            var sujetando=new Vector3(signo*.55f,-1,-.92f);
            var relajado=Vector3.Lerp(new Vector3(signo*.45f,0,-1),new Vector3(signo*.75f,-1.4f,-.1f),sueloActual);
            var polo=lado==0?relajado:Vector3.Lerp(sujetando,relajado,libre);
            // El brazo libre lleva el codo de la animación; la muñeca la marca el guante.
            float animacion=PesoMarcha*(lado==0?1:libre);
            if(animacion>0)polo=Vector3.Slerp(polo.normalized,(mPos[brazo+1]-mPos[brazo]).normalized,animacion);
            Doblar(brazo,fin,polo,animacion);
        }
        for(int i=13;i<16;i++)hueso[i].localPosition=pos[i];
        for(int i=20;i<24;i++)hueso[i].localPosition=pos[i];
        material.SetFloat("_Agarre",libre<.5f?1:0);
    }

    public Camera Vista(bool ver,float altura,bool detalle=false){
        Completo=ver;Shader.SetGlobalFloat("_VistaBG",ver?1:0);
        material.SetFloat("_Completo",ver?1:0);
        ojos.enabled=!ver;tercera.enabled=ver;
        if(!ver)return ojos;
        var centro=transform.TransformPoint(detalle?pos[17]+Vector3.up*.047f:new Vector3(0,altura*.55f,altura<.66f?-.38f:0));
        if(!detalle)centro.y+=Alisado;   // la vista no da el tirón de cada peldaño
        var v=transform.TransformDirection(detalle?new Vector3(.27f,.045f,.8f):new Vector3(.64f,.25f,2.48f));
        if(equipo.Obstaculo(centro,.11f,v.normalized,out var h,v.magnitude))v=v.normalized*Mathf.Max(.23f,h.distance-.07f);
        tercera.transform.SetPositionAndRotation(centro+v,Quaternion.LookRotation(-v));
        return tercera;
    }
    // El sombreador cierra el cuello en un punto del mundo: se fija al final del fotograma para que
    // siga al jugador aunque se le recoloque (el laberinto lo salta 150 m al cruzar el borde).
    Vector3 cuello;
    void LateUpdate(){if(material)material.SetVector("_Cuello",transform.TransformPoint(cuello));}
    void OnDestroy(){if(material)Destroy(material);if(malla)Destroy(malla);}
}