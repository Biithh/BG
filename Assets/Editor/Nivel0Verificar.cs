using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor.SceneManagement;
using UnityEngine;

// Recorre el laberinto montado con las colisiones reales (incluidas escaleras) desde el inicio y
// comprueba que se llega a todas las zonas y que cada paso de cada encargo se puede cumplir.
public static class Nivel0Verificar
{
    const float Paso = .25f;

    public static void Ejecutar()
    {
        EditorSceneManager.OpenScene("Assets/Scenes/Nivel0.unity");
        var lab = UnityEngine.Object.FindFirstObjectByType<Laberinto>();
        var jugador = UnityEngine.Object.FindFirstObjectByType<Explorador15>();
        foreach (var p in UnityEngine.Object.FindObjectsByType<Puerta15>(FindObjectsSortMode.None)) p.GetComponent<Collider>().enabled = false;
        jugador.GetComponent<CharacterController>().enabled = false;
        Physics.SyncTransforms();
        float P = lab.periodo, x0 = lab.centro.x - P / 2, z0 = lab.centro.y - P / 2;
        int N = Mathf.RoundToInt(P / Paso);
        Vector3 Mundo(int i, int j, float h) => new Vector3(x0 + (i + .5f) * Paso, h, z0 + (j + .5f) * Paso);
        // Las colisiones de cada trozo están en su copia del dominio del plano; se consulta la copia más cercana.
        Vector3 EnPlano(Vector3 p)
        {
            var b = new Vector3(lab.origen.x + P / 2, 0, lab.origen.y + P / 2);
            var q = lab.Cercano(p, b); q.y = p.y;
            // La Sala 0 no se repite: dentro de su caja se usa la posición real.
            return lab.sala0.Contains(new Vector3(p.x, lab.sala0.center.y, p.z)) ? p : q;
        }
        bool Libre(Vector3 pie, float radio, float alto) =>
            !Physics.CheckCapsule(pie + Vector3.up * (radio + .33f), pie + Vector3.up * Mathf.Max(radio + .34f, alto - radio), radio, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);

        var alturas = new Dictionary<(int, int, int), float>();
        var cola = new Queue<(int, int, float)>();
        var s = jugador.transform.position;
        int si = Mathf.FloorToInt((s.x - x0) / Paso), sj = Mathf.FloorToInt((s.z - z0) / Paso);
        cola.Enqueue((si, sj, 0)); alturas[(si, sj, 0)] = 0;
        var dirs = new[] { (1, 0), (-1, 0), (0, 1), (0, -1) };
        while (cola.Count > 0)
        {
            var (i, j, h) = cola.Dequeue();
            foreach (var (di, dj) in dirs)
            {
                int a = (i + di + N) % N, b = (j + dj + N) % N;
                var q = EnPlano(Mundo(a, b, h));
                if (!Physics.Raycast(q + Vector3.up * .4f, Vector3.down, out var hit, 3.5f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)) continue;
                float nh = hit.point.y;
                if (nh - h > .33f) continue;
                var clave = (a, b, Mathf.RoundToInt(nh / .6f));
                if (alturas.ContainsKey(clave)) continue;
                q.y = Mathf.Max(nh, h);
                if (!Libre(q, .27f, 1.12f)) continue;                 // agachado se pasa por todo lo pasable
                alturas[clave] = nh; cola.Enqueue((a, b, nh));
            }
        }
        var nodos = alturas.Select(kv => Mundo(kv.Key.Item1, kv.Key.Item2, kv.Value)).ToList();
        var info = new System.Text.StringBuilder();
        info.AppendLine("nodos alcanzables " + nodos.Count);

        // Celdas del plano sin ningún punto alcanzable.
        var celdas = new HashSet<(int, int)>();
        foreach (var n in nodos) celdas.Add((Mathf.FloorToInt(Mathf.Repeat(n.x - lab.origen.x, P) / 2), Mathf.FloorToInt(Mathf.Repeat(n.z - lab.origen.y, P) / 2)));
        var faltan = new List<string>();
        for (int i = 0; i < 75; i++)
            for (int j = 0; j < 75; j++)
            {
                var c = new Vector3(lab.origen.x + i * 2 + 1, lab.sala0.center.y, lab.origen.y + j * 2 + 1);
                if (lab.sala0.Contains(lab.Cercano(c, lab.sala0.center)) || (i >= 26 && i < 34 && j >= 5 && j < 14)) continue;
                if (!celdas.Contains((i, j))) faltan.Add(i + ":" + j);
            }
        info.AppendLine("celdas sin acceso " + faltan.Count + "  " + string.Join(" ", faltan.Take(60)));

        var json = JsonUtility.FromJson<Archivo>(File.ReadAllText("Assets/Resources/Misiones/Nivel0.json"));
        bool Zona(float[] z, Vector3 p)
        {
            if (z == null || z.Length < 4) return true;
            var q = lab.Cercano(new Vector3(p.x, 0, p.z), new Vector3((z[0] + z[2]) / 2, 0, (z[1] + z[3]) / 2));
            return q.x >= z[0] && q.x <= z[2] && q.z >= z[1] && q.z <= z[3];
        }
        int fallos = 0;
        foreach (var m in json.misiones)
            for (int k = 0; k < m.pasos.Length; k++)
            {
                var p = m.pasos[k];
                bool ok = false; string detalle = "";
                IEnumerable<Vector3> validos = nodos.Where(n => Zona(p.zona, n) && n.y >= p.alturaMin && n.y <= p.alturaMax);
                var punto = p.punto != null && p.punto.Length > 1 ? new Vector3(p.punto[0], p.punto.Length > 2 ? p.punto[2] : 0, p.punto[1]) : Vector3.zero;
                switch (p.tipo)
                {
                    case "Llegar": case "Permanecer": ok = validos.Any(); break;
                    case "Visitar": ok = p.zonas.All(z => nodos.Any(n => Zona(z.zona, n))); break;
                    case "Cerca":
                        ok = validos.Any(n => { var h = lab.Cercano(punto, n) - n; h.y = 0; return h.magnitude <= p.radio; }); break;
                    case "Observar":
                    {
                        float ojos = p.postura == 1 ? .98f : p.postura == 2 ? .4f : 1.61f;
                        float mejor = 99;
                        foreach (var n in validos)
                        {
                            var o = lab.Cercano(punto, n); o.y = punto.y;
                            var eye = n + Vector3.up * ojos; var v = o - eye; float d = v.magnitude;
                            if (d > p.distancia || d < .3f) continue;
                            var eye2 = EnPlano(eye); var o2 = eye2 + v;
                            if (!Physics.Raycast(eye2, v / d, out var hit, d, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore) || hit.distance >= d - .7f) { ok = true; break; }
                            if (d - hit.distance < mejor) { mejor = d - hit.distance; detalle = "tapa " + hit.collider.transform.name + " a " + mejor.ToString("0.00") + " m del objetivo"; }
                        }
                        break;
                    }
                    default: ok = true; break;
                }
                if (!ok) { fallos++; info.AppendLine("FALLA " + m.id + " paso " + (k + 1) + " " + p.tipo + " " + p.texto + " " + detalle); }
            }
        info.AppendLine("encargos comprobados " + json.misiones.Length + ", pasos imposibles " + fallos);
        File.WriteAllText(Environment.GetEnvironmentVariable("NIVEL0_INFORME") ?? "nivel0_informe.txt", info.ToString());
        Debug.Log("NIVEL0 verificado: " + info);
    }
    [Serializable] class Archivo { public Misiones.Mision[] misiones; }
}
