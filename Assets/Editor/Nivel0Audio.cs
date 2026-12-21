using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Prepara el audio de Assets/Audio/Nivel0 y lo conecta al jugador de Backrooms 15.
// Las grabaciones de pasos se cortan en pisadas sueltas (Jugador/Pasos/*.wav).
public static class Nivel0Audio
{
    const string DIR = "Assets/Audio/Nivel0/";
    const string ESCENA = "Assets/Scenes/Backrooms15.unity";

    [MenuItem("Cartografo/Backrooms 15/Audio Nivel 0")]
    public static void Aplicar()
    {
        Importar();
        var pasos = CortarPasos(new[] { "Jugador/walk_carpet_01.mp3", "Jugador/walk_carpet_03.mp3" });
        EditorSceneManager.OpenScene(ESCENA);
        var ex = Object.FindFirstObjectByType<Explorador15>();
        if (!ex) throw new System.Exception("Nivel0Audio: falta Explorador15 en la escena");
        var s = ex.GetComponent<Nivel0Sonido>(); if (!s) s = ex.gameObject.AddComponent<Nivel0Sonido>();
        AudioClip C(string n) { var c = AssetDatabase.LoadAssetAtPath<AudioClip>(DIR + n); if (!c) throw new System.Exception("Falta " + n); return c; }
        s.ambiente = new[] {
            new Nivel0Sonido.Capa { clip = C("Ambiente/fluorescent_hum.mp3"), volumen = .085f },
            new Nivel0Sonido.Capa { clip = C("Ambiente/room_ambience.mp3"), volumen = .07f },
            new Nivel0Sonido.Capa { clip = C("Ambiente/ventilation_loop.mp3"), volumen = .045f },
            new Nivel0Sonido.Capa { clip = C("Ambiente/low_frequency_drone.mp3"), volumen = .05f },
        };
        s.pasos = pasos.Select(p => AssetDatabase.LoadAssetAtPath<AudioClip>(p)).Where(c => c).ToArray();
        s.respiracionAgotado = C("Jugador/breathing_exhausted.mp3");
        s.sucesosLejanos = new[] { C("Sucesos/distant_footsteps.mp3"), C("Sucesos/distant_knock.mp3") };
        s.sucesosCercanos = new[] { C("Sucesos/fluorescent_flicker.mp3"), C("Ambiente/electrical_buzz.mp3") };
        EditorUtility.SetDirty(s);
        EditorSceneManager.MarkSceneDirty(ex.gameObject.scene);
        EditorSceneManager.SaveScene(ex.gameObject.scene);
        Debug.Log("Nivel0Audio: " + s.pasos.Length + " pisadas, " + s.ambiente.Length + " capas de ambiente, 4 sucesos");
    }

    public static void AplicarYCompilar() { Aplicar(); Backrooms15.Compilar(); }

    static void Importar()
    {
        foreach (var f in Directory.GetFiles(DIR, "*.mp3", SearchOption.AllDirectories))
        {
            var ruta = f.Replace('\\', '/');
            var ai = (AudioImporter)AssetImporter.GetAtPath(ruta);
            var st = ai.defaultSampleSettings;
            bool largo = ruta.Contains("/Ambiente/");
            st.loadType = largo ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            st.compressionFormat = AudioCompressionFormat.Vorbis; st.quality = .7f; st.preloadAudioData = true;
            ai.defaultSampleSettings = st; ai.forceToMono = !largo; ai.loadInBackground = largo;
            ai.SaveAndReimport();
        }
    }

    // Detecta cada pisada por la subida de la envolvente y la guarda como WAV independiente.
    static List<string> CortarPasos(string[] fuentes)
    {
        var salida = new List<string>();
        Directory.CreateDirectory(DIR + "Jugador/Pasos");
        foreach (var n in fuentes)
        {
            var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(DIR + n);
            clip.LoadAudioData();
            int ch = clip.channels, hz = clip.frequency, len = clip.samples;
            var raw = new float[len * ch]; clip.GetData(raw, 0);
            var mono = new float[len];
            for (int i = 0; i < len; i++) { float a = 0; for (int c = 0; c < ch; c++) a += raw[i * ch + c]; mono[i] = a / ch; }
            int win = hz / 100; int nw = len / win;
            var env = new float[nw];
            for (int w = 0; w < nw; w++) { double e = 0; for (int i = 0; i < win; i++) { float v = mono[w * win + i]; e += v * v; } env[w] = Mathf.Sqrt((float)(e / win)); }
            float pico = env.Max();
            var inicios = new List<int>();
            for (int w = 3; w < nw; w++)
            {
                float prev = Mathf.Max(env[w - 1], Mathf.Max(env[w - 2], env[w - 3]));
                if (env[w] > pico * .3f && prev < pico * .16f && (inicios.Count == 0 || w - inicios[^1] > 18)) inicios.Add(w);
            }
            if (inicios.Count == 0) inicios.Add(0);
            Debug.Log("Nivel0Audio: " + n + " " + clip.length.ToString("0.00") + " s, pisadas en " + string.Join(", ", inicios.Select(w => (w / 100f).ToString("0.00"))));
            for (int k = 0; k < inicios.Count; k++)
            {
                int a = Mathf.Max(0, inicios[k] * win - hz * 15 / 1000);
                int fin = k + 1 < inicios.Count ? inicios[k + 1] * win - hz * 20 / 1000 : len;
                fin = Mathf.Min(fin, a + hz / 2);
                // Recortar la cola por debajo del 3 % del pico.
                while (fin > a + hz / 20 && Mathf.Abs(mono[fin - 1]) < pico * .03f) fin--;
                int m = fin - a; if (m < hz / 25) continue;
                var corte = new float[m];
                int fi = hz * 5 / 1000, fo = Mathf.Min(m / 3, hz * 40 / 1000);
                for (int i = 0; i < m; i++)
                {
                    float g = 1; if (i < fi) g = i / (float)fi; if (i > m - fo) g = (m - i) / (float)fo;
                    corte[i] = mono[a + i] * g;
                }
                var ruta = DIR + "Jugador/Pasos/" + Path.GetFileNameWithoutExtension(n) + "_" + k + ".wav";
                EscribirWav(ruta, corte, hz);
                salida.Add(ruta);
            }
        }
        AssetDatabase.Refresh();
        foreach (var r in salida)
        {
            var ai = (AudioImporter)AssetImporter.GetAtPath(r);
            var st = ai.defaultSampleSettings; st.loadType = AudioClipLoadType.DecompressOnLoad; st.compressionFormat = AudioCompressionFormat.PCM;
            ai.defaultSampleSettings = st; ai.SaveAndReimport();
        }
        return salida;
    }

    static void EscribirWav(string ruta, float[] datos, int hz)
    {
        using var w = new BinaryWriter(File.Create(ruta));
        int bytes = datos.Length * 2;
        w.Write("RIFF".ToCharArray()); w.Write(36 + bytes); w.Write("WAVE".ToCharArray());
        w.Write("fmt ".ToCharArray()); w.Write(16); w.Write((short)1); w.Write((short)1); w.Write(hz); w.Write(hz * 2); w.Write((short)2); w.Write((short)16);
        w.Write("data".ToCharArray()); w.Write(bytes);
        foreach (var v in datos) w.Write((short)Mathf.RoundToInt(Mathf.Clamp(v, -1, 1) * 32767));
    }
}
