using UnityEngine;

// Suena un acorde suave la primera vez que el jugador llega a un lugar especial.
public class Hallazgo : MonoBehaviour
{
    public float radio = 3;
    Transform jugador; AudioSource fuente; bool hecho;

    void Start()
    {
        var e = FindAnyObjectByType<Explorador>(); if (e) jugador = e.transform;
        fuente = GetComponent<AudioSource>();
    }

    void Update()
    {
        if (hecho || !jugador || !fuente) return;
        if ((jugador.position - transform.position).sqrMagnitude < radio * radio) { hecho = true; fuente.Play(); }
    }
}
