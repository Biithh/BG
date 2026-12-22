using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

// Tablet de operaciones de la Sala 0. La pantalla es una textura que se dibuja en tiempo real
// con el estado de Misiones. Mirándola de cerca, E la usa: la cámara se acerca, el ratón mueve
// un puntero sobre la pantalla y el clic pulsa. E, Esc o clic derecho la sueltan.
// Sala0Montaje rellena la geometría de la cara frontal (origen = UV 0,0; ejes U y V; normal).
public class Tablero : MonoBehaviour
{
    public Vector3 origen, ejeU, ejeV, normal;

    const int W = 1024, H = 640;
    const float Alcance = 2.4f, Duracion = .38f;
    static readonly Color Fondo = new Color(.035f, .06f, .1f), Barra = new Color(.055f, .1f, .16f), Panel = new Color(.05f, .09f, .145f),
        Texto1 = new Color(.9f, .93f, .97f), Texto2 = new Color(.62f, .7f, .8f), Texto3 = new Color(.42f, .5f, .6f),
        Azul = new Color(.24f, .48f, .82f), Verde = new Color(.43f, .78f, .59f), Ambar = new Color(.9f, .74f, .35f), Rojo = new Color(.88f, .43f, .37f);

    RenderTexture rt; Explorador15 ex; Misiones mis; Camera cam;
    bool usando, enfoque; float t; // t: 0 fuera, 1 dentro
    Vector3 camLocal, camIni; Quaternion camRotLocal, camRotIni;
    readonly List<Renderer> ocultos = new List<Renderer>();
    Vector2 puntero = new Vector2(-99, -99), desplaz; bool clic; float rueda;
    int pestana, filtro, seleccion = -1; float scroll; bool confirmar; string aviso; float avisoHasta;
    float repintar; bool sucio = true, prueba;
    AudioSource voz; AudioClip tic, ok;
    Font fuente; readonly Dictionary<int, GUIStyle> estilos = new Dictionary<int, GUIStyle>();

    void Start()
    {
        ex = FindAnyObjectByType<Explorador15>();
        if (!ex || ejeU == Vector3.zero) { enabled = false; return; }
        cam = ex.GetComponentInChildren<Camera>();
        rt = new RenderTexture(W, H, 0, RenderTextureFormat.ARGB32) { useMipMap = true, autoGenerateMips = true, filterMode = FilterMode.Trilinear, anisoLevel = 4, name = "TableroPantalla" };
        rt.Create();
        var mr = GetComponent<Renderer>();
        if (mr) { var m = mr.material; m.SetTexture("_BaseMap", rt); m.mainTexture = rt; m.SetColor("_BaseColor", new Color(.95f, .96f, 1f)); }
        fuente = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        voz = gameObject.AddComponent<AudioSource>(); voz.spatialBlend = .7f; voz.volume = .32f; voz.playOnAwake = false; voz.minDistance = 1.5f;
        tic = Tono("tic", .035f, f => Mathf.Sin(2 * Mathf.PI * 2300 * f) * Mathf.Exp(-f * 140));
        ok = Tono("ok", .24f, f => Mathf.Sin(2 * Mathf.PI * (f < .09f ? 880 : 1320) * f) * Mathf.Exp(-(f % .09f) * 22) * .8f);
        prueba = Environment.GetCommandLineArgs().Contains("-pruebaTablero");
        if (prueba) StartCoroutine(Prueba());
    }

    static AudioClip Tono(string n, float dur, Func<float, float> f)
    {
        int sr = 44100, k = (int)(sr * dur); var d = new float[k];
        for (int i = 0; i < k; i++) d[i] = f(i / (float)sr) * Mathf.Min(1, (k - i) / 200f);
        var c = AudioClip.Create(n, k, 1, sr, false); c.SetData(d, 0); return c;
    }
    void Sonar(AudioClip c) { if (voz && c) voz.PlayOneShot(c); }

    Vector3 Centro => origen + (ejeU + ejeV) * .5f;
    Vector3 PoseCamara => Centro + normal * .72f;

    void Update()
    {
        if (!mis) mis = ex.GetComponent<Misiones>();
        if (!usando && t <= 0)
        {
            enfoque = false;
            if (ex.enabled && !ex.EnPausa && cam && Physics.Raycast(cam.transform.position, cam.transform.forward, out var h, Alcance, ~0, QueryTriggerInteraction.Ignore))
                enfoque = h.collider.name.StartsWith("Tablero") && Vector3.Dot(cam.transform.position - Centro, normal) > 0;
            if (enfoque && Input.GetKeyDown(KeyCode.E)) Entrar();
            return;
        }
        t = Mathf.MoveTowards(t, usando ? 1 : 0, Time.deltaTime / Duracion);
        float s = Mathf.SmoothStep(0, 1, t);
        cam.transform.SetPositionAndRotation(Vector3.Lerp(camIni, PoseCamara, s), Quaternion.Slerp(camRotIni, Quaternion.LookRotation(-normal, ejeV.normalized), s));
        if (!usando && t <= 0) { Terminar(); return; }
        if (!usando) return;
        if (!prueba)
        {
            if (Input.GetKeyDown(KeyCode.E) || Input.GetKeyDown(KeyCode.Escape) || Input.GetMouseButtonDown(1)) { Salir(); return; }
            puntero = t > .85f ? PuntoPantalla(Input.mousePosition) : new Vector2(-99, -99);
            if (Input.GetMouseButtonDown(0)) clic = true;
            rueda += Input.mouseScrollDelta.y;
        }
        sucio = true;
    }

    // Rayo del ratón contra el plano de la pantalla -> píxel de la interfaz (y hacia abajo).
    Vector2 PuntoPantalla(Vector3 raton)
    {
        var r = cam.ScreenPointToRay(raton);
        float den = Vector3.Dot(r.direction, normal);
        if (den >= -1e-4f) return new Vector2(-99, -99);
        var d = r.origin + r.direction * (Vector3.Dot(origen - r.origin, normal) / den) - origen;
        return new Vector2(Vector3.Dot(d, ejeU) / ejeU.sqrMagnitude * W, (1 - Vector3.Dot(d, ejeV) / ejeV.sqrMagnitude) * H);
    }

    void Entrar()
    {
        usando = true; confirmar = false;
        camLocal = cam.transform.localPosition; camRotLocal = cam.transform.localRotation;
        camIni = cam.transform.position; camRotIni = cam.transform.rotation;
        ex.enabled = false;
        ocultos.Clear();
        foreach (var r in ex.GetComponentsInChildren<Renderer>()) if (r.enabled) { r.enabled = false; ocultos.Add(r); }
        Cursor.lockState = CursorLockMode.Confined; Cursor.visible = false;
        if (seleccion < 0 && mis && mis.Listo && mis.Activa != null) seleccion = Array.IndexOf(mis.lista, mis.Activa);
        Sonar(tic);
    }
    void Salir() { usando = false; camIni = cam.transform.parent.TransformPoint(camLocal); camRotIni = cam.transform.parent.rotation * camRotLocal; puntero = new Vector2(-99, -99); }
    void Terminar()
    {
        cam.transform.localPosition = camLocal; cam.transform.localRotation = camRotLocal;
        foreach (var r in ocultos) if (r) r.enabled = true;
        ocultos.Clear();
        Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false;
        ex.enabled = true; sucio = true;
    }

    // ---------------------------------------------------------------- dibujo
    void OnGUI()
    {
        if (enfoque && !usando && t <= 0)
        {
            var c = new Rect(Screen.width * .5f - 80, Screen.height * .72f, 160, 26);
            GUI.Box(c, "E   Usar tablero");
        }
        else if (usando && t >= 1 && !prueba)
            GUI.Label(new Rect(Screen.width * .5f - 260, Screen.height - 34, 520, 24), "Clic  seleccionar      Rueda  desplazar      E / Esc  salir", Estilo(14, false, new Color(1, 1, 1, .55f), TextAnchor.MiddleCenter));
        if (Event.current.type != EventType.Repaint || !rt) return;
        if (!sucio && Time.unscaledTime < repintar) return;
        repintar = Time.unscaledTime + .5f; sucio = false;
        var antes = RenderTexture.active; var mat = GUI.matrix;
        RenderTexture.active = rt;
        GL.PushMatrix(); GL.LoadPixelMatrix(0, W, H, 0); GL.Clear(true, true, Fondo);
        GUI.matrix = Matrix4x4.identity;
        try { Dibujar(); } finally { GUI.matrix = mat; GL.PopMatrix(); RenderTexture.active = antes; }
        clic = false; rueda = 0;
    }

    GUIStyle Estilo(int tam, bool negrita, Color c, TextAnchor a = TextAnchor.MiddleLeft, bool envolver = false)
    {
        int k = tam * 64 + (negrita ? 32 : 0) + (int)a * 2 + (envolver ? 1 : 0);
        if (!estilos.TryGetValue(k, out var e))
            estilos[k] = e = new GUIStyle { font = fuente, fontSize = tam, fontStyle = negrita ? FontStyle.Bold : FontStyle.Normal, alignment = a, wordWrap = envolver, richText = false, clipping = TextClipping.Clip };
        e.normal.textColor = c; return e;
    }
    static void Caja(Rect r, Color c, float radio = 0, float borde = 0) => GUI.DrawTexture(r, Texture2D.whiteTexture, ScaleMode.StretchToFill, true, 0, c, borde, radio);
    void Txt(Rect r, string s, int tam, Color c, bool negrita = false, TextAnchor a = TextAnchor.MiddleLeft, bool envolver = false) => GUI.Label(r, s, Estilo(tam, negrita, c, a, envolver));
    bool Sobre(Rect r) => usando && r.Contains(puntero - desplaz);
    bool Pulsa(Rect r) { if (Sobre(r) && clic) { clic = false; Sonar(tic); return true; } return false; }

    bool Boton(Rect r, string s, Color c, bool lleno = true, bool activo = true)
    {
        bool h = activo && Sobre(r);
        if (lleno) Caja(r, activo ? Color.Lerp(c, Color.white, h ? .14f : 0) : new Color(c.r, c.g, c.b, .25f), 8);
        else { Caja(r, new Color(c.r, c.g, c.b, h ? .16f : .06f), 8); Caja(r, c, 8, 1.5f); }
        Txt(r, s, 15, lleno ? Color.white : c, true, TextAnchor.MiddleCenter);
        return activo && Pulsa(r);
    }
    void Pastilla(Rect r, string s, Color c) { Caja(r, c, r.height * .5f, 1.5f); Txt(r, s, 13, c, false, TextAnchor.MiddleCenter); }

    static string Dif(string d) => d == "Facil" ? "Fácil" : d == "Dificil" ? "Difícil" : d;
    static Color ColorDif(string d) => d == "Facil" ? Verde : d == "Media" ? Ambar : Rojo;
    static readonly string[] Filtros = { "Todas", "Facil", "Media", "Dificil" };

    void Dibujar()
    {
        Caja(new Rect(0, 0, W, 52), Barra);
        Caja(new Rect(0, 52, W, 1), new Color(.2f, .32f, .48f, .6f));
        Txt(new Rect(24, 0, 360, 52), "CARTÓGRAFO · OPERACIONES", 19, new Color(.6f, .76f, .94f), true);
        string[] pes = { "ENCARGOS", "PROGRESO" };
        for (int i = 0; i < 2; i++)
        {
            var r = new Rect(430 + i * 140, 8, 130, 36);
            bool h = Sobre(r);
            if (h && pestana != i) Caja(r, new Color(1, 1, 1, .05f), 6);
            Txt(r, pes[i], 15, pestana == i ? Texto1 : h ? Texto2 : Texto3, true, TextAnchor.MiddleCenter);
            if (pestana == i) Caja(new Rect(r.x + 20, 49, r.width - 40, 3), Azul, 1.5f);
            if (Pulsa(r)) { pestana = i; confirmar = false; }
        }
        Txt(new Rect(W - 224, 0, 200, 52), "NIVEL 0  ·  " + DateTime.Now.ToString("HH:mm"), 15, Verde, false, TextAnchor.MiddleRight);

        if (mis == null || !mis.Listo) Txt(new Rect(0, 52, W, 560), "Conectando…", 22, Texto2, false, TextAnchor.MiddleCenter);
        else if (pestana == 0) Encargos();
        else Progreso();

        Txt(new Rect(24, H - 30, W - 48, 24), usando ? "Toca un encargo para ver el detalle" : "Acércate y pulsa E para usar el tablero", 13, Texto3, false, TextAnchor.MiddleLeft);
        if (aviso != null && Time.unscaledTime < avisoHasta)
        {
            var r = new Rect(W * .5f - 170, H - 82, 340, 40);
            Caja(r, new Color(.08f, .16f, .25f, .96f), 20); Caja(r, Verde, 20, 1.5f);
            Txt(r, aviso, 16, Texto1, true, TextAnchor.MiddleCenter);
        }
        if (usando && puntero.x > -50)
        {
            Caja(new Rect(puntero.x - 9, puntero.y - 9, 18, 18), new Color(0, 0, 0, .35f), 9);
            Caja(new Rect(puntero.x - 7, puntero.y - 7, 14, 14), new Color(1, 1, 1, .9f), 7, 2.5f);
        }
    }

    void Avisar(string s) { aviso = s; avisoHasta = Time.unscaledTime + 2.2f; }

    void Encargos()
    {
        var lista = mis.lista;
        for (int i = 0; i < 4; i++)
        {
            var r = new Rect(24 + i * 98, 66, 90, 28);
            bool sel = filtro == i; var c = i == 0 ? Texto2 : ColorDif(Filtros[i]);
            if (sel) Caja(r, new Color(c.r, c.g, c.b, .18f), 14);
            Caja(r, sel ? c : new Color(c.r, c.g, c.b, Sobre(r) ? .8f : .4f), 14, 1.5f);
            Txt(r, i == 0 ? "Todas" : Dif(Filtros[i]), 13, sel ? Texto1 : c, sel, TextAnchor.MiddleCenter);
            if (Pulsa(r)) { filtro = i; scroll = 0; }
        }
        Txt(new Rect(420, 66, 180, 28), mis.Completadas + " / " + lista.Length + " completados", 14, Texto2, false, TextAnchor.MiddleRight);

        var vis = Enumerable.Range(0, lista.Length).Where(i => filtro == 0 || lista[i].dificultad == Filtros[filtro]).ToList();
        if (seleccion < 0) seleccion = mis.Activa != null ? Array.IndexOf(lista, mis.Activa) : vis.FirstOrDefault();
        var area = new Rect(24, 104, 580, 470);
        const float alto = 54, hueco = 6;
        float total = vis.Count * (alto + hueco) - hueco, max = Mathf.Max(0, total - area.height);
        if (rueda != 0 && Sobre(area)) scroll -= rueda * 42;
        scroll = Mathf.Clamp(scroll, 0, max);
        GUI.BeginClip(area); desplaz = area.position;
        for (int k = 0; k < vis.Count; k++)
        {
            int i = vis[k]; var m = lista[i];
            var r = new Rect(0, k * (alto + hueco) - scroll, area.width - 12, alto);
            if (r.yMax < 0 || r.y > area.height) continue;
            bool sel = i == seleccion, h = Sobre(r) && Sobre(new Rect(0, 0, area.width, area.height));
            bool hecha = mis.Completada(m.id), activa = mis.Activa == m;
            Caja(r, sel ? new Color(.11f, .19f, .3f) : h ? new Color(.08f, .14f, .22f) : new Color(.06f, .105f, .165f), 10);
            if (sel) Caja(r, new Color(.35f, .56f, .85f), 10, 1.5f);
            if (hecha || activa) Caja(new Rect(r.x + 6, r.y + 10, 4, alto - 20), hecha ? Verde : Ambar, 2);
            Txt(new Rect(r.x + 20, r.y + 5, 200, 18), m.id, 12, Texto3);
            Txt(new Rect(r.x + 20, r.y + 22, 360, 26), m.titulo, 17, hecha ? Texto2 : Texto1, sel);
            if (hecha) Txt(new Rect(r.xMax - 230, r.y, 120, alto), "COMPLETADO", 11, Verde, true, TextAnchor.MiddleRight);
            else if (activa) Txt(new Rect(r.xMax - 230, r.y, 120, alto), "EN CURSO", 11, Ambar, true, TextAnchor.MiddleRight);
            Pastilla(new Rect(r.xMax - 98, r.y + 15, 84, 24), Dif(m.dificultad), ColorDif(m.dificultad));
            if (h && clic) { clic = false; seleccion = i; confirmar = false; Sonar(tic); }
        }
        GUI.EndClip(); desplaz = Vector2.zero;
        if (max > 0)
        {
            float bh = area.height * area.height / total;
            Caja(new Rect(area.xMax - 5, area.y, 4, area.height), new Color(1, 1, 1, .05f), 2);
            Caja(new Rect(area.xMax - 5, area.y + (area.height - bh) * scroll / max, 4, bh), new Color(.5f, .65f, .85f, .6f), 2);
        }
        if (seleccion >= 0 && seleccion < lista.Length) Detalle(lista[seleccion]);
    }

    void Detalle(Misiones.Mision m)
    {
        var p = new Rect(624, 66, 376, 508);
        Caja(p, Panel, 12);
        float x = p.x + 20, w = p.width - 40, y = p.y + 16;
        Txt(new Rect(x, y, w, 18), "DETALLE DEL ENCARGO", 12, Texto3, true); y += 24;
        var est = Estilo(22, true, Texto1, TextAnchor.UpperLeft, true);
        float th = est.CalcHeight(new GUIContent(m.titulo), w);
        GUI.Label(new Rect(x, y, w, th), m.titulo, est); y += th + 8;
        Pastilla(new Rect(x, y, 84, 24), Dif(m.dificultad), ColorDif(m.dificultad));
        Txt(new Rect(x + 96, y, 200, 24), m.tipo, 14, Texto2); y += 36;
        var eb = Estilo(15, false, new Color(.76f, .82f, .9f), TextAnchor.UpperLeft, true);
        float bh = eb.CalcHeight(new GUIContent(m.briefing), w);
        GUI.Label(new Rect(x, y, w, bh), m.briefing, eb); y += bh + 14;
        if (m.sinCorrer || m.sinLinterna)
        {
            float px = x;
            if (m.sinCorrer) { Pastilla(new Rect(px, y, 110, 24), "Sin correr", Rojo); px += 118; }
            if (m.sinLinterna) Pastilla(new Rect(px, y, 120, 24), "Sin linterna", Rojo);
            y += 36;
        }
        bool hecha = mis.Completada(m.id), activa = mis.Activa == m;
        if (activa && mis.Pasos != null)
        {
            Txt(new Rect(x, y, w, 18), "SEGUIMIENTO", 12, Texto3, true); y += 24;
            var pasos = mis.Pasos;
            for (int i = 0; i <= Mathf.Min(mis.PasoActual, pasos.Count - 1) && y < p.yMax - 110; i++)
            {
                bool hecho = i < mis.PasoActual;
                Caja(new Rect(x + 2, y + 6, 10, 10), hecho ? Verde : Ambar, 5, hecho ? 0 : 2);
                var es = Estilo(14, !hecho, hecho ? Texto3 : Texto1, TextAnchor.UpperLeft, true);
                float sh = es.CalcHeight(new GUIContent(pasos[i].texto), w - 24);
                GUI.Label(new Rect(x + 22, y, w - 24, sh), pasos[i].texto, es); y += sh + 8;
            }
            int resto = pasos.Count - mis.PasoActual - 1;
            if (resto > 0) Txt(new Rect(x + 22, y, w - 24, 20), resto == 1 ? "Queda 1 paso más" : "Quedan " + resto + " pasos más", 13, Texto3);
        }
        var b = new Rect(x, p.yMax - 62, w, 44);
        if (hecha) Boton(b, "ENCARGO COMPLETADO", Verde, false, false);
        else if (activa)
        {
            if (!confirmar) { if (Boton(b, "ABANDONAR ENCARGO", Rojo, false)) confirmar = true; }
            else
            {
                Txt(new Rect(x, b.y - 26, w, 22), "¿Abandonar? Se pierde el avance de este encargo.", 13, Rojo);
                if (Boton(new Rect(x, b.y, w * .48f, 44), "SÍ, ABANDONAR", Rojo)) { mis.Abandonar(); confirmar = false; Avisar("Encargo abandonado"); }
                if (Boton(new Rect(x + w * .52f, b.y, w * .48f, 44), "CANCELAR", Texto2, false)) confirmar = false;
            }
        }
        else if (Boton(b, mis.Activa != null ? "CAMBIAR A ESTE ENCARGO" : "ACEPTAR ENCARGO", Azul))
        {
            mis.Aceptar(m); Sonar(ok); Avisar("Encargo aceptado: " + m.id);
        }
    }

    void Progreso()
    {
        var lista = mis.lista; int n = mis.Completadas;
        var p = new Rect(24, 66, 976, 508);
        Caja(p, Panel, 12);
        Txt(new Rect(56, 92, 300, 90), n + " / " + lista.Length, 64, Texto1, true);
        Txt(new Rect(60, 176, 300, 22), "encargos completados en el Nivel 0", 15, Texto2);
        Caja(new Rect(60, 214, 420, 10), new Color(1, 1, 1, .07f), 5);
        if (n > 0) Caja(new Rect(60, 214, 420f * n / lista.Length, 10), Verde, 5);
        float y = 258;
        foreach (var d in new[] { "Facil", "Media", "Dificil" })
        {
            int tot = lista.Count(m => m.dificultad == d), hech = lista.Count(m => m.dificultad == d && mis.Completada(m.id));
            Txt(new Rect(60, y, 100, 24), Dif(d), 16, ColorDif(d), true);
            Caja(new Rect(170, y + 8, 250, 8), new Color(1, 1, 1, .07f), 4);
            if (hech > 0) Caja(new Rect(170, y + 8, 250f * hech / tot, 8), ColorDif(d), 4);
            Txt(new Rect(430, y, 60, 24), hech + "/" + tot, 15, Texto2, false, TextAnchor.MiddleRight);
            y += 40;
        }
        var a = new Rect(540, 92, 430, 300);
        Txt(new Rect(a.x, a.y, a.width, 20), "ENCARGO EN CURSO", 12, Texto3, true);
        if (mis.Activa == null)
        {
            Txt(new Rect(a.x, a.y + 30, a.width, 60), "Ninguno. Elige uno en la pestaña Encargos.", 17, Texto2, false, TextAnchor.UpperLeft, true);
            if (Boton(new Rect(a.x, a.y + 96, 200, 40), "VER ENCARGOS", Azul)) pestana = 0;
        }
        else
        {
            var m = mis.Activa;
            Txt(new Rect(a.x, a.y + 26, a.width, 30), m.id + "  ·  " + m.titulo, 20, Texto1, true);
            Pastilla(new Rect(a.x, a.y + 64, 84, 24), Dif(m.dificultad), ColorDif(m.dificultad));
            if (mis.Pasos != null && mis.PasoActual < mis.Pasos.Count)
            {
                Txt(new Rect(a.x, a.y + 104, a.width, 20), "Paso " + (mis.PasoActual + 1) + " de " + mis.Pasos.Count, 13, Texto3);
                Txt(new Rect(a.x, a.y + 126, a.width, 80), mis.Pasos[mis.PasoActual].texto, 16, Texto1, false, TextAnchor.UpperLeft, true);
            }
            if (Boton(new Rect(a.x, a.y + 214, 200, 40), "VER DETALLE", Azul)) { pestana = 0; seleccion = Array.IndexOf(lista, m); filtro = 0; }
        }
        var b = new Rect(60, p.yMax - 64, 260, 42);
        if (!confirmar) { if (Boton(b, "BORRAR PROGRESO", Texto3, false)) confirmar = true; }
        else
        {
            Txt(new Rect(340, b.y, 330, 42), "¿Seguro? Se borran todos los encargos hechos.", 14, Rojo);
            if (Boton(new Rect(680, b.y, 140, 42), "BORRAR", Rojo)) { mis.Reiniciar(); confirmar = false; Avisar("Progreso borrado"); }
            if (Boton(new Rect(830, b.y, 140, 42), "CANCELAR", Texto2, false)) confirmar = false;
        }
    }

    // ---------------------------------------------------------------- prueba automática (-pruebaTablero)
    IEnumerator Prueba()
    {
        var dir = Path.Combine(Application.persistentDataPath, "PruebaTablero"); Directory.CreateDirectory(dir);
        yield return new WaitForSeconds(2f);
        var previa = mis ? mis.Activa : null; // la prueba deja el encargo del jugador como estaba
        var cc = ex.GetComponent<CharacterController>(); cc.enabled = false;
        var pie = Centro + normal * 1.3f; pie.y = ex.transform.position.y;
        var mira = -normal; mira.y = 0;
        ex.transform.SetPositionAndRotation(pie, Quaternion.LookRotation(mira)); cc.enabled = true;
        yield return new WaitForSeconds(1.2f);
        ScreenCapture.CaptureScreenshot(Path.Combine(dir, "1_Lejos.png")); yield return null; yield return null;
        Debug.Log("[Tablero] prueba: enfoque " + enfoque);
        Entrar();
        yield return new WaitForSeconds(.8f);
        var acepta = new Vector2(624 + 20 + 168, 574 - 40);
        puntero = new Vector2(300, 104 + 2 * 60 + 27); clic = true; yield return new WaitForSeconds(.3f);
        puntero = acepta; yield return new WaitForSeconds(.3f);
        ScreenCapture.CaptureScreenshot(Path.Combine(dir, "2_Uso.png")); yield return null; yield return null;
        clic = true; yield return new WaitForSeconds(.4f);
        ScreenCapture.CaptureScreenshot(Path.Combine(dir, "3_Aceptado.png")); yield return null; yield return null;
        Debug.Log("[Tablero] prueba: activa " + (mis && mis.Activa != null ? mis.Activa.id : "ninguna"));
        puntero = new Vector2(430 + 140 + 65, 26); clic = true; yield return new WaitForSeconds(.4f);
        ScreenCapture.CaptureScreenshot(Path.Combine(dir, "4_Progreso.png")); yield return null; yield return null;
        if (mis) { mis.Abandonar(); if (previa != null) mis.Aceptar(previa); }
        Salir(); yield return new WaitForSeconds(.8f);
        ScreenCapture.CaptureScreenshot(Path.Combine(dir, "5_Fuera.png")); yield return null; yield return null;
        Debug.Log("[Tablero] prueba terminada, explorador " + ex.enabled);
        Application.Quit();
    }
}
