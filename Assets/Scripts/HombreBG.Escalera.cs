using UnityEngine;

// Cuerpo en las escaleras: cadera sobre la rampa, tronco inclinado y pies en sus peldaños.
public sealed partial class HombreBG
{
    // Cuánto se ha subido o bajado el cuerpo respecto a la cápsula en este fotograma.
    public float Desfase { get; private set; }

    // Lo que hay que sumar a la altura de la cápsula para mirar el cuerpo sin tirones en la escalera.
    public float Alisado => equipo.escalera == null ? 0 : (equipo.escalera.Cuerpo - equipo.transform.position.y) * equipo.escalera.Peso;

    void Escalonar(Escaleras e, float carrera)
    {
        Desfase = 0;
        if (e == null || e.Peso <= 0) return;
        float w = e.Peso;
        var raiz = equipo.transform;
        // La altura de la cadera no la pone el ciclo de andar, sino la escalera, con un leve vaivén.
        float vaiven = .012f * Mathf.Cos(4 * Mathf.PI * (e.Fase - .28f));
        float dy = (e.Cadera - raiz.position.y + basePos[0].y - pos[0].y - e.Hundir + vaiven) * w;
        var objetivo = new Vector3[2];
        for (int lado = 0; lado < 2; lado++)
        {
            int k = lado == 0 ? 1 : 5;
            var p = raiz.InverseTransformPoint(e.Pie[lado]) - modelo.localPosition;
            p.y += basePos[k + 2].y;
            p.z -= .04f;    // se centra la suela, no el tobillo: la puntera no se mete en la contrahuella
            // El talón se levanta girando sobre la puntera, que no se mueve.
            var dedos = basePos[k + 3] - basePos[k + 2];
            p += dedos - Quaternion.Euler(e.Punta[lado], 0, 0) * dedos;
            objetivo[lado] = Vector3.Lerp(pos[k + 2], p, w);
        }
        Desfase = dy;
        var inclinar = Quaternion.Euler((e.Sube ? 9 : 1) * w * (1 + carrera * .5f), 0, 0);
        var eje = pos[0];
        for (int i = 0; i < 24; i++)
        {
            if (i >= 9)
            {
                pos[i] = eje + inclinar * (pos[i] - eje);
                if (i < 16 || i > 19) hueso[i].localRotation = inclinar * hueso[i].localRotation;
            }
            pos[i] += Vector3.up * dy;
        }
        for (int lado = 0; lado < 2; lado++)
        {
            int k = lado == 0 ? 1 : 5;
            float signo = lado == 0 ? -1 : 1;
            var pieAntes = hueso[k + 2].localRotation;
            var dedosAntes = hueso[k + 3].localRotation;
            Doblar(k, objetivo[lado], new Vector3(signo * .1f, 0, 1), PesoMarcha * (1 - w));
            var plano = Quaternion.Euler(0, signo * 7, 0);
            var pie = Quaternion.Slerp(pieAntes, plano * Quaternion.Euler(e.Punta[lado], 0, 0), w);
            hueso[k + 2].localRotation = pie;
            // Con la puntera en el suelo los dedos siguen planos; en el aire van con el pie.
            hueso[k + 3].localRotation = Quaternion.Slerp(dedosAntes, e.Apoyado[lado] ? plano : pie, w);
            pos[k + 3] = pos[k + 2] + pie * (basePos[k + 3] - basePos[k + 2]);
        }
    }
}
