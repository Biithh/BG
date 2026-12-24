using UnityEngine;

// Las casillas del techo que están sueltas o abiertas. El sombreador del mapa lee esta tabla para
// recortar el techo en ellas (sus líneas quedan: son el perfil) y para mojarlo alrededor.
[ExecuteAlways]
public class HuecosTecho : MonoBehaviour
{
    public const float Casilla = .5f;       // lado de la cuadrícula dibujada en el techo

    public Vector2 origen;                  // plano -> mundo (x, z), el del mapa
    public Vector2 lado = new Vector2(220, 200);
    public Vector3[] huecos;                // centro de cada casilla, con la altura de su techo

    Texture2D tabla;

    void OnEnable() => Poner();

    public void Poner()
    {
        if (huecos == null || huecos.Length == 0) return;
        int nx = Mathf.CeilToInt(lado.x / Casilla), ny = Mathf.CeilToInt(lado.y / Casilla);
        var px = new Color[nx * ny];        // r: alto del techo, g: hueco, b: humedad
        foreach (var h in huecos)
        {
            int cx = Mathf.FloorToInt((h.x - origen.x) / Casilla), cy = Mathf.FloorToInt((h.z - origen.y) / Casilla);
            for (int j = -2; j <= 2; j++)
                for (int i = -2; i <= 2; i++)
                {
                    int x = cx + i, y = cy + j;
                    if (x < 0 || y < 0 || x >= nx || y >= ny) continue;
                    var c = px[y * nx + x];
                    c.r = h.y;
                    c.b = Mathf.Max(c.b, 1 - Mathf.Sqrt(i * i + j * j) / 2.9f);
                    if (i == 0 && j == 0) c.g = 1;
                    px[y * nx + x] = c;
                }
        }
        if (tabla) DestroyImmediate(tabla);
        tabla = new Texture2D(nx, ny, TextureFormat.RGBAHalf, false, true)
            { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
        tabla.SetPixels(px); tabla.Apply();
        Shader.SetGlobalTexture("_M22Huecos", tabla);
        Shader.SetGlobalFloat("_M22HayHuecos", 1);
    }

    void OnDisable()
    {
        Shader.SetGlobalFloat("_M22HayHuecos", 0);
        if (tabla) DestroyImmediate(tabla);
    }
}
