using System.Linq;
using UnityEditor;
using UnityEngine;

// Comprueba que Resources/Misiones/Nivel0.json se lee bien y con los valores por defecto esperados.
public static class MisionesEditor
{
    [MenuItem("Cartografo/Misiones/Validar Nivel 0")]
    public static void Validar()
    {
        var txt = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Resources/Misiones/Nivel0.json");
        var m = JsonUtility.FromJson<Archivo>(txt.text).misiones;
        var p = m[0].pasos[0];
        bool defectos = p.postura == -1 && p.linterna == -1 && p.alturaMax > 50;
        var tipos = new[] { "Llegar", "Permanecer", "Cerca", "Observar", "Puertas", "Visitar", "Suceso" };
        var malos = m.SelectMany(x => x.pasos.Where(s => !tipos.Contains(s.tipo)).Select(s => x.id + ":" + s.tipo)).ToArray();
        Debug.Log("MISIONES " + m.Length + " misiones, " + m.Sum(x => x.pasos.Length) + " pasos, defectos " + defectos +
                  " (postura " + p.postura + ", alturaMax " + p.alturaMax + "), dificultad " +
                  string.Join(" ", m.GroupBy(x => x.dificultad).Select(g => g.Key + "=" + g.Count())) + ", tipos desconocidos " + malos.Length);
        if (!defectos || malos.Length > 0 || m.Length != 20) throw new System.Exception("Misiones no válidas");
    }
    [System.Serializable] class Archivo { public Misiones.Mision[] misiones; }

    public static void ValidarYCompilar() { Validar(); Backrooms15.Compilar(); }
}
