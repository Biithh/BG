using System.Collections.Generic;
using UnityEngine;

// Mandos del jugador, con la posibilidad de que los lleve un guion (el grabador de vídeo).
// En una partida normal Guion es falso y esto es exactamente Input.
public static class Mando
{
    public static bool Guion;
    public static readonly HashSet<KeyCode> Abajo = new HashSet<KeyCode>(), Ahora = new HashSet<KeyCode>();
    public static Vector2 Giro, PunteroGuion;

    public static bool Tecla(KeyCode k) => Guion ? Abajo.Contains(k) : Input.GetKey(k);
    public static bool Pulsada(KeyCode k) => Guion ? Ahora.Contains(k) : Input.GetKeyDown(k);
    public static float Eje(string n) => Guion ? (n == "Mouse X" ? Giro.x : n == "Mouse Y" ? Giro.y : 0) : Input.GetAxisRaw(n);
    public static bool Clic(int b) => Guion ? Ahora.Contains(KeyCode.Mouse0 + b) : Input.GetMouseButtonDown(b);
    public static Vector3 Puntero => Guion ? (Vector3)PunteroGuion : Input.mousePosition;
    public static float Rueda => Guion ? 0 : Input.mouseScrollDelta.y;
}
