using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

// Prueba en el ejecutable (-pruebaTrepar): pulsa Espacio delante de bloques de cada altura y de
// objetos del nivel, comprueba dónde acaba el jugador y guarda capturas del motor.
public class PruebaTrepar : MonoBehaviour
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Instalar()
    {
        if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-pruebaTrepar") >= 0 && FindAnyObjectByType<Laberinto>())
            new GameObject("PruebaTrepar").AddComponent<PruebaTrepar>();
    }

    Explorador15 ex; Equipo15 equipo; CharacterController body; Camera cam; string carpeta;
    readonly List<GameObject> puestos = new List<GameObject>();
    int fallos;
    Vector3 campo; float sueloY;
    string ultimoMov; float ultimaSubida;

    void Pulsar(KeyCode k) { Mando.Ahora.Clear(); Mando.Ahora.Add(k); }

    void Colocar(Vector3 p, float rumbo, float cabeceo = 8)
    {
        body.enabled = false; ex.transform.SetPositionAndRotation(p + Vector3.up * .05f, Quaternion.Euler(0, rumbo, 0)); body.enabled = true;
        Physics.SyncTransforms();
        body.Move(Vector3.down * .12f);
        typeof(Explorador15).GetMethod("Postura", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(ex, new object[] { 0 });
        typeof(Explorador15).GetField("tilt", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(ex, cabeceo);
        typeof(Explorador15).GetField("estamina", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(ex, 1f);
        typeof(Explorador15).GetField("cansado", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).SetValue(ex, false);
    }

    GameObject Bloque(Vector3 centro, Vector3 medida, Color color)
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.transform.position = centro; go.transform.localScale = medida;
        var m = new Material(Shader.Find("Universal Render Pipeline/Unlit") ?? go.GetComponent<Renderer>().sharedMaterial.shader);
        m.color = color; if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", color);
        go.GetComponent<Renderer>().sharedMaterial = m;
        puestos.Add(go);
        return go;
    }

    // Bloque de altura h con la cara a 'lejos' metros delante del jugador (que mira a +z).
    void Objeto(float h, float lejos, float ancho = 1.3f, float fondo = .9f)
    {
        var cara = campo + Vector3.forward * lejos;
        Bloque(cara + new Vector3(0, h * .5f, fondo * .5f), new Vector3(ancho, h, fondo), new Color(.22f, .12f, .05f));
        Bloque(cara + new Vector3(0, h - .02f, fondo * .5f), new Vector3(ancho + .02f, .045f, fondo + .02f), new Color(.1f, .07f, .03f));
    }

    void Quitar() { foreach (var p in puestos) DestroyImmediate(p); puestos.Clear(); Physics.SyncTransforms(); }

    void Foto(string nombre, Camera c = null)
    {
        c = c ? c : cam;
        var rt = RenderTexture.GetTemporary(960, 540, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        var previo = RenderTexture.active;
        c.targetTexture = rt; c.Render(); RenderTexture.active = rt;
        var tex = new Texture2D(960, 540, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, 960, 540), 0, 0); tex.Apply();
        RenderTexture.active = previo; c.targetTexture = null; RenderTexture.ReleaseTemporary(rt);
        File.WriteAllBytes(Path.Combine(carpeta, nombre + ".png"), tex.EncodeToPNG()); Destroy(tex);
    }

    void Comprobar(string nombre, bool ok, string datos)
    {
        if (!ok) fallos++;
        Debug.Log($"TREPAR {(ok ? "OK " : "MAL")} {nombre}: {datos}");
    }

    // Pulsa Espacio, sigue el movimiento hasta que termine y saca capturas cada 'cada' segundos.
    IEnumerator Espacio(string nombre, float cada, bool andando = false)
    {
        var antes = ex.transform.position;
        // La cámara exterior mira de lado, desde el costado que tenga más sitio.
        var delante = ex.transform.forward; var lateral = ex.transform.right;
        var centroFoto = antes + delante * .5f + Vector3.up * 1f;
        float Libre(Vector3 dir) => Physics.Raycast(centroFoto + Vector3.up * .3f, dir, out var h, 2.9f) ? h.distance - .1f : 2.9f;
        if (Libre(-lateral) > Libre(lateral) + .2f) lateral = -lateral;
        var desde = centroFoto + lateral * Libre(lateral) + Vector3.up * .4f - delante * .4f;
        Pulsar(KeyCode.Space);
        yield return null;
        Mando.Ahora.Clear();
        string movimiento = ex.MovimientoActual;
        float t = 0, siguiente = 0, camMax = 0, huesoMax = 0, subida = 0, duracion = 0; int n = 0, resto = 30;
        var ojo = cam.transform.position; var huesos = new Vector3[24];
        for (int i = 0; i < 24; i++) huesos[i] = equipo.hombre.Punto(i);
        while ((ex.MovimientoActual != "" || resto-- > 0) && t < 5)    // y medio segundo más, al asentarse
        {
            yield return null;
            float dt = Mathf.Max(Time.deltaTime, .001f); t += dt;
            float vel = Vector3.Distance(cam.transform.position, ojo) / dt;
            if (vel > 5) Debug.Log($"TREPAR pico {nombre} t={t:0.00} dt={dt:0.000} v={vel:0.0} salto={cam.transform.position - ojo:F3} jugador={ex.transform.position:F3} local={cam.transform.localPosition:F3}");
            camMax = Mathf.Max(camMax, vel); ojo = cam.transform.position;
            for (int i = 0; i < 24; i++)
            {
                var p = equipo.hombre.Punto(i);
                huesoMax = Mathf.Max(huesoMax, Vector3.Distance(p, huesos[i]) / dt); huesos[i] = p;
            }
            subida = Mathf.Max(subida, cam.transform.position.y - antes.y);
            if (ex.MovimientoActual != "") duracion = t;
            if (t >= siguiente && ex.MovimientoActual != "")
            {
                Foto($"{nombre}_{n:00}_ojos");
                var fuera = equipo.hombre.Vista(true, 1.61f);
                fuera.transform.SetPositionAndRotation(desde, Quaternion.LookRotation(centroFoto - desde));
                equipo.Actualizar(0, 0, Vector3.zero, ex.linterna.enabled);
                Foto($"{nombre}_{n:00}_fuera", fuera);
                equipo.hombre.Vista(false, 1.61f);
                equipo.Actualizar(0, 0, Vector3.zero, ex.linterna.enabled);
                siguiente += cada; n++;
            }
        }
        var d = ex.transform.position - antes;
        ultimoMov = movimiento; ultimaSubida = subida;
        Debug.Log($"TREPAR dato {nombre}: movimiento '{movimiento}' rechazo '{ex.Rechazo}' duró {duracion:0.00} s, avanzó {d.z:0.00}, lado {d.x:0.00}, quedó {d.y:0.00} más alto, " +
                  $"cámara subió {subida:0.00}, cámara máx {camMax:0.0} m/s, hueso máx {huesoMax:0.0} m/s, postura {ex.PosturaActual}, estamina {ex.Estamina:0.00}, suelo {body.isGrounded}");
    }

    IEnumerator Start()
    {
        Application.runInBackground = true;
        QualitySettings.vSyncCount = 0; Application.targetFrameRate = 60;
        carpeta = System.Environment.GetEnvironmentVariable("TREPAR_CAPTURAS") ?? Path.Combine(Application.persistentDataPath, "PruebaTrepar");
        Directory.CreateDirectory(carpeta);
        Mando.Guion = true;
        ex = FindAnyObjectByType<Explorador15>(); body = ex.GetComponent<CharacterController>(); cam = ex.GetComponentInChildren<Camera>();
        for (int i = 0; i < 40; i++) yield return null;
        typeof(Explorador15).GetMethod("Pause", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(ex, new object[] { false });
        equipo = ex.GetComponent<Equipo15>();
        for (int i = 0; i < 20; i++) yield return null;
        // Cada foto lateral es un segundo dibujo del mismo fotograma: hay que volver a deformar la malla.
        foreach (var piel in ex.GetComponentsInChildren<SkinnedMeshRenderer>(true)) piel.forceMatrixRecalculationPerRender = true;

        // Campo de pruebas: el tramo más despejado alrededor de la entrada.
        var inicio = ex.transform.position;
        campo = inicio;
        for (int r = 0; r < 400; r++)
        {
            var p = inicio + new Vector3((r % 20 - 10) * 2, 0, (r / 20 - 10) * 2);
            if (!Physics.Raycast(p + Vector3.up, Vector3.down, out var suelo, 1.5f) || suelo.point.y > inicio.y + .1f) continue;
            if (Physics.CheckBox(p + new Vector3(0, 1.4f, .9f), new Vector3(1.4f, 1.1f, 1.9f))) continue;
            campo = new Vector3(p.x, suelo.point.y, p.z); break;
        }
        sueloY = campo.y;
        Debug.Log("TREPAR campo " + campo);

        // Los cuatro movimientos y las alturas límite.
        var casos = new (string, float, float, string)[] {
            ("escalon045", .45f, .45f, "escalon"), ("mesa080", .80f, .45f, "mesa"), ("alto120", 1.20f, .45f, "alto"),
            ("bajo033", .34f, .55f, "escalon"), ("limite062", .62f, .33f, "mesa"), ("limite130", 1.30f, .70f, "alto") };
        foreach (var (nombre, h, lejos, esperado) in casos)
        {
            Quitar(); Colocar(campo, 0); Objeto(h, lejos); Physics.SyncTransforms();
            for (int i = 0; i < 20; i++) yield return null;
            yield return Espacio(nombre, nombre.StartsWith("limite") || nombre.StartsWith("bajo") ? .6f : .2f);
            float subido = ex.transform.position.y - sueloY;
            float dentro = ex.transform.position.z - (campo.z + lejos);
            Comprobar(nombre, Mathf.Abs(subido - h) < .08f && dentro > .05f && body.isGrounded && ex.PosturaActual == 0 && ex.Rechazo == "",
                $"esperado {esperado}, altura {subido:0.00} de {h:0.00}, {dentro:0.00} m dentro");
        }

        // Con la linterna en la mano.
        Quitar(); Colocar(campo, 0); equipo.Alternar();
        yield return new WaitForSeconds(2.5f);
        Objeto(.8f, .45f); Physics.SyncTransforms();
        yield return Espacio("linterna080", .2f);
        Comprobar("linterna080", Mathf.Abs(ex.transform.position.y - sueloY - .8f) < .08f && ex.linterna.enabled, "luz " + ex.linterna.enabled);
        equipo.Alternar();
        yield return new WaitForSeconds(2);

        // Lo que no se puede: salta en el sitio.
        foreach (var (nombre, h, ancho, fondo) in new (string, float, float, float)[] {
            ("demasiado_alto", 1.55f, 1.3f, .9f), ("canto_fino", .80f, 1.3f, .14f), ("poste", .80f, .2f, .9f) })
        {
            Quitar(); Colocar(campo, 0); Objeto(h, .45f, ancho, fondo); Physics.SyncTransforms();
            for (int i = 0; i < 20; i++) yield return null;
            yield return Espacio(nombre, .25f);
            Comprobar(nombre, Mathf.Abs(ex.transform.position.y - sueloY) < .08f && ex.Rechazo != "" && ex.transform.position.z < campo.z + .3f, "rechazo " + ex.Rechazo);
        }

        // Balda encima: arriba solo se cabe agachado.
        Quitar(); Colocar(campo, 0); Objeto(.8f, .45f);
        Bloque(campo + new Vector3(0, .8f + 1.45f + .05f, .45f + .6f), new Vector3(1.4f, .1f, .8f), Color.gray); Physics.SyncTransforms();
        for (int i = 0; i < 20; i++) yield return null;
        yield return Espacio("balda", .25f);
        Comprobar("balda", Mathf.Abs(ex.transform.position.y - sueloY - .8f) < .1f && ex.PosturaActual == 1, $"postura {ex.PosturaActual}");

        // Sin nada: salto corto, quieto y corriendo.
        Quitar(); Colocar(campo, 0);
        for (int i = 0; i < 20; i++) yield return null;
        yield return Espacio("salto", .15f);
        Comprobar("salto", ultimoMov == "salto" && ultimaSubida > 1.75f && Mathf.Abs(ex.transform.position.y - sueloY) < .08f && body.isGrounded,
            $"quieto: movimiento '{ultimoMov}', la cámara llega a {ultimaSubida:0.00} m");

        // Corriendo: conserva el impulso en el aire.
        Colocar(campo + Vector3.back * 2, 0);
        for (int i = 0; i < 20; i++) yield return null;
        Mando.Abajo.Add(KeyCode.W); Mando.Abajo.Add(KeyCode.LeftShift);
        yield return new WaitForSeconds(.4f);
        float z0 = ex.transform.position.z;
        yield return Espacio("salto_corriendo", .15f);
        Mando.Abajo.Clear();
        Comprobar("salto_corriendo", ultimoMov == "salto" && ex.transform.position.z - z0 > 2f && body.isGrounded, $"avanzó {ex.transform.position.z - z0:0.00} m");

        // Desde agachado, Espacio primero levanta.
        Colocar(campo, 0);
        for (int i = 0; i < 20; i++) yield return null;
        Pulsar(KeyCode.C); yield return null; Mando.Ahora.Clear();
        for (int i = 0; i < 40; i++) yield return null;
        int agachado = ex.PosturaActual;
        yield return Espacio("levantarse", .3f);
        Comprobar("levantarse", agachado == 1 && ex.PosturaActual == 0 && ultimoMov == "", $"postura {agachado} -> {ex.PosturaActual}");

        // Bajar andando de una altura: cae y amortigua.
        Quitar(); Colocar(campo, 0); Objeto(.8f, .45f); Physics.SyncTransforms();
        for (int i = 0; i < 20; i++) yield return null;
        yield return Espacio("para_bajar", 1.5f);
        ex.transform.rotation = Quaternion.Euler(0, 180, 0);
        Mando.Abajo.Add(KeyCode.W);
        bool amortiguo = false; float espera = 0;
        while (espera < 2.5f) { espera += Time.deltaTime; amortiguo |= ex.MovimientoActual == "salto"; yield return null; if (amortiguo && ex.MovimientoActual == "") break; }
        Mando.Abajo.Clear();
        for (int i = 0; i < 30; i++) yield return null;
        Comprobar("bajar", amortiguo && ex.transform.position.y - sueloY < .1f, $"amortiguó {amortiguo}, altura {ex.transform.position.y - sueloY:0.00}");

        // R a mitad de trepar.
        Quitar(); Colocar(campo, 0); Objeto(1.2f, .45f); Physics.SyncTransforms();
        for (int i = 0; i < 20; i++) yield return null;
        Pulsar(KeyCode.Space); yield return null; Mando.Ahora.Clear();
        yield return new WaitForSeconds(.8f);
        Pulsar(KeyCode.R); yield return null; Mando.Ahora.Clear();
        for (int i = 0; i < 30; i++) yield return null;
        Comprobar("reinicio", ex.MovimientoActual == "" && body.enabled && Vector3.Distance(ex.transform.position, inicio) < .3f, "posición " + ex.transform.position);
        Quitar();

        // Objetos reales del nivel: el primero de cada tipo, de frente.
        foreach (var tipo in new[] { "Obj_silla", "Obj_caja", "Obj_maleta", "Obj_cartel", "Obj_papelera" })
        {
            bool visto = false;
            var objetos = new List<BoxCollider>();
            foreach (var c in FindObjectsByType<BoxCollider>(FindObjectsSortMode.InstanceID)) if (c.name == tipo && (objetos.Count == 0 || objetos[objetos.Count - 1].gameObject != c.gameObject)) objetos.Add(c);
            foreach (var c in objetos)
            {
                if (visto) break;
                var t = c.transform;
                // La silla se sube por delante (-z propio); el resto, por cualquier cara libre.
                foreach (var eje in new[] { -t.forward, t.forward, -t.right, t.right })
                {
                    var frente = -new Vector3(eje.x, 0, eje.z).normalized;
                    var centro = t.position;
                    var b = t.GetComponent<Renderer>().bounds; centro = b.center; centro.y = b.min.y;
                    var p = centro - frente * (Mathf.Abs(Vector3.Dot(frente, t.right)) * c.size.x * .5f + Mathf.Abs(Vector3.Dot(frente, t.forward)) * .3f + .38f);
                    Laberinto.Actual.Colocar(p);
                    Colocar(p, Quaternion.LookRotation(frente).eulerAngles.y, 25);
                    for (int i = 0; i < 20; i++) yield return null;
                    if (Vector3.Distance(ex.transform.position, p) > .3f) continue;
                    Foto($"{tipo}_antes_ojos");
                    yield return Espacio(tipo, .35f);
                    visto = true;
                    break;
                }
            }
        }

        Debug.Log($"TREPAR prueba terminada, {fallos} fallos");
#if UNITY_EDITOR
        UnityEditor.EditorApplication.Exit(fallos == 0 ? 0 : 1);
#else
        Application.Quit(fallos == 0 ? 0 : 1);
#endif
    }
}
