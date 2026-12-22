using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

// Solo con el argumento -pruebaMesa: colisión, vista del jugador y coste de la mesa de la Sala 0 en el ejecutable.
public class PruebaMesa : MonoBehaviour
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Iniciar() { if (Array.IndexOf(Environment.GetCommandLineArgs(), "-pruebaMesa") >= 0) new GameObject("PruebaMesa").AddComponent<PruebaMesa>(); }

    IEnumerator Start()
    {
        Application.runInBackground = true;
        yield return new WaitForSecondsRealtime(2);
        var desplazamiento = GameObject.Find("Sala0").transform.position;
        var jug = FindFirstObjectByType<Explorador15>(); var cuerpo = jug.GetComponent<CharacterController>(); jug.enabled = false; Time.timeScale = 1;
        QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;
        // Empujar 3 m contra la mesa desde delante y desde el lateral.
        foreach (var (n, p, d) in new[] { ("frente", new Vector3(39.4f, .1f, -4.3f), Vector3.right), ("cajonera", new Vector3(39.4f, .1f, -5f), Vector3.right), ("lateral", new Vector3(41.5f, .1f, -6.6f), Vector3.forward) })
        {
            cuerpo.enabled = false; jug.transform.position = p + desplazamiento; cuerpo.enabled = true; Physics.SyncTransforms();
            for (int i = 0; i < 100; i++) cuerpo.Move(d * .03f + Vector3.down * .02f);
            Debug.Log("PRUEBAMESA " + n + " " + p.ToString("0.00") + " -> " + jug.transform.position.ToString("0.00"));
        }
        cuerpo.enabled = false; jug.transform.position = desplazamiento + new Vector3(39.6f, .08f, -4.5f); jug.transform.rotation = Quaternion.LookRotation(Vector3.right);
        var ojos = jug.GetComponentInChildren<Camera>(); ojos.transform.localRotation = Quaternion.Euler(21, 0, 0);
        yield return new WaitForSecondsRealtime(1);
        ScreenCapture.CaptureScreenshot(System.IO.Path.Combine(Application.dataPath, "../Mesa_ejecutable.png"));
        yield return new WaitForSecondsRealtime(1);
        var piezas = new List<GameObject>(); foreach (var n in new[] { "Mesa", "Sala0_Flexo", "Sala0_ReflejosMesa" }) { var g = GameObject.Find(n); if (g) piezas.Add(g); else Debug.LogWarning("PRUEBAMESA falta " + n); }
        // Rondas alternas para que una deriva del equipo no favorezca a ninguna.
        for (int ronda = 0; ronda < 3; ronda++) foreach (bool con in new[] { true, false })
        {
            foreach (var g in piezas) g.SetActive(con);
            yield return new WaitForSecondsRealtime(.7f);
            var t = new List<float>(); float fin = Time.realtimeSinceStartup + 3; while (Time.realtimeSinceStartup < fin) { yield return null; t.Add(Time.unscaledDeltaTime * 1000); }
            t.Sort(); Debug.Log("PRUEBAMESA " + (con ? "con" : "sin") + " mesa: mediana " + t[t.Count / 2].ToString("0.00") + " ms, p99 " + t[t.Count * 99 / 100].ToString("0.00") + " ms, " + Screen.width + "x" + Screen.height);
        }
        Application.Quit();
    }
}
