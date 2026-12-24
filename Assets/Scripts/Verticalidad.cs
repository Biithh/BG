using System;
using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// Las Fosas y El Atrio son dos piezas aparte del mapa (y Almacenes Lucero otra, con su propio componente). Se entra por un vano oscuro de la zona
// amarilla; sus pasillos acaban en otros vanos que devuelven al mapa por sitios distintos, y quien cae
// en un pozo se mata y despierta al principio. Aquí están los pasos, el fundido a negro, la caída,
// las luces que alumbran el cuerpo y el zumbido de los tubos de estas salas.
[DefaultExecutionOrder(210)]
public sealed class Verticalidad : MonoBehaviour
{
    [Serializable] public class Paso
    {
        public string nombre; public Bounds caja; public Vector3 destino; public float rumbo;
        public bool atraviesa;              // portal de cinta: al tocar la pared pasas directamente por el otro lado
        public Vector3 muro, normal;        // si atraviesa: el pie del hueco y hacia dónde da la pared
        public Renderer velo;               // vista del destino durante el paso
    }

    public Paso[] pasos;
    public Bounds zona;                     // todo lo que ocupan las dos piezas
    public Bounds pozos;                    // planta de las Fosas
    public Vector3 reinicioPozos;
    public Renderer[] dibujo;               // se apaga mientras se está fuera
    public Vector3[] lamparas;
    public float brillo = 3f;
    public Material remolino;               // el tirón de pantalla al cruzar un portal

    const int NumLuces = 8, NumZumbidos = 3;
    const float Fundido = .2f;
    Explorador15 jugador;
    Light[] luces;
    AudioSource[] zumbidos;
    float[] distancias;
    int[] orden;
    Vector3 destino; float rumbo;
    float negro, proxima;
    bool cerrando, visible = true;
    bool cayendo, muerto;
    float tiempoMuerto, limite;
    AudioSource viento, golpe;
    Vector3 arranque;
    const float FondoMortal = -64;

    public bool Dentro => zona.Contains(jugador.transform.position);
    bool anticipando;
    Paso activo;
    Vector3 anterior;
    float progreso;
    Vector3 llegadaVista;
    Camera vista;
    RenderTexture imagen;
    MaterialPropertyBlock ventana;

    void PrepararVista(Camera ojos)
    {
        if (!vista)
        {
            vista = new GameObject("Vista al otro lado").AddComponent<Camera>();
            vista.transform.SetParent(transform, false);
            vista.GetUniversalAdditionalCameraData().renderPostProcessing = false;
            ventana = new MaterialPropertyBlock();
        }
        vista.CopyFrom(ojos);
        vista.depth = ojos.depth - 1;
        vista.useOcclusionCulling = false;
        if (!imagen || imagen.width != ojos.pixelWidth || imagen.height != ojos.pixelHeight)
        {
            if (imagen) { vista.targetTexture = null; imagen.Release(); Destroy(imagen); }
            imagen = new RenderTexture(ojos.pixelWidth, ojos.pixelHeight, 24, RenderTextureFormat.DefaultHDR);
            imagen.Create();
        }
        vista.targetTexture = imagen;
        vista.enabled = true;
        ventana.SetTexture("_Destino", imagen);
    }

    void OnDestroy()
    {
        if (vista) vista.targetTexture = null;
        if (imagen) { imagen.Release(); Destroy(imagen); }
    }

    public bool Cayendo => cayendo;
    int cruces;

    void Start()
    {
        jugador = FindAnyObjectByType<Explorador15>();
        luces = new Light[NumLuces];
        for (int k = 0; k < NumLuces; k++)
        {
            var l = new GameObject("LuzSala").AddComponent<Light>();
            l.transform.SetParent(transform, false);
            l.type = LightType.Point; l.color = new Color(1, .88f, .62f); l.range = 8; l.shadows = LightShadows.None; l.enabled = false;
            luces[k] = l;
        }
        var clip = Resources.Load<AudioClip>("Reactancia20");
        zumbidos = new AudioSource[NumZumbidos];
        for (int k = 0; k < NumZumbidos; k++)
        {
            var s = new GameObject("ZumbidoSala").AddComponent<AudioSource>();
            s.transform.SetParent(transform, false);
            s.clip = clip; s.loop = true; s.playOnAwake = false; s.spatialBlend = 1; s.dopplerLevel = 0;
            s.rolloffMode = AudioRolloffMode.Linear; s.minDistance = 1; s.maxDistance = 11; s.volume = 0;
            zumbidos[k] = s;
        }
        distancias = new float[lamparas.Length]; orden = new int[lamparas.Length];
        limite = jugador.limiteCaida;
        arranque = jugador.transform.position;
        viento = Fuente2D(Viento(), true); golpe = Fuente2D(Golpe(), false);
        Mostrar(Dentro);
        foreach (var paso in pasos) if (paso.velo) paso.velo.enabled = false;
        var args = Environment.GetCommandLineArgs();
        int i = Array.IndexOf(args, "-verticalidad");
        if (i >= 0 && i + 1 < args.Length && pozos.size.x > 0) StartCoroutine(Probar(args[i + 1]));
        int j = Array.IndexOf(args, "-tienda");
        if (j >= 0 && j + 1 < args.Length && pozos.size.x == 0) StartCoroutine(ProbarTienda(args[j + 1]));
    }

    // Autoprueba con el juego en marcha: cruza cada paso, cae a un pozo, fotografía y mide. Luego sale.
    IEnumerator Probar(string carpeta)
    {
        System.IO.Directory.CreateDirectory(carpeta);
        yield return new WaitForSeconds(3);
        IEnumerator Cruzar(string nombre, Vector3 desde, Vector3 hasta)
        {
            jugador.Trasladar(desde, 0);
            yield return new WaitForSeconds(1.2f);
            var p = jugador.transform.position;
            Debug.Log($"VERJUEGO {nombre}: {((p - hasta).magnitude < 1 ? "bien" : "MAL en " + p)}, salas visibles {visible}");
            ScreenCapture.CaptureScreenshot($"{carpeta}/{nombre}.png");
            yield return new WaitForSeconds(.4f);
        }
        foreach (var paso in pasos)
            yield return Cruzar(paso.nombre, new Vector3(paso.caja.center.x, paso.destino.y > -1 ? paso.caja.min.y + .05f : .05f, paso.caja.center.z), paso.destino);
        // La caída: se muere y se despierta al principio.
        var inicio = arranque;
        jugador.Trasladar(reinicioPozos + new Vector3(2.4f, 0, 4.15f), 0);
        foreach (var (nombre, espera) in new[] { ("cayendo", .9f), ("muerto", 4f), ("despierto", 5f) })
        {
            yield return new WaitForSeconds(espera);
            Debug.Log($"VERJUEGO {nombre}: altura {jugador.transform.position.y:F1}, muerto {muerto}, al principio {(jugador.transform.position - inicio).magnitude < 1}");
            ScreenCapture.CaptureScreenshot($"{carpeta}/{nombre}.png");
            yield return new WaitForSeconds(.4f);
        }
        // Lo que cuesta mirar el atrio entero desde su entrada.
        jugador.Trasladar(pasos[0].destino, 0);
        yield return new WaitForSeconds(1.5f);
        int n = 0; float t0 = Time.realtimeSinceStartup;
        while (Time.realtimeSinceStartup - t0 < 2) { n++; yield return null; }
        Debug.Log($"VERJUEGO atrio {n / (Time.realtimeSinceStartup - t0):F0} fps a {Screen.width}x{Screen.height}");
        ScreenCapture.CaptureScreenshot($"{carpeta}/atrio.png");
        yield return new WaitForSeconds(.5f);
        Application.Quit();
    }

    // Autoprueba de la tienda: cruza la portada de ida y vuelta, fotografía y mide. Luego sale.
    IEnumerator ProbarTienda(string carpeta)
    {
        Application.runInBackground = true;
        QualitySettings.vSyncCount = 0;
        System.IO.Directory.CreateDirectory(carpeta);
        yield return new WaitForSeconds(3);
        var cuerpo = jugador.GetComponent<CharacterController>();
        IEnumerator Foto(string nombre, float espera)
        {
            yield return new WaitForSeconds(espera);
            ScreenCapture.CaptureScreenshot($"{carpeta}/{nombre}.png");
        }
        foreach (var paso in pasos)
        {
            // Andando de verdad hacia la pared, un poco descentrado.
            var lado = Vector3.Cross(Vector3.up, paso.normal) * .2f;
            jugador.Trasladar(paso.muro + paso.normal * 1.5f + lado + Vector3.up * .05f, Quaternion.LookRotation(-paso.normal).eulerAngles.y);
            yield return Foto("ante_" + paso.nombre, 1);
            yield return new WaitForSeconds(.4f);
            int antes = cruces;
            IEnumerator Andar(float hasta)
            {
                for (float t = 0; t < 3 && cruces == antes; t += Time.deltaTime)
                {
                    float d = Vector3.Dot(jugador.transform.position - paso.muro, paso.normal);
                    if (Mathf.Abs(d - hasta) < .002f) break;
                    float desplazamiento = Mathf.Clamp(hasta - d, -1.6f * Time.deltaTime, 1.6f * Time.deltaTime);
                    cuerpo.Move(paso.normal * desplazamiento - Vector3.up * Time.deltaTime);
                    yield return null;
                }
            }
            yield return Andar(.60f);
            yield return Foto("cerca_" + paso.nombre, .15f);
            Debug.Log($"TIENDAJUEGO {paso.nombre} a 60 cm, opaca {activo == null && progreso == 0}");
            yield return Andar((InicioVista + FinVista) * .5f);
            yield return null;
            float mitad = progreso;
            yield return Foto("contacto_" + paso.nombre, .55f);
            Debug.Log($"TIENDAJUEGO {paso.nombre} pausa {mitad:F3} a {progreso:F3}, control {jugador.enabled && cuerpo.enabled}");
            yield return Andar(.60f);
            yield return Foto("retroceso_" + paso.nombre, .15f);
            Debug.Log($"TIENDAJUEGO {paso.nombre} retroceso {progreso:F3}, cancelado {activo == null && cruces == antes}");
            yield return Andar(Mathf.Lerp(InicioVista, FinVista, .88f));
            yield return Foto("umbral_" + paso.nombre, .15f);
            yield return Andar(.25f);
            Debug.Log($"TIENDAJUEGO {paso.nombre}: {(cruces == antes + 1 ? "cruce" : "NO cruza")}");
            var p = jugador.transform.position;
            Debug.Log($"TIENDAJUEGO {paso.nombre}: {((p - paso.destino).magnitude < .3f && jugador.enabled ? "bien" : "MAL en " + p)}, visible {visible}");
            yield return Foto("llegada_" + paso.nombre, 0);
            yield return new WaitForSeconds(.4f);
        }
        foreach (var (nombre, sitio) in new[] { ("fachada", pasos[0].destino), ("dentro", pasos[0].destino + new Vector3(0, 0, 13.5f)) })
        {
            jugador.Trasladar(sitio, 0);
            yield return new WaitForSeconds(1.2f);
            int n = 0; float t0 = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - t0 < 2) { n++; yield return null; }
            Debug.Log($"TIENDAJUEGO {nombre}: {n / (Time.realtimeSinceStartup - t0):F0} fps a {Screen.width}x{Screen.height}");
            ScreenCapture.CaptureScreenshot($"{carpeta}/{nombre}.png");
            yield return new WaitForSeconds(.4f);
        }
        Application.Quit();
    }

    AudioSource Fuente2D(AudioClip clip, bool bucle)
    {
        var s = new GameObject(clip.name).AddComponent<AudioSource>();
        s.transform.SetParent(transform, false);
        s.clip = clip; s.loop = bucle; s.playOnAwake = false; s.spatialBlend = 0;
        return s;
    }

    // Aire que silba al caer: ruido grave que se cose consigo mismo para repetirse sin salto.
    static AudioClip Viento()
    {
        const int hz = 44100, n = hz * 3, cosido = hz / 2;
        var azar = new System.Random(7);
        var crudo = new float[n + cosido];
        float a = 0, b = 0;
        for (int i = 0; i < crudo.Length; i++)
        {
            a += .09f * ((float)azar.NextDouble() * 2 - 1 - a); b += .2f * (a - b);
            float t = i / (float)hz;
            crudo[i] = b * 2.6f * (.8f + .2f * Mathf.Sin(t * 2 * Mathf.PI * 1.7f));
        }
        var m = new float[n];
        for (int i = 0; i < n; i++)
        {
            float f = i < cosido ? i / (float)cosido : 1;
            m[i] = Mathf.Clamp(i < cosido ? crudo[i] * f + crudo[n + i] * (1 - f) : crudo[i], -1, 1);
        }
        var c = AudioClip.Create("VientoCaida", n, 1, hz, false); c.SetData(m, 0);
        return c;
    }

    // El cuerpo contra el fondo: un golpe sordo, un chasquido y la cola.
    static AudioClip Golpe()
    {
        const int hz = 44100, n = hz * 3 / 2;
        var azar = new System.Random(23);
        var m = new float[n];
        float grave = 0, fase = 0;
        for (int i = 0; i < n; i++)
        {
            float t = i / (float)hz, r = (float)azar.NextDouble() * 2 - 1;
            grave += .04f * (r - grave);
            fase += 2 * Mathf.PI * Mathf.Lerp(32, 85, Mathf.Exp(-t * 12)) / hz;
            float v = Mathf.Sin(fase) * Mathf.Exp(-t * 6) * .9f + grave * 3.5f * Mathf.Exp(-t * 4.5f)
                    + r * Mathf.Exp(-t * 55) * .7f + r * Mathf.Exp(-Mathf.Abs(t - .06f) * 160) * .5f;
            m[i] = Mathf.Clamp(v, -1, 1);
        }
        var c = AudioClip.Create("GolpeCaida", n, 1, hz, false); c.SetData(m, 0);
        return c;
    }

    // Caída sin vuelta: los mandos se sueltan, la vista se va hacia abajo y al final, el golpe.
    IEnumerator Caida()
    {
        cayendo = true;
        var cuerpo = jugador.GetComponent<CharacterController>();
        var ojos = jugador.GetComponentInChildren<Camera>().transform;
        var inicial = ojos.localRotation;
        var empuje = cuerpo.velocity; empuje.y = 0;
        float rapidez = Mathf.Max(4, -cuerpo.velocity.y), t = 0;
        jugador.enabled = false;
        viento.volume = 0; viento.Play();
        while (jugador.transform.position.y > FondoMortal && t < 8)
        {
            float dt = Mathf.Min(Time.deltaTime, .05f); t += dt;
            rapidez = Mathf.Min(rapidez + 14 * dt, 26);
            empuje = Vector3.MoveTowards(empuje, Vector3.zero, 2.5f * dt);
            cuerpo.Move((empuje + Vector3.down * rapidez) * dt);
            ojos.localRotation = Quaternion.Slerp(inicial, Quaternion.Euler(74, 0, Mathf.Sin(t * 2.4f) * 11), Mathf.SmoothStep(0, 1, t / 1.8f));
            viento.volume = Mathf.Clamp01(t / 1.6f) * .85f; viento.pitch = .8f + rapidez / 40;
            yield return null;
        }
        viento.Stop(); golpe.Play();
        muerto = true; tiempoMuerto = 0; negro = 1;
        while (tiempoMuerto < 3.5f) { tiempoMuerto += Time.deltaTime; yield return null; }
        jugador.enabled = true;
        jugador.Renacer();
        muerto = cayendo = false;
    }

    void Mostrar(bool si)
    {
        visible = si;
        foreach (var r in dibujo) if (r) r.enabled = si;
    }

    void Ir(Vector3 pies, float hacia)
    {
        destino = pies; rumbo = hacia; cerrando = true;
    }

    void LateUpdate()
    {
        var p = jugador.transform.position;
        Paso candidato = null;
        if (cayendo) { }
        else if (cerrando)
        {
            negro = Mathf.MoveTowards(negro, 1, Time.deltaTime / Fundido);
            if (negro >= 1)
            {
                jugador.Trasladar(destino, rumbo);
                p = destino; cerrando = false; proxima = 0;
            }
        }
        else
        {
            negro = Mathf.MoveTowards(negro, 0, Time.deltaTime / (Fundido * 2.5f));
            var cuerpo = p + Vector3.up * .9f;
            foreach (var paso in pasos)
            {
                if (!paso.atraviesa)
                {
                    if (paso.caja.Contains(cuerpo)) { Ir(paso.destino, paso.rumbo); break; }
                }
                else if (Delante(paso, p)) { candidato = paso; break; }
            }
            if (!cerrando && !jugador.Escalando && p.y < -2.2f && p.x > pozos.min.x && p.x < pozos.max.x && p.z > pozos.min.z && p.z < pozos.max.z)
                StartCoroutine(Caida());
        }

        if (activo != candidato) CerrarVista();
        if (candidato != null) ActualizarPaso(candidato, p);
        p = anterior = jugador.transform.position;
        bool dentro = zona.Contains(p) || anticipando;
        // aquí los pozos bajan mucho más que el límite de caída del mapa
        if (pozos.size.x > 0) jugador.limiteCaida = dentro ? -500 : limite;
        if (dentro != visible)
        {
            Mostrar(dentro);
            if (!dentro)
            {
                foreach (var l in luces) l.enabled = false;
                foreach (var s in zumbidos) s.Stop();
            }
        }
        if (dentro && Time.time >= proxima) { proxima = Time.time + .25f; Alumbrar(anticipando ? llegadaVista : p); }
    }

    const float InicioVista = .52f, FinVista = .34f;

    bool Delante(Paso paso, Vector3 p)
    {
        var d = p - paso.muro;
        float fondo = Vector3.Dot(d, paso.normal);
        float lado = Vector3.Dot(d, Vector3.Cross(Vector3.up, paso.normal));
        return !jugador.Escalando && fondo > -.1f && fondo < InicioVista
            && Mathf.Abs(lado) < .45f && Mathf.Abs(d.y) < .5f
            && Vector3.Dot(jugador.transform.forward, -paso.normal) > .35f;
    }

    void CerrarVista()
    {
        if (activo != null) activo.velo.enabled = false;
        if (vista) vista.enabled = false;
        activo = null;
        progreso = 0;
        anticipando = false;
    }

    // El propio controlador mueve al jugador. La distancia al muro determina
    // la imagen incluso si se detiene o vuelve atrás durante el cruce.
    void ActualizarPaso(Paso paso, Vector3 p)
    {
        var ojos = jugador.GetComponentInChildren<Camera>();
        if (activo == null || imagen.width != ojos.pixelWidth || imagen.height != ojos.pixelHeight)
        {
            PrepararVista(ojos);
            activo = paso;
            paso.velo.enabled = true;
            proxima = 0;
        }
        var entrada = Quaternion.LookRotation(-paso.normal);
        var salida = Quaternion.Euler(0, paso.rumbo, 0);
        var giro = salida * Quaternion.Inverse(entrada);
        float fondo = Vector3.Dot(p - paso.muro, paso.normal);
        progreso = Mathf.InverseLerp(InicioVista, FinVista, fondo);
        float lateral = Vector3.Dot(p - paso.muro, entrada * Vector3.right);
        var pies = paso.destino + salida * Vector3.right * lateral;
        pies.y += Mathf.Max(0, p.y - paso.muro.y - .05f);
        llegadaVista = pies - salida * Vector3.forward * (InicioVista - FinVista) * (1 - progreso);
        anticipando = zona.Contains(pies);
        vista.transform.SetPositionAndRotation(llegadaVista + giro * (ojos.transform.position - p), giro * ojos.transform.rotation);
        vista.fieldOfView = ojos.fieldOfView;
        ventana.SetFloat("_Fuerza", progreso);
        paso.velo.SetPropertyBlock(ventana);

        if (fondo > FinVista || jugador.EnPausa || !jugador.enabled ||
            Vector3.Dot(anterior - p, paso.normal) <= .000001f) return;
        float angulo = Mathf.DeltaAngle(entrada.eulerAngles.y, jugador.transform.eulerAngles.y);
        CerrarVista();
        jugador.Trasladar(pies, paso.rumbo + angulo);
        proxima = 0;
        cruces++;
    }

    // Luces y zumbido en las lámparas más cercanas, sin contar las de otra planta como si estuvieran al lado.
    void Alumbrar(Vector3 p)
    {
        for (int k = 0; k < lamparas.Length; k++)
        {
            var d = lamparas[k] - p; d.y = Mathf.Max(0, Mathf.Abs(d.y - 2) - 1.5f) * 3;
            distancias[k] = d.sqrMagnitude; orden[k] = k;
        }
        Array.Sort(distancias, orden);
        for (int k = 0; k < NumLuces; k++)
        {
            bool hay = k < orden.Length && distancias[k] < 20 * 20;
            luces[k].enabled = hay;
            if (!hay) continue;
            luces[k].transform.position = lamparas[orden[k]] + Vector3.down * .35f;
            luces[k].intensity = brillo;
        }
        for (int k = 0; k < NumZumbidos; k++)
        {
            var s = zumbidos[k];
            bool hay = k < orden.Length && distancias[k] < 144 && s.clip;
            s.volume = hay && !jugador.EnPausa ? .1f : 0;
            if (!hay) { if (s.isPlaying) s.Stop(); continue; }
            s.transform.position = lamparas[orden[k]];
            if (!s.isPlaying) { s.time = UnityEngine.Random.Range(0, s.clip.length * .9f); s.Play(); }
        }
    }

    void OnGUI()
    {
        if (negro <= 0) return;
        GUI.depth = -1000;
        var antes = GUI.color;
        GUI.color = new Color(0, 0, 0, negro);
        GUI.DrawTexture(new Rect(0, 0, Screen.width, Screen.height), Texture2D.whiteTexture);
        if (muerto && tiempoMuerto > .9f)
        {
            GUI.color = new Color(1, 1, 1, Mathf.Clamp01((tiempoMuerto - .9f) / .8f));
            var letra = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter, fontSize = Screen.height / 16 };
            letra.normal.textColor = new Color(.62f, .08f, .05f);
            GUI.Label(new Rect(0, 0, Screen.width, Screen.height), "Has muerto", letra);
        }
        GUI.color = antes;
    }
}
