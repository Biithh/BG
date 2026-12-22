using UnityEditor;
public static class CompilarEquipo15 {
    public static void Ejecutar(){
        var carpeta=System.Environment.GetEnvironmentVariable("CARTOGRAFO_SALIDA")??"Build/Windows";
        System.IO.Directory.CreateDirectory(carpeta);
        var r=BuildPipeline.BuildPlayer(new[]{"Assets/Mapa/Mapa.unity"},carpeta+"/Cartografo.exe",BuildTarget.StandaloneWindows64,BuildOptions.None);
        if(r.summary.result!=UnityEditor.Build.Reporting.BuildResult.Succeeded)throw new System.Exception(r.summary.result.ToString());
    }
}
