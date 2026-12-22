using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using Unity.Collections;
using UnityEngine;

// Grabador de vídeo en el ejecutable (-videoNivel0): juega un recorrido de 30 s manejando los mandos
// del jugador (Mando) y guarda cada fotograma, con el sonido del juego, en la carpeta NIVEL0_VIDEO.
// Acepta un encargo en el tablero, así que hay que guardar antes la partida y restaurarla después.
// Con -videoAndar graba solo 15 s de andar y correr, en primera persona y vistos de lado.
// Con -videoLado graba unos 19 s de paso lateral y andar agachado, desde los ojos y desde fuera.
[DefaultExecutionOrder(1000)]
public class VideoNivel0 : MonoBehaviour
{
    const int Fps = 30;

    static bool Con(string a) => System.Array.IndexOf(System.Environment.GetCommandLineArgs(), a) >= 0;
    static bool Pedido => Con("-videoNivel0") || Con("-videoAndar") || Con("-videoLado");
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Preparar() { if (Pedido) Mando.Guion = true; }
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Instalar() { if (Pedido && FindAnyObjectByType<Laberinto>()) new GameObject("VideoNivel0").AddComponent<VideoNivel0>(); }

    Explorador15 ex; CharacterController body; Camera cam; Laberinto lab; Tablero tablero;
    string carpeta; int fotograma, canales; float yaw, pitch;
    readonly List<float> sonido = new List<float>();

    const BindingFlags Privado = BindingFlags.NonPublic | BindingFlags.Instance;
    void Poner(string campo, object v) => typeof(Explorador15).GetField(campo, Privado).SetValue(ex, v);
    float Leer(string campo) => (float)typeof(Explorador15).GetField(campo, Privado).GetValue(ex);
    void Llamar(string metodo, params object[] a) => typeof(Explorador15).GetMethod(metodo, Privado).Invoke(ex, a);

    // Plano -> mundo.
    Vector3 U(float x, float y, float alto = .06f) => new Vector3(x + lab.origen.x, alto, y + lab.origen.y);

    // Corte: coloca al jugador para el siguiente plano.
    void Corte(Vector3 p, float rumbo, float cabeceo)
    {
        Llamar("Postura", 0);
        ex.GetComponent<Equipo15>().Reiniciar(); ex.linterna.enabled = false;
        body.enabled = false; ex.transform.SetPositionAndRotation(p, Quaternion.Euler(0, rumbo, 0)); body.enabled = true;
        yaw = rumbo; pitch = cabeceo; Poner("tilt", cabeceo); Poner("estamina", 1f); Poner("ojos", 1.61f);
        Physics.SyncTransforms();
    }

    // Mueve el ratón hacia un rumbo y un cabeceo, con arranque y frenada suaves.
    void Mirar(float rumbo, float cabeceo, float maximo = 4, float suavidad = .14f)
    {
        float dy = Mathf.Clamp(Mathf.DeltaAngle(yaw, rumbo) * suavidad, -maximo, maximo);
        float dp = Mathf.Clamp((cabeceo - pitch) * suavidad, -maximo, maximo);
        yaw += dy; pitch += dp;
        float sens = Leer("sens");
        Mando.Giro = new Vector2(dy / sens, -dp / sens);
    }
    void MirarA(Vector3 punto, float maximo = 4)
    {
        var v = punto - cam.transform.position;
        Mirar(Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg, -Mathf.Atan2(v.y, new Vector2(v.x, v.z).magnitude) * Mathf.Rad2Deg, maximo);
    }
    // Pulsa WASD para ir hacia 'destino', mire donde mire.
    void Ir(Vector3 destino, bool correr = false)
    {
        var a = lab.Cercano(destino, ex.transform.position) - ex.transform.position; a.y = 0;
        if (a.magnitude < .15f) return;
        var l = Quaternion.Euler(0, -yaw, 0) * a.normalized;
        if (l.z > .38f) Mando.Abajo.Add(KeyCode.W);
        if (l.z < -.38f) Mando.Abajo.Add(KeyCode.S);
        if (l.x > .38f) Mando.Abajo.Add(KeyCode.D);
        if (l.x < -.38f) Mando.Abajo.Add(KeyCode.A);
        if (correr) Mando.Abajo.Add(KeyCode.LeftShift);
    }
    // Píxel de la pantalla del tablero (1024 x 640) -> píxel de la ventana.
    Vector2 EnTablero(float u, float v) => cam.WorldToScreenPoint(tablero.origen + tablero.ejeU * (u / 1024f) + tablero.ejeV * (1 - v / 640f));

    IEnumerator Cuadro()
    {
        yield return new WaitForEndOfFrame();
        var tex = ScreenCapture.CaptureScreenshotAsTexture();
        File.WriteAllBytes(Path.Combine(carpeta, fotograma.ToString("D4") + ".jpg"), tex.EncodeToJPG(95));
        Destroy(tex);
        using (var b = new NativeArray<float>(AudioRenderer.GetSampleCountForCaptureFrame() * canales, Allocator.Temp))
        {
            AudioRenderer.Render(b);
            for (int i = 0; i + canales <= b.Length; i += canales) { sonido.Add(b[i]); sonido.Add(b[i + (canales > 1 ? 1 : 0)]); }
        }
        Mando.Abajo.Clear(); Mando.Ahora.Clear(); Mando.Giro = Vector2.zero;
        Cursor.lockState = CursorLockMode.None;
        fotograma++;
    }

    IEnumerator Start()
    {
        Application.runInBackground = true;
        QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;
        carpeta = System.Environment.GetEnvironmentVariable("NIVEL0_VIDEO") ?? Path.Combine(Application.persistentDataPath, "Video");
        Directory.CreateDirectory(carpeta);
        ex = FindAnyObjectByType<Explorador15>(); body = ex.GetComponent<CharacterController>(); cam = ex.GetComponentInChildren<Camera>();
        lab = Laberinto.Actual; tablero = FindAnyObjectByType<Tablero>();
        for (int i = 0; i < 40; i++) yield return null;
        Llamar("Pause", false);
        var salida = ex.transform.position; float rumbo0 = ex.transform.eulerAngles.y;
        Corte(salida, rumbo0, 3);
        for (int i = 0; i < 10; i++) yield return null;

        switch (AudioSettings.speakerMode)
        {
            case AudioSpeakerMode.Mono: canales = 1; break;
            case AudioSpeakerMode.Quad: canales = 4; break;
            case AudioSpeakerMode.Surround: canales = 5; break;
            case AudioSpeakerMode.Mode5point1: canales = 6; break;
            case AudioSpeakerMode.Mode7point1: canales = 8; break;
            default: canales = 2; break;
        }
        Time.captureFramerate = Fps;
        AudioRenderer.Start();
        if (Con("-videoAndar")) { yield return Andar(); yield break; }
        if (Con("-videoLado")) { yield return DeLado(); yield break; }

        // 1. Sala 0: acercarse al tablero y aceptar un encargo (8 s).
        var centro = tablero.origen + (tablero.ejeU + tablero.ejeV) * .5f;
        var frente = tablero.normal; frente.y = 0; frente.Normalize();
        var puesto = centro + frente * 1.35f; puesto.y = salida.y;
        for (int f = 0; f < 240; f++)
        {
            if (f < 24) Mirar(rumbo0, 3);
            else if (f < 100) { Ir(puesto); MirarA(centro, 3.2f); }
            if (f == 100) Mando.Ahora.Add(KeyCode.E);
            if (f >= 114 && f < 140) Mando.PunteroGuion = Vector2.Lerp(EnTablero(520, 420), EnTablero(300, 191), Mathf.SmoothStep(0, 1, (f - 114) / 22f));
            if (f == 143) Mando.Ahora.Add(KeyCode.Mouse0);
            if (f >= 152 && f < 182) Mando.PunteroGuion = Vector2.Lerp(EnTablero(300, 191), EnTablero(812, 534), Mathf.SmoothStep(0, 1, (f - 152) / 26f));
            if (f == 186) Mando.Ahora.Add(KeyCode.Mouse0);
            if (f == 224) Mando.Ahora.Add(KeyCode.E);
            yield return Cuadro();
        }

        // 2. Salir de la Sala 0 y correr por el pasillo (9 s).
        Corte(new Vector3(36, .06f, -29), 0, 3);
        bool girando = false;
        for (int f = 0; f < 270; f++)
        {
            girando |= ex.transform.position.z > -23.1f;
            if (!girando) { Ir(U(60, 29.1f)); Mirar(0, 3); }
            else { Ir(U(140, 29), f > 125); Mirar(90, f > 190 ? 1 : 3, 3.6f); }
            yield return Cuadro();
        }

        // 3. La nave de los pilares (3 s).
        lab.Colocar(U(59, 112));            // trae los pilares antes de medir: el mapa se recoloca solo
        float calle = 112;                  // una calle entre columnas, dentro de la nave (y del plano 108..128)
        for (int k = 0; k < 56; k++)
        {
            calle = 116 + (k + 1) / 2 * (k % 2 == 0 ? -.25f : .25f);
            var a = U(49.5f, calle);
            if (!Physics.CheckCapsule(a + Vector3.up * .95f, a + Vector3.up * 1.6f, .75f) &&
                !Physics.CapsuleCast(a + Vector3.up * .95f, a + Vector3.up * 1.6f, .75f, Vector3.right, 10f)) break;
        }
        Debug.Log($"NIVEL0 video: calle entre pilares en y = {calle}");
        Corte(U(49.5f, calle), 95, -6);
        for (int f = 0; f < 90; f++) { Mando.Abajo.Add(KeyCode.W); Mirar(85, -3, .25f, .04f); yield return Cuadro(); }

        // 4. Abrir una puerta (3 s).
        Corte(U(69.8f, 35), 90, 5);
        for (int f = 0; f < 90; f++)
        {
            if (f == 12) Mando.Ahora.Add(KeyCode.E);
            if (f > 38) Ir(U(76, 35));
            Mirar(90, 4);
            yield return Cuadro();
        }

        // 5. Agacharse ante una lámpara rota (3 s).
        Corte(U(107.9f, 66.7f), 54, 8);
        for (int f = 0; f < 90; f++)
        {
            if (f == 8) Mando.Ahora.Add(KeyCode.C);
            if (f > 20) Ir(U(109.5f, 67.9f));
            MirarA(U(111, 69, .02f), 1.6f);
            yield return Cuadro();
        }

        // 6. A oscuras: sacar la linterna (4 s).
        Corte(U(133, 33), 42, 9);
        for (int f = 0; f < 120; f++)
        {
            if (f == 8) Mando.Ahora.Add(KeyCode.F);
            float rumbo = f < 48 ? 42 : f < 84 ? 20 : 58;
            Mirar(rumbo, 9, 1.6f, .07f);
            if (f > 50) Ir(U(134.2f, 34.2f));
            yield return Cuadro();
        }

        Terminar();
    }

    void Terminar()
    {
        AudioRenderer.Stop();
        Guardar(Path.Combine(carpeta, "sonido.wav"), AudioSettings.outputSampleRate);
        Debug.Log($"NIVEL0 video terminado: {fotograma} fotogramas, {sonido.Count / 2f / AudioSettings.outputSampleRate:0.00} s de sonido, linterna {ex.linterna.enabled}");
        Application.Quit();
    }

    // Cámara de lado o de frente para -videoAndar y -videoLado: sustituye a la de la tecla V.
    bool deLado, deFrente; float lado = 1, alturaVista = .95f; Camera fuera;
    void LateUpdate()
    {
        if (!(deLado || deFrente) || !fuera || !fuera.enabled) return;
        var centro = ex.transform.position + Vector3.up * alturaVista;
        var v = deFrente ? ex.transform.forward * 2.6f + ex.transform.right * .7f + Vector3.up * .3f
            : ex.transform.right * (2.5f * lado) + ex.transform.forward * .5f + Vector3.up * .2f;
        float d = v.magnitude; v /= d;
        if (Physics.SphereCast(centro, .12f, v, out var h, d, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
            d = Mathf.Max(.9f, h.distance - .05f);
        fuera.transform.SetPositionAndRotation(centro + v * d, Quaternion.LookRotation(-v));
        fuera.fieldOfView = 2 * Mathf.Atan((alturaVista < .9f ? .9f : 1.12f) / d) * Mathf.Rad2Deg;
    }

    IEnumerator Andar()
    {
        fuera = GameObject.Find("Vista del explorador").GetComponent<Camera>();
        // (inicio en x, fotogramas, correr, de lado, cabeceo al empezar y al acabar)
        var tomas = new (float x, int n, bool correr, bool fuera, float a, float b)[] {
            (62, 120, false, false, 68, 40), (66, 120, false, true, 5, 5), (70, 105, true, true, 5, 5), (80, 105, true, false, 64, 30) };
        foreach (var toma in tomas)
        {
            var p = U(toma.x, 29.05f);
            lab.Colocar(p);
            Corte(p, 90, toma.a);
            deLado = toma.fuera;
            var centro = p + Vector3.up * .95f;
            float Libre(float s) => Physics.Raycast(centro + Vector3.right * 4, ex.transform.right * s, out var h, 6) ? h.distance : 6;
            lado = Libre(1) >= Libre(-1) ? 1 : -1;
            for (int f = 0; f < toma.n; f++)
            {
                Mando.Abajo.Add(KeyCode.W);
                if (toma.correr) Mando.Abajo.Add(KeyCode.LeftShift);
                if (toma.fuera) Mando.Abajo.Add(KeyCode.V);
                Mirar(90, f < toma.n * 6 / 10 ? toma.a : toma.b, 2.5f, .09f);
                yield return Cuadro();
            }
            Debug.Log($"NIVEL0 video andar: toma terminada en x {ex.transform.position.x - lab.origen.x:0.0}, lado libre {Libre(lado):0.0}");
        }
        Terminar();
    }

    IEnumerator DeLado()
    {
        fuera = GameObject.Find("Vista del explorador").GetComponent<Camera>();
        // Calle libre de la nave de los pilares, para andar de lado sin tocar columnas.
        lab.Colocar(U(59, 112));
        float calle = 112;
        for (int k = 0; k < 56; k++)
        {
            calle = 116 + (k + 1) / 2 * (k % 2 == 0 ? -.25f : .25f);
            var a = U(49.5f, calle);
            if (!Physics.CheckCapsule(a + Vector3.up * .95f, a + Vector3.up * 1.6f, .75f) &&
                !Physics.CapsuleCast(a + Vector3.up * .95f, a + Vector3.up * 1.6f, .75f, Vector3.right, 10f)) break;
        }
        // (agachado, vista: 0 ojos, 1 de lado, 2 de frente; fotogramas; de lado; cabeceo inicial y final)
        var tomas = new (bool bajo, int vista, int n, bool lateral, float a, float b)[] {
            (false, 2, 120, true, 5, 5), (false, 0, 90, true, 82, 70),
            (true, 1, 90, false, 8, 8), (true, 0, 90, false, 83, 68),
            (true, 2, 120, true, 8, 8), (true, 0, 90, true, 82, 72) };
        foreach (var toma in tomas)
        {
            // De lado se avanza por la calle mirando a un costado; de frente, a lo largo de ella.
            float rumbo = toma.lateral ? 0 : 90;
            var p = U(toma.lateral ? 52.5f : 50.5f, calle);
            lab.Colocar(p);
            Corte(p, rumbo, toma.a);
            if (toma.bajo)
            {
                Llamar("Postura", 1); Poner("ojos", .98f);
                cam.transform.localPosition = Vector3.up * .98f;
            }
            deLado = toma.vista == 1; deFrente = toma.vista == 2; alturaVista = toma.bajo ? .62f : .95f;
            var centro = p + Vector3.up * .8f;
            float Libre(float s) => Physics.Raycast(centro + Vector3.right * 2, ex.transform.right * s, out var h, 6) ? h.distance : 6;
            lado = Libre(1) >= Libre(-1) ? 1 : -1;
            for (int f = 0; f < toma.n; f++)
            {
                Mando.Abajo.Add(!toma.lateral ? KeyCode.W : f < toma.n / 2 ? KeyCode.D : KeyCode.A);
                if (toma.vista != 0) Mando.Abajo.Add(KeyCode.V);
                Mirar(rumbo, f < toma.n / 2 ? toma.a : toma.b, 2.5f, .09f);
                yield return Cuadro();
            }
            Debug.Log($"NIVEL0 video lado: toma terminada en plano x {ex.transform.position.x - lab.origen.x:0.0}, y {ex.transform.position.z - lab.origen.y:0.0}, postura {ex.PosturaActual}");
        }
        deLado = deFrente = false;
        Terminar();
    }

    void Guardar(string ruta, int hz)
    {
        using var w = new BinaryWriter(File.Create(ruta));
        int bytes = sonido.Count * 2;
        w.Write("RIFF".ToCharArray()); w.Write(36 + bytes); w.Write("WAVEfmt ".ToCharArray()); w.Write(16);
        w.Write((short)1); w.Write((short)2); w.Write(hz); w.Write(hz * 4); w.Write((short)4); w.Write((short)16);
        w.Write("data".ToCharArray()); w.Write(bytes);
        foreach (var s in sonido) w.Write((short)Mathf.RoundToInt(Mathf.Clamp(s, -1, 1) * 32767));
    }
}
