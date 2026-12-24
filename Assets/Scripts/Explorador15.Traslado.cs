using UnityEngine;

// Llevar al jugador a otro sitio (vanos que comunican salas separadas) sin arrastrar el impulso.
public partial class Explorador15
{
    public bool Escalando => Trepando;
    // Lo mismo que volver a la entrada: de pie, sin linterna y con las puertas cerradas.
    public void Renacer() => ResetPosition();

    // Panel de lugares (F9): suelta los mandos y libera el ratón mientras está abierto.
    public void Panel(bool abierto)
    {
        Pause(false);
        enabled = !abierto;
        if (abierto) { Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }
    }
    public void Inclinar(float grados) { tilt = grados; eyes.transform.localRotation = Quaternion.Euler(grados, 0, 0); }

    public void Trasladar(Vector3 pies, float rumbo)
    {
        CancelarTrepar();
        escaleras.Reiniciar(transform);
        body.enabled = false;
        transform.SetPositionAndRotation(pies, Quaternion.Euler(0, rumbo, 0));
        body.enabled = true;
        drop = 0;
        enfocada = null;
    }
}
