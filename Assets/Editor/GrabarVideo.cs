using UnityEditor;
using UnityEditor.SceneManagement;

// Graba las tomas de VideoMapa sin abrir ventana:
//   VIDEO_MAPA=<carpeta> VIDEO_TOMAS=<tomas.json>
//   Unity -batchmode -projectPath . -executeMethod GrabarVideo.Ejecutar     (sin -quit)
public static class GrabarVideo
{
    public static void Ejecutar()
    {
        if (string.IsNullOrEmpty(System.Environment.GetEnvironmentVariable("VIDEO_MAPA")))
            throw new System.Exception("Falta VIDEO_MAPA");
        EditorSceneManager.OpenScene("Assets/Mapa/Mapa.unity");
        EditorApplication.EnterPlaymode();
    }
}
