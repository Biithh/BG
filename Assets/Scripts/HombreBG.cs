using UnityEngine;
using System.IO;
using System.Collections.Generic;

// Huesos del personaje en el espacio local del controlador. Los puntos de contacto
// de la animación existente mandan sobre las muñecas y los tobillos.
public sealed class HombreBG : MonoBehaviour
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

    public void Crear(Equipo15 controlador,Camera cam)
    {
        equipo=controlador;ojos=cam;
        var modelo=new GameObject("Explorador | BG").transform;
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
    void Doblar(int i,Vector3 fin,Vector3 polo){
        var eje=fin-pos[i];float largo=Mathf.Max(.001f,eje.magnitude);
        var a=(basePos[i+1]-basePos[i]).magnitude;
        var b=(basePos[i+2]-basePos[i+1]).magnitude;
        var x=(a*a-b*b+largo*largo)/(2*largo);
        var y=Mathf.Sqrt(Mathf.Max(0,a*a-x*x));
        pos[i+1]=pos[i]+eje.normalized*x+Vector3.ProjectOnPlane(polo,eje).normalized*y;
        pos[i+2]=fin;
        Articular(i,i+1,Quaternion.identity);
        Articular(i+1,i+2,Quaternion.identity);
        hueso[i+2].localRotation=hueso[i+1].localRotation;
    }

    public void Posar(float bajo,float suelo,float fase,float paso,Vector3 pieI,Vector3 pieD,
        Transform manoD,Transform apoyoI,Transform apoyoD,bool linterna)
    {
        float a=fase*2*Mathf.PI;
        float giro=Mathf.Cos(a)*paso;
        var centro=Vector3.Lerp(new Vector3(.012f*Mathf.Sin(a)*paso,.972f-.385f*bajo+.01f*paso*Mathf.Sin(2*a),-.043f-.119f*bajo),
            new Vector3(.021f*giro,.18f,-.45f),suelo);
        var torso=Quaternion.Euler(Mathf.Lerp(13*bajo,79,suelo),4*giro,0);
        for(int i=0;i<24;i++){
            pos[i]=centro+torso*(basePos[i]-basePos[0]);
            hueso[i].localRotation=torso;
        }
        float tilt=Mathf.Clamp(Mathf.DeltaAngle(0,ojos.transform.localEulerAngles.x),-38,42);
        var cabeza=Quaternion.Euler(tilt*.52f+suelo*13,0,0);
        for(int i=16;i<20;i++){
            pos[i]=pos[16]+cabeza*(basePos[i]-basePos[16]);
            hueso[i].localRotation=cabeza;
        }
        for(int lado=0;lado<2;lado++){
            float signo=lado==0?-1:1;
            int k=lado==0?1:5;
            Vector3 offset=lado==0?pieI:pieD;
            float impulso=(.5f+.5f*signo*giro)*suelo;
            var tobillo=basePos[k+2]+offset+new Vector3(-signo*.036f,0,-.076f);
            var atras=new Vector3(signo*(.16f+.15f*impulso),.15f,-1.31f+.22f*impulso);
            Doblar(k,Vector3.Lerp(tobillo,atras,suelo),Vector3.Lerp(new Vector3(signo*.24f,0,1),new Vector3(signo,-.24f,0),suelo));
            var pie=Quaternion.Euler(44*suelo,signo*suelo*28,0);
            hueso[k+2].localRotation=hueso[k+3].localRotation=pie;
            pos[k+3]=pos[k+2]+pie*(basePos[k+3]-basePos[k+2]);
            int brazo=lado==0?13:21;
            var palma=lado==0?apoyoI:apoyoD.gameObject.activeSelf?apoyoD:manoD;
            bool libre=lado==0?!apoyoI.gameObject.activeSelf:!linterna&&!apoyoD.gameObject.activeSelf;
            var fin=libre?new Vector3(signo*.299f,.93f,.08f+signo*.16f*giro):
                transform.InverseTransformPoint(palma.TransformPoint(palma==manoD?new Vector3(.045f,-.024f,-.064f):new Vector3(0,.028f,-.05f)));
            Doblar(brazo,fin,new Vector3(signo*.55f,-1,-.92f));
        }
        for(int i=0;i<24;i++)hueso[i].localPosition=pos[i];
        material.SetFloat("_Suelo",suelo);
        material.SetVector("_Retroceso",transform.forward*((.34f+.15f*bajo)*(1-suelo)));
        material.SetFloat("_Agarre",linterna||apoyoD.gameObject.activeSelf?1:0);
        material.SetFloat("_Apoyo",apoyoI.gameObject.activeSelf?1:0);
    }

    public Camera Vista(bool ver,float altura,bool detalle=false){
        Completo=ver;equipo.AjustarVista(ver);Shader.SetGlobalFloat("_VistaBG",ver?1:0);
        material.SetFloat("_Completo",ver?1:0);
        ojos.enabled=!ver;tercera.enabled=ver;
        if(!ver)return ojos;
        var centro=transform.TransformPoint(detalle?pos[17]+Vector3.up*.047f:new Vector3(0,altura*.55f,altura<.66f?-.38f:0));
        var v=transform.TransformDirection(detalle?new Vector3(.27f,.045f,.8f):new Vector3(.64f,.25f,2.48f));
        if(equipo.Obstaculo(centro,.11f,v.normalized,out var h,v.magnitude))v=v.normalized*Mathf.Max(.23f,h.distance-.07f);
        tercera.transform.SetPositionAndRotation(centro+v,Quaternion.LookRotation(-v));
        return tercera;
    }
    void OnDestroy(){if(material)Destroy(material);if(malla)Destroy(malla);}
}