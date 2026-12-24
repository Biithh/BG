using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;

public static class InfinitasMontaje
{
    const string DIR="Assets/Verticalidad/", Nivel="Escaleras infinitas";
    [Serializable] class Mat { public string nombre,textura; public float[] color; public float escala,emision; public int nv,ni; }
    [Serializable] class Datos { public Mat[] materiales; }

    static (Vector3,Vector3) Buscar(Transform mapa)
    {
        Physics.SyncTransforms();
        var inicio=Object.FindFirstObjectByType<Explorador15>().transform.position;
        var sala=mapa.GetComponent<Mapa22>().sala0;
        sala.Expand(3);
        foreach(var c in VerticalidadMontaje.Recorrer(inicio))
        {
            if(c.pasos<26 || Mathf.Abs(c.pie.y)>.15f || sala.Contains(new Vector3(c.pie.x,sala.center.y,c.pie.z)))continue;
            foreach(var d in new[]{Vector3.right,Vector3.left,Vector3.forward,Vector3.back})
            {
                if(!VerticalidadMontaje.Pared(c.pie,d,out float distancia))continue;
                var p=c.pie+d*distancia;
                if(Vector3.Distance(p,mapa.Find("Verticalidad/Vano").position)<5 || Vector3.Distance(p,mapa.Find("Tienda/Vano").position)<5)continue;
                var q=p-d*1.6f;
                if(Physics.CheckCapsule(q+Vector3.up*.55f,q+Vector3.up*1.6f,.46f,~0,QueryTriggerInteraction.Ignore))continue;
                if(!Physics.Raycast(q+Vector3.up*.5f,Vector3.down,.65f))continue;
                return (p,-d);
            }
        }
        throw new Exception("No se encontró una pared para la escalera");
    }

    [MenuItem("Cartografo/Mapa 22/Escaleras infinitas")]
    public static void Aplicar()
    {
        var escena=EditorSceneManager.OpenScene("Assets/Mapa/Mapa.unity");
        var mapa=GameObject.Find("Mapa22").transform;
        var anterior=mapa.Find(Nivel);
        // El mapa abierto ya tiene recortes de atlas y colisión compartidos.
        // No borrar esos activos cuando se vuelve a compilar una escena terminada.
        if(anterior && anterior.Find("Descansillo conectado")) return;
        if(anterior)Object.DestroyImmediate(anterior.gameObject);
        var (pie,normal)=Buscar(mapa);
        var raiz=new GameObject(Nivel).transform;
        raiz.SetParent(mapa,false);
        raiz.position=new Vector3(380,32,380);
        var bucle=raiz.gameObject.AddComponent<EscaleraInfinita>();
        var piezas=new GameObject("Tramo").transform;
        piezas.SetParent(raiz,false);
        bucle.tramo=piezas;
        Importar(piezas);
        void Caja(Vector3 centro, Vector3 tam)
        {
            var c=piezas.gameObject.AddComponent<BoxCollider>(); c.center=centro; c.size=tam;
        }
        Caja(new Vector3(0,3.2f,-3.44f),new Vector3(6.8f,6.4f,.08f));
        Caja(new Vector3(2.45f,1.475f,-2.45f),new Vector3(1.9f,.25f,1.9f));
        for(int i=0;i<10;i++)
        {
            float x=-1.35f+.3f*i,y=.16f*(i+1);
            Caja(new Vector3(x,y-.16f,-2.45f),new Vector3(.3f,.32f,1.9f));
            Caja(new Vector3(x,y+.76f,-1.59f),new Vector3(.31f,1.8f,.08f));
        }
        var original=mapa.Find("Verticalidad/Vano");
        var puerta=bucle.entrada=Object.Instantiate(original,raiz,false);
        puerta.name="Entrada";
        puerta.SetPositionAndRotation(pie,Quaternion.LookRotation(normal));
        var salida=bucle.salida=Object.Instantiate(original,raiz,false);
        salida.name="Regreso";
        salida.localPosition=new Vector3(-3.4f,0,-2.45f);
        salida.localRotation=Quaternion.Euler(0,90,0);
        var llegada=raiz.position+new Vector3(-2.45f,.05f,-2.45f);
        var vuelta=pie+normal*1.6f+Vector3.up*.05f;
        var salas=mapa.Find("Verticalidad").GetComponent<Verticalidad>();
        Verticalidad.Paso Paso(string nombre,Transform t,Vector3 destino,float rumbo)
        {
            var centro=t.position+t.forward*.24f+Vector3.up*1.1f;
            return new Verticalidad.Paso{nombre=nombre,caja=new Bounds(centro,Mathf.Abs(t.forward.x)>.5f?new Vector3(.48f,2.2f,1.16f):new Vector3(1.16f,2.2f,.48f)),destino=destino,rumbo=rumbo};
        }
        salas.pasos=salas.pasos.Where(p=>!p.nombre.StartsWith("infinita_")).Concat(new[]{
            Paso("infinita_entrada",puerta,llegada,90),Paso("infinita_salida",salida,vuelta,puerta.eulerAngles.y)
        }).ToArray();
        var panel=Object.FindFirstObjectByType<PanelTP>();
        panel.lugares=new[]{
            new PanelTP.Lugar{nivel=Nivel,grupo="Accesos",nombre="Primer descansillo",pie=llegada,rumbo=90,cabeceo=-8},
            new PanelTP.Lugar{nivel=Nivel,grupo="Accesos",nombre="Entrada en el Nivel 0",pie=vuelta,rumbo=puerta.eulerAngles.y+180}
        }.Concat(panel.lugares.Where(l=>l.nivel!=Nivel)).ToArray();
        PasosAbiertos.Conectar(mapa);
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(escena);
        if(!EditorSceneManager.SaveScene(escena))throw new Exception("Error guardando escalera");
        Debug.Log($"INFINITA vano {pie} normal {normal}");
    }
    public static void Compilar(){Aplicar();CompilarEquipo15.Ejecutar();}

    static void Importar(Transform piezas)
    {
        var datos=JsonUtility.FromJson<Datos>(File.ReadAllText(DIR+"infinitas.json"));
        var sala=Shader.Find("BG/Sala") ?? throw new Exception("Falta BG/Sala");
        const float Exposicion=1.15f;
        AssetDatabase.DeleteAsset(DIR+"Generado/infinitas.asset");
        var bytes = File.ReadAllBytes(DIR + "infinitas.bytes");
        int o = 0;
        Mesh primera = null;
        void Guardar(Object objeto)
        {
            if (!primera) { primera = (Mesh)objeto; AssetDatabase.CreateAsset(objeto, DIR + "Generado/infinitas.asset"); }
            else AssetDatabase.AddObjectToAsset(objeto, primera);
        }
        Vector3[] Leer3(int n)
        {
            var a = new float[n * 3];
            Buffer.BlockCopy(bytes, o, a, 0, a.Length * 4); o += a.Length * 4;
            var r = new Vector3[n];
            for (int k = 0; k < n; k++) r[k] = new Vector3(a[k * 3], a[k * 3 + 1], a[k * 3 + 2]);
            return r;
        }
        int[] Leer(int n) { var a = new int[n]; Buffer.BlockCopy(bytes, o, a, 0, n * 4); o += n * 4; return a; }
        
        for (int i = 0; i < datos.materiales.Length; i++)
        {
            var d = datos.materiales[i];
            var v = Leer3(d.nv); var n = Leer3(d.nv);
            var f = new float[d.nv * 2]; Buffer.BlockCopy(bytes, o, f, 0, f.Length * 4); o += f.Length * 4;
            var uv = new Vector2[d.nv];
            for (int k = 0; k < d.nv; k++) uv[k] = new Vector2(f[k * 2], f[k * 2 + 1]);
            var luz = Leer3(d.nv); var t = Leer(d.ni);
            var m = new Mesh { name = i + " " + d.nombre, indexFormat = IndexFormat.UInt32 };
            m.vertices = v; m.normals = n; m.uv = uv; m.SetUVs(1, luz); m.triangles = t;
            m.RecalculateBounds();
            Guardar(m);
            var mat = new Material(sala) { name = m.name };
            if (!string.IsNullOrEmpty(d.textura))
                mat.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(d.textura) ?? throw new Exception("Falta " + d.textura));
            mat.SetVector("_Tinte", new Vector4(d.color[0], d.color[1], d.color[2], 1));
            mat.SetFloat("_Escala", d.escala);
            mat.SetFloat("_Emision", d.emision);
            mat.SetFloat("_Exposicion", Exposicion);
            AssetDatabase.AddObjectToAsset(mat, primera);
            Pieza(m.name, piezas, m, mat);
        }
    }
    static void Pieza(string nombre, Transform padre, Mesh malla, Material mat)
    {
        var go = new GameObject(nombre);
        go.transform.SetParent(padre, false);
        go.AddComponent<MeshFilter>().sharedMesh = malla;
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = mat;
        r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
        r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
    }
}
