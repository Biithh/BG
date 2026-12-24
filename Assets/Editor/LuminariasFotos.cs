using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

// Fotos en el motor de las luminarias, para compararlas con los renders. LUM_CAPTURAS = carpeta.
public static class LuminariasFotos
{
    public static void Capturar()
    {
        EditorSceneManager.OpenScene("Assets/Mapa/Mapa.unity");
        var mapa = Object.FindFirstObjectByType<Mapa22>();
        typeof(Mapa22).GetMethod("Awake", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(mapa, null);
        var cam = Object.FindFirstObjectByType<Explorador15>().GetComponentInChildren<Camera>();
        cam.useOcclusionCulling = false;
        var carpeta = Environment.GetEnvironmentVariable("LUM_CAPTURAS") ?? "Capturas";
        Directory.CreateDirectory(carpeta);
        Physics.SyncTransforms();
        var luminarias = GameObject.Find("Mapa22").transform.Find("Luminarias").Cast<Transform>().ToArray();
        string Clave(Transform t) => t.GetComponent<MeshRenderer>().sharedMaterial.name;

        void Foto(string nombre, Transform l, Vector3 desde, float campo, float fase = float.NaN)
        {
            var p = l.position;
            cam.transform.position = p + desde; cam.transform.rotation = Quaternion.LookRotation(-desde); cam.fieldOfView = campo;
            // el grupo A empieza a fallar en t = 14 y el B en t = 8 (periodos 24 y 31, desfases 0 y 13)
            float inicio = Clave(l).Split('_')[2] == "2" ? 8 : 14;
            mapa.adelanto = float.IsNaN(fase) ? -Time.time : inicio + fase - Time.time;
            mapa.Globales(null);
            var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            cam.targetTexture = rt; cam.Render(); cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); tex.Apply();
            File.WriteAllBytes($"{carpeta}/{nombre}.png", tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null;
            Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
            Debug.Log($"LUMFOTO {nombre} {l.name} {Clave(l)} {p}");
        }

        // La primera de cada tipo que tenga sitio libre debajo para la cámara.
        (Transform, Vector3) Buscar(Func<string, bool> vale, Vector3 desde)
        {
            foreach (var l in luminarias.Where(t => vale(Clave(t)) && t.localScale.x > .9f))
                foreach (var giro in new[] { 0, 90, 180, 270 })
                {
                    var d = Quaternion.Euler(0, giro, 0) * desde;
                    var a = l.position + Vector3.down * .25f;
                    if (!Physics.Linecast(a, l.position + d) && !Physics.CheckSphere(l.position + d, .25f)
                        && Physics.Raycast(l.position + d, Vector3.down, 2.5f)) return (l, d);
                }
            throw new Exception("No hay sitio para fotografiar");
        }

        var (entera, d1) = Buscar(c => c.StartsWith("L_0000_0"), new Vector3(.45f, -1.15f, -1.05f));
        Foto("1_encendida", entera, d1, 55);
        Foto("2_cerca", entera, d1 * .5f, 55);
        var (lejana, d4) = Buscar(c => c.StartsWith("L_0000_0"), new Vector3(1.6f, -1.15f, -3.2f));
        Foto("3_distancia", lejana, d4, 69);
        var (falla, d2) = Buscar(c => c.StartsWith("L_0000_1") || c.Contains("_1_0"), new Vector3(.45f, -1.15f, -1.05f));
        Foto("4_falla", falla, d2, 55, .6f);
        Foto("5_apagandose", falla, d2, 55, 3.6f);
        Foto("6_resplandor", falla, d2, 55, 5.0f);
        var (rota, d3) = Buscar(c => c.EndsWith("_1") && c.StartsWith("L_"), new Vector3(.45f, -1.2f, -1.2f));
        Foto("7_rota", rota, d3, 60);
    }
}
