using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

// Prueba en el ejecutable (-pruebaMapa22): sale de la Sala 0 y anda, con los mandos del jugador, cada
// recorrido del mapa abriendo las puertas; se mete en la piscina honda y sale nadando; mide el tiempo por
// fotograma y guarda capturas del motor. M22_JSON = ruta de mapa22.json; M22_CAPTURAS = carpeta.
public class PruebaMapa22 : MonoBehaviour
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Instalar()
    {
        if (Array.IndexOf(Environment.GetCommandLineArgs(), "-pruebaMapa22") >= 0 && FindAnyObjectByType<Mapa22>())
            new GameObject("PruebaMapa22").AddComponent<PruebaMapa22>();
    }

    [Serializable] class Punto { public float x, y, z; }
    [Serializable] class Ruta { public string n; public float[] p; }
    [Serializable] class Vista { public string n; public float[] ojo, mira; }
    [Serializable] class Nivel { public Ruta[] rutas; public Vista[] vistas; public Punto[] vado; }

    Explorador15 ex; CharacterController body; Camera cam; string carpeta; Puerta15[] puertas;

    void Mover(Vector3 p, float rumbo, float cabeceo = 4)
    {
        body.enabled = false; ex.transform.SetPositionAndRotation(p, Quaternion.Euler(0, rumbo, 0)); body.enabled = true;
        // El jugador rehace la rotación de la cámara en cada fotograma a partir de su cabeceo.
        typeof(Explorador15).GetField("tilt", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(ex, cabeceo);
        cam.transform.localRotation = Quaternion.Euler(cabeceo, 0, 0);
        Physics.SyncTransforms();
    }

    void Foto(string nombre)
    {
        var rt = RenderTexture.GetTemporary(1600, 900, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        var previo = RenderTexture.active;
        cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
        var tex = new Texture2D(1600, 900, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, 1600, 900), 0, 0); tex.Apply();
        RenderTexture.active = previo; cam.targetTexture = null; RenderTexture.ReleaseTemporary(rt);
        File.WriteAllBytes(Path.Combine(carpeta, nombre + ".png"), tex.EncodeToPNG()); Destroy(tex);
    }

    void Reanudar() => typeof(Explorador15).GetMethod("Pause", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(ex, new object[] { false });

    static float Plano(Vector3 a, Vector3 b) { a.y = b.y = 0; return Vector3.Distance(a, b); }

    // Lleva al jugador hasta 'meta' pulsando W; abre la puerta que se le ponga delante. Devuelve si llegó.
    IEnumerator Andar(Vector3 meta, float cerca, Action<bool> fin)
    {
        float mejor = Plano(ex.transform.position, meta), desde = Time.time, limite = Time.time + 4 + mejor;
        while (Plano(ex.transform.position, meta) > cerca)
        {
            var d = meta - ex.transform.position;
            ex.transform.rotation = Quaternion.Euler(0, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, 0);
            Mando.Abajo.Add(KeyCode.W);
            yield return null;
            float queda = Plano(ex.transform.position, meta);
            if (queda < mejor - .12f) { mejor = queda; desde = Time.time; }
            if (Time.time - desde > .7f)
            {
                foreach (var p in puertas)
                    if (!p.Abierta && !p.EnMovimiento && Plano(p.Centro, ex.transform.position) < 1.9f && Mathf.Abs(p.Centro.y - ex.transform.position.y - 1) < 1.5f)
                        p.Accionar(ex.transform.position);
                desde = Time.time;
            }
            if (Time.time > limite) { Mando.Abajo.Clear(); fin(false); yield break; }
        }
        Mando.Abajo.Clear();
        fin(true);
    }

    IEnumerator Start()
    {
        Application.runInBackground = true;
        QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;
        carpeta = Environment.GetEnvironmentVariable("M22_CAPTURAS") ?? Application.persistentDataPath;
        Directory.CreateDirectory(carpeta);
        var nivel = JsonUtility.FromJson<Nivel>(File.ReadAllText(Environment.GetEnvironmentVariable("M22_JSON")));
        ex = FindAnyObjectByType<Explorador15>(); body = ex.GetComponent<CharacterController>(); cam = ex.GetComponentInChildren<Camera>();
        puertas = FindObjectsByType<Puerta15>(FindObjectsSortMode.None);
        for (int i = 0; i < 30; i++) yield return null;
        Reanudar();
        for (int i = 0; i < 10; i++) yield return null;
        var inicio = ex.transform.position;
        Foto("00_inicio");

        // 1. Recorridos a pie desde la base.
        Mando.Guion = true;
        var argumentos = Environment.GetCommandLineArgs();
        if (Array.IndexOf(argumentos, "-sinRecorridos") < 0)
        {
            // Avanzar con pasos de 1/60 s en las pruebas sin ventana.
            bool fijo = Array.IndexOf(argumentos, "-pasoFijoMapa") >= 0;
            if (fijo) Time.captureFramerate = 180;
            Time.timeScale = 3;
            foreach (var ruta in nivel.rutas)
            {
                Reanudar();
                var q = new List<Vector3>();
                for (int i = 0; i + 2 < ruta.p.Length; i += 3) q.Add(new Vector3(ruta.p[i], ruta.p[i + 1], ruta.p[i + 2]));
                Mover(q[0] + Vector3.up * .08f, 0);
                yield return null;
                int fallos = 0; float bajo = 0, largo = 0; string donde = "";
                for (int i = 1; i < q.Count && fallos < 12; i++)
                {
                    bool llego = false;
                    yield return Andar(q[i], .45f, r => llego = r);
                    largo += Plano(q[i - 1], q[i]);
                    bajo = Mathf.Min(bajo, ex.transform.position.y);
                    if (!llego)
                    {
                        fallos++; donde += $" [{ex.transform.position.x:0.0},{ex.transform.position.y:0.0},{ex.transform.position.z:0.0} -> {q[i].x:0.0},{q[i].y:0.0},{q[i].z:0.0}]";
                        Mover(q[i] + Vector3.up * .1f, ex.transform.eulerAngles.y);
                    }
                }
                Debug.Log($"MAPA22 recorrido {ruta.n}: {largo:0} m, atascos {fallos}, punto más bajo {bajo:0.00}{donde}");
                if (ruta.n == "CuartoAlto" || ruta.n == "Observatorio")
                {
                    float cima = ex.transform.position.y;
                    bool regreso = fallos == 0 && Mathf.Abs(cima - q[q.Count - 1].y) < .20f;
                    for (int i = q.Count - 2; i >= 0 && regreso; i--)
                        yield return Andar(q[i], .45f, ok => regreso = ok);
                    regreso &= Mathf.Abs(ex.transform.position.y - q[0].y) < .20f;
                    Debug.Log($"MAPA22 escalera {ruta.n} llegada {cima:0.00} regreso {regreso} final {ex.transform.position}");
                }
                foreach (var p in puertas) p.Restablecer();
            }
            Time.timeScale = 1;
            if (fijo) Time.captureFramerate = 60;
        }

        // 2. Piscina honda: caer, flotar y salir nadando por el vado.
        var vado = new List<Vector3>();
        foreach (var v in nivel.vado) vado.Add(new Vector3(v.x, v.y, v.z));
        Reanudar();
        Mover(vado[0] + Vector3.up * 1.2f, 90, 8);
        for (float t = 0; t < 4; t += Time.deltaTime) yield return null;
        Debug.Log($"MAPA22 nadando: pies a {ex.transform.position.y:0.00}, hundido {ex.Hundido():0.00} m, ojos a {cam.transform.position.y - ex.transform.position.y - ex.Hundido():0.00} m sobre el agua");
        Foto("01_nadando");
        int atascos = 0;
        for (int i = 1; i < vado.Count; i++) { bool llego = false; yield return Andar(vado[i], .5f, r => llego = r); if (!llego) atascos++; }
        Debug.Log($"MAPA22 salida del agua: atascos {atascos}, hundido {ex.Hundido():0.00}, pies a {ex.transform.position.y:0.00}");
        Foto("02_fuera_del_agua");

        // 3. La tecla R devuelve a la base.
        Mando.Ahora.Add(KeyCode.R); yield return null; Mando.Ahora.Clear(); yield return null;
        Debug.Log($"MAPA22 reinicio: a {Vector3.Distance(ex.transform.position, inicio):0.00} m del punto de salida");

        if (Array.IndexOf(argumentos, "-pasoFijoMapa") >= 0) Time.captureFramerate = 0;
        // 4. Rendimiento y capturas donde se tomaron los renders.
        foreach (var vista in nivel.vistas)
        {
            Reanudar();
            var ojo = new Vector3(vista.ojo[0], vista.ojo[1], vista.ojo[2]);
            var mira = new Vector3(vista.mira[0], vista.mira[1], vista.mira[2]);
            var d = mira - ojo;
            var suelo = Physics.Raycast(ojo, Vector3.down, out var golpe, 8) ? golpe.point : ojo + Vector3.down * 1.61f;
            Mover(suelo + Vector3.up * .06f, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, -Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg);
            for (int i = 0; i < 60; i++) yield return null;
            float t0 = Time.realtimeSinceStartup, peor = 0;
            for (int i = 0; i < 240; i++) { yield return null; peor = Mathf.Max(peor, Time.unscaledDeltaTime); }
            Debug.Log($"MAPA22 {vista.n}: {(Time.realtimeSinceStartup - t0) / .24f:0.00} ms por fotograma (peor {peor * 1000:0.0}) a {Screen.width}x{Screen.height}");
            Foto(vista.n);
        }
        // 5. Linterna con la tecla F, donde haya una lámpara rota.
        Mando.Ahora.Add(KeyCode.F); yield return null; Mando.Ahora.Clear();
        yield return new WaitForSeconds(4);
        Debug.Log($"MAPA22 linterna encendida {ex.linterna.enabled}, intensidad {ex.linterna.intensity:0.0}");
        Foto("90_linterna");
        Debug.Log("MAPA22 prueba terminada");
        Application.Quit();
    }
}
