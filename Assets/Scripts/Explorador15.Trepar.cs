using UnityEngine;

// Espacio: subirse a lo que haya delante (manos, impulso, rodilla arriba) o, si no hay nada,
// un salto corto. Al bajar de golpe, las rodillas amortiguan la caída.
public partial class Explorador15
{
    const float Entrada = .22f, Salida = .3f;          // fundidos con la pose normal, en segundos
    const float Despegue = .33f, GravedadSalto = 9.81f, AlturaSalto = .32f;
    static readonly float[] Coste = { .08f, .16f, .24f, .07f };          // estamina
    static readonly float[] Cuclillas = { 1.03f, 1.39f, 1.87f };         // donde se queda si no cabe de pie
    static readonly string[] NombreMov = { "escalon", "mesa", "alto", "salto" };

    Movimientos movimientos;
    Movimientos.Movimiento mov;
    readonly Movimientos.Pose pose = new Movimientos.Pose(), cero = new Movimientos.Pose();
    readonly Equipo15.Trepa capa = new Equipo15.Trepa();
    float tMov, tDesde, finMov, desvio, giroExtra, mirarExtra, velocidadSalto, cabeceoFinal;
    Vector3 origen, inicio, destino, ultimaPos, ojoInicio;
    Vector3 asiento, asientoPuesto;      // lo que le queda a la cámara por recorrer al acabar de trepar
    float tAsiento;
    Quaternion rumbo, rumboInicio, camInicio;
    bool enAire, despegado, agacharAlFinal, enSuelo = true;

    public bool Trepando => mov != null && mov.Tipo != Movimientos.Salto;
    bool Saltando => mov != null && mov.Tipo == Movimientos.Salto;
    public string MovimientoActual => mov == null ? "" : NombreMov[mov.Tipo];
    public string Rechazo { get; private set; }
    float TiempoAire => 2 * Mathf.Sqrt(2 * GravedadSalto * AlturaSalto) / GravedadSalto;

    void PrepararTrepar()
    {
        movimientos = new Movimientos();
        Bordes.AjustarObjetos();
    }

    static float Suave(float a, float b, float x) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(a, b, x));

    public void Saltar()
    {
        if (mov != null || !body.isGrounded) return;
        // Desde el suelo, Espacio primero levanta.
        if (postura > 0) { if (!Postura(0)) Postura(1); return; }
        float piso = transform.position.y;
        if (Physics.Raycast(transform.position + Vector3.up * .25f, Vector3.down, out var suelo, .6f,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)) piso = suelo.point.y;
        var pies = new Vector3(transform.position.x, piso, transform.position.z);
        bool hay = Bordes.Buscar(transform, pies, transform.forward, out var b, out var motivo);
        if (hay && b.tipo == Movimientos.Alto && cansado) { hay = false; motivo = "sin estamina"; }
        Rechazo = motivo;
        if (hay) Trepar(b, piso); else SaltoCorto();
    }

    void Gastar(int tipo)
    {
        estamina = Mathf.Max(0, estamina - Coste[tipo]);
        if (estamina <= 0) cansado = true;
    }

    void Trepar(Bordes.Borde b, float piso)
    {
        float dn = movimientos.DistanciaBase(b.tipo);
        // La cámara de la coreografía va unos 19 cm por delante del punto de partida.
        float d = Mathf.Clamp(b.distancia + .19f, dn - .02f, dn + .08f);
        mov = movimientos.Crear(b.tipo, b.h, d);
        origen = b.cara - b.frente * d; origen.y = piso;
        rumbo = Quaternion.LookRotation(b.frente);
        desvio = b.L - Bordes.Aterrizaje[b.tipo];
        agacharAlFinal = b.agachado;
        finMov = agacharAlFinal ? Cuclillas[b.tipo] + Salida : mov.Fin;
        inicio = ultimaPos = transform.position; rumboInicio = transform.rotation;
        destino = origen + b.frente * (d + b.L + .04f) + Vector3.up * (b.h + .02f);
        ojoInicio = eyes.transform.position; camInicio = eyes.transform.rotation;
        tMov = giroExtra = mirarExtra = 0; drop = -3; sway = 0; hombro = 0;
        asiento = asientoPuesto = Vector3.zero;
        corriendo = false;
        body.enabled = false;
        Gastar(b.tipo);
    }

    void AvanzarTrepa(float dt)
    {
        // El laberinto recoloca al jugador 150 m al cruzar el borde del mapa: todo se mueve con él.
        var salto = transform.position - ultimaPos;
        if (salto.sqrMagnitude > 25) { origen += salto; inicio += salto; destino += salto; ojoInicio += salto; }
        tMov += dt;
        giroExtra = Mathf.Clamp(giroExtra + Mando.Eje("Mouse X") * sens, -100, 100);
        mirarExtra = Mathf.Clamp(mirarExtra - Mando.Eje("Mouse Y") * sens, -60, 60);
        float t = Mathf.Min(tMov, agacharAlFinal ? Cuclillas[mov.Tipo] : mov.Fin);
        mov.Calcular(t, desvio, pose);

        float entra = Suave(0, Entrada, tMov), sale = 1 - Suave(finMov - Salida, finMov, tMov), peso = entra * sale;
        var raiz = Vector3.Lerp(inicio, destino, Suave(0, finMov - Salida, tMov));
        raiz.y = Mathf.Lerp(inicio.y, destino.y, Suave(finMov * .3f, finMov - Salida, tMov));
        var rotRaiz = Quaternion.Slerp(rumboInicio, rumbo, entra);
        transform.SetPositionAndRotation(raiz, rotRaiz);
        ultimaPos = raiz;

        // Cámara: la de la coreografía, con el ratón sumado encima.
        var ojo = origen + rumbo * pose.ojo;
        var cabeza = origen + rumbo * pose.pos[17];
        var hacia = ojo - cabeza;
        if (equipo.Obstaculo(cabeza, .08f, hacia.normalized, out var pared, hacia.magnitude))
            ojo = cabeza + hacia.normalized * Mathf.Max(0, pared.distance - .01f);
        cabeceoFinal = Mathf.Clamp(pose.mirar + mirarExtra, -85, 85);
        var giro = rumbo * Quaternion.Euler(cabeceoFinal, giroExtra, pose.roll * sale);
        int posturaFinal = agacharAlFinal ? 1 : 0;
        var ojoNormal = raiz + Vector3.up * Ojos[posturaFinal];
        ojo = Vector3.Lerp(ojoNormal, ojo, sale);
        ojo = Vector3.Lerp(ojoInicio, ojo, entra);
        giro = Quaternion.Slerp(camInicio, giro, entra);
        eyes.transform.SetPositionAndRotation(ojo, giro);

        // Cuerpo y manos, en el espacio del jugador.
        var inv = Quaternion.Inverse(rotRaiz);
        for (int i = 0; i < 24; i++)
        {
            capa.pos[i] = inv * (origen + rumbo * pose.pos[i] - raiz);
            capa.rot[i] = inv * rumbo * pose.rot[i];
        }
        capa.peso = peso;
        capa.bajo = agacharAlFinal ? 1 - sale : 0;
        capa.apoyoI = 1 - pose.sueltaI; capa.apoyoD = 1 - pose.sueltaD;
        equipo.trepa = capa;
        mostrar = Mathf.MoveTowards(mostrar, 1, dt * 4);
        if (equipo.Actualizar(dt, cycle, Vector3.zero, linterna.enabled)) Alternar();
        if (tMov >= finMov) Terminar();
    }

    void Terminar()
    {
        var ojoAntes = eyes.transform.position;
        postura = agacharAlFinal ? 1 : 0;
        body.height = Alturas[postura]; body.center = new Vector3(0, Alturas[postura] * .5f, 0);
        body.stepOffset = Mathf.Min(.32f, Alturas[postura] * .45f);
        transform.SetPositionAndRotation(destino, rumbo * Quaternion.Euler(0, giroExtra, 0));
        body.enabled = true;
        Physics.SyncTransforms();
        body.Move(Vector3.down * .06f);
        tilt = cabeceoFinal; ojos = Ojos[postura]; drop = -3; enSuelo = true;
        eyes.transform.localPosition = Vector3.up * ojos;
        eyes.transform.localRotation = Quaternion.Euler(tilt, 0, 0);
        // La cápsula puede recolocarse al apoyarse arriba: la cámara lo recorre poco a poco, sin tirón.
        asiento = ojoAntes - eyes.transform.position; tAsiento = 0;
        asientoPuesto = transform.InverseTransformVector(asiento);
        eyes.transform.localPosition += asientoPuesto;
        equipo.trepa = null; mov = null;
        NumeroPaso++; // el golpe de los pies arriba
    }

    // ---------------------------------------------------------- salto corto y aterrizaje
    void SaltoCorto()
    {
        mov = movimientos.Crear(Movimientos.Salto, 0, 3);
        mov.Calcular(0, 0, cero);
        tMov = tDesde = 0; enAire = despegado = false;
        Gastar(Movimientos.Salto);
    }

    // Al bajar de una altura se usa la última parte del salto.
    void Amortiguar()
    {
        mov = movimientos.Crear(Movimientos.Salto, 0, 3);
        mov.Calcular(0, 0, cero);
        tMov = tDesde = Despegue + TiempoAire; enAire = false; despegado = true;
    }

    // Antes de mover: el reloj del salto y el impulso.
    void AvanzarSalto(float dt, float velocidad)
    {
        if (!Saltando) return;
        tMov += dt;
        if (!despegado && tMov >= Despegue)
        {
            despegado = enAire = true;
            drop = Mathf.Sqrt(2 * GravedadSalto * AlturaSalto);
            velocidadSalto = velocidad;
        }
        // Si el suelo tarda en llegar, las piernas esperan.
        if (enAire) tMov = Mathf.Min(tMov, Despegue + TiempoAire - .02f);
    }

    // Después de mover: tocar suelo.
    void TrasMover()
    {
        bool suelo = body.isGrounded;
        if (enAire && drop < 0 && suelo)
        {
            enAire = false; drop = -3; NumeroPaso++;
            tMov = Mathf.Max(tMov, Despegue + TiempoAire);
        }
        else if (mov == null && suelo && !enSuelo && drop < -4.8f) { Amortiguar(); NumeroPaso++; }
        enSuelo = suelo;
    }

    void CamaraSalto()
    {
        if (Saltando) FlexionSalto();
        Asentar();
    }

    void Asentar()
    {
        asientoPuesto = Vector3.zero;
        if (asiento == Vector3.zero) return;
        tAsiento += Time.deltaTime;
        float queda = 1 - Suave(0, .35f, tAsiento);
        if (queda <= 0) { asiento = Vector3.zero; return; }
        asientoPuesto = transform.InverseTransformVector(asiento * queda);
        eyes.transform.localPosition += asientoPuesto;
    }

    // Sobre la cámara y el cuerpo normales: lo que se mueve la coreografía respecto a su pose inicial.
    void FlexionSalto()
    {
        float fin = mov.Fin, t = Mathf.Min(tMov, fin);
        mov.Calcular(t, 0, pose);
        float aire = Mathf.Clamp(t - Despegue, 0, TiempoAire);
        float sube = Mathf.Sqrt(2 * GravedadSalto * AlturaSalto) * aire - GravedadSalto * aire * aire * .5f;
        float peso = Suave(tDesde, tDesde + .12f, t) * (1 - Suave(fin - .25f, fin, t));
        // La subida la lleva la cápsula; aquí queda la flexión.
        var delta = pose.ojo - cero.ojo; delta.y -= sube;
        eyes.transform.localPosition = new Vector3(0, ojos, 0) + delta;
        eyes.transform.localRotation = Quaternion.Euler(Mathf.Clamp(tilt + (pose.mirar - cero.mirar) * .6f, -85, 85), 0, 0);
        var desfase = new Vector3(0, -sube, -.043f - equipo.hombre.Retro - cero.pos[0].z);
        for (int i = 0; i < 24; i++) { capa.pos[i] = pose.pos[i] + desfase; capa.rot[i] = pose.rot[i]; }
        capa.peso = peso; capa.bajo = 0; capa.apoyoI = capa.apoyoD = 0;
        equipo.trepa = capa;
        if (tMov >= fin) { mov = null; equipo.trepa = null; }
    }

    void CancelarTrepar()
    {
        mov = null; enAire = false; enSuelo = true;
        eyes.transform.localPosition -= asientoPuesto; asiento = asientoPuesto = Vector3.zero;
        if (equipo) equipo.trepa = null;
        body.enabled = true;
    }
}
