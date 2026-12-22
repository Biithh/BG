using UnityEngine;

// Manos y linterna mientras se salta o se trepa.
public sealed partial class Equipo15
{
    // Pose de saltar o trepar, ya en el espacio del jugador.
    public sealed class Trepa
    {
        public readonly Vector3[] pos = new Vector3[24];
        public readonly Quaternion[] rot = new Quaternion[24];
        public float peso, bajo;          // cuánto manda sobre la pose normal, y si acaba agachado
        public float apoyoI, apoyoD;      // 1 = la palma está sobre el borde
    }
    public Trepa trepa;

    void TreparMano(Transform brazo, int hueso, int lado)
    {
        hombre.ManoClip(trepa.rot[hueso], lado, out var giro);
        var p = trepa.pos[hueso] - giro * new Vector3(0, .028f, -.056f);
        brazo.localPosition = Vector3.Lerp(brazo.localPosition, p, trepa.peso);
        brazo.localRotation = Quaternion.Slerp(brazo.localRotation, giro, trepa.peso);
    }

    // Con la linterna en la mano no se suelta: se apoyan los nudillos en el borde.
    void TreparLinterna()
    {
        float k = trepa.peso * trepa.apoyoD * Curva(.718f, 1, tiempo);
        if (k <= 0) return;
        var rot = Quaternion.Euler(6, -8, -90);
        var p = trepa.pos[23] - rot * new Vector3(.045f, -.024f, -.064f) + Vector3.up * .012f;
        tubo.localPosition = Vector3.Lerp(tubo.localPosition, p, k);
        tubo.localRotation = Quaternion.Slerp(tubo.localRotation, rot, k);
        tubo.localScale = Vector3.Lerp(tubo.localScale, Vector3.one, k);
    }
}
