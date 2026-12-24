using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

// Calcula los lugares del panel F9 (PanelTP): parte de las vistas y recorridos del mapa, las puertas,
// las placas sueltas y las dos salas de verticalidad, y deja cada uno sobre suelo firme y con sitio.
public static class PanelMontaje
{
    [Serializable] class Ruta { public string n; public float[] p; }
    [Serializable] class Vista { public string n; public float[] ojo, mira; }
    [Serializable] class Nivel { public Ruta[] rutas; public Vista[] vistas; }

    static readonly Collider[] tocados = new Collider[16];

    static bool Libre(Vector3 pie)
    {
        int n = Physics.OverlapCapsuleNonAlloc(pie + Vector3.up * .55f, pie + Vector3.up * 1.5f, .31f, tocados, ~0, QueryTriggerInteraction.Ignore);
        for (int i = 0; i < n; i++)
            if (!(tocados[i] is CharacterController) && !tocados[i].GetComponentInParent<Puerta15>() && !tocados[i].name.StartsWith("Puerta")) return false;
        return true;
    }

    // El suelo libre más cercano al punto pedido (la altura, la del pie).
    static bool Posar(Vector3 pedido, out Vector3 pie)
    {
        foreach (var r in new[] { 0f, .3f, .6f, .9f, 1.3f, 1.8f, 2.4f, 3f })
            for (int k = 0; k < (r == 0 ? 1 : 16); k++)
            {
                var p = pedido + Quaternion.Euler(0, k * 22.5f, 0) * Vector3.forward * r;
                if (!Physics.Raycast(p + Vector3.up * 1.2f, Vector3.down, out var h, 2.2f, ~0, QueryTriggerInteraction.Ignore)) continue;
                if (Mathf.Abs(h.point.y - pedido.y) > .7f || h.normal.y < .7f) continue;
                pie = new Vector3(p.x, h.point.y, p.z);
                if (Libre(pie)) return true;
            }
        pie = pedido;
        return false;
    }

    static float Rumbo(Vector3 d) => Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;

    // Hacia donde más se ve.
    static float Despejado(Vector3 pie) => Enumerable.Range(0, 16).Select(k => k * 22.5f).OrderByDescending(a =>
        Physics.Raycast(pie + Vector3.up * 1.6f, Quaternion.Euler(0, a, 0) * Vector3.forward, out var h, 60, ~0, QueryTriggerInteraction.Ignore) ? h.distance : 60).First();

    static readonly Dictionary<string, string> Bonitos = new Dictionary<string, string>
    {
        {"PozoFondo","Pozo (fondo)"},{"PozoBorde","Pozo (borde)"},{"CanalAgua","Canal de agua"},{"Bano","Baño"},{"Banito","Baño pequeño"},
        {"BanoOeste","Baño oeste"},{"CuartoSofa","Cuarto del sofá"},{"PaseoHondo","Paseo hondo"},{"EscaleraEste","Escalera este"},
        {"Lamparas","Lámparas"},{"Salon","Salón"},{"Rincon","Rincón"},{"Vacio_Cajas","Vacío de las cajas"},{"Vacio_Silla","Vacío de la silla"},
        {"Vacio_Galeria","Vacío de la galería"},{"CuartoAlto","Cuarto alto"},{"1_saliendo_de_tu_base","Saliendo de tu base"},
        {"2_su_entrada_hacia_tu_base","La entrada, mirando a tu base"},{"3_lampara_rota","Lámpara rota"},{"4_objetos_sillas","Las sillas"},
        {"5_objetos_sofas","Los sofás"},{"6_piscinas_lejos","Piscinas, de lejos"},{"7_piscinas_mas_cerca","Piscinas, más cerca"},
        {"8_piscinas_al_lado","Piscinas, al lado"},{"9_piscinas","Piscinas"},{"10_su_gran_sala","La gran sala"},{"11_su_casa","La casa"},
        {"12_pozo","El pozo"},{"Silla","La silla sola"},{"Cajas","Las cajas"},{"Galeria","La galería"},{"Vestibulo","Vestíbulo"}
    };

    public static void Poner(Transform mapa)
    {
        Physics.SyncTransforms();
        var nivel = JsonUtility.FromJson<Nivel>(File.ReadAllText("Assets/Mapa/mapa22.json"));
        var lista = new List<PanelTP.Lugar>();
        var fallan = new List<string>();
        void Poner1(string n, string g, string nombre, Vector3 pedido, float? rumbo = null, float cabeceo = 0)
        {
            if (!Posar(pedido, out var pie)) { fallan.Add($"{g}/{nombre}"); return; }
            lista.Add(new PanelTP.Lugar { nivel = n, grupo = g, nombre = nombre, pie = pie, rumbo = rumbo ?? Despejado(pie), cabeceo = cabeceo });
        }
        string B(string n) => Bonitos.TryGetValue(n, out var s) ? s : n.StartsWith("Mar") ? "Mar amarillo " + n.Substring(3) : n;
        Vector3 V(float[] a, int i) => new Vector3(a[i], a[i + 1], a[i + 2]);

        const string N0 = "Nivel 0";
        var jugador = Object.FindFirstObjectByType<Explorador15>();
        Poner1("Base", "Sala 0", "Donde empiezas", jugador.transform.position, jugador.transform.eulerAngles.y);
        var tablero = Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None).FirstOrDefault(r => r.name.StartsWith("Tablero") || r.transform.parent && r.transform.parent.name == "Sala0_Tablero");
        if (tablero)
        {
            var c = tablero.bounds.center;
            var d = jugador.transform.position - c; d.y = 0;
            var p = c + d.normalized * 1.7f; p.y = jugador.transform.position.y;
            Poner1("Base", "Sala 0", "Tablero de misiones", p, Rumbo(c - p), 8);
        }

        foreach (var v in nivel.vistas)
        {
            var ojo = V(v.ojo, 0); var mira = V(v.mira, 0) - ojo;
            bool altura = new[] { "Vestibulo", "Giro", "Cuarto", "Subida", "Tramo", "Mirador", "Ventana" }.Contains(v.n);
            bool mar = v.n.StartsWith("Mar");
            Poner1(N0, altura ? "Escaleras y habitaciones altas" : mar ? "Mar amarillo" : "Vistas destacadas", B(v.n),
                ojo + Vector3.down * 1.61f, Rumbo(mira), Mathf.Clamp(-Mathf.Atan2(mira.y, new Vector2(mira.x, mira.z).magnitude) * Mathf.Rad2Deg, -30, 30));
        }

        var agua = new[] { "PozoFondo", "PozoBorde", "Terraza", "Trampolin", "Isla", "CanalAgua", "Piscina", "Hoyo", "Bano", "Banito", "BanoOeste", "Vestuario" };
        var casa = new[] { "Rellano", "Salon", "Dormitorio", "Cocina", "Patio", "Tubo" };
        var alturas = new[] { "Vacio_Cajas", "Vacio_Silla", "Vacio_Galeria", "CuartoAlto", "Observatorio" };
        foreach (var r in nivel.rutas)
        {
            var fin = V(r.p, r.p.Length - 3);
            Poner1(N0, agua.Contains(r.n) ? "Piscinas y baños" : casa.Contains(r.n) ? "La casa" : alturas.Contains(r.n) ? "Techos altos" : "Salas y rincones", B(r.n), fin);
        }

        var puertas = mapa.Find("PuertasMapa");
        if (puertas)
        {
            int k = 0;
            foreach (var puerta in puertas.GetComponentsInChildren<Puerta15>().OrderBy(p => p.name.Length).ThenBy(p => p.name))
            {
                var t = puerta.transform;
                var centro = t.position + t.rotation * new Vector3(.64f, 0, 0);
                var frente = t.rotation * Vector3.forward;
                var a = centro + frente * 1.6f; var b = centro - frente * 1.6f;
                var sitio = Libre(a + Vector3.up * .05f) ? a : b;
                Poner1(N0, "Puertas", "Puerta " + (++k), sitio, Rumbo(centro - sitio));
            }
        }

        var placas = mapa.Find("Placas");
        if (placas)
        {
            int hay = 0;
            var vistas = new List<Vector3>();
            // las que están en zona iluminada primero: a oscuras no se ven
            var luz = File.ReadAllBytes("Assets/Resources/Ambiente22.bytes");
            var origen = mapa.GetComponent<Mapa22>().origen;
            int Luz(Transform t)
            {
                var c = t.GetComponent<Renderer>().bounds.center;
                int x = Mathf.Clamp((int)((c.x - origen.x) * 4), 0, 879), y = Mathf.Clamp((int)((c.z - origen.y) * 4), 0, 799);
                return luz[(y * 880 + x) * 4];
            }
            foreach (var o in placas.Cast<Transform>().Where(t => t.GetComponent<Renderer>()).OrderByDescending(Luz))
            {
                var r = o.GetComponent<Renderer>(); if (!r) continue;
                var c = r.bounds.center;
                if (hay >= 8 || vistas.Any(v => (v - c).sqrMagnitude < 18 * 18)) continue;
                if (!Physics.Raycast(c + Vector3.down * .5f, Vector3.down, out var suelo, 6, ~0, QueryTriggerInteraction.Ignore)) continue;
                for (int k = 0; k < 8; k++)
                {
                    var p = suelo.point + Quaternion.Euler(0, k * 45, 0) * Vector3.forward * 2.2f;
                    if (!Libre(p + Vector3.up * .05f)) continue;
                    var d = c - (p + Vector3.up * 1.61f);
                    if (Physics.Raycast(p + Vector3.up * 1.61f, d.normalized, d.magnitude - .45f, ~0, QueryTriggerInteraction.Ignore)) continue;
                    int antes = lista.Count;
                    Poner1(N0, "Placas sueltas del techo", "Placa " + (hay + 1), p, Rumbo(d),
                        Mathf.Clamp(-Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg, -40, 0));
                    if (lista.Count > antes) { hay++; vistas.Add(c); }
                    break;
                }
            }
        }

        var salas = mapa.Find("Verticalidad/Salas");
        var vano = mapa.Find("Verticalidad/Vano");
        if (salas && vano)
        {
            var o = salas.position;
            // Coordenadas de Blender (x, y en planta; z la altura del suelo), mirando a (mx, my).
            void Sala(string n, string g, string nombre, float x, float y, float z, float mx, float my, float cabeceo = 0)
            {
                float dx = n == "El Atrio" ? 110 : 0;
                Poner1(n, g, nombre, o + new Vector3(x + dx, z, y), Rumbo(new Vector3(mx - x, 0, my - y)), cabeceo);
            }
            Poner1("El Atrio", "Cómo se llega", "El vano negro (en el Nivel 0)", vano.position + vano.forward * 2.5f, Rumbo(-vano.forward));
            Sala("El Atrio", "Abajo", "Entrada", 7, -4.6f, 0, 7, 8);
            Sala("El Atrio", "Abajo", "Vista del atrio", 7.2f, .7f, 0, 6.6f, 10, -20);
            Sala("El Atrio", "Abajo", "Pie de la escalera", 2.8f, .9f, 0, 3, 8, -12);
            Sala("El Atrio", "Abajo", "Pasillo oeste", .9f, 5, 0, -6, 5);
            Sala("El Atrio", "Abajo", "Pasillo este", 12.6f, 8.9f, 0, 23, 8.9f);
            Sala("El Atrio", "Abajo", "Pasillo norte (puerta a Las Fosas)", 4.9f, 24, 0, 4.9f, 28);
            Sala("El Atrio", "Abajo", "Zigzag", 10.1f, 13, 0, 10.1f, 19);
            Sala("El Atrio", "Primera planta", "El puente", 3, 9.3f, 3.4f, 12, 9.3f);
            Sala("El Atrio", "Primera planta", "Galería norte", 1, 13, 3.4f, 12, 13);
            Sala("El Atrio", "Primera planta", "Galería oeste", 1, 1.5f, 3.4f, 1, 12);
            Sala("El Atrio", "Arriba: habitaciones", "Salón", -.8f, 3, 3.4f, -4.6f, 4, 10);
            Sala("El Atrio", "Arriba: habitaciones", "Trastero", -.8f, 11.8f, 3.4f, -4.6f, 10.3f, 10);
            Sala("El Atrio", "Arriba: habitaciones", "Dormitorio", 14.85f, 6.45f, 3.4f, 18.7f, 4.6f, 12);
            Sala("El Atrio", "Arriba: habitaciones", "Oficina", 2.6f, 14.85f, 3.4f, 2.4f, 18.6f, 12);
            Sala("El Atrio", "Arriba: habitaciones", "Sala de espera", 6.8f, 14.85f, 3.4f, 7.3f, 18.8f, 12);
            Sala("El Atrio", "Arriba: habitaciones", "Enfermería", 10.95f, 14.85f, 3.4f, 12.3f, 18.6f, 12);
            Sala("Las Fosas", "Puentes y pozos", "Entrada", 15.15f, 1.3f, 0, 15.15f, 20);
            Sala("Las Fosas", "Puentes y pozos", "En el centro", 15.15f, 18.15f, 0, 25, 28, 22);
            Sala("Las Fosas", "Puentes y pozos", "Al borde de un pozo", 15.15f, 5.45f, 0, 17.5f, 5.45f, 55);
            Sala("Las Fosas", "Puentes y pozos", "Salida norte", 15.15f, 34.8f, 0, 15.15f, 40);
            Sala("Las Fosas", "Puentes y pozos", "Esquina", .45f, .45f, 0, 20, 24, 8);
        }

        var tienda = mapa.Find("Tienda/Salas");
        var portada = mapa.Find("Tienda/Vano");
        if (tienda && portada)
        {
            const string T = "Almacenes Lucero";
            Poner1(T, "Cómo se llega", "La puerta de cinta (Nivel 0)", portada.position + portada.forward * 2.8f, Rumbo(-portada.forward));
            // Coordenadas de Blender (x, y en planta), mirando a (mx, my).
            void Sitio(string g, string nombre, float x, float y, float mx, float my, float cabeceo = 0) =>
                Poner1(T, g, nombre, tienda.position + new Vector3(x, 0, y), Rumbo(new Vector3(mx - x, 0, my - y)), cabeceo);
            Sitio("Fuera", "La fachada", 19.2f, 1.5f, 17.8f, 12.6f, -8);
            Sitio("Fuera", "El coche", 13, 4, 9.4f, 7.4f, 8);
            Sitio("Fuera", "La puerta de cinta (salida)", 18, 2.8f, 18, 0, 6);
            Sitio("Dentro", "La entrada", 18, 14.4f, 17, 27);
            Sitio("Dentro", "Las cajas", 16.4f, 20.2f, 10.6f, 15.2f, 12);
            Sitio("Dentro", "Pasillo de estanterías", 10.3f, 19.4f, 10.1f, 30, 5);
            Sitio("Dentro", "Muebles", 21, 18, 29, 25, 15);
            Sitio("Dentro", "Electrónica", 27, 31, 28, 37);
            Sitio("Dentro", "Almacén de cajas", 10, 30.6f, 6, 35, 5);
        }

        // ventanales, cosas atravesadas y lo nuevo de El Atrio: cada uno trae desde dónde se mira
        foreach (var m in mapa.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("Mirar|")))
        {
            var p = m.name.Split('|');
            // se mira al objeto desde donde de verdad quede el pie
            if (!Posar(m.position, out var pie)) { fallan.Add(p[3]); continue; }
            var mira = (m.GetChild(0).position - (pie + Vector3.up * 1.61f)).normalized;
            Poner1(p[1], p[2], p[3], pie, Rumbo(mira), Mathf.Clamp(-Mathf.Asin(mira.y) * Mathf.Rad2Deg, -35, 40));
        }

        var panel = mapa.GetComponent<PanelTP>() ?? mapa.gameObject.AddComponent<PanelTP>();
        string[] orden = { "Base", N0, "Almacenes Lucero", "El Atrio", "Las Fosas" };
        panel.lugares = lista.OrderBy(l => Array.IndexOf(orden, l.nivel)).ToArray();
        EditorUtility.SetDirty(panel);
        Debug.Log($"PANEL {lista.Count} lugares; sin sitio: {string.Join(", ", fallan)}");
    }
}
