using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

// Panel de pruebas: F9 abre a la derecha la lista de niveles; cada uno despliega sus lugares y un
// clic lleva allí, para revisar el mapa sin tener que ir andando. Los lugares los calcula
// Assets/Editor/PanelMontaje.cs al montar el mapa.
public sealed class PanelTP : MonoBehaviour
{
    [Serializable] public class Lugar { public string nivel, grupo, nombre; public Vector3 pie; public float rumbo, cabeceo; }
    public Lugar[] lugares;

    const float Ancho = 380;
    Explorador15 jugador;
    Verticalidad[] salas;
    bool abierto;
    readonly HashSet<string> desplegados = new HashSet<string>();
    Vector2 rodado;
    Lugar actual;
    float avisoHasta;
    GUIStyle titulo, nivel, grupo, boton, pequeno;

    void Start()
    {
        jugador = FindAnyObjectByType<Explorador15>();
        salas = FindObjectsByType<Verticalidad>(FindObjectsSortMode.None);
        var args = Environment.GetCommandLineArgs();
        int i = Array.IndexOf(args, "-panel");
        if (i >= 0 && i + 1 < args.Length) StartCoroutine(Probar(args[i + 1]));
    }

    void Update()
    {
        if (System.Array.Exists(salas, s => s.Cayendo)) { if (abierto) Cerrar(); return; }     // muriendo no hay atajos
        if (Mando.Pulsada(KeyCode.F9)) { if (abierto) Cerrar(); else Abrir(); }
        else if (abierto && Mando.Pulsada(KeyCode.Escape)) Cerrar();
    }

    void LateUpdate()
    {
        if (abierto) { Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }
    }

    void Abrir() { abierto = true; jugador.Panel(true); }
    void Cerrar() { abierto = false; jugador.Panel(false); }

    void Ir(Lugar l)
    {
        Cerrar();
        jugador.Trasladar(l.pie + Vector3.up * .05f, l.rumbo);
        jugador.Inclinar(l.cabeceo);
        actual = l; avisoHasta = Time.unscaledTime + 4;
    }

    static string Nombre(Lugar l) => $"{l.nivel}  ·  {l.grupo}  ·  {l.nombre}";

    void Estilos()
    {
        if (titulo != null) return;
        titulo = new GUIStyle(GUI.skin.label) { fontSize = 19, fontStyle = FontStyle.Bold };
        nivel = new GUIStyle(GUI.skin.label) { fontSize = 16, fontStyle = FontStyle.Bold };
        nivel.normal.textColor = new Color(1, .86f, .45f);
        grupo = new GUIStyle(GUI.skin.button) { fontSize = 15, alignment = TextAnchor.MiddleLeft };
        boton = new GUIStyle(GUI.skin.button) { fontSize = 14, alignment = TextAnchor.MiddleLeft };
        pequeno = new GUIStyle(GUI.skin.label) { fontSize = 13, wordWrap = true };
    }

    void OnGUI()
    {
        Estilos();
        float escala = Mathf.Max(.6f, Screen.height / 1009f);
        GUI.matrix = Matrix4x4.Scale(new Vector3(escala, escala, 1));
        GUI.depth = -900;
        float ancho = Screen.width / escala, alto = Screen.height / escala;
        if (!abierto)
        {
            if (actual != null && Time.unscaledTime < avisoHasta)
                GUI.Label(new Rect(16, 12, 700, 26), Nombre(actual), nivel);
            return;
        }
        var caja = new Rect(ancho - Ancho - 10, 10, Ancho, alto - 20);
        GUI.Box(caja, GUIContent.none); GUI.Box(caja, GUIContent.none);     // dos veces: fondo más opaco
        GUILayout.BeginArea(new Rect(caja.x + 12, caja.y + 8, caja.width - 20, caja.height - 16));
        GUILayout.Label("Ir a un lugar", titulo);
        GUILayout.Label("F9 o Esc cierran. Al pulsar un lugar apareces allí.", pequeno);
        if (actual != null) GUILayout.Label("Último: " + Nombre(actual), pequeno);
        rodado = GUILayout.BeginScrollView(rodado);
        foreach (var n in lugares.Select(l => l.nivel).Distinct())
        {
            GUILayout.Space(8);
            GUILayout.Label(n.ToUpperInvariant(), nivel);
            foreach (var g in lugares.Where(l => l.nivel == n).GroupBy(l => l.grupo))
            {
                string clave = n + "/" + g.Key;
                bool visto = desplegados.Contains(clave);
                if (GUILayout.Button($"{(visto ? "▼" : "►")}  {g.Key}   ({g.Count()})", grupo, GUILayout.Height(28)))
                { if (visto) desplegados.Remove(clave); else desplegados.Add(clave); }
                if (!visto) continue;
                foreach (var l in g)
                {
                    GUILayout.BeginHorizontal();
                    GUILayout.Space(22);
                    if (GUILayout.Button(l.nombre, boton, GUILayout.Height(24))) Ir(l);
                    GUILayout.EndHorizontal();
                }
            }
        }
        GUILayout.EndScrollView();
        GUILayout.EndArea();
    }

    // Autoprueba con el juego en marcha: fotografía el panel y visita todos los lugares.
    IEnumerator Probar(string carpeta)
    {
        System.IO.Directory.CreateDirectory(carpeta);
        yield return new WaitForSeconds(3);
        QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;   // para medir sin tope
        Application.runInBackground = true;                                   // que no se pare al cambiar de ventana
        Abrir();
        desplegados.Add("Base/Sala 0");
        desplegados.Add("El Atrio/Arriba: habitaciones");
        yield return new WaitForSeconds(.5f);
        ScreenCapture.CaptureScreenshot(carpeta + "/panel.png");
        yield return new WaitForSeconds(.5f);
        Cerrar();
        // -solo "texto;texto": visita solo los lugares cuyo nombre lleve alguno (para pruebas cortas)
        var args = Environment.GetCommandLineArgs();
        int s = Array.IndexOf(args, "-solo");
        var solo = s >= 0 && s + 1 < args.Length ? args[s + 1].Split(';') : null;
        int mal = 0, visitados = 0;
        for (int k = 0; k < lugares.Length; k++)
        {
            var l = lugares[k];
            if (solo != null && !Array.Exists(solo, t => Nombre(l).Contains(t))) continue;
            visitados++;
            Ir(l);
            yield return new WaitForSeconds(.45f);
            var d = jugador.transform.position - l.pie;
            if (new Vector2(d.x, d.z).magnitude > .4f || Mathf.Abs(d.y) > .45f)
            {
                mal++;
                Debug.Log($"PANELJUEGO mal {Nombre(l)}: queda en {jugador.transform.position:F1}, se pedía {l.pie:F1}");
            }
            avisoHasta = 0;
            float tiempo = 0;
            for (int f = 0; f < 40; f++) { yield return null; tiempo += Time.unscaledDeltaTime; }
            Debug.Log($"PANELFPS {40 / tiempo:F0} {Nombre(l)}");
            ScreenCapture.CaptureScreenshot($"{carpeta}/{k:D3}.png");
            yield return null;
            jugador.linterna.enabled = true;            // para distinguir lo oscuro de una cámara metida en un muro
            yield return null; yield return null;
            ScreenCapture.CaptureScreenshot($"{carpeta}/luz{k:D3}.png");
            yield return null;
            jugador.linterna.enabled = false;
        }
        Debug.Log($"PANELJUEGO {visitados} de {lugares.Length} lugares, {mal} mal");
        Application.Quit();
    }
}
