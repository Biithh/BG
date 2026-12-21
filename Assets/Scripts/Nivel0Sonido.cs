using UnityEngine;

// Sonido del Nivel 0 (Backrooms 15): capas de ambiente en bucle con fundido cruzado,
// pasos según postura y velocidad, respiración al agotarse y sucesos lejanos poco frecuentes.
// Los sucesos usan azar con enfriamiento largo: puede pasar mucho tiempo sin ninguno.
[RequireComponent(typeof(Explorador15))]
public class Nivel0Sonido : MonoBehaviour
{
    [System.Serializable] public class Capa { public AudioClip clip; [Range(0,1)] public float volumen = .1f; }
    public Capa[] ambiente;
    public AudioClip[] pasos;
    public AudioClip respiracionAgotado;
    public AudioClip[] sucesosLejanos;   // pasos lejanos, golpes
    public AudioClip[] sucesosCercanos;  // parpadeo y zumbido eléctrico, desde el techo
    public float volumenPasos = .32f, volumenRespiracion = .38f, volumenSucesos = .55f;
    public Vector2 esperaSucesos = new Vector2(75, 210);

    const float Fundido = 1.6f;
    Explorador15 ex;
    CharacterController body;
    AudioSource[,] bucles;
    float[] siguiente;
    int[] activo;
    AudioSource pie, aliento, suceso;
    Vector3 ultima;
    int pasoAnterior;
    float proximoSuceso, alientoObjetivo, desplazamiento;
    int ultimoPaso = -1, ultimoSuceso = -1;
    Vector3 deriva;
    // Para las misiones: cuántos sucesos han sonado y dónde empezó el último.
    public int Sucesos { get; private set; }
    public Vector3 OrigenSuceso { get; private set; }

    AudioSource Fuente(string nombre, Transform padre, bool espacial)
    {
        var go = new GameObject(nombre); go.transform.SetParent(padre, false);
        var s = go.AddComponent<AudioSource>(); s.playOnAwake = false; s.spatialBlend = espacial ? 1 : 0;
        if (espacial) { s.rolloffMode = AudioRolloffMode.Logarithmic; s.minDistance = 3; s.maxDistance = 45; s.dopplerLevel = 0; s.spread = 60; }
        return s;
    }

    void Start()
    {
        ex = GetComponent<Explorador15>(); body = GetComponent<CharacterController>();
        if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-prueba15") >= 0) { enabled = false; return; }
        bucles = new AudioSource[ambiente.Length, 2]; siguiente = new float[ambiente.Length]; activo = new int[ambiente.Length];
        for (int i = 0; i < ambiente.Length; i++)
        {
            for (int j = 0; j < 2; j++) { bucles[i, j] = Fuente("Ambiente" + i + "_" + j, transform, false); bucles[i, j].clip = ambiente[i].clip; }
            if (!ambiente[i].clip) continue;
            // Cada capa arranca en un punto distinto para que no coincidan los empalmes.
            var s = bucles[i, 0]; s.time = Random.Range(0, ambiente[i].clip.length * .6f); s.volume = 0; s.Play();
            siguiente[i] = Time.time + ambiente[i].clip.length - s.time - Fundido;
        }
        pie = Fuente("Pasos", transform, false);
        aliento = Fuente("Respiracion", transform, false); aliento.clip = respiracionAgotado; aliento.loop = true; aliento.volume = 0;
        suceso = Fuente("Suceso", null, true);
        ultima = transform.position;
        proximoSuceso = Time.time + Random.Range(50, 110);
    }

    void Update()
    {
        float nivel = Mathf.Clamp(ex.NivelAmbiente, 0, 4);
        // Ambiente: dos fuentes por capa que se relevan con un fundido cruzado.
        for (int i = 0; i < ambiente.Length; i++)
        {
            if (!ambiente[i].clip) continue;
            var a = bucles[i, activo[i]]; var b = bucles[i, 1 - activo[i]];
            float objetivo = ambiente[i].volumen * nivel;
            if (Time.time >= siguiente[i])
            {
                b.time = 0; b.volume = 0; b.Play(); activo[i] = 1 - activo[i];
                siguiente[i] = Time.time + ambiente[i].clip.length - Fundido;
                var t = a; a = b; b = t;
            }
            float paso = Time.deltaTime / Fundido * Mathf.Max(objetivo, .02f);
            a.volume = Mathf.MoveTowards(a.volume, objetivo, paso);
            if (b.isPlaying) { b.volume = Mathf.MoveTowards(b.volume, 0, paso); if (b.volume <= 0) b.Stop(); }
        }

        // Pasos: uno por zancada recorrida en el suelo; tumbado solo un roce muy bajo.
        var d = transform.position - ultima; d.y = 0; ultima = transform.position;
        if (body.isGrounded && !ex.EnPausa && pasos.Length > 0 && d.magnitude < 1)
        {
            int postura = ex.PosturaActual;
            if (pasoAnterior != ex.NumeroPaso)
            {
                pasoAnterior=ex.NumeroPaso;
                int k = Random.Range(0, pasos.Length);
                if (pasos.Length > 1 && k == ultimoPaso) k = (k + 1) % pasos.Length;
                ultimoPaso = k;
                float v = ex.Corriendo ? 1.45f : postura == 0 ? 1 : postura == 1 ? .45f : .22f;
                pie.pitch = Random.Range(.92f, 1.06f) * (ex.Corriendo ? 1.06f : postura == 2 ? .85f : 1);
                pie.PlayOneShot(pasos[k], volumenPasos * v * Random.Range(.85f, 1f));
            }
        }
        else pasoAnterior=ex.NumeroPaso;

        // Respiración: entra al agotarse y se apaga al recuperar aire.
        if (respiracionAgotado)
        {
            if (ex.Cansado) alientoObjetivo = volumenRespiracion;
            else if (ex.Estamina > .6f) alientoObjetivo = 0;
            if (alientoObjetivo > 0 && !aliento.isPlaying) { aliento.time = 0; aliento.Play(); }
            aliento.volume = Mathf.MoveTowards(aliento.volume, alientoObjetivo, Time.deltaTime * (alientoObjetivo > 0 ? .9f : .12f));
            if (alientoObjetivo <= 0 && aliento.volume <= 0 && aliento.isPlaying) aliento.Stop();
        }

        // Sucesos: el reloj se detiene en pausa y nunca se solapan.
        if (ex.EnPausa) proximoSuceso += Time.deltaTime;
        else if (suceso.isPlaying) { suceso.transform.position += deriva * Time.deltaTime; proximoSuceso = Mathf.Max(proximoSuceso, Time.time + esperaSucesos.x); }
        else if (Time.time >= proximoSuceso) Suceso();
    }

    void Suceso()
    {
        proximoSuceso = Time.time + Random.Range(esperaSucesos.x, esperaSucesos.y);
        int lejanos = sucesosLejanos.Length, total = lejanos + sucesosCercanos.Length;
        if (total == 0) return;
        int k = Random.Range(0, total);
        if (total > 1 && k == ultimoSuceso) k = (k + 1) % total;
        ultimoSuceso = k;
        bool lejos = k < lejanos;
        var clip = lejos ? sucesosLejanos[k] : sucesosCercanos[k - lejanos];
        float ang = Random.Range(0, Mathf.PI * 2);
        var dir = new Vector3(Mathf.Cos(ang), 0, Mathf.Sin(ang));
        float dist = lejos ? Random.Range(14f, 26f) : Random.Range(3.5f, 8f);
        suceso.transform.position = transform.position + dir * dist + Vector3.up * (lejos ? 1.2f : 2.6f);
        // Los pasos lejanos cruzan de lado, sin acercarse.
        deriva = lejos && clip.name.Contains("footsteps") ? Vector3.Cross(Vector3.up, dir) * Random.Range(.9f, 1.4f) * (Random.value < .5f ? -1 : 1) : Vector3.zero;
        suceso.pitch = Random.Range(.94f, 1.03f);
        suceso.clip = clip; suceso.volume = volumenSucesos * (lejos ? 1 : .6f) * Mathf.Clamp(ex.NivelAmbiente, .3f, 2);
        suceso.Play();
        Sucesos++; OrigenSuceso = suceso.transform.position;
    }
}
