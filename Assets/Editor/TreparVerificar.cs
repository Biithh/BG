using System.IO;
using UnityEditor;
using UnityEngine;

// Comprueba que Movimientos (C#) calcula las mismas poses que Blender/Trepar/trepar.py.
//   Unity -batchmode -quit -projectPath . -executeMethod TreparVerificar.Paridad
public static class TreparVerificar
{
    [System.Serializable] class Referencia { public Muestra[] muestras; }
    [System.Serializable] class Muestra { public string clip; public float h, d, t, mirar, roll; public float[] pos, rot, ojo; }

    public static void Paridad()
    {
        var r = JsonUtility.FromJson<Referencia>(File.ReadAllText("Prueba/Trepar/referencia.json"));
        var movimientos = new Movimientos();
        var pose = new Movimientos.Pose();
        float peorPos = 0, peorGiro = 0, peorOjo = 0, peorCamara = 0; string donde = "", dondeGiro = "";
        foreach (var m in r.muestras)
        {
            int tipo = System.Array.IndexOf(new[] { "escalon", "mesa", "alto", "salto" }, m.clip);
            movimientos.Crear(tipo, m.h, m.d).Calcular(m.t, 0, pose);
            for (int i = 0; i < 24; i++)
            {
                float e = Vector3.Distance(pose.pos[i], new Vector3(m.pos[3 * i], m.pos[3 * i + 1], m.pos[3 * i + 2]));
                if (e > peorPos) { peorPos = e; donde = $"{m.clip} h {m.h} t {m.t} hueso {i}"; }
                float a = Quaternion.Angle(pose.rot[i], new Quaternion(m.rot[4 * i], m.rot[4 * i + 1], m.rot[4 * i + 2], m.rot[4 * i + 3]));
                if (a > peorGiro) { peorGiro = a; dondeGiro = $"{m.clip} h {m.h} t {m.t} hueso {i}"; }
            }
            peorOjo = Mathf.Max(peorOjo, Vector3.Distance(pose.ojo, new Vector3(m.ojo[0], m.ojo[1], m.ojo[2])));
            peorCamara = Mathf.Max(peorCamara, Mathf.Abs(pose.mirar - m.mirar), Mathf.Abs(pose.roll - m.roll));
        }
        bool ok = r.muestras.Length > 0 && peorPos < .005f && peorGiro < 1.5f && peorOjo < .005f && peorCamara < .05f;
        Debug.Log($"TREPAR paridad {(ok ? "OK" : "FALLA")}: {r.muestras.Length} poses, posición {peorPos * 1000:0.00} mm ({donde}), " +
                  $"giro {peorGiro:0.00}° ({dondeGiro}), ojo {peorOjo * 1000:0.00} mm, cámara {peorCamara:0.000}°");
        if (!ok) throw new System.Exception("Las poses de Unity no coinciden con las de Blender");
    }
}
