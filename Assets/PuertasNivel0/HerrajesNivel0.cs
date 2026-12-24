using UnityEngine;

// Puerta15 y el jugador controlan el tiempo, también durante pausas y bloqueos.
public sealed class HerrajesNivel0 : MonoBehaviour
{
    public Transform manilla;
    public AudioSource mecanismo, giro;
    public AudioClip pestillo, bisagra, cierre;
    public float segundosGiro = .72f;
    bool girando, bloqueada;
    const float Retraso = .13f;
    public bool Frenada => bloqueada;

    public void Iniciar(bool abre)
    {
        Reiniciar();
        if (abre) mecanismo.PlayOneShot(pestillo, .85f);
    }

    public float Progreso(float tiempo, bool abre)
    {
        return Mathf.Clamp01((tiempo - (abre ? Retraso : 0f)) / segundosGiro);
    }

    public void Bloquear()
    {
        if (girando && !bloqueada) { giro.Pause(); bloqueada = true; }
    }

    public void Animar(float tiempo, float t, bool abre)
    {
        float bajada = abre ? Mathf.SmoothStep(0,1,tiempo / Retraso)
            * (1-Mathf.SmoothStep(0,1,(tiempo-.19f)/.17f)) : 0;
        manilla.localRotation = Quaternion.Euler(0,0,26*bajada);
        if (bloqueada) { giro.UnPause(); bloqueada = false; }
        if (!girando && t>0 && t<1) {
            girando = true;
            giro.clip = bisagra;
            giro.pitch = bisagra.length / segundosGiro * (abre ? 1f : 1.04f);
            giro.Play();
        }
        if (t>=1 && !abre) mecanismo.PlayOneShot(cierre);
    }

    public void Reiniciar()
    {
        mecanismo.Stop(); giro.Stop();
        girando = bloqueada = false;
        manilla.localRotation = Quaternion.identity;
    }
}
