using System.Collections;
using System.IO;
using UnityEngine;

// Prueba en el ejecutable (-pruebaNivel0): anda en línea recta los 150 m hasta volver al inicio,
// mide el tiempo por fotograma en varios puntos y guarda capturas del motor.
public class PruebaNivel0 : MonoBehaviour
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Instalar()
    {
        if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-pruebaNivel0") >= 0 && FindAnyObjectByType<Laberinto>())
            new GameObject("PruebaNivel0").AddComponent<PruebaNivel0>();
    }

    Explorador15 ex; CharacterController body; Camera cam; Laberinto lab; string carpeta;

    void Mover(Vector3 p, float rumbo, float cabeceo = 4)
    {
        body.enabled = false; ex.transform.SetPositionAndRotation(p, Quaternion.Euler(0, rumbo, 0)); body.enabled = true;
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

    // Sin foco la ventana pone el juego en pausa y el cuerpo deja de animarse.
    void Reanudar() => typeof(Explorador15).GetMethod("Pause", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(ex, new object[] { false });

    IEnumerator Start()
    {
        Application.runInBackground = true;
        QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;
        carpeta = System.Environment.GetEnvironmentVariable("NIVEL0_CAPTURAS") ?? Application.persistentDataPath;
        Directory.CreateDirectory(carpeta);
        ex = FindAnyObjectByType<Explorador15>(); body = ex.GetComponent<CharacterController>(); cam = ex.GetComponentInChildren<Camera>(); lab = Laberinto.Actual;
        for (int i = 0; i < 30; i++) yield return null;
        Reanudar();
        for (int i = 0; i < 10; i++) yield return null;

        // Plano -> mundo.
        Vector3 U(float x, float y) => new Vector3(x + lab.origen.x, .06f, y + lab.origen.y);
        Foto("00_inicio");

        // Andar en línea recta por el pasillo de la puerta, sin tocar nada más que el mando de avance.
        var salida = U(60, 29);
        Mover(salida, 90);
        for (int i = 0; i < 20; i++) yield return null;
        Foto("01_recta_salida");
        float andado = 0; bool saltado = false; int atascos = 0; float maxDesvio = 0;
        while (andado < lab.periodo && atascos < 40)
        {
            var antes = ex.transform.position;
            body.Move(new Vector3(.25f, -.05f, 0));
            yield return null;
            var d = ex.transform.position - antes;
            if (d.x < -100)
            {
                saltado = true; d.x += lab.periodo;
                // El mismo fotograma del salto, mirando al suelo (donde se vería el cuerpo estirado).
                cam.transform.localRotation = Quaternion.Euler(45, 0, 0);
                yield return new WaitForEndOfFrame();
                Foto("02_salto");
                cam.transform.localRotation = Quaternion.Euler(4, 0, 0);
            }
            andado += d.x; atascos = d.x < .05f ? atascos + 1 : 0;
            maxDesvio = Mathf.Max(maxDesvio, Mathf.Abs(ex.transform.position.z - salida.z));
        }
        var fin = lab.Cercano(ex.transform.position, salida) - salida;
        for (int i = 0; i < 10; i++) yield return null;
        Foto("02_recta_vuelta");
        Debug.Log($"NIVEL0 vuelta: andados {andado:0.0} m, salto de mapa {saltado}, atascos {atascos}, desvío {maxDesvio:0.00} m, diferencia con la salida {fin.x:0.00} {fin.z:0.00}");

        // Rendimiento y capturas en varios puntos (x, y del plano, rumbo, cabeceo).
        var puntos = new (string, float, float, float, float)[] {
            ("03_pasillo", 40, 29, 90, 4), ("04_puerta_sala0", 60, 36, 180, 4), ("05_nave", 50, 110, 75, -8),
            ("06_llanura", 63, 47, 40, 6), ("07_catedral", 83, 116, 30, -30), ("08_sillas", 101, 13, 60, 14),
            ("09_archivo", 41, 60, -90, 2), ("10_almacen", 97, 85, 55, 6), ("11_tele", 15, 134, 0, 6), ("12_maquina", 127, 41, 0, 6),
            ("13_dormitorio", 133, 33, 45, 10), ("14_casa", 29, 37, 40, 12) };
        foreach (var (nombre, x, y, rumbo, cabeceo) in puntos)
        {
            Reanudar();
            Mover(U(x, y), rumbo, cabeceo);
            body.Move(Vector3.down * .1f);
            for (int i = 0; i < 40; i++) yield return null;
            float t0 = Time.realtimeSinceStartup;
            for (int i = 0; i < 200; i++) yield return null;
            float ms = (Time.realtimeSinceStartup - t0) * 5;
            Debug.Log($"NIVEL0 {nombre}: {ms:0.00} ms por fotograma a {Screen.width}x{Screen.height}");
            Foto(nombre);
        }
        // Linterna como con la tecla F: la mano la saca y pulsa el interruptor.
        Mover(U(15, 134), 0, 8);
        // Si la ventana no tiene el foco el juego se pone en pausa y la mano no se mueve: se reanuda.
        Reanudar();
        ex.GetComponent<Equipo15>().Alternar();
        yield return new WaitForSeconds(4);
        Debug.Log($"NIVEL0 linterna encendida {ex.linterna.enabled}, intensidad {ex.linterna.intensity:0.0}");
        Foto("15_linterna");
        Debug.Log("NIVEL0 prueba terminada");
        Application.Quit();
    }
}
