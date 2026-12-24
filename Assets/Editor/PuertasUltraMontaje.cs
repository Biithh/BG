using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

// Prefabs de las puertas ultrarrealistas (Blender/PuertasNivel0/Ultra/exportar.py). Parten de los prefabs
// anteriores para conservar sonidos, manilla y comportamiento; cambian mallas, materiales y el cerco.
public static class PuertasUltraMontaje
{
    const string BASE = "Assets/PuertasNivel0/", DIR = BASE + "Ultra/";

    static Texture2D Textura(string nombre, bool color, bool normal, int maximo)
    {
        var ruta = DIR + nombre + ".png";
        var ti = AssetImporter.GetAtPath(ruta) as TextureImporter;
        if (!ti) throw new Exception("Falta " + ruta);
        var hecha = AssetDatabase.LoadAssetAtPath<Texture2D>(ruta);
        if (hecha && ti.textureType == (normal ? TextureImporterType.NormalMap : TextureImporterType.Default) &&
            ti.sRGBTexture == color && ti.maxTextureSize == maximo && ti.wrapMode == TextureWrapMode.Clamp) return hecha;
        ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
        ti.sRGBTexture = color; ti.wrapMode = TextureWrapMode.Clamp; ti.mipmapEnabled = true;
        ti.filterMode = FilterMode.Trilinear; ti.anisoLevel = 8; ti.maxTextureSize = maximo;
        ti.npotScale = TextureImporterNPOTScale.None; ti.alphaIsTransparency = false;
        ti.alphaSource = TextureImporterAlphaSource.FromInput;
        ti.textureCompression = TextureImporterCompression.CompressedHQ;
        ti.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(ruta);
    }

    static Material Material(string nombre, int maximo, float realce, Shader shader)
    {
        var ruta = DIR + nombre + ".mat";
        var m = AssetDatabase.LoadAssetAtPath<Material>(ruta);
        if (!m) { m = new Material(shader); AssetDatabase.CreateAsset(m, ruta); }
        m.shader = shader;
        m.SetTexture("_BaseMap", Textura(nombre + "_color", true, false, maximo));
        m.SetTexture("_BumpMap", Textura(nombre + "_normal", false, true, maximo));
        m.SetTexture("_Mascara", Textura(nombre + "_mascara", false, false, maximo));
        m.SetFloat("_Realce", realce);
        EditorUtility.SetDirty(m);
        return m;
    }

    // Tres mallas (hoja, manilla y marco), cada una con las submallas chapa, madera maciza y latón.
    static List<(Mesh malla, int[] materiales)> Mallas()
    {
        var salida = new List<(Mesh, int[])>();
        using var f = new BinaryReader(File.OpenRead(DIR + "mallas.bytes"));
        foreach (var nombre in new[] { "Hoja", "Manilla", "Marco" })
        {
            int nv = f.ReadInt32();
            float[] F(int cuantos) { var a = new float[cuantos]; Buffer.BlockCopy(f.ReadBytes(cuantos * 4), 0, a, 0, cuantos * 4); return a; }
            var p = F(nv * 3); var n = F(nv * 3); var uv = F(nv * 2);
            var indices = new List<int[]>(); var usados = new List<int>();
            for (int s = 0; s < 3; s++)
            {
                var a = new int[f.ReadInt32()]; Buffer.BlockCopy(f.ReadBytes(a.Length * 4), 0, a, 0, a.Length * 4);
                if (a.Length > 0) { indices.Add(a); usados.Add(s); }
            }
            var m = new Mesh { name = nombre, indexFormat = nv > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
            m.vertices = Enumerable.Range(0, nv).Select(i => new Vector3(p[i * 3], p[i * 3 + 1], p[i * 3 + 2])).ToArray();
            m.normals = Enumerable.Range(0, nv).Select(i => new Vector3(n[i * 3], n[i * 3 + 1], n[i * 3 + 2])).ToArray();
            m.uv = Enumerable.Range(0, nv).Select(i => new Vector2(uv[i * 2], uv[i * 2 + 1])).ToArray();
            m.subMeshCount = indices.Count;
            for (int s = 0; s < indices.Count; s++) m.SetTriangles(indices[s], s);
            m.RecalculateBounds();
            var ruta = DIR + nombre + ".asset";
            var hecha = AssetDatabase.LoadAssetAtPath<Mesh>(ruta);
            if (hecha) { EditorUtility.CopySerialized(m, hecha); m = hecha; }
            else AssetDatabase.CreateAsset(m, ruta);
            salida.Add((m, usados.ToArray()));
        }
        return salida;
    }

    [MenuItem("Cartografo/Mapa 22/Preparar puertas")]
    public static void Preparar()
    {
        AssetDatabase.Refresh();
        var shader = Shader.Find("BG/Puerta");
        if (!shader || ShaderUtil.ShaderHasError(shader)) throw new Exception("El sombreador de las puertas no compila");
        var mallas = Mallas();
        var laton = Material("Laton", 2048, 1f, shader);
        foreach (var variante in new[] { "Nogal", "Moho" })
        {
            float realce = variante == "Moho" ? 3.6f : 2.6f;                   // el moho está en los cuartos más apagados
            var mats = new[] { Material("Hoja_" + variante, 4096, realce, shader), Material("Madera_" + variante, 2048, realce, shader), laton };
            var antiguo = AssetDatabase.LoadAssetAtPath<GameObject>(BASE + "Puerta_" + variante + ".prefab");
            if (!antiguo) throw new Exception("Falta el prefab Puerta_" + variante);
            var go = Object.Instantiate(antiguo); go.name = "Puerta_" + variante;
            var hoja = go.transform.Find("Hoja");
            var piezas = new[] { hoja, hoja.Find("Manilla"), go.transform.Find("Marco") };
            for (int k = 0; k < 3; k++)
            {
                piezas[k].GetComponent<MeshFilter>().sharedMesh = mallas[k].malla;
                piezas[k].GetComponent<MeshRenderer>().sharedMaterials = mallas[k].materiales.Select(s => mats[s]).ToArray();
            }
            // El cerco ya viene con el ancho y el fondo del hueco del mapa (1,52 x 0,26 m).
            var cajas = piezas[2].GetComponents<BoxCollider>();
            for (int k = 0; k < 2; k++) { cajas[k].center = new Vector3((k * 2 - 1) * .7176f, 1.0625f, 0); cajas[k].size = new Vector3(.0874f, 2.125f, .259f); }
            cajas[2].center = new Vector3(0, 2.17f, 0); cajas[2].size = new Vector3(1.524f, .09f, .259f);
            PrefabUtility.SaveAsPrefabAsset(go, DIR + go.name + ".prefab");
            Object.DestroyImmediate(go);
        }
        AssetDatabase.SaveAssets();
    }
}
