using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;

public static class PasosAbiertos
{
    const string Carpeta="Assets/Verticalidad/Generado/";
    static Mesh archivo;
    static void Guardar(Mesh m)
    {
        if(!archivo){archivo=m;AssetDatabase.CreateAsset(m,Carpeta+"PasosAbiertos.asset");}
        else AssetDatabase.AddObjectToAsset(m,archivo);
    }

    // Recortar los triángulos del marco interpolando también la luz horneada y las UV de atlas.
    struct V
    {
        public Vector3 p,n,a,b,c;
        public static V Mezcla(V u,V v,float t)=>new V{p=Vector3.Lerp(u.p,v.p,t),n=Vector3.Lerp(u.n,v.n,t),
            a=Vector3.Lerp(u.a,v.a,t),b=Vector3.Lerp(u.b,v.b,t),c=Vector3.Lerp(u.c,v.c,t)};
    }
    static Mesh Cortar(Mesh m,Func<Vector3,bool> plano,int eje,float centro,float baseY,float ancho,float alto,bool fino=false)
    {
        var p=m.vertices;var n=m.normals;var t=m.triangles;
        var a=new List<Vector3>();var b=new List<Vector3>();var c=new List<Vector3>();
        m.GetUVs(0,a);m.GetUVs(1,b);m.GetUVs(2,c);
        var vs=new List<V>();var ts=new List<int>();int cortados=0;
        for(int i=0;i<p.Length;i++)vs.Add(new V{p=p[i],n=n.Length>i?n[i]:Vector3.up,a=a.Count>i?a[i]:default,b=b.Count>i?b[i]:default,c=c.Count>i?c[i]:default});
        void Emitir(List<int> f){for(int j=2;j<f.Count;j++){ts.Add(f[0]);ts.Add(f[j-1]);ts.Add(f[j]);}}
        for(int i=0;i<t.Length;i+=3)
        {
            int u=t[i],v=t[i+1],w=t[i+2];
            if(!(plano(p[u])&&plano(p[v])&&plano(p[w]))){ts.Add(u);ts.Add(v);ts.Add(w);continue;}
            var pol=new List<int>{u,v,w};
            void Partir(int dim,float corte,int signo)
            {
                if(pol.Count<3)return;
                var fuera=new List<int>();var dentro=new List<int>();
                int prev=pol[pol.Count-1];
                foreach(int actual in pol)
                {
                    float d0=(vs[prev].p[dim]-corte)*signo,d1=(vs[actual].p[dim]-corte)*signo;
                    if(d0*d1<0){int q=vs.Count;vs.Add(V.Mezcla(vs[prev],vs[actual],d0/(d0-d1)));fuera.Add(q);dentro.Add(q);}
                    if(d1<=0)fuera.Add(actual);
                    if(d1>=0)dentro.Add(actual);
                    prev=actual;
                }
                Emitir(fuera);pol=dentro;
            }
            Partir(eje,centro-ancho/2,1);Partir(eje,centro+ancho/2,-1);
            Partir(1,baseY,1);Partir(1,baseY+alto,-1);
            if(pol.Count>=3)cortados++;
        }
        if(cortados==0 && !fino)return m;
        var r=new Mesh{name=m.name+" abierto",indexFormat=IndexFormat.UInt32};
        r.vertices=vs.Select(q=>fino && q.p.z< -3.4f?new Vector3(q.p.x,q.p.y,-3.401f):q.p).ToArray();
        r.normals=vs.Select(q=>q.n).ToArray();
        if(a.Count>0)r.SetUVs(0,vs.Select(q=>q.a).ToList());
        if(b.Count>0)r.SetUVs(1,vs.Select(q=>q.b).ToList());
        if(c.Count>0)r.SetUVs(2,vs.Select(q=>q.c).ToList());
        r.triangles=ts.ToArray();r.RecalculateBounds();Guardar(r);
        Debug.Log($"PASO {m.name} recorte {cortados}");
        return r;
    }

    static Vector3 Buscar(List<VerticalidadMontaje.Celda> celdas, bool este)
    {
        var d=este?Vector3.right:Vector3.forward;
        float limite=este?161.5f:106.1f;
        var borde=Enumerable.Range(-100,300).Select(i=>new VerticalidadMontaje.Celda{
            pie=este?new Vector3(160.8f,0,i*.7f):new Vector3(i*.7f,0,105.4f)});
        foreach(var c in celdas.Where(c=>Mathf.Abs(c.pie.y)<.06f && Mathf.Abs(Vector3.Dot(c.pie,d)-limite)<1.17f)
           .OrderBy(c=>Mathf.Abs(este?c.pie.z-43:c.pie.x-12)).Concat(borde.OrderBy(c=>Mathf.Abs(este?c.pie.z-43:c.pie.x-12))))
        {
            if(!VerticalidadMontaje.Pared(c.pie,d,out float distancia))continue;
            var pie=c.pie+d*distancia;
            if(Mathf.Abs(Vector3.Dot(pie,d)-limite)>.01f)continue;
            if(Physics.CheckBox(pie-d*1.52f+Vector3.up*1.35f,este?new Vector3(1.38f,1.2f,.85f):new Vector3(.85f,1.2f,1.38f),Quaternion.identity,~0,QueryTriggerInteraction.Ignore))continue;
            pie.y=0;return pie;
        }
        throw new Exception("Sin acceso al perímetro "+d);
    }
    static void Abrir(Transform mapa,Vector3 pie,bool este)
    {
        int eje=este?2:0;
        foreach(var f in mapa.GetComponentsInChildren<MeshFilter>(true))
        {
            if(!f.transform.parent.name.StartsWith("Trozo_") || !f.sharedMesh)continue;
            var m=f.sharedMesh;
            if(!m.bounds.Intersects(new Bounds(pie+Vector3.up,Vector3.one*3)))continue;
            if(!f.name.StartsWith("Papel")&&!f.name.Contains("Rodapie")&&!f.name.Contains("Zocalo"))continue;
            var r=Cortar(m,q=>Mathf.Abs(q[2-eje]-pie[2-eje])<.075f,eje,pie[eje],-.01f,1.60f,2.71f);
            if(r==m)continue;
            f.sharedMesh=r;
            if(f.TryGetComponent<MeshCollider>(out var col))col.sharedMesh=r;
            GameObjectUtility.SetStaticEditorFlags(f.gameObject,0);
        }
    }

    public static void Conectar(Transform mapa)
    {
        var e=mapa.GetComponentInChildren<EscaleraInfinita>();
        if(e.transform.position.x<300)return;
        Physics.SyncTransforms();
        var celdas=VerticalidadMontaje.Recorrer(Object.FindFirstObjectByType<Explorador15>().transform.position,190000,460);
        Debug.Log($"PASO celdas {celdas.Count} X {celdas.Max(c=>c.pie.x)} Z {celdas.Max(c=>c.pie.z)}");
        var este=Buscar(celdas,true);var norte=Buscar(celdas,false);
        Debug.Log($"PASO este {este} norte {norte}");
        archivo=null;
        AssetDatabase.DeleteAsset(Carpeta+"PasosAbiertos.asset");
        Abrir(mapa,este,true);Abrir(mapa,norte,false);
        var v=mapa.Find("Verticalidad").GetComponent<Verticalidad>();
        var piezas=v.transform.Find("Salas");
        var delta=norte-new Vector3(117,0,-7)-piezas.position;
        var antes=v.zona;
        piezas.position+=delta;
        v.zona.center+=delta;v.pozos.center+=delta;v.reinicioPozos+=delta;
        for(int i=0;i<v.lamparas.Length;i++)v.lamparas[i]+=delta;
        v.pasos=v.pasos.Where(p=>p.nombre!="entrar" && p.nombre!="salir" && !p.nombre.StartsWith("infinita_")).ToArray();
        foreach(var paso in v.pasos){paso.caja.center+=delta;if(antes.Contains(paso.destino))paso.destino+=delta;}
        var vano=v.transform.Find("Vano");
        foreach(var t in vano.Cast<Transform>().ToArray())Object.DestroyImmediate(t.gameObject);
        vano.SetPositionAndRotation(norte,Quaternion.LookRotation(Vector3.back));
        bool Sur(Vector3 q)=>Mathf.Abs(q.z+7)<.03f;
        foreach(var f in piezas.GetComponentsInChildren<MeshFilter>(true))
        {
            if(!f.name.EndsWith(" Papel")&&!f.name.EndsWith(" Negro"))continue;
            f.sharedMesh=Cortar(f.sharedMesh,Sur,0,117,-.01f,1.62f,2.72f);
            if(f.name.EndsWith(" Negro"))
            {
                // Conservar la oscuridad del fondo de los pozos y dar papel a las bocas de los pasillos.
                var m=Object.Instantiate(f.sharedMesh);
                m.SetUVs(1,m.vertices.Select(p=>p.y<-.1f?Vector3.zero:new Vector3(.38f,.31f,.20f)).ToList());
                Guardar(m);f.sharedMesh=m;
                f.GetComponent<Renderer>().sharedMaterial=piezas.Find("34 Papel").GetComponent<Renderer>().sharedMaterial;
            }
        }
        var choque=piezas.Find("Colision").GetComponent<MeshCollider>();
        choque.sharedMesh=Cortar(choque.sharedMesh,Sur,0,117,-.01f,1.62f,2.72f);

        e.transform.position=este+new Vector3(3.406f,0,2.45f);
        foreach(var t in e.entrada.Cast<Transform>().ToArray())Object.DestroyImmediate(t.gameObject);
        e.entrada.SetPositionAndRotation(este,Quaternion.LookRotation(Vector3.left));
        Object.DestroyImmediate(e.salida.gameObject);
        var acceso=e.salida=Object.Instantiate(e.tramo,e.transform,false);
        acceso.name="Descansillo conectado";
        acceso.localPosition=Vector3.down*1.6f;
        acceso.localRotation=Quaternion.Euler(0,90,0);
        foreach(var f in acceso.GetComponentsInChildren<MeshFilter>())
        {
            if(f.name.EndsWith(" Papel")||f.name.EndsWith(" Zocalo"))
                f.sharedMesh=Cortar(f.sharedMesh,q=>q.z< -3.37f,0,2.45f,1.595f,1.60f,2.705f,true);
        }
        var muro=acceso.GetComponents<BoxCollider>().First(c=>c.size.y>6);
        Object.DestroyImmediate(muro);
        void Lateral(float a,float b,float y,float h)
        {
            var c=acceso.gameObject.AddComponent<BoxCollider>();c.center=new Vector3((a+b)/2,y+h/2,-3.44f);c.size=new Vector3(b-a,h,.08f);
        }
        Lateral(-3.4f,1.65f,0,6.4f);Lateral(3.25f,3.4f,0,6.4f);Lateral(1.65f,3.25f,0,1.6f);Lateral(1.65f,3.25f,4.3f,2.1f);
        var panel=mapa.GetComponentInChildren<PanelTP>();
        if(!panel)panel=Object.FindFirstObjectByType<PanelTP>();
        foreach(var l in panel.lugares)
        {
            if(l.nivel=="Escaleras infinitas")l.pie=este+Vector3.right*(l.nombre.StartsWith("Primer")?.956f:-2.2f);
            else if(l.nombre.Contains("vano negro")){l.nombre="Pasillo norte del Nivel 0";l.pie=norte-Vector3.forward*2;l.rumbo=0;}
            else if(antes.Contains(l.pie))l.pie+=delta;
        }
        Physics.SyncTransforms();
        foreach(var p in new[]{este,norte})
        {
            var d=p==este?Vector3.right:Vector3.forward;
            if(Physics.Raycast(p-d+Vector3.up*1.4f,d,out var h,1.7f))throw new Exception("Obstáculo "+h.collider.name+" en "+h.point);
        }
    }
    public static void Compilar()
    {
        var scene=EditorSceneManager.OpenScene("Assets/Mapa/Mapa.unity");
        Conectar(GameObject.Find("Mapa22").transform);
        AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);
        if(!EditorSceneManager.SaveScene(scene))throw new Exception("Error al guardar");
        CompilarEquipo15.Ejecutar();
    }
}
