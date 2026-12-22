using UnityEngine;

// El cuerpo mientras se salta o se trepa.
public sealed partial class HombreBG
{
    // Orientación del guante para una mano de la coreografía.
    public void ManoClip(Quaternion q, int lado, out Quaternion giro)
    {
        int i = lado < 0 ? 15 : 23;
        var dedos = (basePos[i] - basePos[i - 1]).normalized;
        var dorso = Vector3.ProjectOnPlane(new Vector3(lado, 0, 0), dedos).normalized;
        giro = Quaternion.LookRotation(q * dedos, q * dorso);
    }

    // Mezcla la pose de saltar o trepar sobre la que ya está puesta. Con la linterna en la mano,
    // el brazo derecho va adonde esté el guante.
    public void PosarClip(Equipo15.Trepa t, Transform manoD, bool sujeta)
    {
        material.SetFloat("_Trepa", t != null && t.peso > .5f ? 1 : 0);
        if (t == null || t.peso <= 0) return;
        for (int i = 0; i < 24; i++)
        {
            pos[i] = Vector3.Lerp(pos[i], t.pos[i] - modelo.localPosition, t.peso);
            hueso[i].localRotation = Quaternion.Slerp(hueso[i].localRotation, t.rot[i], t.peso);
            hueso[i].localPosition = pos[i];
        }
        if (sujeta)
        {
            var fin = transform.InverseTransformPoint(manoD.TransformPoint(new Vector3(.045f, -.024f, -.064f))) - modelo.localPosition;
            Doblar(21, fin, new Vector3(.95f, .05f, -.65f));
            for (int i = 21; i < 24; i++) hueso[i].localPosition = pos[i];
        }
        cuello = pos[16] + modelo.localPosition;
        if (t.peso > .5f) material.SetFloat("_Agarre", 0);
    }
}
