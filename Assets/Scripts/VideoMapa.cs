using System.IO;
using System.Reflection;
using UnityEngine;

// Graba tomas del juego manejando los mandos del jugador (Mando). Solo actúa si existe la variable
// VIDEO_MAPA (carpeta de salida); VIDEO_TOMAS es el JSON con las tomas y VIDEO_MARCHA, opcional,
// otra Marcha.bytes para ver una propuesta sin tocar la del juego. Se lanza sin ventana con
//   Unity -batchmode -projectPath . -executeMethod GrabarVideo.Ejecutar
[DefaultExecutionOrder(-200)]
public class VideoMapa : MonoBehaviour
{
    [System.Serializable] class Guion { public Toma[] tomas; }
    [System.Serializable]
    class Toma
    {
        public string nombre;
        public float x, y, z, rumbo, cabeceo = 5;
        public int n = 60;
        public bool quieto, correr, linterna, medir, atras;
        public int parar = 100000;       // cuadro en el que se suelta la tecla de andar
        public int vista;                 // 0 ojos, 1 de lado desde la derecha, -1 desde la izquierda
        public float distancia = 2.6f, altura = .95f;
    }

    static string Variable(string n) => System.Environment.GetEnvironmentVariable(n);
    static bool Pedido => !string.IsNullOrEmpty(Variable("VIDEO_MAPA"));
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Preparar() { if (Pedido) Mando.Guion = true; }
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Instalar() { if (Pedido) new GameObject("VideoMapa").AddComponent<VideoMapa>(); }

    const BindingFlags Privado = BindingFlags.NonPublic | BindingFlags.Instance;
    Toma[] tomas;
    Explorador15 ex; CharacterController body; Camera ojos, fuera;
    int toma = -1, cuadro, espera = 8, total;
    string carpeta;

    void Start()
    {
        carpeta = Variable("VIDEO_MAPA");
        Directory.CreateDirectory(carpeta);
        tomas = JsonUtility.FromJson<Guion>(File.ReadAllText(Variable("VIDEO_TOMAS"))).tomas;
        Time.captureFramerate = 30;
        Escaleras.Apagadas = Variable("VIDEO_SIN_ESCALERAS") == "1";
    }

    void Poner(string campo, object v) => typeof(Explorador15).GetField(campo, Privado).SetValue(ex, v);
    T Leer<T>(string campo) => (T)typeof(Explorador15).GetField(campo, Privado).GetValue(ex);

    bool Arrancar()
    {
        ex = FindAnyObjectByType<Explorador15>();
        var equipo = ex ? ex.GetComponent<Equipo15>() : null;
        if (!equipo || !equipo.hombre) return false;
        body = ex.GetComponent<CharacterController>();
        ojos = ex.GetComponentInChildren<Camera>();
        fuera = GameObject.Find("Vista del explorador").GetComponent<Camera>();
        ex.GetComponentInChildren<SkinnedMeshRenderer>().forceMatrixRecalculationPerRender = true;
        var marcha = Variable("VIDEO_MARCHA");
        if (!string.IsNullOrEmpty(marcha))
        {
            var clip = typeof(HombreBG).GetNestedType("Clip", BindingFlags.NonPublic);
            float Constante(string n) => (float)typeof(HombreBG).GetField(n, BindingFlags.NonPublic | BindingFlags.Static).GetRawConstantValue();
            using var r = new BinaryReader(File.OpenRead(marcha));
            foreach (var (campo, cuello) in new[] { ("andar", "CuelloZ"), ("correr", "CuelloZ"), ("agachado", "CuelloBajoZ") })
                typeof(HombreBG).GetField(campo, Privado).SetValue(equipo.hombre, System.Activator.CreateInstance(clip, r, Constante(cuello)));
        }
        return true;
    }

    void Colocar(Toma t)
    {
        ex.GetComponent<Equipo15>().Reiniciar(); ex.linterna.enabled = false;
        body.enabled = false;
        ex.transform.SetPositionAndRotation(new Vector3(t.x, t.y, t.z), Quaternion.Euler(0, t.rumbo, 0));
        body.enabled = true;
        Physics.SyncTransforms();
        body.Move(Vector3.down * .2f);
        Poner("tilt", t.cabeceo); Poner("estamina", 1f); Poner("cansado", false); Poner("ojos", 1.61f); Poner("cycle", 0f);
        ojos.transform.localPosition = Vector3.up * 1.61f;
        ojos.transform.localRotation = Quaternion.Euler(t.cabeceo, 0, 0);
    }

    void Capturar(Toma t)
    {
        var cam = ojos;
        if (t.vista != 0)
        {
            cam = fuera;
            var centro = ex.transform.position + Vector3.up * (t.altura + ex.GetComponent<Equipo15>().hombre.Alisado);
            var v = ex.transform.right * (t.distancia * t.vista);
            cam.transform.SetPositionAndRotation(centro + v, Quaternion.LookRotation(-v));
            cam.fieldOfView = 44;
            cam.nearClipPlane = Mathf.Max(.05f, t.distancia - .65f);   // si hay una pared en medio, se corta
        }
        int ancho = t.vista == 0 ? 960 : 720;
        var rt = RenderTexture.GetTemporary(ancho, 540, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        var previo = RenderTexture.active;
        cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
        var tex = new Texture2D(ancho, 540, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, ancho, 540), 0, 0); tex.Apply();
        RenderTexture.active = previo; cam.targetTexture = null; RenderTexture.ReleaseTemporary(rt);
        File.WriteAllBytes(Path.Combine(carpeta, $"{t.nombre}_{cuadro:000}.png"), tex.EncodeToPNG());
        if (t.medir) Medir();
        Destroy(tex);
    }

    // Altura de cada suela (tobillo y punta del pie) sobre lo que tiene debajo, en centímetros.
    void Medir()
    {
        var h = ex.GetComponent<Equipo15>().hombre;
        var texto = "VIDEO pie " + cuadro;
        foreach (int i in new[] { 3, 7 })
        {
            var tobillo = ex.transform.TransformPoint(h.Punto(i));
            var punta = ex.transform.TransformPoint(h.Punto(i + 1));
            float Sobre(Vector3 p) => Physics.Raycast(p + Vector3.up * .3f, Vector3.down, out var r, 1.5f) ? (p.y - r.point.y) * 100 : 999;
            texto += $" | tobillo {Sobre(tobillo):0} punta {Sobre(punta):0}";
        }
        Debug.Log(texto);
        // Trayectorias en el mundo (avance y altura, en metros) para ver tirones en cuerpo y pies.
        var cad = System.FormattableString.Invariant($"VIDEO cad {tomas[toma].nombre} {cuadro} capsula {ex.transform.position.x:0.000} {ex.transform.position.y:0.000}");
        var mira = ojos.transform.position;
        cad += System.FormattableString.Invariant($" ojos {mira.x:0.000} {mira.y:0.000}");
        foreach (var (n, i) in new[] { ("cadera", 0), ("cabeza", 17), ("rodI", 2), ("tobI", 3), ("rodD", 6), ("tobD", 7) })
        {
            var q = ex.transform.TransformPoint(h.Punto(i));
            cad += System.FormattableString.Invariant($" {n} {q.x:0.000} {q.y:0.000}");
        }
        float Estirada(int m) => Vector3.Distance(h.Punto(m), h.Punto(m + 2)) / (Vector3.Distance(h.Punto(m), h.Punto(m + 1)) + Vector3.Distance(h.Punto(m + 1), h.Punto(m + 2)));
        Debug.Log(cad + System.FormattableString.Invariant($" extI {Estirada(1):0.000} extD {Estirada(5):0.000}"));
    }

    // Va antes que el jugador: primero se guarda el cuadro que quedó montado y luego se pulsan las teclas.
    void Update()
    {
        if (++total > 3000) { Salir(1); return; }
        Mando.Abajo.Clear(); Mando.Ahora.Clear(); Mando.Giro = Vector2.zero;
        if (espera > 0) { espera--; return; }
        if (!ex && !Arrancar()) return;
        if (toma >= 0 && cuadro >= 0) Capturar(tomas[toma]);
        if (toma < 0 || ++cuadro >= tomas[toma].n)
        {
            if (toma >= 0) Debug.Log($"VIDEO toma {tomas[toma].nombre} fin en {ex.transform.position} rechazo '{ex.Rechazo}'");
            if (++toma >= tomas.Length) { Salir(0); return; }
            Colocar(tomas[toma]);
            cuadro = tomas[toma].linterna ? -45 : -14;     // para que el cuerpo se asiente y la linterna salga
        }
        var t = tomas[toma];
        if (t.vista != 0) Mando.Abajo.Add(KeyCode.V);
        if (t.linterna && cuadro == -44) Mando.Ahora.Add(KeyCode.F);
        if (t.quieto || cuadro < -12 || cuadro >= t.parar) return;
        Mando.Abajo.Add(t.atras ? KeyCode.S : KeyCode.W);
        if (t.correr) Mando.Abajo.Add(KeyCode.LeftShift);
    }

    void Salir(int codigo)
    {
        Debug.Log("VIDEO terminado " + codigo);
#if UNITY_EDITOR
        UnityEditor.EditorApplication.Exit(codigo);
#else
        Application.Quit(codigo);
#endif
        enabled = false;
    }
}
