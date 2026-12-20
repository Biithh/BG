using System;
using UnityEditor;
using UnityEngine;
using System.IO;
using UnityEditor.Build.Reporting;

public static class Verificar {
    public static void Actualizar() {
        Montaje.RefreshMeshes();
        Windows();
    }
    public static void Windows() {
        Montaje.Create();
        var cam=Camera.main;
        var body=cam.GetComponentInParent<CharacterController>();
        if(!GameObject.Find("Verde") || !body) throw new Exception("Montaje incompleto");
        foreach(var key in new[]{"Red","Aire","Conducto","Balasto","Paso","Suela"})
            for(int i=0;i<6;i++) {
                string name=key=="Paso" || key=="Suela" ? key+i : key;
                if(!Resources.Load<AudioClip>("Audio/"+name))throw new Exception(name);
            }
        Physics.SyncTransforms();
        Vector3 start=body.transform.position;
        for(int i=0;i<160;i++)body.Move(new Vector3(0,-.05f,.04f));
        Debug.Log("Entrada "+body.transform.position);
        if(body.transform.position.z<-5 || !body.isGrounded) throw new Exception("Entrada bloqueada");
        foreach(int sign in new[]{-1,1}) {
            body.enabled=false;
            body.transform.position=new Vector3(14*sign,.04f,8);
            body.enabled=true;
            Physics.SyncTransforms();
            for(int i=0;i<700;i++)body.Move(new Vector3(-sign*.04f,-.05f,0));
            Debug.Log("Escaleras "+body.transform.position);
            if(body.transform.position.x*sign>-13 || !body.isGrounded)throw new Exception("Escalera bloqueada");
        }
        body.enabled=false;
        body.transform.position=start;
        body.enabled=true;
        var rt=RenderTexture.GetTemporary(960,540,24);
        cam.targetTexture=rt;
        var original=cam.transform.position;
        var rotation=cam.transform.rotation;
        void Foto(string label,Vector3 position,Vector3 target) {
        cam.transform.SetPositionAndRotation(position,Quaternion.LookRotation(target-position));
        cam.Render();
        RenderTexture.active=rt;
        var tex=new Texture2D(960,540,TextureFormat.RGB24,false);
        tex.ReadPixels(new Rect(0,0,960,540),0,0);
        File.WriteAllBytes("Unity"+label+".png",tex.EncodeToPNG());
        RenderTexture.active=null;
        UnityEngine.Object.DestroyImmediate(tex);
        }
        Foto("Entrada",original,original+Vector3.forward);
        Foto("Nave",new Vector3(1,1.61f,-5.51f),new Vector3(0,1.95f,5));
        Foto("Archivo",new Vector3(5.65f,1.6f,-1.7f),new Vector3(10,1.3f,0));
        Foto("Telefono",new Vector3(-6,1.61f,11.1f),new Vector3(-11,1.5f,12.6f));
        cam.transform.SetPositionAndRotation(original,rotation);
        cam.targetTexture=null;
        RenderTexture.ReleaseTemporary(rt);
        Directory.CreateDirectory("Build/Windows");
        PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
        PlayerSettings.defaultScreenWidth=1600;
        PlayerSettings.defaultScreenHeight=900;
        PlayerSettings.bundleVersion="0.1.1";
        var report=BuildPipeline.BuildPlayer(new[]{"Assets/Scenes/Edificio.unity"},"Build/Windows/Cartografo.exe",BuildTarget.StandaloneWindows64,BuildOptions.None);
        if(report.summary.result!=BuildResult.Succeeded)throw new Exception(report.summary.result.ToString());
    }
}