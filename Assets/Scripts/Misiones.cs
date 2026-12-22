using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

// Sistema de misiones. Se eligen en el tablero de la Sala 0 (Tablero.cs). Lee Resources/Misiones/<nivel>.json,
// sigue una misión activa cada vez y guarda el progreso en persistentDataPath.
// Las misiones dicen qué investigar, no dónde está: no hay marcadores, ni tiempo límite,
// ni castigo por desviarse. Incumplir una restricción solo reinicia el paso en curso.
// Teclas de prueba: F9 pasa a la siguiente misión, F8 borra el progreso.
public class Misiones : MonoBehaviour
{
    [Serializable] public class ZonaNombrada { public string nombre; public float[] zona; }
    [Serializable] public class Paso
    {
        public string tipo, texto;
        public float[] zona, punto;
        public float alturaMin = -99, alturaMax = 99, radio = 2, distancia = 4, segundos;
        public bool quieto;
        public int postura = -1, linterna = -1, cantidad = 1;
        public ZonaNombrada[] zonas;
    }
    [Serializable] public class Mision
    {
        public string id, titulo, dificultad, tipo, briefing;
        public bool sinCorrer, sinLinterna, volverAlInicio;
        public Paso[] pasos;
    }
    [Serializable] class Archivo { public string nivel; public float[] inicio; public Mision[] misiones; }
    [Serializable] class Guardado { public List<string> completadas = new List<string>(); public string activa; }

    float[] zonaInicio;                     // zona [x0, z0, x1, z1] a la que hay que volver
    const float ConoObservar = .97f; // unos 14° alrededor del centro de la vista

    public string nivel = "Nivel0";
    public Mision[] lista;
    public Mision Activa { get; private set; }
    public int PasoActual { get; private set; }
    public event Action<Mision> AlCompletar;
    public event Action<Mision, int> AlAvanzar;
    public IReadOnlyList<Paso> Pasos => pasos;
    public bool Completada(string id) => estado.completadas.Contains(id);
    public int Completadas => estado.completadas.Count;
    public bool Listo => lista != null;

    // Llamadas desde el tablero.
    public void Aceptar(Mision m) { if (m != null && !Completada(m.id) && m != Activa) Activar(m); }
    public void Abandonar() { if (Activa != null) { Debug.Log("[Misiones] Abandonada " + Activa.id); Activar(null); } }
    public void Reiniciar() { estado = new Guardado(); Activar(null); Debug.Log("[Misiones] Progreso borrado"); }

    Explorador15 ex; Nivel0Sonido sonido; Light linterna; Camera ojos; Puerta15[] puertas;
    List<Paso> pasos;
    Guardado estado = new Guardado();
    float tiempo; Vector3 anterior; float velocidad;
    readonly HashSet<int> visitadas = new HashSet<int>();
    readonly HashSet<Puerta15> abiertas = new HashSet<Puerta15>();
    int sucesoInicial;
    string RutaGuardado => Path.Combine(Application.persistentDataPath, "misiones_" + nivel + ".json");
    string RutaEstado => Path.Combine(Application.persistentDataPath, "misiones_" + nivel + ".txt");

    // Se añade solo al jugador de los Backrooms al cargar la escena; no hay que tocar la escena.
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Instalar()
    {
        if (Array.IndexOf(Environment.GetCommandLineArgs(), "-prueba15") >= 0 || Array.IndexOf(Environment.GetCommandLineArgs(), "-salas17") >= 0
            || Array.IndexOf(Environment.GetCommandLineArgs(), "-pruebaNivel0") >= 0
            || Array.IndexOf(Environment.GetCommandLineArgs(), "-pruebaMapa22") >= 0) return;      // la prueba no toca el guardado
        var e = FindAnyObjectByType<Explorador15>();
        if (e && !e.GetComponent<Misiones>()) e.gameObject.AddComponent<Misiones>();
    }

    void Start()
    {
        ex = GetComponent<Explorador15>(); sonido = GetComponent<Nivel0Sonido>();
        ojos = GetComponentInChildren<Camera>();
        linterna = GetComponentsInChildren<Light>(true).FirstOrDefault(l => l.type == LightType.Spot);
        puertas = FindObjectsByType<Puerta15>(FindObjectsSortMode.None);
        var txt = Resources.Load<TextAsset>("Misiones/" + nivel);
        if (!txt) { Debug.LogWarning("[Misiones] No se encuentra Resources/Misiones/" + nivel); enabled = false; return; }
        var archivo = JsonUtility.FromJson<Archivo>(txt.text);
        lista = archivo.misiones; zonaInicio = archivo.inicio;
        try { if (File.Exists(RutaGuardado)) estado = JsonUtility.FromJson<Guardado>(File.ReadAllText(RutaGuardado)) ?? new Guardado(); } catch { estado = new Guardado(); }
        anterior = transform.position;
        // Sin encargo hasta que se acepta uno en el tablero (o el que quedó guardado a medias).
        Activar(lista.FirstOrDefault(m => m.id == estado.activa && !estado.completadas.Contains(m.id)));
    }

    Mision Siguiente(Mision desde)
    {
        int i = desde == null ? -1 : Array.IndexOf(lista, desde);
        for (int k = 1; k <= lista.Length; k++)
        {
            var m = lista[(i + k + lista.Length) % lista.Length];
            if (!estado.completadas.Contains(m.id) && m != desde) return m;
        }
        return null;
    }

    void Activar(Mision m)
    {
        Activa = m; PasoActual = 0; pasos = null;
        if (m != null)
        {
            pasos = new List<Paso>(m.pasos ?? new Paso[0]);
            if (m.volverAlInicio) pasos.Add(new Paso { tipo = "Llegar", texto = "Volver a la entrada", zona = zonaInicio });
            Debug.Log("[Misiones] Nueva misión " + m.id + " (" + m.dificultad + ") " + m.titulo + ": " + m.briefing);
        }
        else Debug.Log(estado.completadas.Count >= lista.Length ? "[Misiones] Todas las misiones de " + nivel + " completadas" : "[Misiones] Sin misión activa: se elige en el tablero");
        estado.activa = m?.id;
        ReiniciarPaso();
        Guardar();
    }

    void ReiniciarPaso()
    {
        tiempo = 0; visitadas.Clear(); abiertas.Clear();
        sucesoInicial = sonido ? sonido.Sucesos : 0;
    }

    void Update()
    {
        if (Input.GetKeyDown(KeyCode.F9)) Activar(Siguiente(Activa));
        if (Input.GetKeyDown(KeyCode.F8)) Reiniciar();
        float dt = Time.deltaTime;
        var d = transform.position - anterior; d.y = 0; anterior = transform.position;
        if (d.sqrMagnitude > 25) d = Vector3.zero;          // salto al repetirse el mapa o volver al inicio
        velocidad = dt > 0 ? d.magnitude / dt : 0;
        if (Activa == null || ex.EnPausa || pasos == null || PasoActual >= pasos.Count) return;

        if ((Activa.sinCorrer && ex.Corriendo) || (Activa.sinLinterna && Luz))
        {
            if (tiempo > 0 || visitadas.Count > 0 || abiertas.Count > 0)
                Debug.Log("[Misiones] " + Activa.id + ": restricción incumplida (" + (ex.Corriendo ? "correr" : "linterna") + "), se repite el paso");
            ReiniciarPaso();
            return;
        }
        if (Cumple(pasos[PasoActual], dt))
        {
            Debug.Log("[Misiones] " + Activa.id + " paso " + (PasoActual + 1) + "/" + pasos.Count + " hecho: " + pasos[PasoActual].texto);
            PasoActual++; ReiniciarPaso();
            AlAvanzar?.Invoke(Activa, PasoActual);
            if (PasoActual >= pasos.Count)
            {
                var hecha = Activa;
                estado.completadas.Add(hecha.id);
                Debug.Log("[Misiones] Completada " + hecha.id + " " + hecha.titulo + " (" + estado.completadas.Count + "/" + lista.Length + ")");
                AlCompletar?.Invoke(hecha);
                Activar(null);
            }
            else Guardar();
        }
    }

    bool Luz => linterna && linterna.enabled;
    // Posición del jugador en el plano de Blender: (x, y) en planta, z la altura del suelo.
    Vector3 Plano => new Vector3(transform.position.x, transform.position.z, transform.position.y);
    static Vector3 AUnity(float[] p) => new Vector3(p[0], p.Length > 2 ? p[2] : 0, p[1]);
    // El mapa del laberinto se repite: se compara con la copia más cercana.
    static Vector3 Copia(Vector3 p, Vector3 referencia) => Laberinto.Actual ? Laberinto.Actual.Cercano(p, referencia) : p;
    static bool Dentro(float[] z, Vector3 pl)
    {
        if (z == null || z.Length < 4) return true;
        var q = Copia(new Vector3(pl.x, 0, pl.y), new Vector3((z[0] + z[2]) / 2, 0, (z[1] + z[3]) / 2));
        return q.x >= z[0] && q.x <= z[2] && q.z >= z[1] && q.z <= z[3];
    }

    bool Condiciones(Paso p)
    {
        var pl = Plano;
        if (!Dentro(p.zona, pl) || pl.z < p.alturaMin || pl.z > p.alturaMax) return false;
        if (p.postura >= 0 && ex.PosturaActual != p.postura) return false;
        if (p.linterna == 1 && !Luz) return false;
        if (p.linterna == 0 && Luz) return false;
        if (p.quieto && velocidad > .08f) return false;
        return true;
    }

    // Acumula tiempo mientras se cumple; si se rompe, vuelve a empezar.
    bool Sostener(bool ok, float segundos, float dt)
    {
        tiempo = ok ? tiempo + dt : 0;
        return ok && tiempo >= segundos;
    }

    bool Cumple(Paso p, float dt)
    {
        switch (p.tipo)
        {
            case "Llegar":
            case "Permanecer":
                return Sostener(Condiciones(p), p.segundos, dt);
            case "Cerca":
            {
                var o = Copia(AUnity(p.punto), transform.position); var h = transform.position - o; h.y = 0;
                return Sostener(Condiciones(p) && h.magnitude <= p.radio, p.segundos, dt);
            }
            case "Observar":
                return Sostener(Condiciones(p) && Mirando(Copia(AUnity(p.punto), transform.position), p.distancia), p.segundos, dt);
            case "Puertas":
                foreach (var pu in puertas) if (pu.Abierta) abiertas.Add(pu);
                return abiertas.Count >= p.cantidad;
            case "Visitar":
            {
                if (p.zonas == null || p.zonas.Length == 0) return true;
                var pl = Plano;
                for (int i = 0; i < p.zonas.Length; i++)
                    if (!visitadas.Contains(i) && Dentro(p.zonas[i].zona, pl))
                    {
                        visitadas.Add(i);
                        Debug.Log("[Misiones] " + Activa.id + ": visitada " + p.zonas[i].nombre + " (" + visitadas.Count + "/" + p.zonas.Length + ")");
                    }
                return visitadas.Count >= p.zonas.Length;
            }
            case "Suceso":
            {
                if (!sonido || sonido.Sucesos == sucesoInicial) return false;
                var h = transform.position - Copia(sonido.OrigenSuceso, transform.position); h.y = 0;
                return h.magnitude <= p.radio;
            }
        }
        Debug.LogWarning("[Misiones] Tipo de paso desconocido: " + p.tipo);
        return false;
    }

    bool Mirando(Vector3 objetivo, float distancia)
    {
        var t = ojos.transform; var v = objetivo - t.position; float dist = v.magnitude;
        if (dist > distancia || Vector3.Dot(v / dist, t.forward) < ConoObservar) return false;
        // Línea de visión: vale si lo primero que se toca está junto al objetivo.
        return !Physics.Raycast(t.position, v / dist, out var hit, dist, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)
            || hit.distance >= dist - .7f;
    }

    void Guardar()
    {
        try
        {
            File.WriteAllText(RutaGuardado, JsonUtility.ToJson(estado, true));
            var s = new System.Text.StringBuilder();
            s.AppendLine("Misiones " + nivel + "   " + estado.completadas.Count + "/" + lista.Length + " completadas");
            if (Activa != null)
            {
                s.AppendLine();
                s.AppendLine("ACTIVA  " + Activa.id + "  " + Activa.titulo + "  [" + Activa.dificultad + "]");
                s.AppendLine("  " + Activa.briefing);
                for (int i = 0; i < pasos.Count; i++) s.AppendLine("  " + (i < PasoActual ? "[x] " : "[ ] ") + pasos[i].texto);
                if (Activa.sinCorrer) s.AppendLine("  Restricción: sin correr");
                if (Activa.sinLinterna) s.AppendLine("  Restricción: sin linterna");
            }
            s.AppendLine();
            foreach (var m in lista) s.AppendLine((estado.completadas.Contains(m.id) ? "[x] " : "[ ] ") + m.id + "  " + m.dificultad.PadRight(8) + m.titulo);
            File.WriteAllText(RutaEstado, s.ToString());
        }
        catch (Exception e) { Debug.LogWarning("[Misiones] No se pudo guardar: " + e.Message); }
    }
}
