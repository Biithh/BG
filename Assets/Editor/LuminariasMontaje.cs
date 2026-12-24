using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// Pone la luminaria de Blender/Luminarias en los sitios de las del mapa y quita el panel y los tubos
// antiguos. Los cables, los cristales y los restos de las rotas se quedan.
// «Aplicar» lo hace sobre Mapa.unity sin remontar el mapa (mallas.asset no cambia).
public static class LuminariasMontaje
{
    const string DIR = "Assets/Luminarias/", HOR = "Assets/Luminarias/Horneado/", GEN = "Assets/Luminarias/Generado/", ESCENA = "Assets/Mapa/Mapa.unity";

    [Serializable] class Una { public float[] p, r, s; public int[] e; public int g, rota; }
    [Serializable] class Todas { public Una[] lamparas; }

    // Color por vértice de lo que se sustituye: marco, lamas, reflector, portalámparas y tubo fundido.
    static readonly Vector3[] Viejas =
    {
        new Vector3(.05f, .045f, .038f), new Vector3(.16f, .14f, .11f), new Vector3(.83f, .80f, .72f),
        new Vector3(.62f, .60f, .54f), new Vector3(.52f, .50f, .45f),
    };

    static bool Vieja(Color c, Vector2 uv0) =>
        uv0.x > 0 || Viejas.Any(v => Mathf.Abs(v.x - c.r) < .005f && Mathf.Abs(v.y - c.g) < .005f && Mathf.Abs(v.z - c.b) < .005f);

    public static int[] SinPanel(int[] tri, Color[] color, Vector2[] uv0)
    {
        var quedan = new List<int>();
        for (int k = 0; k < tri.Length; k += 3)
            if (!Vieja(color[tri[k]], uv0[tri[k]])) { quedan.Add(tri[k]); quedan.Add(tri[k + 1]); quedan.Add(tri[k + 2]); }
        return quedan.ToArray();
    }

    // Los mismos triángulos sin arrastrar los vértices que ya no usa ninguno (estas mallas solo llevan color y dos UV).
    static Mesh Compacta(Mesh vieja, int[] tri)
    {
        Vector3[] pos = vieja.vertices, nor = vieja.normals;
        Color[] col = vieja.colors;
        Vector2[] uv = vieja.uv, uv2 = vieja.uv2;
        var nuevo = new Dictionary<int, int>();
        var viejo = new List<int>();
        var indices = new int[tri.Length];
        for (int k = 0; k < tri.Length; k++)
        {
            if (!nuevo.TryGetValue(tri[k], out var n)) { n = viejo.Count; nuevo[tri[k]] = n; viejo.Add(tri[k]); }
            indices[k] = n;
        }
        T[] Toma<T>(T[] de) => de.Length == 0 ? de : viejo.Select(v => de[v]).ToArray();
        var m = new Mesh { name = vieja.name, indexFormat = viejo.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
        m.vertices = Toma(pos); m.normals = Toma(nor); m.colors = Toma(col); m.uv = Toma(uv); m.uv2 = Toma(uv2);
        m.triangles = indices; m.RecalculateBounds();
        return m;
    }

    static Texture2D Textura(string nombre, int maximo, bool sinPerdida = false)
    {
        var ruta = HOR + nombre + ".png";
        var ti = AssetImporter.GetAtPath(ruta) as TextureImporter;
        if (!ti) throw new Exception("Falta " + ruta);
        ti.textureType = TextureImporterType.Default; ti.sRGBTexture = false; ti.wrapMode = TextureWrapMode.Clamp;
        ti.mipmapEnabled = true; ti.anisoLevel = 8; ti.filterMode = FilterMode.Trilinear; ti.maxTextureSize = maximo;
        ti.alphaSource = TextureImporterAlphaSource.FromInput; ti.alphaIsTransparency = false;
        ti.textureCompression = sinPerdida ? TextureImporterCompression.Uncompressed : TextureImporterCompression.CompressedHQ;
        ti.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(ruta);
    }

    static void Guardar(Object o, string nombre)
    {
        AssetDatabase.DeleteAsset(GEN + nombre);
        AssetDatabase.CreateAsset(o, GEN + nombre);
    }

    static Mesh Malla()
    {
        using var f = new BinaryReader(File.OpenRead(HOR + "Luminaria.bytes"));
        int nv = f.ReadInt32(), ni = f.ReadInt32();
        float Lee() => f.ReadSingle();
        var pos = new Vector3[nv]; var nor = new Vector3[nv]; var uv = new Vector2[nv]; var id = new Vector2[nv];
        for (int k = 0; k < nv; k++) pos[k] = new Vector3(Lee(), Lee(), Lee());
        for (int k = 0; k < nv; k++) nor[k] = new Vector3(Lee(), Lee(), Lee());
        for (int k = 0; k < nv; k++) uv[k] = new Vector2(Lee(), Lee());
        for (int k = 0; k < nv; k++) id[k] = new Vector2(Lee(), 0);
        var tri = new int[ni];
        for (int k = 0; k < ni; k++) tri[k] = f.ReadInt32();
        var m = new Mesh { name = "Luminaria", indexFormat = nv > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
        m.vertices = pos; m.normals = nor; m.uv = uv; m.uv2 = id; m.triangles = tri;
        m.RecalculateBounds();
        var b = m.bounds; b.Expand(.3f); m.bounds = b;          // la lama vencida se sale un poco
        return m;
    }

    public static void Poner(Transform raiz)
    {
        AssetDatabase.Refresh();
        Directory.CreateDirectory(GEN);
        var anterior = raiz.Find("Luminarias");
        if (anterior) Object.DestroyImmediate(anterior.gameObject);
        var sombreador = AssetDatabase.LoadAssetAtPath<Shader>(DIR + "Luminaria.shader");
        if (!sombreador || ShaderUtil.ShaderHasError(sombreador)) throw new Exception("El sombreador de las luminarias no compila");
        Texture2D color = Textura("Color", 2048), tubos = Textura("Tubos", 2048), ambiente = Textura("Ambiente", 1024),
                  rotulo = Textura("Rotulo", 1024, true);
        var malla = Malla();
        Guardar(malla, "luminaria.asset");
        var materiales = new Dictionary<string, Material>();
        var grupo = new GameObject("Luminarias").transform; grupo.SetParent(raiz, false);
        var datos = JsonUtility.FromJson<Todas>(File.ReadAllText(DIR + "colocacion.json"));
        int n = 0;
        foreach (var l in datos.lamparas)
        {
            var clave = $"L_{l.e[0]}{l.e[1]}{l.e[2]}{l.e[3]}_{l.g}_{l.rota}";
            if (!materiales.TryGetValue(clave, out var mat))
            {
                mat = new Material(sombreador) { name = clave };
                mat.SetTexture("_Color", color); mat.SetTexture("_Tubos", tubos); mat.SetTexture("_Ambiente", ambiente); mat.SetTexture("_Rotulo", rotulo);
                mat.SetVector("_Estado", new Vector4(l.e[0], l.e[1], l.e[2], l.e[3]));
                float potencia = l.e.Sum(t => t == 0 ? .25f : t == 1 ? .05f : 0);
                mat.SetFloat("_Grupo", l.g); mat.SetFloat("_Potencia", potencia); mat.SetFloat("_Rota", l.rota);
                Guardar(mat, clave + ".mat");
                materiales[clave] = mat;
            }
            var o = new GameObject("Luminaria " + n++, typeof(MeshFilter), typeof(MeshRenderer));
            o.transform.SetParent(grupo, false);
            o.transform.SetPositionAndRotation(new Vector3(l.p[0], l.p[1], l.p[2]), new Quaternion(l.r[0], l.r[1], l.r[2], l.r[3]));
            o.transform.localScale = new Vector3(l.s[0], l.s[1], l.s[2]);
            o.GetComponent<MeshFilter>().sharedMesh = malla;
            var mr = o.GetComponent<MeshRenderer>();
            mr.sharedMaterial = mat; mr.shadowCastingMode = ShadowCastingMode.Off; mr.receiveShadows = false;
            mr.lightProbeUsage = LightProbeUsage.Off; mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }
        Debug.Log($"LUMINARIAS puestas: {n}, {materiales.Count} materiales, {malla.triangles.Length / 3} triángulos cada una");
    }

    [MenuItem("Cartografo/Mapa 22/Luminarias nuevas")]
    public static void Aplicar()
    {
        var escena = EditorSceneManager.OpenScene(ESCENA);
        var raiz = escena.GetRootGameObjects().First(g => g.name == "Mapa22").transform;
        Directory.CreateDirectory(GEN);
        var originales = AssetDatabase.LoadAllAssetsAtPath("Assets/Mapa/Generado/mallas.asset").OfType<Mesh>()
            .Where(m => m.name.StartsWith("Lamparas_")).ToDictionary(m => m.name);
        var cubo = ScriptableObject.CreateInstance<Nivel0Contenedor>();
        Guardar(cubo, "restos.asset");
        int quitados = 0, quedan = 0;
        foreach (var filtro in raiz.GetComponentsInChildren<MeshFilter>(true).Where(f => f.name.StartsWith("Lamparas_")).ToArray())
        {
            var vieja = originales[filtro.name];
            var tri = SinPanel(vieja.triangles, vieja.colors, vieja.uv);
            quitados += (vieja.triangles.Length - tri.Length) / 3; quedan += tri.Length / 3;
            var m = Compacta(vieja, tri);
            AssetDatabase.AddObjectToAsset(m, cubo);
            filtro.sharedMesh = m;
        }
        Debug.Log($"LUMINARIAS antiguas quitadas: {quitados} triángulos; quedan {quedan} de cables y cristales");
        Poner(raiz);
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(escena);
        EditorSceneManager.SaveScene(escena);
    }
}
