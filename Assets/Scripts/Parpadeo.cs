using UnityEngine;

// Fluorescente que falla: una luz en tiempo real que tiembla y se apaga a ratos,
// con su zumbido. La luz horneada del panel queda baja; esto añade el parpadeo.
[RequireComponent(typeof(Light))]
public class Parpadeo : MonoBehaviour
{
    public float intensidad = 1.2f;
    Light luz; AudioSource zumbido; float t, siguiente, objetivo = 1, actual = 1;

    void Start()
    {
        luz = GetComponent<Light>(); zumbido = GetComponent<AudioSource>();
        siguiente = Random.Range(.05f, 1.5f);
    }

    void Update()
    {
        t += Time.deltaTime;
        if (t > siguiente)
        {
            t = 0;
            float r = Random.value;
            if (r < .55f) { objetivo = Random.Range(.85f, 1f); siguiente = Random.Range(.4f, 3f); }
            else if (r < .9f) { objetivo = Random.Range(0f, .25f); siguiente = Random.Range(.03f, .12f); }
            else { objetivo = 0; siguiente = Random.Range(.6f, 2.5f); }
        }
        actual = Mathf.MoveTowards(actual, objetivo, Time.deltaTime * 40);
        luz.intensity = intensidad * actual;
        if (zumbido) zumbido.volume = .12f + .3f * actual;
    }
}
