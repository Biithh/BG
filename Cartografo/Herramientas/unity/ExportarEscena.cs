// Vuelca la escena montada del juego (Assets/Mapa/Mapa.unity) a ficheros que lee Herramientas/convertir_escena.py.
// Se copia a _copia_unity/Assets/Editor: nunca al proyecto original.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static class ExportarEscena
{
    static string salida;
    static readonly Dictionary<Object, int> mallas = new Dictionary<Object, int>();
    static readonly Dictionary<Object, int> materiales = new Dictionary<Object, int>();
    static readonly Dictionary<Object, string> texturas = new Dictionary<Object, string>();
    static readonly List<string> jsonMallas = new List<string>(), jsonMateriales = new List<string>(), jsonObjetos = new List<string>();

    public static void Exportar()
    {
        salida = Environment.GetEnvironmentVariable("EXPORT_DIR") ?? throw new Exception("Falta EXPORT_DIR");
        Directory.CreateDirectory(salida + "/mallas");
        Directory.CreateDirectory(salida + "/texturas");
        var escena = EditorSceneManager.OpenScene("Assets/Mapa/Mapa.unity");
        int renderers = 0, colisionadores = 0;
        foreach (var raiz in escena.GetRootGameObjects())
            foreach (var t in raiz.GetComponentsInChildren<Transform>(true))
                Objeto(t, ref renderers, ref colisionadores);
        var s = new StringBuilder("{\"renderers\":").Append(renderers).Append(",\"colisionadores\":").Append(colisionadores)
            .Append(",\"objetos\":[").Append(string.Join(",\n", jsonObjetos))
            .Append("],\"mallas\":[").Append(string.Join(",\n", jsonMallas))
            .Append("],\"materiales\":[").Append(string.Join(",\n", jsonMateriales)).Append("]}");
        File.WriteAllText(salida + "/escena.json", s.ToString());
        Debug.Log($"EXPORTADO objetos {jsonObjetos.Count} renderers {renderers} colisionadores {colisionadores} mallas {mallas.Count} materiales {materiales.Count} texturas {texturas.Count}");
    }

    static string Ruta(Transform t) => t.parent ? Ruta(t.parent) + "/" + t.name : t.name;

    static void Objeto(Transform t, ref int renderers, ref int colisionadores)
    {
        var go = t.gameObject;
        var m = t.localToWorldMatrix;
        var campos = new List<string>
        {
            "\"id\":" + go.GetInstanceID(), "\"ruta\":" + Cadena(Ruta(t)), "\"activo\":" + Si(go.activeInHierarchy),
            "\"matriz\":" + Lista(Enumerable.Range(0, 16).Select(i => m[i / 4, i % 4])),
        };
        var mr = go.GetComponent<MeshRenderer>();
        var mf = go.GetComponent<MeshFilter>();
        if (mr && mf && mf.sharedMesh)
        {
            renderers++;
            campos.Add("\"malla\":" + Malla(mf.sharedMesh));
            campos.Add("\"materiales\":" + "[" + string.Join(",", mr.sharedMaterials.Select(Material_)) + "]");
            campos.Add("\"visible\":" + Si(mr.enabled));
        }
        var cols = go.GetComponents<Collider>().Select(c =>
        {
            var d = new List<string> { "\"tipo\":" + Cadena(c.GetType().Name), "\"activo\":" + Si(c.enabled), "\"disparador\":" + Si(c.isTrigger) };
            if (c is BoxCollider b) { d.Add("\"centro\":" + V(b.center)); d.Add("\"tam\":" + V(b.size)); }
            if (c is SphereCollider e) { d.Add("\"centro\":" + V(e.center)); d.Add("\"radio\":" + N(e.radius)); }
            if (c is CapsuleCollider k) { d.Add("\"centro\":" + V(k.center)); d.Add("\"radio\":" + N(k.radius)); d.Add("\"alto\":" + N(k.height)); d.Add("\"eje\":" + k.direction); }
            if (c is MeshCollider mc && mc.sharedMesh) d.Add("\"malla\":" + Malla(mc.sharedMesh));
            return "{" + string.Join(",", d) + "}";
        }).ToList();
        colisionadores += cols.Count;
        if (cols.Count > 0) campos.Add("\"colisiones\":[" + string.Join(",", cols) + "]");
        var luz = go.GetComponent<Light>();
        if (luz)
            campos.Add("\"luz\":{\"tipo\":" + Cadena(luz.type.ToString()) + ",\"color\":" + C(luz.color) + ",\"intensidad\":" + N(luz.intensity)
                + ",\"alcance\":" + N(luz.range) + ",\"angulo\":" + N(luz.spotAngle) + ",\"anguloInterior\":" + N(luz.innerSpotAngle) + ",\"activa\":" + Si(luz.enabled) + "}");
        var audio = go.GetComponent<AudioSource>();
        if (audio && audio.clip)
            campos.Add("\"audio\":{\"clip\":" + Cadena(AssetDatabase.GetAssetPath(audio.clip)) + ",\"volumen\":" + N(audio.volume) + ",\"bucle\":" + Si(audio.loop)
                + ",\"espacial\":" + N(audio.spatialBlend) + ",\"min\":" + N(audio.minDistance) + ",\"max\":" + N(audio.maxDistance) + "}");
        var guiones = go.GetComponents<MonoBehaviour>().Where(x => x).Select(Guion).ToList();
        if (guiones.Count > 0) campos.Add("\"guiones\":[" + string.Join(",", guiones) + "]");
        jsonObjetos.Add("{" + string.Join(",", campos) + "}");
    }

    // Los campos serializados de un componente, con las referencias cambiadas por ruta de objeto o de asset.
    static string Guion(MonoBehaviour g)
    {
        var so = new SerializedObject(g);
        var p = so.GetIterator();
        var campos = new List<string>();
        for (bool entrar = true; p.NextVisible(entrar); entrar = false)
            if (p.name != "m_Script") campos.Add(Cadena(p.name) + ":" + Valor(p));
        return "{\"tipo\":" + Cadena(g.GetType().Name) + ",\"activo\":" + Si(g.enabled) + ",\"campos\":{" + string.Join(",", campos) + "}}";
    }

    static string Valor(SerializedProperty p)
    {
        if (p.isArray && p.propertyType != SerializedPropertyType.String)
            return "[" + string.Join(",", Enumerable.Range(0, p.arraySize).Select(i => Valor(p.GetArrayElementAtIndex(i)))) + "]";
        switch (p.propertyType)
        {
            case SerializedPropertyType.Integer: return p.longValue.ToString(CultureInfo.InvariantCulture);
            case SerializedPropertyType.Boolean: return Si(p.boolValue);
            case SerializedPropertyType.Float: return N(p.floatValue);
            case SerializedPropertyType.String: return Cadena(p.stringValue);
            case SerializedPropertyType.Enum: return p.intValue.ToString();
            case SerializedPropertyType.LayerMask: return p.intValue.ToString();
            case SerializedPropertyType.Color: return C(p.colorValue);
            case SerializedPropertyType.Vector2: return "[" + N(p.vector2Value.x) + "," + N(p.vector2Value.y) + "]";
            case SerializedPropertyType.Vector3: return V(p.vector3Value);
            case SerializedPropertyType.Vector4: var a = p.vector4Value; return "[" + N(a.x) + "," + N(a.y) + "," + N(a.z) + "," + N(a.w) + "]";
            case SerializedPropertyType.Bounds: var b = p.boundsValue; return "{\"centro\":" + V(b.center) + ",\"tam\":" + V(b.size) + "}";
            case SerializedPropertyType.ObjectReference:
                var o = p.objectReferenceValue;
                if (!o) return "null";
                var asset = AssetDatabase.GetAssetPath(o);
                if (o is Material mat) return "{\"material\":" + Material_(mat) + "}";
                if (o is Mesh malla) return "{\"malla\":" + Malla(malla) + "}";
                if (!string.IsNullOrEmpty(asset)) return "{\"asset\":" + Cadena(asset) + ",\"nombre\":" + Cadena(o.name) + "}";
                var go = o is Component comp ? comp.gameObject : o as GameObject;
                return go ? "{\"objeto\":" + go.GetInstanceID() + "}" : "null";
            case SerializedPropertyType.Generic:
                var campos = new List<string>();
                var fin = p.GetEndProperty();
                var h = p.Copy();
                for (bool entrar = true; h.NextVisible(entrar) && !SerializedProperty.EqualContents(h, fin); entrar = false)
                    campos.Add(Cadena(h.name) + ":" + Valor(h.Copy()));
                return "{" + string.Join(",", campos) + "}";
            default: return "null";
        }
    }

    static int Malla(Mesh m)
    {
        if (mallas.TryGetValue(m, out var n)) return n;
        n = mallas[m] = mallas.Count;
        using (var w = new BinaryWriter(File.Create($"{salida}/mallas/{n}.bin")))
        {
            var v = m.vertices; var normales = m.normals; var uv = m.uv; var color = m.colors;
            w.Write(v.Length);
            w.Write(normales.Length == v.Length); w.Write(uv.Length == v.Length); w.Write(color.Length == v.Length);
            foreach (var p in v) { w.Write(p.x); w.Write(p.y); w.Write(p.z); }
            if (normales.Length == v.Length) foreach (var p in normales) { w.Write(p.x); w.Write(p.y); w.Write(p.z); }
            if (uv.Length == v.Length) foreach (var p in uv) { w.Write(p.x); w.Write(p.y); }
            if (color.Length == v.Length) foreach (var p in color) { w.Write(p.r); w.Write(p.g); w.Write(p.b); w.Write(p.a); }
            w.Write(m.subMeshCount);
            for (int s = 0; s < m.subMeshCount; s++)
            {
                var t = m.GetTopology(s) == MeshTopology.Triangles ? m.GetTriangles(s) : new int[0];
                w.Write(t.Length);
                foreach (var i in t) w.Write(i);
            }
            // La luz horneada de las salas va en el segundo canal (tres componentes).
            var luz = new List<Vector3>(); m.GetUVs(1, luz);
            w.Write(luz.Count == v.Length);
            if (luz.Count == v.Length) foreach (var p in luz) { w.Write(p.x); w.Write(p.y); w.Write(p.z); }
        }
        jsonMallas.Add("{\"n\":" + n + ",\"nombre\":" + Cadena(m.name) + ",\"vertices\":" + m.vertexCount + ",\"sub\":" + m.subMeshCount + "}");
        return n;
    }

    static int Material_(Material m)
    {
        if (!m) return -1;
        if (materiales.TryGetValue(m, out var n)) return n;
        n = materiales[m] = materiales.Count;
        var s = m.shader;
        var props = new List<string>();
        for (int i = 0; i < ShaderUtil.GetPropertyCount(s); i++)
        {
            var nombre = ShaderUtil.GetPropertyName(s, i);
            switch (ShaderUtil.GetPropertyType(s, i))
            {
                case ShaderUtil.ShaderPropertyType.Color: props.Add(Cadena(nombre) + ":" + C(m.GetColor(nombre))); break;
                case ShaderUtil.ShaderPropertyType.Vector:
                    var a = m.GetVector(nombre); props.Add(Cadena(nombre) + ":[" + N(a.x) + "," + N(a.y) + "," + N(a.z) + "," + N(a.w) + "]"); break;
                case ShaderUtil.ShaderPropertyType.TexEnv:
                    var t = m.GetTexture(nombre);
                    if (!t) break;
                    var e = m.GetTextureScale(nombre); var o = m.GetTextureOffset(nombre);
                    props.Add(Cadena(nombre) + ":{\"textura\":" + Cadena(Textura(t)) + ",\"escala\":[" + N(e.x) + "," + N(e.y) + "],\"despl\":[" + N(o.x) + "," + N(o.y) + "]}");
                    break;
                default: props.Add(Cadena(nombre) + ":" + N(m.GetFloat(nombre))); break;
            }
        }
        jsonMateriales.Add("{\"n\":" + n + ",\"nombre\":" + Cadena(m.name) + ",\"sombreador\":" + Cadena(s.name) + ",\"cola\":" + m.renderQueue
            + ",\"claves\":[" + string.Join(",", m.shaderKeywords.Select(Cadena)) + "],\"props\":{" + string.Join(",", props) + "}}");
        return n;
    }

    // Copia el fichero de origen; las texturas generadas en memoria se leen y se guardan como PNG.
    static string Textura(Texture t)
    {
        if (texturas.TryGetValue(t, out var nombre)) return nombre;
        var ruta = AssetDatabase.GetAssetPath(t);
        var ext = Path.GetExtension(ruta).ToLowerInvariant();
        var limpio = string.Concat(t.name.Select(c => char.IsLetterOrDigit(c) ? c : '_'));
        if (ext == ".png" || ext == ".jpg" || ext == ".jpeg" || ext == ".tga" || ext == ".exr")
        {
            nombre = $"{texturas.Count:000}_{limpio}{ext}";
            File.Copy(ruta, $"{salida}/texturas/{nombre}", true);
        }
        else if (t is Texture2D t2)
        {
            nombre = $"{texturas.Count:000}_{limpio}.png";
            var rt = RenderTexture.GetTemporary(t2.width, t2.height, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
            Graphics.Blit(t2, rt);
            var antes = RenderTexture.active; RenderTexture.active = rt;
            var copia = new Texture2D(t2.width, t2.height, TextureFormat.RGBA32, false, true);
            copia.ReadPixels(new Rect(0, 0, t2.width, t2.height), 0, 0); copia.Apply();
            RenderTexture.active = antes; RenderTexture.ReleaseTemporary(rt);
            File.WriteAllBytes($"{salida}/texturas/{nombre}", copia.EncodeToPNG());
            Object.DestroyImmediate(copia);
        }
        else nombre = "";
        return texturas[t] = nombre;
    }

    static string N(float x) => float.IsNaN(x) || float.IsInfinity(x) ? "0" : x.ToString("R", CultureInfo.InvariantCulture);
    static string Si(bool b) => b ? "true" : "false";
    static string V(Vector3 v) => "[" + N(v.x) + "," + N(v.y) + "," + N(v.z) + "]";
    static string C(Color c) => "[" + N(c.r) + "," + N(c.g) + "," + N(c.b) + "," + N(c.a) + "]";
    static string Lista(IEnumerable<float> xs) => "[" + string.Join(",", xs.Select(N)) + "]";
    static string Cadena(string s)
    {
        var b = new StringBuilder("\"");
        foreach (var c in s ?? "")
            if (c == '"' || c == '\\') b.Append('\\').Append(c);
            else if (c < ' ') b.Append("\\u").Append(((int)c).ToString("x4"));
            else b.Append(c);
        return b.Append('"').ToString();
    }
}
