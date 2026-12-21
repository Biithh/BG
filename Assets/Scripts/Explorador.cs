using UnityEngine;

// Jugador de los Backrooms (Revisión 13): mirar con el ratón, WASD, Mayús para ir rápido,
// pasos que cambian con el suelo, R para volver a la entrada y Esc para el menú.
[RequireComponent(typeof(CharacterController))]
public class Explorador : MonoBehaviour
{
    [Tooltip("Tipo de suelo por celda de 2 m: 0 moqueta, 1 baldosa, 2 parqué")]
    public int[] suelo; public int ancho, alto; public float celda = 2;
    public Vector2 origen; public Vector2 signo = new Vector2(-1, -1);
    CharacterController body; Camera eyes; AudioSource steps;
    readonly AudioClip[][] clips = new AudioClip[3][];
    float tilt, drop, stride, cycle, sway, sens = 1.8f, volPasos = .6f;
    bool paused, bob = true;
    Vector3 start; Quaternion startRot;

    void Start()
    {
        body = GetComponent<CharacterController>();
        eyes = GetComponentInChildren<Camera>();
        start = transform.position; startRot = transform.rotation;
        steps = gameObject.AddComponent<AudioSource>(); steps.playOnAwake = false; steps.spatialBlend = 0;
        string[] nombres = { "Tejido", "Suela", "Paso" };
        for (int k = 0; k < 3; k++) { clips[k] = new AudioClip[6]; for (int i = 0; i < 6; i++) clips[k][i] = Resources.Load<AudioClip>("Audio/" + nombres[k] + i); }
        sens = PlayerPrefs.GetFloat("Sens13", 1.8f); volPasos = PlayerPrefs.GetFloat("Pasos13", .6f);
        Pause(false);
    }

    int Suelo(Vector3 p)
    {
        if (suelo == null || suelo.Length == 0 || p.y > .5f) return 0;
        int i = Mathf.FloorToInt((p.x * signo.x - origen.x) / celda), j = Mathf.FloorToInt((p.z * signo.y - origen.y) / celda);
        if (i < 0 || j < 0 || i >= ancho || j >= alto) return 0;
        return suelo[j * ancho + i];
    }

    void Pause(bool state)
    {
        paused = state;
        Cursor.lockState = state ? CursorLockMode.None : CursorLockMode.Locked;
        Cursor.visible = state;
    }
    void OnApplicationFocus(bool focus) { if (!focus) Pause(true); }

    void ResetPosition()
    {
        body.enabled = false; transform.SetPositionAndRotation(start, startRot); body.enabled = true;
        tilt = drop = stride = cycle = sway = 0; Pause(false);
    }

    void Update()
    {
        if (Input.GetKeyDown(KeyCode.Escape)) Pause(!paused);
        if (paused) return;
        if (Input.GetKeyDown(KeyCode.R) || transform.position.y < -3) ResetPosition();
        transform.Rotate(0, Input.GetAxisRaw("Mouse X") * sens, 0);
        tilt = Mathf.Clamp(tilt - Input.GetAxisRaw("Mouse Y") * sens, -85, 85);
        eyes.transform.localRotation = Quaternion.Euler(tilt, 0, 0);
        var dir = new Vector3((Input.GetKey(KeyCode.D) ? 1 : 0) - (Input.GetKey(KeyCode.A) ? 1 : 0), 0,
                              (Input.GetKey(KeyCode.W) ? 1 : 0) - (Input.GetKey(KeyCode.S) ? 1 : 0));
        float dt = Mathf.Min(Time.deltaTime, .05f);
        float speed = Input.GetKey(KeyCode.LeftShift) ? 4.5f : 2.72f;
        Vector3 old = transform.position;
        drop = body.isGrounded ? -3 : Mathf.Max(-16, drop - 22 * dt);
        body.Move((transform.TransformDirection(dir.normalized) * speed + Vector3.up * drop) * dt);
        Vector3 d = transform.position - old; d.y = 0;
        stride += d.magnitude; cycle = (cycle + d.magnitude) % 1.35f;
        if (stride >= (speed > 3 ? 1.19f : .91f) && body.isGrounded && d.sqrMagnitude > 1e-6f)
        {
            stride = 0; var set = clips[Suelo(transform.position)];
            var c = set[Random.Range(0, 6)];
            steps.pitch = Random.Range(.94f, 1.055f);
            if (c && volPasos > 0) steps.PlayOneShot(c, (speed > 3 ? .8f : .55f) * volPasos);
        }
        sway = Mathf.Lerp(sway, bob && d.sqrMagnitude > 1e-6f ? .018f : 0, dt * 10);
        var p = eyes.transform.localPosition; p.z = 0;
        p.y = Mathf.MoveTowards(p.y + old.y - transform.position.y, 1.61f + sway * Mathf.Sin(cycle * 4.6542f), dt * 1.9f);
        p.y = Mathf.Clamp(p.y, 1.42f, 1.76f);
        eyes.transform.localPosition = p;
    }

    void OnGUI()
    {
        if (!paused) return;
        GUILayout.BeginArea(new Rect(Screen.width / 2 - 160, Screen.height / 2 - 150, 320, 300), GUI.skin.box);
        GUILayout.Space(12);
        GUILayout.Label("CARTÓGRAFO    /    Backrooms");
        GUILayout.Space(8);
        GUILayout.Label("WASD   Andar        Mayús   Acelerar        R   Volver");
        GUILayout.Label("Sensibilidad del ratón");
        sens = GUILayout.HorizontalSlider(sens, .4f, 5);
        bob = GUILayout.Toggle(bob, " Movimiento de cámara al andar");
        GUILayout.Label("Pasos   " + Mathf.RoundToInt(volPasos * 100) + " %");
        volPasos = GUILayout.HorizontalSlider(volPasos, 0, 1);
        PlayerPrefs.SetFloat("Sens13", sens); PlayerPrefs.SetFloat("Pasos13", volPasos);
        GUILayout.Space(8);
        if (GUILayout.Button("Continuar", GUILayout.Height(30))) Pause(false);
        if (GUILayout.Button("Volver a la entrada", GUILayout.Height(30))) ResetPosition();
        if (GUILayout.Button("Salir", GUILayout.Height(30)))
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
        GUILayout.EndArea();
    }
}
