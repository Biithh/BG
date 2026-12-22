using System.Collections.Generic;
using UnityEngine;

// Nivel 0 como laberinto que se cierra sobre sí mismo. El mapa mide 'periodo' metros y se repite:
// cada trozo se coloca en la copia más cercana al jugador y el jugador vuelve al dominio al salirse,
// así que andando en línea recta se regresa al punto de partida sin ver ningún salto.
// También lleva el parpadeo, la linterna sobre las superficies horneadas, unas pocas luces para
// los objetos y el zumbido de las lámparas cercanas.
[DefaultExecutionOrder(200)]
public class Laberinto : MonoBehaviour
{
    public static Laberinto Actual;

    public float periodo = 150;
    public Vector2 origen;                  // plano -> mundo (x, z)
    public Vector2 centro;                  // centro del dominio del jugador
    public Transform[] trozos;
    public Vector2[] bases;                 // posición original de cada trozo (x, z)
    public Vector4[] lamparas;              // x, alto, z en el mundo, y potencia
    public int[] grupos;
    public int[] muros;                    // por celda de 2 m: 1 = muro al este, 2 = muro al norte
    public Texture2D humedad, ruido;
    public Bounds sala0;
    public Renderer[] muebles;            // lo que no está horneado en Blender
    public Color[] luzMuebles;            // y la luz que le llega de las lámparas
    public float exposicion = 1, lucesObjetos = 9f;
    public Color niebla = new Color(.012f, .009f, .004f);
    public float nieblaInicio = 24, nieblaFin = 58;

    const int NumLuces = 14, NumZumbidos = 5;
    Explorador15 jugador;
    CharacterController cuerpo;
    Light[] luces;
    int[] lampara;
    AudioSource[] zumbidos, chispas;
    int[] lamparaSonido;
    float proxima, fa = 1, fb = 1, fAnterior = 1;
    readonly List<int> cercanas = new List<int>();

    // Copia de 'p' más cercana a 'referencia' (el mapa se repite).
    public Vector3 Cercano(Vector3 p, Vector3 referencia)
    {
        p.x += periodo * Mathf.Round((referencia.x - p.x) / periodo);
        p.z += periodo * Mathf.Round((referencia.z - p.z) / periodo);
        return p;
    }

    void Awake()
    {
        Actual = this;
        var mapa = new Texture2D(75, 75, TextureFormat.RGBA32, false, true) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Repeat };
        var px = new Color[75 * 75];
        for (int k = 0; muros != null && k < muros.Length; k++) px[k] = new Color(0, 0, muros[k] / 3f, 1);
        for (int k = 0; k < lamparas.Length; k++)
        {
            var l = lamparas[k];
            int i = Mathf.FloorToInt(Mathf.Repeat(l.x - origen.x, periodo) / 2), j = Mathf.FloorToInt(Mathf.Repeat(l.z - origen.y, periodo) / 2);
            px[j * 75 + i] = new Color(l.w, grupos[k] / 2f, px[j * 75 + i].b, 1);
        }
        mapa.SetPixels(px); mapa.Apply();
        Shader.SetGlobalTexture("_N0Lamp", mapa);
        Shader.SetGlobalTexture("_N0Humedad", humedad);
        Shader.SetGlobalTexture("_N0Ruido", ruido);
        Shader.SetGlobalVector("_N0Origen", new Vector4(origen.x, origen.y, periodo, 0));
        Globales(null);
        Iluminar();
    }

    // Luz ambiente propia de cada mueble (la de la escena es negra, así se ajustó la Sala 0).
    public void Iluminar()
    {
        var bloque = new MaterialPropertyBlock();
        for (int k = 0; muebles != null && k < muebles.Length; k++)
        {
            var r = muebles[k]; if (!r) continue;
            var c = luzMuebles[k];
            // más luz en las caras que miran al techo que en las que miran al suelo
            bloque.SetVector("unity_SHAr", new Vector4(0, c.r * .55f, 0, c.r));
            bloque.SetVector("unity_SHAg", new Vector4(0, c.g * .55f, 0, c.g));
            bloque.SetVector("unity_SHAb", new Vector4(0, c.b * .55f, 0, c.b));
            bloque.SetVector("unity_SHBr", Vector4.zero); bloque.SetVector("unity_SHBg", Vector4.zero);
            bloque.SetVector("unity_SHBb", Vector4.zero); bloque.SetVector("unity_SHC", Vector4.zero);
            bloque.SetVector("unity_ProbesOcclusion", Vector4.one);
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.CustomProvided;
            r.SetPropertyBlock(bloque);
        }
    }

    void Start()
    {
        jugador = FindAnyObjectByType<Explorador15>();
        cuerpo = jugador.GetComponent<CharacterController>();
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
        zumbidos = new AudioSource[NumZumbidos]; chispas = new AudioSource[NumZumbidos]; lamparaSonido = new int[NumZumbidos];
        for (int k = 0; k < NumZumbidos; k++)
        {
            zumbidos[k] = Fuente(zumbido, true); chispas[k] = Fuente(cebador, false); lamparaSonido[k] = -1;
        }
        Colocar(jugador.transform.position);
    }

    AudioSource Fuente(AudioClip clip, bool bucle)
    {
        var s = new GameObject("Zumbido").AddComponent<AudioSource>();
        s.transform.SetParent(transform, false);
        s.clip = clip; s.loop = bucle; s.playOnAwake = false; s.spatialBlend = 1; s.dopplerLevel = 0;
        s.rolloffMode = AudioRolloffMode.Linear; s.minDistance = 1; s.maxDistance = 11; s.volume = 0;
        return s;
    }

    // Tramos estables con ráfagas de fallos.
    static float Parpadeo(float t, float semilla)
    {
        if (Mathf.PerlinNoise(t * .45f, semilla) < .50f) return .90f + .10f * Mathf.PerlinNoise(t * 9, semilla + 3);
        float r = Mathf.PerlinNoise(t * 19f, semilla + 7);
        return r < .40f ? .05f : r < .52f ? .45f : 1f;
    }

    void Globales(Light linterna)
    {
        float t = Time.time;
        fa = Parpadeo(t, 1.3f); fb = Parpadeo(t * 1.21f, 17.8f);
        float fija = .975f + .025f * Mathf.PerlinNoise(t * 5, 41);
        Shader.SetGlobalVector("_N0Parpadeo", new Vector4(fija, fa, fb, exposicion));
        Color n = niebla;
        Shader.SetGlobalVector("_N0Niebla", new Vector4(n.r, n.g, n.b, nieblaInicio));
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

    // Trae cada trozo a la copia del mapa más cercana al jugador.
    public void Colocar(Vector3 ojo)
    {
        bool movido = false;
        for (int k = 0; k < trozos.Length; k++)
        {
            var p = Cercano(new Vector3(bases[k].x, 0, bases[k].y), ojo);
            if ((trozos[k].position - p).sqrMagnitude > 1) { trozos[k].position = p; movido = true; }
        }
        if (movido) Physics.SyncTransforms();
    }

    // El salto de borde se hace justo después de que el jugador se mueva (orden 200), antes de que
    // nadie lea su posición en LateUpdate.
    void Update()
    {
        var p = jugador.transform.position;
        var q = Cercano(p, new Vector3(centro.x, 0, centro.y));
        if ((q - p).sqrMagnitude > 1)
        {
            bool activo = cuerpo.enabled;
            cuerpo.enabled = false; jugador.transform.position = q; cuerpo.enabled = activo;
            p = q; proxima = 0;
        }
        Colocar(p);
    }

    void LateUpdate()
    {
        var p = jugador.transform.position;
        Globales(jugador.linterna);
        if (Time.time >= proxima) { proxima = Time.time + .25f; Elegir(p); }
        Animar(p);
    }

    void Elegir(Vector3 ojo)
    {
        bool enSala0 = sala0.Contains(new Vector3(ojo.x, sala0.center.y, ojo.z));
        cercanas.Clear();
        for (int k = 0; k < lamparas.Length; k++)
        {
            if (lamparas[k].w <= 0) continue;
            var p = Cercano(Posicion(k), ojo);
            var d = p - ojo; d.y = 0;
            if (d.sqrMagnitude > 26 * 26) continue;
            if (enSala0 && sala0.SqrDistance(new Vector3(p.x, sala0.center.y, p.z)) < 100) continue;
            cercanas.Add(k);
        }
        cercanas.Sort((a, b) => Lejos(a, ojo).CompareTo(Lejos(b, ojo)));
        for (int k = 0; k < NumLuces; k++) lampara[k] = k < cercanas.Count ? cercanas[k] : -1;
        for (int k = 0; k < NumZumbidos; k++) lamparaSonido[k] = !enSala0 && k < cercanas.Count && Lejos(cercanas[k], ojo) < 144 ? cercanas[k] : -1;
    }

    Vector3 Posicion(int k) => new Vector3(lamparas[k].x, lamparas[k].y, lamparas[k].z);
    float Lejos(int k, Vector3 ojo) { var d = Cercano(Posicion(k), ojo) - ojo; d.y = 0; return d.sqrMagnitude; }
    float Factor(int k) => grupos[k] == 1 ? fa : grupos[k] == 2 ? fb : 1;

    void Animar(Vector3 ojo)
    {
        for (int k = 0; k < NumLuces; k++)
        {
            int n = lampara[k];
            luces[k].enabled = n >= 0;
            if (n < 0) continue;
            var p = Cercano(Posicion(n), ojo);
            float alto = p.y; p.y -= .35f;
            luces[k].transform.position = p;
            luces[k].range = Mathf.Max(7.5f, alto + 4);
            luces[k].intensity = lucesObjetos * lamparas[n].w * Factor(n) * Mathf.Max(1, alto / 2.7f);
        }
        bool cae = Mathf.Min(fa, fb) < .2f && fAnterior >= .2f;
        fAnterior = Mathf.Min(fa, fb);
        for (int k = 0; k < NumZumbidos; k++)
        {
            int n = lamparaSonido[k];
            var s = zumbidos[k];
            if (n < 0 || !s.clip) { s.volume = 0; if (s.isPlaying) s.Stop(); continue; }
            var p = Cercano(Posicion(n), ojo);
            s.transform.position = p; chispas[k].transform.position = p;
            s.volume = .16f * Factor(n) * lamparas[n].w * (jugador.EnPausa ? 0 : 1);
            if (!s.isPlaying) { s.time = Random.Range(0, s.clip.length * .9f); s.Play(); }
            if (cae && grupos[n] > 0 && chispas[k].clip && !jugador.EnPausa && Random.value < .5f)
            {
                chispas[k].volume = .25f; chispas[k].pitch = Random.Range(.9f, 1.1f); chispas[k].Play();
            }
        }
    }
}
