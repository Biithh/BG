using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using Unity.Collections;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// Monta Almacenes Lucero (Blender/Bloques) como otra pieza aparte del mapa, igual que El Atrio: su portada en
// una pared amarilla cerca de la base, la tienda lejos del rectángulo del mapa y los dos pasos entre ambas.
// Se puede repetir: sustituye lo que hubiera. Lo llama VerticalidadMontaje, antes del panel F9.
public static class TiendaMontaje
{
    const string DIR = "Assets/Tienda/", ESCENA = "Assets/Mapa/Mapa.unity";
    // Cuánto se aclara la luz de Blender para que, pasada por el color del mapa, se parezca a sus renders.
    const float Exposicion = 1.25f;

    [Serializable] class Mat { public string nombre, textura, grupo; public float[] color; public float escala, emision; public int nv, ni; public bool vidrio; }
    [Serializable] class Caja { public float x, y, z, w, h, d; }
    [Serializable] class Punto { public float x, y, z; }
    [Serializable] class Datos { public Mat[] materiales; public Caja[] cajas; public Punto[] lamparas; public Punto entrada; public Caja centro; }

    [StructLayout(LayoutKind.Sequential)]
    struct Vertice { public Vector3 p; public uint n; public Vector2 uv; public ulong luz; }

    [MenuItem("Cartografo/Mapa 22/Tienda")]
    public static void Aplicar()
    {
        AssetDatabase.Refresh();
        var escena = EditorSceneManager.OpenScene(ESCENA);
        var mapa = GameObject.Find("Mapa22").transform;
        Poner(mapa);
        PanelMontaje.Poner(mapa);
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(escena);
        if (!EditorSceneManager.SaveScene(escena)) throw new Exception("No se pudo guardar el mapa");
        Debug.Log("TIENDA guardada");
    }

    // Monta, comprueba por dónde se puede andar y fotografía las vistas aprobadas.
    public static void Revisar()
    {
        Aplicar();
        Andar();
        Capturar();
    }

    public static void Poner(Transform mapa)
    {
        var antes = mapa.Find("Tienda");
        if (antes) Object.DestroyImmediate(antes.gameObject);
        var datos = JsonUtility.FromJson<Datos>(File.ReadAllText(DIR + "tienda.json"));
        var mapa22 = mapa.GetComponent<Mapa22>();
        var jugador = Object.FindFirstObjectByType<Explorador15>();
        Physics.SyncTransforms();
        var (pie, normal, pasos) = BuscarPared(mapa, mapa22, jugador.transform.position);

        var raiz = new GameObject("Tienda").transform; raiz.SetParent(mapa, false);
        var piezas = new GameObject("Salas").transform; piezas.SetParent(raiz, false);
        // Lejos del rectángulo del mapa y de las otras dos piezas.
        piezas.position = new Vector3(mapa22.origen.x - 180, 0, mapa22.origen.y + 100);
        var portada = new GameObject("Vano").transform; portada.SetParent(raiz, false);
        portada.SetPositionAndRotation(pie, Quaternion.LookRotation(normal));

        Directory.CreateDirectory(DIR + "Generado");
        AssetDatabase.DeleteAsset(DIR + "Generado/tienda.asset");
        var contenedor = ScriptableObject.CreateInstance<TiendaContenedor>();
        AssetDatabase.CreateAsset(contenedor, DIR + "Generado/tienda.asset");
        var sala = Shader.Find("BG/Sala") ?? throw new Exception("Falta BG/Sala");
        var vidrio = Shader.Find("BG/Vidrio") ?? throw new Exception("Falta BG/Vidrio");
        var bytes = File.ReadAllBytes(DIR + "tienda.bytes");
        int o = 0, triangulos = 0;
        float[] Flotantes(int n) { var a = new float[n]; Buffer.BlockCopy(bytes, o, a, 0, n * 4); o += n * 4; return a; }
        int[] Enteros(int n) { var a = new int[n]; Buffer.BlockCopy(bytes, o, a, 0, n * 4); o += n * 4; return a; }

        AssetDatabase.StartAssetEditing();
        try
        {
            for (int i = 0; i < datos.materiales.Length; i++)
            {
                var d = datos.materiales[i];
                var p = Flotantes(d.nv * 3); var n = Flotantes(d.nv * 3); var uv = Flotantes(d.nv * 2); var luz = Flotantes(d.nv * 3);
                var tri = Enteros(d.ni);
                var m = Malla(i + " " + d.nombre, d.nv, p, n, uv, luz, tri);
                var mat = new Material(d.vidrio ? vidrio : sala) { name = m.name };
                if (!d.vidrio)
                {
                    if (!string.IsNullOrEmpty(d.textura))
                        mat.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(d.textura) ?? throw new Exception("Falta " + d.textura));
                    mat.SetVector("_Tinte", new Vector4(d.color[0], d.color[1], d.color[2], 1));
                    mat.SetFloat("_Escala", d.escala);
                    mat.SetFloat("_Emision", d.emision);
                    mat.SetFloat("_Exposicion", Exposicion);
                }
                AssetDatabase.AddObjectToAsset(m, contenedor);
                AssetDatabase.AddObjectToAsset(mat, contenedor);
                Pieza(m.name, d.grupo == "portal" ? portada : piezas, m, mat);
                triangulos += d.ni / 3;
            }

            // Colisión de la obra a dos caras, para que no importe hacia dónde mire cada plano; lo demás, cajas.
            var cuantos = Enteros(2);
            var cv = Flotantes(cuantos[0] * 3); var ct = Enteros(cuantos[1]);
            var v = new Vector3[cuantos[0]];
            for (int k = 0; k < v.Length; k++) v[k] = new Vector3(cv[k * 3], cv[k * 3 + 1], cv[k * 3 + 2]);
            var doble = new int[ct.Length * 2];
            for (int k = 0; k < ct.Length; k += 3)
            {
                doble[k] = ct[k]; doble[k + 1] = ct[k + 1]; doble[k + 2] = ct[k + 2];
                doble[ct.Length + k] = ct[k]; doble[ct.Length + k + 1] = ct[k + 2]; doble[ct.Length + k + 2] = ct[k + 1];
            }
            var choque = new Mesh { name = "Colision", indexFormat = IndexFormat.UInt32 };
            choque.vertices = v; choque.triangles = doble; choque.RecalculateBounds();
            AssetDatabase.AddObjectToAsset(choque, contenedor);
            var muro = new GameObject("Colision").AddComponent<MeshCollider>();
            muro.transform.SetParent(piezas, false); muro.sharedMesh = choque;
        }
        finally { AssetDatabase.StopAssetEditing(); }
        foreach (var c in datos.cajas)
        {
            var caja = new GameObject("Mueble").AddComponent<BoxCollider>();
            caja.transform.SetParent(piezas, false);
            caja.transform.localPosition = new Vector3(c.x, c.y, c.z); caja.size = new Vector3(c.w, c.h, c.d);
        }

        var origen = piezas.position;
        Vector3 S(float x, float y, float z) => origen + new Vector3(x, y, z);
        float Rumbo(Vector3 d) => Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
        var logica = raiz.gameObject.AddComponent<Verticalidad>();
        // Los dos lados son iguales: la pared ondula dentro de la cinta y, al tocarla, te absorbe.
        var velo = Velo();
        var ondas = new Material(Shader.Find("BG/Portal") ?? throw new Exception("Falta BG/Portal")) { name = "Ondas" };
        var remolino = new Material(Shader.Find("BG/Remolino") ?? throw new Exception("Falta BG/Remolino")) { name = "Remolino" };
        AssetDatabase.AddObjectToAsset(velo, contenedor);
        AssetDatabase.AddObjectToAsset(ondas, contenedor);
        AssetDatabase.AddObjectToAsset(remolino, contenedor);
        Verticalidad.Paso Cruce(string nombre, Vector3 muro, Vector3 hacia, Vector3 llegada, float rumbo)
        {
            var go = new GameObject("Velo " + nombre);
            go.transform.SetParent(raiz, false);
            go.transform.SetPositionAndRotation(muro + hacia * .0015f, Quaternion.LookRotation(hacia));
            go.AddComponent<MeshFilter>().sharedMesh = velo;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = ondas; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            r.enabled = false;
            return new Verticalidad.Paso { nombre = nombre, atraviesa = true, muro = muro, normal = hacia, destino = llegada, rumbo = rumbo, velo = r };
        }
        logica.remolino = remolino;
        logica.pasos = new[]
        {
            Cruce("entrar_tienda", pie, normal, S(datos.entrada.x, datos.entrada.y, .8f), 0),
            Cruce("salir_tienda", S(datos.entrada.x, 0, 0), Vector3.forward, pie + normal * .8f + Vector3.up * .05f, Rumbo(normal))
        };
        logica.zona = new Bounds(S(datos.centro.x, datos.centro.y, datos.centro.z), new Vector3(datos.centro.w, datos.centro.h, datos.centro.d));
        logica.lamparas = datos.lamparas.Select(l => S(l.x, l.y, l.z)).ToArray();
        logica.dibujo = piezas.GetComponentsInChildren<Renderer>();
        EditorUtility.SetDirty(logica);
        Debug.Log($"TIENDA triángulos {triangulos}, cajas {datos.cajas.Length}, portada en {pie} mirando {normal}, a {pasos * .5f:F0} m andando");
    }

    // El plano del portal, del tamaño del hueco, apoyado en el suelo y mirando a +Z.
    static Mesh Velo()
    {
        var m = new Mesh { name = "Velo" };
        m.vertices = new[] { new Vector3(-.46f, 0, 0), new Vector3(.46f, 0, 0), new Vector3(.46f, 2.1f, 0), new Vector3(-.46f, 2.1f, 0) };
        m.uv = new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1) };
        m.triangles = new[] { 0, 1, 2, 0, 2, 3 };
        m.RecalculateBounds();
        return m;
    }

    static Mesh Malla(string nombre, int nv, float[] p, float[] n, float[] uv, float[] luz, int[] tri)
    {
        var datos = new NativeArray<Vertice>(nv, Allocator.Temp, NativeArrayOptions.UninitializedMemory);
        var min = Vector3.positiveInfinity; var max = Vector3.negativeInfinity;
        uint S8(float x) => (byte)(sbyte)Mathf.RoundToInt(Mathf.Clamp(x, -1, 1) * 127);
        ulong H(float x) => Mathf.FloatToHalf(x);
        for (int k = 0; k < nv; k++)
        {
            var q = new Vector3(p[k * 3], p[k * 3 + 1], p[k * 3 + 2]);
            min = Vector3.Min(min, q); max = Vector3.Max(max, q);
            datos[k] = new Vertice
            {
                p = q,
                n = S8(n[k * 3]) | S8(n[k * 3 + 1]) << 8 | S8(n[k * 3 + 2]) << 16,
                uv = new Vector2(uv[k * 2], uv[k * 2 + 1]),
                luz = H(luz[k * 3]) | H(luz[k * 3 + 1]) << 16 | H(luz[k * 3 + 2]) << 32 | H(1) << 48
            };
        }
        var m = new Mesh { name = nombre };
        m.SetVertexBufferParams(nv,
            new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3),
            new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.SNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.Float16, 4));
        m.SetVertexBufferData(datos, 0, 0, nv);
        datos.Dispose();
        m.indexFormat = nv > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
        m.SetTriangles(tri, 0, false);
        m.bounds = new Bounds((min + max) / 2, max - min);
        return m;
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

    // La pared lisa más cercana a la salida donde quepa la portada (2,16 x 2,74 m), sin pisar otras cosas.
    static (Vector3 pie, Vector3 normal, int pasos) BuscarPared(Transform mapa, Mapa22 mapa22, Vector3 inicio)
    {
        var sala0 = mapa22.sala0; sala0.Expand(3);
        var atrio = mapa.Find("Verticalidad/Vano");
        var ocupado = new List<Bounds>();
        foreach (var t in mapa.Cast<Transform>().Where(t => !t.name.StartsWith("Trozo_") && t.name != "Luminarias" && t.name != "Tienda"))
            foreach (var r in t.GetComponentsInChildren<Renderer>(true))
                if (r.bounds.size.magnitude < 12) ocupado.Add(r.bounds);
        foreach (var c in VerticalidadMontaje.Recorrer(inicio).Where(c => c.pasos * .5f >= 9 && Mathf.Abs(c.pie.y) < .2f).OrderBy(c => c.pasos))
        {
            if (sala0.Contains(new Vector3(c.pie.x, sala0.center.y, c.pie.z))) continue;
            foreach (var hacia in new[] { Vector3.forward, Vector3.back, Vector3.right, Vector3.left })
            {
                if (!VerticalidadMontaje.Pared(c.pie, hacia, out var d)) continue;
                var pie = c.pie + hacia * d;
                if (atrio && (atrio.position - pie).magnitude < 7) continue;
                var lado = Vector3.Cross(Vector3.up, hacia);
                bool liso = true;
                foreach (var s in new[] { -1.15f, -.55f, 0, .55f, 1.15f })
                    foreach (var h in new[] { .1f, 2.45f, 2.76f })
                        liso &= Physics.Raycast(c.pie + lado * s + Vector3.up * h, hacia, out var golpe, 1.3f, ~0, QueryTriggerInteraction.Ignore)
                            && Mathf.Abs(golpe.distance - d) < .012f;
                if (!liso) continue;
                if (!new[] { -.8f, 0, .8f }.All(s => !Physics.CheckCapsule(pie - hacia * 1.6f + lado * s + Vector3.up * .6f, pie - hacia * 1.6f + lado * s + Vector3.up * 1.5f, .35f, ~0, QueryTriggerInteraction.Ignore))) continue;
                // ni ventanales ni muebles atravesados en la pared ni justo delante
                var hueco = new Bounds(pie - hacia * .7f + Vector3.up * 1.37f,
                    Mathf.Abs(hacia.x) > .5f ? new Vector3(1.5f, 2.7f, 2.7f) : new Vector3(2.7f, 2.7f, 1.5f));
                if (ocupado.Any(b => b.Intersects(hueco))) continue;
                return (pie, -hacia, c.pasos);
            }
        }
        throw new Exception("No hay pared para la portada de la tienda");
    }

    // ---------------------------------------------------------------- comprobaciones

    // Desde donde se llega, ¿se puede ir andando a cada parte de la tienda?
    static void Andar()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var o = GameObject.Find("Mapa22/Tienda/Salas").transform.position;
        Physics.SyncTransforms();
        var celdas = VerticalidadMontaje.Recorrer(o + new Vector3(18, .05f, 1.9f));
        var fallos = new List<string>();
        // x, y de la planta de Blender
        foreach (var (nombre, x, y) in new (string, float, float)[]
        {
            ("salida", 18, .6f), ("fachada", 18, 11), ("entrada", 18, 14.5f), ("pasillo estanterías", 10.3f, 25), ("pasillo izquierdo", 3.4f, 25),
            ("cajas", 12, 18.5f), ("muebles", 27.5f, 20), ("dormitorio", 25.3f, 24.6f), ("electrónica", 28, 34), ("almacén", 9, 31),
            ("fondo centro", 18, 34), ("escaparate derecho", 30, 15), ("aparcamiento izquierdo", 4, 3), ("aparcamiento derecho", 30, 3)
        })
        {
            var meta = o + new Vector3(x, 0, y);
            var cerca = celdas.Min(c => new Vector2(c.pie.x - meta.x, c.pie.z - meta.z).magnitude);
            if (cerca > .8f) fallos.Add($"{nombre} (a {cerca:F1} m)");
        }
        Debug.Log($"TIENDARUTA celdas {celdas.Count}, sin llegar: {(fallos.Count == 0 ? "ninguna" : string.Join(", ", fallos))}");
        var vano = GameObject.Find("Mapa22/Tienda/Vano").transform;
        var mapa = VerticalidadMontaje.Recorrer(Object.FindFirstObjectByType<Explorador15>().transform.position);
        var delante = vano.position + vano.forward * .5f;
        Debug.Log($"TIENDARUTA hasta la portada: {mapa.Min(c => (c.pie - delante).magnitude):F2} m de ella");
    }

    static void Capturar()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var mapa = Object.FindFirstObjectByType<Mapa22>();
        var carpeta = Environment.GetEnvironmentVariable("TIENDA_CAPTURAS") ?? "Capturas";
        Directory.CreateDirectory(carpeta);
        typeof(Mapa22).GetMethod("Awake", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(mapa, null);
        var cam = Object.FindFirstObjectByType<Explorador15>().GetComponentInChildren<Camera>();
        cam.useOcclusionCulling = false;
        var o = GameObject.Find("Mapa22/Tienda/Salas").transform.position;
        var vano = GameObject.Find("Mapa22/Tienda/Vano").transform;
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
        Foto("vano", vano.position + vano.forward * 3.4f + Vector3.up * 1.61f, vano.position + Vector3.up * 1.35f, 69);
        Foto("fachada", F(19.2f, .7f, 1.65f), F(17.8f, 12.6f, 2.9f), 62);
        Foto("entrada", F(18, 13.9f, 1.75f), F(17, 27, 1.2f), 66);
        Foto("pasillo", F(10.3f, 19.2f, 1.65f), F(10.1f, 30, 1.1f), 62);
        Foto("muebles", F(20.2f, 17.6f, 2.5f), F(29, 25, .5f), 62);
        Foto("cajas", F(16.6f, 20.4f, 1.7f), F(10.6f, 15.2f, .9f), 66);
        Foto("salida", F(18, 4.5f, 1.65f), F(18, 0, 1.4f), 69);
        Foto("cinta", F(19.15f, 2.1f, 1.62f), F(17.93f, 0, 1.15f), 69);
    }
}
