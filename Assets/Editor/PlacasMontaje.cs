using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;
using Azar = System.Random;

// Reparte por el techo las placas sueltas de Blender/Placas. «Aplicar» solo añade su grupo a Mapa.unity.
public static class PlacasMontaje
{
    const string DIR = "Assets/Placas/", GEN = "Assets/Placas/Generado/", ESCENA = "Assets/Mapa/Mapa.unity";
    const int Cuantas = 60;
    // en el orden de placas.bytes
    static readonly string[] Nombres = { "colgando", "corrida", "esquina", "partida", "hundida", "abierta" };
    static bool Cuelga(int v) => v == 0 || v == 3;

    class Sitio { public Vector3 p; public float u, ux, uz, v, vx, vz; public Material techo; }

    // La luz de la zona (la tabla que usa el mapa): 0,07 en las apagadas y por encima de 0,5 en las encendidas.
    static float Luz(Vector3 p, Vector2 origen, byte[] ambiente)
    {
        int i = Mathf.Clamp((int)((p.x - origen.x) * 4), 0, 879), j = Mathf.Clamp((int)((p.z - origen.y) * 4), 0, 799);
        return ambiente[(j * 880 + i) * 4 + (p.y > 5.2f ? 1 : 0)] / 255f;
    }

    static Mesh[] Mallas()
    {
        using var f = new BinaryReader(File.OpenRead(DIR + "placas.bytes"));
        var todas = new Mesh[f.ReadInt32()];
        for (int m = 0; m < todas.Length; m++)
        {
            int nv = f.ReadInt32(), ni = f.ReadInt32();
            float Lee() => f.ReadSingle();
            var pos = new Vector3[nv]; var nor = new Vector3[nv]; var uv = new Vector2[nv]; var col = new Color[nv];
            for (int k = 0; k < nv; k++) pos[k] = new Vector3(Lee(), Lee(), Lee());
            for (int k = 0; k < nv; k++) nor[k] = new Vector3(Lee(), Lee(), Lee());
            for (int k = 0; k < nv; k++) uv[k] = new Vector2(Lee(), Lee());
            for (int k = 0; k < nv; k++) col[k] = new Color(Lee(), Lee(), Lee(), Lee());
            var tri = new int[ni];
            for (int k = 0; k < ni; k++) tri[k] = f.ReadInt32();
            var malla = new Mesh { name = "Placa_" + Nombres[m] };
            malla.vertices = pos; malla.normals = nor; malla.uv = uv; malla.colors = col; malla.triangles = tri;
            malla.RecalculateBounds();
            todas[m] = malla;
        }
        return todas;
    }

    static bool Techo(Vector3 p, out RaycastHit hit) =>
        Physics.Raycast(new Vector3(p.x, p.y - .15f, p.z), Vector3.up, out hit, .2f) &&
        hit.collider.name.StartsWith("Techo_") && Mathf.Abs(hit.point.y - p.y) < .005f;

    // ¿Cabe aquí una placa? Techo liso alrededor, nada pegado debajo ni encima y sin lámparas al lado.
    static Sitio Vale(Vector3 p, List<Vector3> lamparas, Bounds sala0)
    {
        if (sala0.SqrDistance(new Vector3(p.x, sala0.center.y, p.z)) < 4) return null;
        foreach (var l in lamparas)
            if (Mathf.Abs(l.y - p.y) < 1 && new Vector2(l.x - p.x, l.z - p.z).sqrMagnitude < 1.35f * 1.35f) return null;
        foreach (var dx in new[] { -.65f, 0, .65f })
            foreach (var dz in new[] { -.65f, 0, .65f })
                if (!Techo(p + new Vector3(dx, 0, dz), out _)) return null;
        if (Physics.CheckBox(p + Vector3.down * .3f, new Vector3(.6f, .27f, .6f))) return null;
        if (Physics.CheckBox(p + Vector3.up * .25f, new Vector3(.6f, .2f, .6f))) return null;
        if (Physics.Raycast(p + Vector3.up * .6f, Vector3.down, .58f)) return null;       // suelo de un piso de arriba

        // cómo cae el mapa de luz sobre esta casilla
        Techo(p, out var c); Techo(p + Vector3.right * .2f, out var x); Techo(p + Vector3.forward * .2f, out var z);
        Vector2 a = c.textureCoord2, b = x.textureCoord2, d = z.textureCoord2;
        var s = new Sitio { p = p, ux = (b.x - a.x) / .2f, uz = (d.x - a.x) / .2f, vx = (b.y - a.y) / .2f, vz = (d.y - a.y) / .2f };
        s.u = a.x - s.ux * p.x - s.uz * p.z; s.v = a.y - s.vx * p.x - s.vz * p.z;
        s.techo = c.collider.GetComponent<MeshRenderer>().sharedMaterial;
        return s;
    }

    public static void Poner(Transform raiz)
    {
        AssetDatabase.Refresh();
        Physics.SyncTransforms();
        var anterior = raiz.Find("Placas");
        if (anterior) Object.DestroyImmediate(anterior.gameObject);
        var sombreador = AssetDatabase.LoadAssetAtPath<Shader>(DIR + "Placa.shader");
        if (!sombreador || ShaderUtil.ShaderHasError(sombreador)) throw new Exception("El sombreador de las placas no compila");
        var mapa = raiz.GetComponent<Mapa22>();
        if (!mapa) throw new Exception("Sin mapa");
        var lamparas = mapa.lamparas.Select(l => new Vector3(l.x, l.y, l.z)).ToList();
        var origen = mapa.origen;
        var ambiente = Resources.Load<TextAsset>("Ambiente22").bytes;

        // puntos de todo el techo, en el centro de su casilla
        var azar = new Azar(12);
        var puntos = new List<Vector3>();
        var vistos = new HashSet<Vector3Int>();
        foreach (var filtro in raiz.GetComponentsInChildren<MeshFilter>(true).Where(f => f.name.StartsWith("Techo_")).OrderBy(f => f.name, StringComparer.Ordinal))
        {
            var v = filtro.sharedMesh.vertices; var t = filtro.sharedMesh.triangles; var n = filtro.sharedMesh.normals;
            for (int k = 0; k < t.Length; k += 3)
            {
                if (n[t[k]].y > -.9f) continue;
                Vector3 a = filtro.transform.TransformPoint(v[t[k]]), b = filtro.transform.TransformPoint(v[t[k + 1]]), c = filtro.transform.TransformPoint(v[t[k + 2]]);
                if (a.y < 2.2f) continue;
                float area = Vector3.Cross(b - a, c - a).magnitude / 2;
                int muestras = (int)(area / 6) + (azar.NextDouble() < area % 6 / 6 ? 1 : 0);
                for (int m = 0; m < muestras; m++)
                {
                    float r = Mathf.Sqrt((float)azar.NextDouble()), s = (float)azar.NextDouble();
                    var p = a * (1 - r) + b * (r * (1 - s)) + c * (r * s);
                    int cx = Mathf.FloorToInt((p.x - origen.x) / HuecosTecho.Casilla), cz = Mathf.FloorToInt((p.z - origen.y) / HuecosTecho.Casilla);
                    if (!vistos.Add(new Vector3Int(cx, Mathf.RoundToInt(a.y * 10), cz))) continue;
                    puntos.Add(new Vector3(origen.x + (cx + .5f) * HuecosTecho.Casilla, a.y, origen.y + (cz + .5f) * HuecosTecho.Casilla));
                }
            }
        }
        for (int k = puntos.Count - 1; k > 0; k--) { int j = azar.Next(k + 1); (puntos[k], puntos[j]) = (puntos[j], puntos[k]); }

        var elegidos = new List<Sitio>();
        bool Lejos(Vector3 p, float cuanto) => elegidos.All(s => Mathf.Abs(s.p.y - p.y) > 1.5f || Vector2.Distance(new Vector2(s.p.x, s.p.z), new Vector2(p.x, p.z)) > cuanto);
        void Elegir(IEnumerable<Vector3> de, int hasta, float separacion)
        {
            foreach (var p in de)
            {
                if (elegidos.Count >= hasta) return;
                if (!Lejos(p, separacion)) continue;
                var s = Vale(p, lamparas, mapa.sala0);
                if (s != null) elegidos.Add(s);
            }
        }
        // Las primeras, cerca de donde se empieza, para que se vean pronto.
        var salida = Object.FindFirstObjectByType<Explorador15>().transform.position;
        float Cerca(Vector3 p) => Vector2.Distance(new Vector2(p.x, p.z), new Vector2(salida.x, salida.z));
        var claros = puntos.Where(p => Luz(p, origen, ambiente) > .4f).ToList();
        Elegir(claros.Where(p => Cerca(p) > 3 && Cerca(p) < 40).OrderBy(Cerca), 4, 3.5f);
        int primeras = elegidos.Count;
        Elegir(claros, Cuantas - 12, 6);                   // la mayoría donde se ven
        Elegir(puntos, Cuantas, 8);                        // y unas pocas en penumbra, para la linterna
        Elegir(puntos, Cuantas, 5);
        if (elegidos.Count < 20) throw new Exception("Solo hay sitio para " + elegidos.Count + " placas");

        Directory.CreateDirectory(GEN);
        var cubo = ScriptableObject.CreateInstance<Nivel0Contenedor>();
        AssetDatabase.DeleteAsset(GEN + "placas.asset");
        AssetDatabase.CreateAsset(cubo, GEN + "placas.asset");
        var mallas = Mallas();
        foreach (var m in mallas) AssetDatabase.AddObjectToAsset(m, cubo);

        var grupo = new GameObject("Placas").transform; grupo.SetParent(raiz, false);
        var cuenta = new int[Nombres.Length];
        for (int k = 0; k < elegidos.Count; k++)
        {
            var s = elegidos[k];
            // la menos usada que quepa a esa altura
            int v = Enumerable.Range(0, Nombres.Length).Where(i => s.p.y >= 2.6f || !Cuelga(i))
                .OrderBy(i => cuenta[i]).ThenBy(_ => azar.Next()).First();
            if (k < primeras) v = new[] { 0, 5, 3, 2 }[k] is var quiero && (s.p.y >= 2.6f || !Cuelga(quiero)) ? quiero : v;
            cuenta[v]++;
            var mat = new Material(sombreador) { name = "Placa " + k };
            mat.SetTexture("_BaseMap", s.techo.GetTexture("_BaseMap"));
            mat.SetTexture("_Luz", s.techo.GetTexture("_Luz"));
            mat.SetTexture("_LuzColor", s.techo.GetTexture("_LuzColor"));
            mat.SetVector("_Tinte", s.techo.GetVector("_Tinte"));
            mat.SetVector("_LuzU", new Vector4(s.ux, s.uz, s.u, 0));
            mat.SetVector("_LuzV", new Vector4(s.vx, s.vz, s.v, 0));
            mat.SetVector("_Casilla", new Vector4(s.p.x, s.p.y, s.p.z, 0));
            AssetDatabase.AddObjectToAsset(mat, cubo);
            var o = new GameObject($"Placa {k} {Nombres[v]}", typeof(MeshFilter), typeof(MeshRenderer));
            o.transform.SetParent(grupo, false);
            o.transform.SetPositionAndRotation(s.p, Quaternion.Euler(0, 90 * azar.Next(4), 0));
            o.GetComponent<MeshFilter>().sharedMesh = mallas[v];
            var mr = o.GetComponent<MeshRenderer>();
            mr.sharedMaterial = mat; mr.shadowCastingMode = ShadowCastingMode.Off; mr.receiveShadows = false;
            mr.lightProbeUsage = LightProbeUsage.Off; mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
            if (k < primeras) Debug.Log($"PLACAS cerca de la salida: {o.name} a {Cerca(s.p):0} m en {s.p}");
        }
        foreach (var mat in raiz.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith("Techo_")).Select(r => r.sharedMaterial).Distinct())
        {
            mat.SetFloat("_EsTecho", 1);
            EditorUtility.SetDirty(mat);
        }
        var huecos = grupo.gameObject.AddComponent<HuecosTecho>();
        huecos.origen = origen; huecos.lado = mapa.lado; huecos.huecos = elegidos.Select(s => s.p).ToArray();
        huecos.Poner();
        Debug.Log($"PLACAS con luz: {elegidos.Count(s => Luz(s.p, origen, ambiente) > .4f)}");
        Debug.Log($"PLACAS puestas: {elegidos.Count} ({string.Join(", ", Nombres.Select((n, i) => n + " " + cuenta[i]))}); {puntos.Count} puntos mirados");
    }

    [MenuItem("Cartografo/Mapa 22/Placas sueltas")]
    public static void Aplicar()
    {
        var escena = EditorSceneManager.OpenScene(ESCENA);
        var raiz = escena.GetRootGameObjects().First(g => g.name == "Mapa22").transform;
        Poner(raiz);
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(escena);
        if (!EditorSceneManager.SaveScene(escena)) throw new Exception("No se pudo guardar el mapa");
    }

    // PLA_CAPTURAS = carpeta. Una foto de cada tipo (desde donde estaría el jugador) y la primera de la salida.
    public static void Capturar()
    {
        EditorSceneManager.OpenScene(ESCENA);
        var mapa = Object.FindFirstObjectByType<Mapa22>();
        typeof(Mapa22).GetMethod("Awake", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(mapa, null);
        var cam = Object.FindFirstObjectByType<Explorador15>().GetComponentInChildren<Camera>();
        cam.useOcclusionCulling = false;
        var carpeta = Environment.GetEnvironmentVariable("PLA_CAPTURAS") ?? "Capturas";
        Directory.CreateDirectory(carpeta);
        Physics.SyncTransforms();
        var grupo = GameObject.Find("Mapa22").transform.Find("Placas");
        grupo.GetComponent<HuecosTecho>().Poner();
        var placas = grupo.Cast<Transform>().ToArray();

        var luz = Resources.Load<TextAsset>("Ambiente22").bytes;
        void Foto(string nombre, Transform placa, float lejos)
        {
            var p = placa.position;
            Vector3 desde = default;
            // como lo ve el jugador de pie, empezando por el lado bueno de la pieza
            float suelo = Physics.Raycast(p + Vector3.down * .6f, Vector3.down, out var pie, 12) ? pie.point.y : p.y - 2.7f;
            for (int giro = 0; giro < 360; giro += 30)
                for (float d = lejos; d > .7f; d -= .4f)
                {
                    var q = p + Quaternion.Euler(0, placa.eulerAngles.y + 150 + giro, 0) * new Vector3(0, 0, d);
                    q.y = suelo + 1.61f;
                    if (desde == default && !Physics.Linecast(q, p + Vector3.down * .5f) && !Physics.CheckSphere(q, .2f)) desde = q;
                }
            if (desde == default) desde = new Vector3(p.x + .5f, suelo + 1.61f, p.z - .9f);
            cam.transform.position = desde; cam.transform.rotation = Quaternion.LookRotation(p + Vector3.down * .12f - desde); cam.fieldOfView = nombre == "conjunto" ? 69 : 36;
            mapa.adelanto = -Time.time;
            foreach (var (sufijo, exposicion) in new[] { ("", 1f), ("_claro", 2f) })     // la segunda, solo para revisar
            {
                mapa.exposicion = exposicion;
                mapa.Globales(null);
                var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
                cam.targetTexture = rt; cam.Render(); cam.Render();
                RenderTexture.active = rt;
                var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); tex.Apply();
                File.WriteAllBytes($"{carpeta}/{nombre}{sufijo}.png", tex.EncodeToPNG());
                RenderTexture.active = null; cam.targetTexture = null;
                Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
            }
            Debug.Log($"PLAFOTO {nombre} {placa.name} luz {Luz(p, mapa.origen, luz):0.00} desde {desde}");
        }

        foreach (var n in Nombres)
        {
            var placa = placas.Where(t => t.name.EndsWith(" " + n)).OrderByDescending(t => Luz(t.position, mapa.origen, luz)).FirstOrDefault();
            if (placa) Foto(n, placa, 1.5f);
        }
        Foto("conjunto", placas[0], 5.5f);
    }
}
