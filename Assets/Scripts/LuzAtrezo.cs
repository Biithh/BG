using UnityEngine;
using UnityEngine.Rendering;

// Luz ambiente propia de un objeto añadido después del horneado (la mide AtrezoMontaje en su sitio).
[ExecuteAlways, RequireComponent(typeof(MeshRenderer))]
public class LuzAtrezo : MonoBehaviour
{
    public float[] sh = new float[27];
    void OnEnable() { Aplicar(); }
    public void Aplicar()
    {
        var s = new SphericalHarmonicsL2(); for (int c = 0; c < 3; c++) for (int i = 0; i < 9; i++) s[c, i] = sh[c * 9 + i];
        var r = GetComponent<MeshRenderer>(); var b = new MaterialPropertyBlock();
        b.CopySHCoefficientArraysFrom(new[] { s }); r.lightProbeUsage = LightProbeUsage.CustomProvided; r.SetPropertyBlock(b);
    }
}
