using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// Monta Las Fosas y El Atrio (Blender/Verticalidad) como piezas aparte del mapa, sin rehornearlo:
// mallas con su luz en los vértices, colisión, las puertas del juego, el vano de entrada en la zona
// amarilla y a dónde devuelve cada salida. Se puede repetir: sustituye lo que hubiera.
public static class VerticalidadMontaje
{
    const string DIR = "Assets/Verticalidad/", ESCENA = "Assets/Mapa/Mapa.unity";

    [Serializable] class Mat { public string nombre, textura; public float[] color; public float escala, emision; public int nv, ni; }
    [Serializable] class Puerta { public float x, y, z, fx, fz; public bool moho; }
    [Serializable] class Punto { public float x, y, z; }
    [Serializable] class Caja { public float x, y, z, w, h, d; }
    [Serializable] class Paso { public string nombre; public float x, y, z, w, h, d, tx, ty, tz, mira; public bool amarilla; }
    [Serializable] class Entrada { public float x, y, z, mira; }
    [Serializable] class Fosas { public float x0, z0, x1, z1, x, z; }
    [Serializable] class Datos
    {
        public Mat[] materiales; public Puerta[] puertas; public Punto[] lamparas; public Caja[] cajas; public Paso[] pasos;
        public Entrada entrada; public Fosas fosas;
    }
    struct Muestra { public Vector3 p, n, luz; }

    // Cuánto se aclara la luz de Blender para que, pasada por el color del mapa, se parezca a sus renders.
    const float Exposicion = 1.25f;

    [MenuItem("Cartografo/Mapa 22/Verticalidad")]
    public static void Aplicar()
    {
        AssetDatabase.Refresh();
        var escena = EditorSceneManager.OpenScene(ESCENA);
        Poner(GameObject.Find("Mapa22").transform);
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(escena);
        if (!EditorSceneManager.SaveScene(escena)) throw new Exception("No se pudo guardar el mapa");
        Debug.Log("VERTICALIDAD guardada");
    }

    // Monta, recorre las salas con un cuerpo de prueba y fotografía las vistas aprobadas.
    public static void Revisar()
    {
        Aplicar();
        Andar();
        Capturar();
    }

    static void Andar()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var piezas = GameObject.Find("Mapa22/Verticalidad/Salas").transform;
        foreach (var p in Object.FindObjectsByType<Puerta15>(FindObjectsSortMode.None))       // como si estuvieran abiertas
            if (p.name.StartsWith("Puerta v")) p.GetComponent<BoxCollider>().enabled = false;
        Physics.SyncTransforms();
        var o = piezas.position;
        var cuerpo = new GameObject("Prueba").AddComponent<CharacterController>();
        cuerpo.radius = .29f; cuerpo.height = 1.8f; cuerpo.center = new Vector3(0, .9f, 0); cuerpo.stepOffset = .32f; cuerpo.skinWidth = .03f;
        int fallos = 0;
        // Puntos en la pieza: x, y de la planta de Blender, y la altura a la que se debe llegar.
        void Ruta(string nombre, float ax, params float[] q)
        {
            cuerpo.enabled = false; cuerpo.transform.position = o + new Vector3(q[0] + ax, q[2] + .05f, q[1]); cuerpo.enabled = true;
            Physics.SyncTransforms();
            for (int k = 3; k < q.Length; k += 3)
            {
                var meta = o + new Vector3(q[k] + ax, q[k + 2], q[k + 1]);
                Vector3 d = Vector3.zero;
                for (int i = 0; i < 900; i++)
                {
                    d = meta - cuerpo.transform.position; d.y = 0;
                    if (d.magnitude < .12f) break;
                    cuerpo.Move(Vector3.ClampMagnitude(d, .06f) + Vector3.down * .12f);
                }
                for (int i = 0; i < 6; i++) cuerpo.Move(Vector3.down * .12f);
                var f = cuerpo.transform.position - meta;
                if (new Vector2(f.x, f.z).magnitude > .3f || Mathf.Abs(f.y) > .3f)
                {
                    fallos++;
                    Debug.Log($"VERRUTA {nombre} punto {k / 3}: se queda en {(cuerpo.transform.position - o - Vector3.right * ax):F2}");
                    return;
                }
            }
            Debug.Log($"VERRUTA {nombre} bien");
        }
        const float A = 110, P = 3.4f;
        Ruta("salir", A, 7, -4.6f, 0, 7, -6.7f, 0);
        Ruta("escalera y salón", A, 7, -4.6f, 0, 7, 1, 0, 2.8f, 1.2f, 0, 2.8f, 9.3f, P, 1, 9.3f, P, 1, 3.6f, P, -2.5f, 3.6f, P);
        Ruta("trastero", A, 2.8f, 9.3f, P, 1, 9.3f, P, 1, 12.2f, P, -2.5f, 12.2f, P);
        Ruta("dormitorio", A, 2.8f, 9.3f, P, 13, 9.3f, P, 13, 6, P, 16, 6, P);
        Ruta("oficina", A, 2.8f, 9.3f, P, 1, 9.3f, P, 1, 13, P, 3, 13, P, 3, 15.6f, P);
        Ruta("espera", A, 2.8f, 9.3f, P, 1, 9.3f, P, 1, 13, P, 7.2f, 13, P, 7.2f, 15.6f, P);
        Ruta("enfermería", A, 2.8f, 9.3f, P, 1, 9.3f, P, 1, 13, P, 11.4f, 13, P, 11.4f, 15.6f, P);
        Ruta("pasillo oeste", A, 7, 1, 0, 1, 1, 0, 1, 5, 0, -6, 5, 0, -6, 12, 0, -12.1f, 12.1f, 0);
        Ruta("pasillo este", A, 7, 1, 0, 12, 8.9f, 0, 22.6f, 8.9f, 0, 22.6f, 15.6f, 0);
        Ruta("pasillo este sur", A, 7, 1, 0, 12, 8.9f, 0, 22.6f, 8.9f, 0, 22.6f, 2.4f, 0);
        Ruta("pasillo norte", A, 7, 1, 0, 4.9f, 7, 0, 4.9f, 28.4f, 0);
        Ruta("zigzag", A, 7, 1, 0, 8, 7, 0, 10.1f, 12, 0, 10.1f, 18.6f, 0, 16.6f, 18.6f, 0, 16.6f, 25.6f, 0);
        Ruta("fosas de punta a punta", 0, 15.15f, 1.3f, 0, 15.15f, 36.6f, 0);
        Ruta("fosas volver", 0, 15.15f, 1.3f, 0, 15.15f, -.5f, 0);
        cuerpo.enabled = false; cuerpo.transform.position = o + new Vector3(15.15f, .05f, 5.45f); cuerpo.enabled = true;
        Physics.SyncTransforms();
        for (int i = 0; i < 60; i++) cuerpo.Move(new Vector3(.06f, -.12f, 0));
        Debug.Log($"VERRUTA caída al pozo: altura {cuerpo.transform.position.y:F1}");
        Debug.Log($"VERRUTA fallos {fallos}");
        Object.DestroyImmediate(cuerpo.gameObject);
    }

    static void Capturar()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var mapa = Object.FindFirstObjectByType<Mapa22>();
        var logica = GameObject.Find("Mapa22/Verticalidad").GetComponent<Verticalidad>();
        var carpeta = Environment.GetEnvironmentVariable("VER_CAPTURAS") ?? "Capturas";
        Directory.CreateDirectory(carpeta);
        typeof(Mapa22).GetMethod("Awake", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(mapa, null);
        var cam = Object.FindFirstObjectByType<Explorador15>().GetComponentInChildren<Camera>();
        cam.useOcclusionCulling = false;
        var o = GameObject.Find("Mapa22/Verticalidad/Salas").transform.position;
        var vano = GameObject.Find("Mapa22/Verticalidad/Vano").transform;
        void Foto(string nombre, Vector3 ojo, Vector3 mira, float fov)
        {
            cam.transform.position = ojo; cam.transform.rotation = Quaternion.LookRotation(mira - ojo); cam.fieldOfView = fov;
            mapa.Globales(null);
            var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            cam.targetTexture = rt; cam.Render(); cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); tex.Apply();
            File.WriteAllBytes($"{carpeta}/{nombre}.png", tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null;
            Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
        }
        Vector3 F(float x, float y, float z) => o + new Vector3(x, z, y);
        Vector3 At(float x, float y, float z) => F(x + 110, y, z);
        Foto("vano", vano.position + vano.forward * 3.6f + Vector3.up * 1.61f, vano.position + Vector3.up * 1.2f, 69);
        for (int k = 0; k < logica.pasos.Length; k++)
        {
            var p = logica.pasos[k];
            if (p.destino.x > o.x + 140 || p.nombre == "salir")
                Foto("llegada_" + p.nombre, p.destino + Vector3.up * 1.61f, p.destino + Vector3.up * 1.5f + Quaternion.Euler(0, p.rumbo, 0) * Vector3.forward * 4, 69);
        }
        Foto("fosas_entrada", F(15.15f, .5f, 1.61f), F(15.15f, 18, -1), 69);
        Foto("fosas_puente", F(15.15f, 13, 1.61f), F(19.15f, 19, -2.6f), 69);
        Foto("cayendo", F(17.55f, 5.45f, -10), F(18.3f, 6.2f, -16), 69);
        Foto("atrio_entrada", At(7.2f, .7f, 1.61f), At(6.6f, 10, 4.6f), 75);
        Foto("atrio_escalera", At(2.8f, .35f, 1.61f), At(3.6f, 8.6f, 3), 69);
        Foto("atrio_puente", At(4.6f, 9.3f, 5.01f), At(10.5f, 13.5f, 3.9f), 80);
        Foto("atrio_galeria", At(.7f, 9.6f, 5.01f), At(7, 14.2f, 4.4f), 75);
        Foto("pasillo_norte", At(4.9f, 12.8f, 1.61f), At(4.9f, 24, 1.4f), 69);
        Foto("hab_salon", At(-.8f, 3, 5.01f), At(-4.6f, 4, 4), 80);
        Foto("hab_trastero", At(-.8f, 11.8f, 5.01f), At(-4.6f, 10.3f, 4), 80);
        Foto("hab_dormitorio", At(14.85f, 6.45f, 5.01f), At(18.7f, 4.6f, 3.9f), 80);
        Foto("hab_espera", At(6.8f, 14.85f, 5.01f), At(7.3f, 18.8f, 3.9f), 80);
    }

    public static void Poner(Transform mapa)
    {
        var antes = mapa.Find("Verticalidad");
        if (antes) Object.DestroyImmediate(antes.gameObject);
        var datos = JsonUtility.FromJson<Datos>(File.ReadAllText(DIR + "salas.json"));
        var mapa22 = mapa.GetComponent<Mapa22>();
        var jugador = Object.FindFirstObjectByType<Explorador15>();
        Physics.SyncTransforms();
        // El sitio del mapa se busca antes de añadir nada.
        var alcanzables = Recorrer(jugador.transform.position);
        var vano = BuscarPared(alcanzables, mapa22);
        var destinos = Repartir(alcanzables, vano.pie, datos.pasos.Count(p => p.amarilla && p.nombre != "salir"));

        var raiz = new GameObject("Verticalidad").transform; raiz.SetParent(mapa, false);
        var piezas = new GameObject("Salas").transform; piezas.SetParent(raiz, false);
        // Fuera del rectángulo del mapa: allí su luz ambiental no se aplica.
        piezas.position = new Vector3(mapa22.origen.x - 180, 0, mapa22.origen.y - 80);

        Directory.CreateDirectory(DIR + "Generado");
        AssetDatabase.DeleteAsset(DIR + "Generado/salas.asset");
        var contenedor = ScriptableObject.CreateInstance<ScriptableObject>();
        var sala = Shader.Find("BG/Sala") ?? throw new Exception("Falta BG/Sala");
        var muestras = new List<Muestra>();
        var bytes = File.ReadAllBytes(DIR + "salas.bytes");
        int o = 0;
        Mesh primera = null;
        void Guardar(Object objeto)
        {
            if (!primera) { primera = (Mesh)objeto; AssetDatabase.CreateAsset(objeto, DIR + "Generado/salas.asset"); }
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
        int triangulos = 0;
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
            triangulos += d.ni / 3;
            for (int k = 0; k < d.nv; k++) muestras.Add(new Muestra { p = v[k], n = n[k], luz = luz[k] });
        }

        // Colisión: a dos caras, para que no importe hacia dónde mire cada plano.
        int nvc = BitConverter.ToInt32(bytes, o), nic = BitConverter.ToInt32(bytes, o + 4); o += 8;
        var cv = Leer3(nvc); var ct = Leer(nic);
        var doble = new int[nic * 2];
        for (int k = 0; k < nic; k += 3)
        {
            doble[k] = ct[k]; doble[k + 1] = ct[k + 1]; doble[k + 2] = ct[k + 2];
            doble[nic + k] = ct[k]; doble[nic + k + 1] = ct[k + 2]; doble[nic + k + 2] = ct[k + 1];
        }
        var choque = new Mesh { name = "Colision", indexFormat = IndexFormat.UInt32 };
        choque.vertices = cv; choque.triangles = doble; choque.RecalculateBounds();
        Guardar(choque);
        var muro = new GameObject("Colision").AddComponent<MeshCollider>();
        muro.transform.SetParent(piezas, false); muro.sharedMesh = choque;
        foreach (var c in datos.cajas)
        {
            var caja = new GameObject("Mueble").AddComponent<BoxCollider>();
            caja.transform.SetParent(piezas, false);
            caja.transform.localPosition = new Vector3(c.x, c.y, c.z); caja.size = new Vector3(c.w, c.h, c.d);
        }

        Puertas(datos, piezas, muestras, primera);

        // El vano de la zona amarilla: hueco negro con su marco, pegado a una pared.
        var giro = Quaternion.LookRotation(vano.normal);
        var portal = new GameObject("Vano").transform; portal.SetParent(raiz, false);
        portal.SetPositionAndRotation(vano.pie, giro);
        var negro = new Material(sala) { name = "Vano negro" };
        negro.SetVector("_Tinte", Vector4.zero);
        var marco = new Material(sala) { name = "Vano marco" };
        marco.SetVector("_Tinte", new Vector4(.16f, .12f, .05f, 1));
        AssetDatabase.AddObjectToAsset(negro, primera); AssetDatabase.AddObjectToAsset(marco, primera);
        float ambiente = .55f;
        Mesh Plano(string nombre, float x0, float y0, float x1, float y1, float z)
        {
            var m = new Mesh { name = nombre };
            m.vertices = new[] { new Vector3(x0, y0, z), new Vector3(x1, y0, z), new Vector3(x1, y1, z), new Vector3(x0, y1, z) };
            m.normals = Enumerable.Repeat(Vector3.forward, 4).ToArray();
            m.uv = new Vector2[4]; m.SetUVs(1, Enumerable.Repeat(Vector3.one * ambiente, 4).ToList());
            m.triangles = new[] { 0, 1, 2, 0, 2, 3 }; m.RecalculateBounds();
            AssetDatabase.AddObjectToAsset(m, primera);
            return m;
        }
        Pieza("Hueco", portal, Plano("Hueco", -.8f, 0, .8f, 2.4f, .022f), negro);
        Pieza("Jamba", portal, Plano("JambaI", -.88f, 0, -.8f, 2.48f, .03f), marco);
        Pieza("Jamba", portal, Plano("JambaD", .8f, 0, .88f, 2.48f, .03f), marco);
        Pieza("Dintel", portal, Plano("Dintel", -.8f, 2.4f, .8f, 2.48f, .03f), marco);

        // Los pasos.
        Vector3 origen = piezas.position;
        float Rumbo(Vector3 d) => Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
        var delante = vano.pie + vano.normal * 1.5f + Vector3.up * .05f;
        var pasos = new List<Verticalidad.Paso>
        {
            new Verticalidad.Paso
            {
                nombre = "entrar",
                caja = new Bounds(vano.pie + vano.normal * .24f + Vector3.up * 1.1f,
                    Mathf.Abs(vano.normal.x) > .5f ? new Vector3(.48f, 2.2f, 1.2f) : new Vector3(1.2f, 2.2f, .48f)),
                destino = origen + new Vector3(datos.entrada.x, datos.entrada.y, datos.entrada.z), rumbo = datos.entrada.mira
            }
        };
        int siguiente = 0;
        foreach (var p in datos.pasos)
        {
            var paso = new Verticalidad.Paso { nombre = p.nombre, caja = new Bounds(origen + new Vector3(p.x, p.y, p.z), new Vector3(p.w, p.h, p.d)) };
            if (!p.amarilla) { paso.destino = origen + new Vector3(p.tx, p.ty, p.tz); paso.rumbo = p.mira; }
            else if (p.nombre == "salir") { paso.destino = delante; paso.rumbo = Rumbo(vano.normal); }
            else
            {
                var q = destinos[siguiente++ % destinos.Count];
                paso.destino = q.pie + Vector3.up * .05f; paso.rumbo = Rumbo(q.normal);
            }
            pasos.Add(paso);
        }

        var logica = raiz.gameObject.AddComponent<Verticalidad>();
        logica.pasos = pasos.ToArray();
        logica.zona = new Bounds(origen + new Vector3(67, -30, 15), new Vector3(150, 100, 60));     // las dos piezas, con sus pozos
        var fs = datos.fosas;
        logica.pozos = new Bounds(origen + new Vector3((fs.x0 + fs.x1) / 2, -6, (fs.z0 + fs.z1) / 2), new Vector3(fs.x1 - fs.x0, 12, fs.z1 - fs.z0));
        logica.reinicioPozos = origen + new Vector3(fs.x, .05f, fs.z);
        logica.lamparas = datos.lamparas.Select(l => origen + new Vector3(l.x, l.y, l.z)).ToArray();
        // ventanales y cosas atravesadas: por el Nivel 0 y, en El Atrio, un ventanal y la puerta de lamas
        RarosMontaje.Poner(mapa, piezas, muestras.Select(q => (q.p, q.n, q.luz)).ToList(), logica);
        logica.dibujo = piezas.GetComponentsInChildren<Renderer>();
        EditorUtility.SetDirty(logica);
        Object.DestroyImmediate(contenedor);
        TiendaMontaje.Poner(mapa);      // Almacenes Lucero, buscando pared sin pisar lo de aquí
        PanelMontaje.Poner(mapa);       // el panel F9, con los lugares nuevos ya puestos
        Debug.Log($"VERTICALIDAD triángulos {triangulos}, puertas {datos.puertas.Length}, vano en {vano.pie} mirando {vano.normal}, " +
            $"a {vano.pasos * Paso_:F0} m andando; salidas en {string.Join(" ", destinos.Select(q => q.pie.ToString("F1")))}");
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

    // ---------------------------------------------------------------- puertas

    static void Puertas(Datos datos, Transform piezas, List<Muestra> muestras, Mesh contenedor)
    {
        PuertasUltraMontaje.Preparar();
        GameObject Prefab(string n) => AssetDatabase.LoadAssetAtPath<GameObject>("Assets/PuertasNivel0/Ultra/" + n + ".prefab")
            ?? throw new Exception("Falta el prefab " + n);
        var nogal = Prefab("Puerta_Nogal"); var moho = Prefab("Puerta_Moho");
        for (int k = 0; k < datos.puertas.Length; k++)
        {
            var h = datos.puertas[k];
            var puerta = Object.Instantiate(h.moho ? moho : nogal);
            var pie = piezas.TransformPoint(new Vector3(h.x, h.y, h.z));
            puerta.transform.SetPositionAndRotation(pie, Quaternion.LookRotation(new Vector3(h.fx, 0, h.fz)));
            var hoja = puerta.transform.Find("Hoja"); var marco = puerta.transform.Find("Marco");
            hoja.name = "Puerta v" + k + (h.moho ? " moho" : " nogal"); marco.name = hoja.name + " cerco";
            hoja.SetParent(piezas, true); marco.SetParent(piezas, true);
            Object.DestroyImmediate(puerta);
            var local = new Vector3(h.x, h.y + 1.1f, h.z);
            var cerca = muestras.Where(q => Mathf.Abs(q.p.x - local.x) < 1.3f && Mathf.Abs(q.p.z - local.z) < 1.3f && Mathf.Abs(q.p.y - local.y) < 1.6f)
                .Select(q => new Muestra { p = piezas.TransformPoint(q.p), n = q.n, luz = q.luz }).ToList();
            if (cerca.Count == 0) throw new Exception("Puerta sin luz " + k);
            foreach (var pieza in new[] { hoja, marco })
            {
                foreach (var r in pieza.GetComponentsInChildren<MeshRenderer>())
                {
                    r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                    r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
                }
                Iluminar(pieza, cerca, contenedor);
            }
        }
    }

    // La luz de cada vértice de la puerta es la media de la que hay en lo que la rodea y mira igual.
    static void Iluminar(Transform pieza, List<Muestra> muestras, Mesh contenedor)
    {
        foreach (var filtro in pieza.GetComponentsInChildren<MeshFilter>())
        {
            var malla = Object.Instantiate(filtro.sharedMesh); malla.name = pieza.name + " " + filtro.name;
            var v = malla.vertices; var n = malla.normals;
            var color = new Vector3[v.Length];
            var hechas = new Dictionary<(Vector3Int, Vector3Int), Vector3>();
            for (int i = 0; i < v.Length; i++)
            {
                var p = filtro.transform.TransformPoint(v[i]);
                var d = filtro.transform.TransformDirection(n[i]).normalized;
                var c = (Vector3Int.RoundToInt(p * 10), Vector3Int.RoundToInt(d * 2));
                if (!hechas.TryGetValue(c, out color[i]))
                {
                    Vector3 suma = Vector3.zero; float total = 0;
                    for (int pasada = 0; pasada < 2 && total <= 0; pasada++)
                        foreach (var q in muestras)
                        {
                            float cara = pasada == 0 ? Vector3.Dot(q.n, d) : 1;
                            if (cara < .5f) continue;
                            float lejos = (q.p - p).sqrMagnitude + .02f, peso = cara / (lejos * lejos);
                            suma += q.luz * peso; total += peso;
                        }
                    hechas[c] = color[i] = total > 0 ? suma / total * Exposicion : Vector3.zero;
                }
            }
            malla.SetUVs(1, new Vector3[v.Length]); malla.SetUVs(2, color);
            AssetDatabase.AddObjectToAsset(malla, contenedor);
            filtro.sharedMesh = malla;
        }
    }

    // ---------------------------------------------------------------- dónde poner los vanos

    const float Paso_ = .5f;
    internal struct Celda { public Vector3 pie; public int pasos; }
    struct Sitio { public Vector3 pie, normal; public int pasos; }
    static readonly Collider[] tocados = new Collider[16];

    static bool Fijo(Collider c) => !(c is CharacterController) && !c.GetComponentInParent<Explorador15>()
        && !c.GetComponentInParent<Puerta15>() && !c.name.StartsWith("Puerta");

    static bool Libre(Vector3 pie, float radio)
    {
        int n = Physics.OverlapCapsuleNonAlloc(pie + Vector3.up * (radio + .2f), pie + Vector3.up * 1.5f, radio, tocados, ~0, QueryTriggerInteraction.Ignore);
        for (int i = 0; i < n; i++) if (Fijo(tocados[i])) return false;
        return true;
    }

    // Todo lo que se puede andar desde la salida del jugador.
    internal static List<Celda> Recorrer(Vector3 inicio, int maximo=60000, int radio=240)
    {
        var vistas = new HashSet<Vector2Int> { Vector2Int.zero };
        var cola = new Queue<(Vector2Int c, float y, int pasos)>();
        cola.Enqueue((Vector2Int.zero, inicio.y, 0));
        var todas = new List<Celda>();
        while (cola.Count > 0 && todas.Count < maximo)
        {
            var (c, y, pasos) = cola.Dequeue();
            todas.Add(new Celda { pie = new Vector3(inicio.x + c.x * Paso_, y, inicio.z + c.y * Paso_), pasos = pasos });
            foreach (var d in new[] { Vector2Int.right, Vector2Int.left, Vector2Int.up, Vector2Int.down })
            {
                var s = c + d;
                if (Mathf.Abs(s.x) > radio || Mathf.Abs(s.y) > radio || vistas.Contains(s)) continue;
                var p = new Vector3(inicio.x + s.x * Paso_, y, inicio.z + s.y * Paso_);
                if (!Physics.Raycast(p + Vector3.up * .9f, Vector3.down, out var suelo, 1.4f, ~0, QueryTriggerInteraction.Ignore)) continue;
                if (Mathf.Abs(suelo.point.y - y) > .32f) continue;
                p.y = suelo.point.y;
                if (!Libre(p, .29f)) continue;
                vistas.Add(s);
                cola.Enqueue((s, p.y, pasos + 1));
            }
        }
        return todas;
    }

    internal static bool Pared(Vector3 p, Vector3 hacia, out float distancia)
    {
        distancia = 0;
        var lado = Vector3.Cross(Vector3.up, hacia);
        bool primera = true;
        foreach (var s in new[] { -1.05f, -.6f, 0, .6f, 1.05f })
            foreach (var h in new[] { .25f, 1.3f, 2.45f })
            {
                if (!Physics.Raycast(p + lado * s + Vector3.up * h, hacia, out var hit, 1.2f, ~0, QueryTriggerInteraction.Ignore)) return false;
                if (!Fijo(hit.collider) || Vector3.Dot(hit.normal, -hacia) < .99f) return false;
                if (primera) { distancia = hit.distance; primera = false; }
                else if (Mathf.Abs(hit.distance - distancia) > .012f) return false;
            }
        return true;
    }

    // La pared lisa más cercana a la salida, ya en la zona amarilla y con sitio delante.
    static Sitio BuscarPared(List<Celda> celdas, Mapa22 mapa)
    {
        var sala0 = mapa.sala0; sala0.Expand(3);
        foreach (var c in celdas.Where(c => c.pasos * Paso_ >= 9 && Mathf.Abs(c.pie.y) < .2f).OrderBy(c => c.pasos))
        {
            if (sala0.Contains(new Vector3(c.pie.x, sala0.center.y, c.pie.z))) continue;
            foreach (var hacia in new[] { Vector3.forward, Vector3.back, Vector3.right, Vector3.left })
            {
                if (!Pared(c.pie, hacia, out var d)) continue;
                var pie = c.pie + hacia * d;
                var lado = Vector3.Cross(Vector3.up, hacia);
                if (!new[] { -.7f, 0, .7f }.All(s => Libre(pie - hacia * 1.5f + lado * s, .35f))) continue;
                return new Sitio { pie = pie, normal = -hacia, pasos = c.pasos };
            }
        }
        throw new Exception("No hay pared para el vano (celdas " + celdas.Count + ")");
    }

    // Sitios despejados y alejados entre sí a los que devuelven los pasillos; se sale mirando a lo más largo.
    static List<Sitio> Repartir(List<Celda> celdas, Vector3 vano, int cuantos)
    {
        var sitios = celdas.Where(c => c.pasos * Paso_ >= 18 && c.pasos * Paso_ <= 110 && Mathf.Abs(c.pie.y) < .2f && c.pie.x % 1 != 0.123f)
            .Where(c => Libre(c.pie, .9f)).ToList();
        var puestos = new List<Sitio>();
        var usados = new List<Vector3> { vano };
        while (puestos.Count < cuantos && sitios.Count > 0)
        {
            var mejor = sitios.OrderByDescending(c => usados.Min(u => (u - c.pie).sqrMagnitude)).First();
            sitios.Remove(mejor);
            var mira = new[] { Vector3.forward, Vector3.back, Vector3.right, Vector3.left }.OrderByDescending(d =>
                Physics.Raycast(mejor.pie + Vector3.up * 1.5f, d, out var h, 40, ~0, QueryTriggerInteraction.Ignore) ? h.distance : 40).First();
            usados.Add(mejor.pie);
            puestos.Add(new Sitio { pie = mejor.pie, normal = mira, pasos = mejor.pasos });
        }
        if (puestos.Count == 0) throw new Exception("No hay sitios de salida");
        return puestos;
    }
}
