using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

// Solo con el argumento -pruebaAtrezo: colisiones y coste del atrezo del Nivel 0 en el ejecutable.
public class PruebaAtrezo : MonoBehaviour
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Iniciar() { if (Array.IndexOf(Environment.GetCommandLineArgs(), "-pruebaAtrezo") >= 0) new GameObject("PruebaAtrezo").AddComponent<PruebaAtrezo>(); }
    IEnumerator Start()
    {
        Application.runInBackground = true; yield return new WaitForSecondsRealtime(2);
        var jug = FindFirstObjectByType<Explorador15>(); var cc = jug.GetComponent<CharacterController>(); jug.enabled = false; Time.timeScale = 1; QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;
        var raiz = GameObject.Find("Atrezo15"); var ojos = jug.GetComponentInChildren<Camera>();
        foreach (var b in raiz.GetComponentsInChildren<BoxCollider>())
        {
            string res = "SIN ACCESO"; var c = b.bounds.center;
            foreach (var d in new[] { Vector3.forward, Vector3.back, Vector3.left, Vector3.right })
            {
                var p = new Vector3(c.x, .08f, c.z) + d * (Vector3.Scale(b.bounds.extents, d).magnitude + .8f);
                if (Physics.CheckCapsule(p + Vector3.up * .4f, p + Vector3.up * 1.5f, .3f) || Physics.Linecast(p + Vector3.up * c.y, b.ClosestPoint(p + Vector3.up * c.y) + d * .02f)) continue;
                cc.enabled = false; jug.transform.position = p; cc.enabled = true; Physics.SyncTransforms();
                for (int i = 0; i < 80; i++) cc.Move(-d * .025f + Vector3.down * .02f);
                var q = jug.transform.position; float hueco = Vector3.Dot(q - c, d) - Vector3.Scale(b.bounds.extents, d).magnitude;
                res = (hueco > .2f ? "OK" : "ATRAVIESA") + " hueco " + hueco.ToString("0.00") + " altura " + q.y.ToString("0.00"); break;
            }
            Debug.Log("PRUEBA " + b.name + " " + res);
        }
        // Rondas alternas mirando a la sala grande, con y sin atrezo.
        cc.enabled = false; jug.transform.position = new Vector3(42, .08f, 22); jug.transform.rotation = Quaternion.LookRotation(new Vector3(1, 0, 2)); ojos.transform.localRotation = Quaternion.identity;
        yield return new WaitForSecondsRealtime(1); ScreenCapture.CaptureScreenshot(System.IO.Path.Combine(Application.dataPath, "../Atrezo_ejecutable.png")); yield return new WaitForSecondsRealtime(1);
        for (int r = 0; r < 3; r++) foreach (bool con in new[] { true, false })
        {
            raiz.SetActive(con); yield return new WaitForSecondsRealtime(.5f);
            var t = new List<float>(); float fin = Time.realtimeSinceStartup + 2; while (Time.realtimeSinceStartup < fin) { yield return null; t.Add(Time.unscaledDeltaTime * 1000); }
            t.Sort(); Debug.Log("PRUEBA " + (con ? "con" : "sin") + " atrezo: mediana " + t[t.Count / 2].ToString("0.00") + " ms, p99 " + t[t.Count * 99 / 100].ToString("0.00") + " ms");
        }
        Application.Quit();
    }
}
