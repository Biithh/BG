using UnityEngine;

// Cuerpo en las escaleras: cadera a la altura suavizada, tronco inclinado y pies en sus peldaños.
public sealed partial class HombreBG
{
    // Cuánto se ha subido o bajado el cuerpo respecto a la cápsula en este fotograma.
    public float Desfase { get; private set; }

    void Escalonar(Escaleras e, float carrera)
    {
        Desfase = 0;
        if (e == null || e.Peso <= 0) return;
        float w = e.Peso;
        var raiz = equipo.transform;
        var objetivo = new Vector3[2];
        float dy = (e.Cuerpo - raiz.position.y) * w - .035f * w;   // rodillas algo sueltas
        for (int lado = 0; lado < 2; lado++)
        {
            int k = lado == 0 ? 1 : 5;
            var p = raiz.InverseTransformPoint(e.Pie[lado]) - modelo.localPosition;
            p.y += basePos[k + 2].y;
            objetivo[lado] = Vector3.Lerp(pos[k + 2], p, w);
            // La cadera baja lo justo para que las dos piernas lleguen.
            float largo = ((basePos[k + 1] - basePos[k]).magnitude + (basePos[k + 2] - basePos[k + 1]).magnitude) * .985f;
            var cadera = pos[k] + Vector3.up * dy;
            float h = new Vector2(objetivo[lado].x - cadera.x, objetivo[lado].z - cadera.z).magnitude;
            float alto = cadera.y - objetivo[lado].y, maximo = Mathf.Sqrt(Mathf.Max(0, largo * largo - h * h));
            if (alto > maximo) dy -= alto - maximo;
        }
        Desfase = dy;
        var inclinar = Quaternion.Euler((e.Sube ? 9 : -2) * w * (1 + carrera * .5f), 0, 0);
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
            var plano = Quaternion.Euler(e.Punta[lado], signo * 7, 0);
            var pie = Quaternion.Slerp(pieAntes, plano, w);
            hueso[k + 2].localRotation = pie;
            hueso[k + 3].localRotation = Quaternion.Slerp(dedosAntes, plano, w);
            pos[k + 3] = pos[k + 2] + pie * (basePos[k + 3] - basePos[k + 2]);
        }
    }
}
