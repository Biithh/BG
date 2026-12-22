using UnityEditor;
public class TexturaHombre : AssetPostprocessor {
    void OnPreprocessTexture(){
        if(!assetPath.StartsWith("Assets/Resources/Explorador/"))return;
        var t=(TextureImporter)assetImporter;
        t.sRGBTexture=assetPath.EndsWith("Color.jpg");
        t.maxTextureSize=4096;
        t.mipmapEnabled=true;
        t.textureCompression=TextureImporterCompression.CompressedHQ;
    }
}
