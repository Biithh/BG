using System.Collections.Generic;
using UnityEngine;

// El mapa de la Revisión 22 en marcha: parpadeo, linterna sobre las superficies horneadas, los datos
// que usa el suelo mojado para reflejar los paneles, unas pocas luces para el cuerpo del jugador y el
// zumbido y los chispazos de las lámparas cercanas. Es lo que hacía Laberinto.cs, sin repetir el mapa.
[DefaultExecutionOrder(200)]
public partial class Mapa22 : MonoBehaviour
{
    public Vector2 origen;                  // plano -> mundo (x, z)
    public Vector2 lado = new Vector2(220, 200);
    public Vector4[] lamparas;              // x, alto, z en el mundo, y potencia
    public int[] grupos;
    public Vector2[] medidas;               // medio ancho y medio largo de cada panel
    public Texture2D humedad, ruido, muros;
    public Bounds sala0;
    public float exposicion = 1, lucesObjetos = 6f;
    public Texture3D tabla;                 // la curva de color de los renders
    public Color niebla = new Color(.010f, .008f, .004f);
    public float nieblaInicio = 45, nieblaFin = 150;

    const int NumLuces = 14, NumZumbidos = 5;
    Explorador15 jugador;
    Light[] luces;
    int[] lampara;
    AudioSource[] zumbidos, chispas;
    int[] lamparaSonido;
    float proxima, fa = 1, fb = 1;
    AudioClip clac;
    readonly List<int> cercanas = new List<int>();

    Texture2D ambiente;
    float[] luzLocal;

    void Awake()
    {
        ambiente = new Texture2D(880, 800, TextureFormat.RGBA32, false, true)
            { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
        ambiente.LoadRawTextureData(Resources.Load<TextAsset>("Ambiente22").bytes);
        ambiente.Apply(false, false);
        Shader.SetGlobalTexture("_M22Ambiente", ambiente);
        luzLocal = new float[lamparas.Length];
        int nx = Mathf.CeilToInt(lado.x / 2), ny = Mathf.CeilToInt(lado.y / 2);
        var a = new Color[nx * ny]; var b = new Color[nx * ny];
        for (int k = 0; k < lamparas.Length; k++)
        {
            var l = lamparas[k];
            if (l.w <= 0) continue;
            float x = l.x - origen.x, z = l.z - origen.y;
            var ambientePanel = ambiente.GetPixelBilinear(x / lado.x, z / lado.y);
            luzLocal[k] = Mathf.Max(.045f, l.y > 5.2f ? ambientePanel.g : ambientePanel.r);
            int i = Mathf.Clamp(Mathf.FloorToInt(x / 2), 0, nx - 1), j = Mathf.Clamp(Mathf.FloorToInt(z / 2), 0, ny - 1);
            int c = j * nx + i;
            if (a[c].r >= l.w) continue;
            a[c] = new Color(l.w, grupos[k] / 2f, x - (i + .5f) * 2, z - (j + .5f) * 2);
            b[c] = new Color(l.y, medidas[k].x, medidas[k].y, 0);
        }
        Shader.SetGlobalTexture("_M22Lamp", Tabla(a, nx, ny));
        Shader.SetGlobalTexture("_M22LampB", Tabla(b, nx, ny));
        Shader.SetGlobalVector("_M22Plano", new Vector4(lado.x, lado.y, nx, ny));
        Shader.SetGlobalTexture("_M22Humedad", humedad);
        Shader.SetGlobalTexture("_M22Ruido", ruido);
        Shader.SetGlobalTexture("_M22Muros", muros);
        Shader.SetGlobalVector("_N0Origen", new Vector4(origen.x, origen.y, 0, 0));
        Globales(null);
    }

    static Texture2D Tabla(Color[] px, int nx, int ny)
    {
        var t = new Texture2D(nx, ny, TextureFormat.RGBAHalf, false, true) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
        t.SetPixels(px); t.Apply();
        return t;
    }

    void Start()
    {
        jugador = FindAnyObjectByType<Explorador15>();
        luces = new Light[NumLuces]; lampara = new int[NumLuces];
        for (int k = 0; k < NumLuces; k++)
        {
            var l = new GameObject("LuzCercana").AddComponent<Light>();
            l.transform.SetParent(transform, false);
            l.type = LightType.Point; l.color = new Color(1, .88f, .62f); l.shadows = LightShadows.None; l.enabled = false;
            luces[k] = l; lampara[k] = -1;
        }
        var zumbido = Resources.Load<AudioClip>("Reactancia20");
        var cebador = Resources.Load<AudioClip>("Cebador20");
        clac = Resources.Load<AudioClip>("ApagadoTubo");
        zumbidos = new AudioSource[NumZumbidos]; chispas = new AudioSource[NumZumbidos]; lamparaSonido = new int[NumZumbidos];
        for (int k = 0; k < NumZumbidos; k++)
        {
            zumbidos[k] = Fuente(zumbido, true); chispas[k] = Fuente(cebador, false); chispas[k].volume = .3f; lamparaSonido[k] = -1;
        }
    }

    AudioSource Fuente(AudioClip clip, bool bucle)
    {
        var s = new GameObject("Zumbido").AddComponent<AudioSource>();
        s.transform.SetParent(transform, false);
        s.clip = clip; s.loop = bucle; s.playOnAwake = false; s.spatialBlend = 1; s.dopplerLevel = 0;
        s.rolloffMode = AudioRolloffMode.Linear; s.minDistance = 1; s.maxDistance = 11; s.volume = 0;
        return s;
    }

    public void Globales(Light linterna)
    {
        float t = Time.time;
        Apagado(t, out fa, out fb);
        float fija = .975f + .025f * Mathf.PerlinNoise(t * 5, 41);
        Shader.SetGlobalVector("_N0Parpadeo", new Vector4(fija, fa, fb, exposicion));
        Shader.SetGlobalTexture("_M22Tabla", tabla);
        Shader.SetGlobalVector("_N0Niebla", new Vector4(niebla.r, niebla.g, niebla.b, nieblaInicio));
        Shader.SetGlobalFloat("_N0NieblaFin", nieblaFin);
        if (linterna && linterna.enabled)
        {
            var c = linterna.color.linear * linterna.intensity;
            var p = linterna.transform.position; var d = linterna.transform.forward;
            Shader.SetGlobalVector("_N0LinPos", new Vector4(p.x, p.y, p.z, linterna.range));
            Shader.SetGlobalVector("_N0LinDir", new Vector4(d.x, d.y, d.z, Mathf.Cos(linterna.spotAngle * .5f * Mathf.Deg2Rad)));
            Shader.SetGlobalVector("_N0LinColor", new Vector4(c.r, c.g, c.b, Mathf.Cos(linterna.innerSpotAngle * .5f * Mathf.Deg2Rad)));
        }
        else Shader.SetGlobalVector("_N0LinColor", new Vector4(0, 0, 0, 1));
    }

    void LateUpdate()
    {
        var p = jugador.transform.position;
        Globales(jugador.linterna);
        if (Time.time >= proxima) { proxima = Time.time + .25f; Elegir(p); }
        Animar();
    }

    Vector3 Posicion(int k) => new Vector3(lamparas[k].x, lamparas[k].y, lamparas[k].z);
    // Distancia en planta, penalizando las de otra altura (salas hundidas y pisos).
    float Lejos(int k, Vector3 ojo) { var d = Posicion(k) - ojo; float alto = Mathf.Max(0, Mathf.Abs(d.y - 2) - 2); d.y = alto * 3; return d.sqrMagnitude; }
    float Factor(int k) => grupos[k] == 1 ? fa : grupos[k] == 2 ? fb : 1;

    public void Elegir(Vector3 ojo)
    {
        bool enSala0 = sala0.Contains(new Vector3(ojo.x, sala0.center.y, ojo.z));
        cercanas.Clear();
        for (int k = 0; k < lamparas.Length; k++)
        {
            if (lamparas[k].w <= 0 || Lejos(k, ojo) > 26 * 26) continue;
            if (enSala0 && sala0.SqrDistance(new Vector3(lamparas[k].x, sala0.center.y, lamparas[k].z)) < 100) continue;
            cercanas.Add(k);
        }
        cercanas.Sort((x, y) => Lejos(x, ojo).CompareTo(Lejos(y, ojo)));
        for (int k = 0; k < NumLuces; k++) lampara[k] = k < cercanas.Count ? cercanas[k] : -1;
        for (int k = 0; k < NumZumbidos; k++) lamparaSonido[k] = !enSala0 && k < cercanas.Count && Lejos(cercanas[k], ojo) < 144 ? cercanas[k] : -1;
    }

    void Animar()
    {
        SonidoApagado(clac, Time.time);
        for (int k = 0; k < NumLuces; k++)
        {
            int n = lampara[k];
            luces[k].enabled = n >= 0;
            if (n < 0) continue;
            var p = Posicion(n); p.y -= .35f;
            luces[k].transform.position = p;
            luces[k].range = 7.5f;
            luces[k].intensity = lucesObjetos * lamparas[n].w * Factor(n) * luzLocal[n];
        }
        for (int k = 0; k < NumZumbidos; k++)
        {
            int n = lamparaSonido[k];
            var s = zumbidos[k];
            if (n < 0 || !s.clip) { s.volume = 0; if (s.isPlaying) s.Stop(); continue; }
            s.transform.position = Posicion(n); chispas[k].transform.position = Posicion(n);
            s.volume = .16f * Factor(n) * lamparas[n].w * (jugador.EnPausa ? 0 : 1);
            if (!s.isPlaying) { s.time = Random.Range(0, s.clip.length * .9f); s.Play(); }
        }
    }
}
