using UnityEngine;

// Busca delante del jugador un borde al que subirse y comprueba que arriba hay sitio de verdad
// para las manos, los pies y el cuerpo.
public static class Bordes
{
    public struct Borde
    {
        public int tipo;            // Movimientos.Escalon, Mesa o Alto
        public float h, distancia;  // altura del borde sobre el suelo y distancia del jugador a su cara
        public float L;             // dónde queda la cadera, desde la cara hacia dentro
        public Vector3 cara, frente; // punto de la cara a ras de suelo y dirección hacia el objeto
        public bool agachado;       // arriba no se cabe de pie
    }

    const float AlturaMin = .30f, AlturaMax = 1.32f, Alcance = .75f;
    // Dónde cae la cadera en la coreografía de cada movimiento, desde la cara del objeto.
    public static readonly float[] Aterrizaje = { .26f, .36f, .36f };
    static readonly float[] Rayos = { .31f, .4f, .5f, .65f, .8f, .95f, 1.1f, 1.25f };
    static readonly float[] Lados = { 0, .1f, -.1f, .2f, -.2f, .3f, -.3f };
    static readonly float[] Fondos = { .30f, .22f, .16f, .11f };
    // Primero donde cabe el cuerpo entero (así no se recoloca al llegar) y, si no, más ajustado.
    static readonly float[] Holguras = { .30f, .22f };
    static readonly RaycastHit[] golpes = new RaycastHit[24];
    static readonly Collider[] solapes = new Collider[24];

    static bool Rayo(Transform propio, Vector3 origen, Vector3 dir, float largo, out RaycastHit cerca)
    {
        int n = Physics.RaycastNonAlloc(origen, dir, golpes, largo, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
        cerca = default; bool hay = false;
        for (int i = 0; i < n; i++)
        {
            if (golpes[i].collider.transform.IsChildOf(propio) || golpes[i].distance > largo) continue;
            cerca = golpes[i]; largo = golpes[i].distance; hay = true;
        }
        return hay;
    }

    static bool Ocupado(Transform propio, Vector3 a, Vector3 b, float radio)
    {
        int n = Physics.OverlapCapsuleNonAlloc(a, b, radio, solapes, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
        for (int i = 0; i < n; i++) if (!solapes[i].transform.IsChildOf(propio)) return true;
        return false;
    }

    // Objetos cuya forma no admite subirse: el cartel es de dos hojas y la papelera está abierta.
    static bool Prohibido(Collider c) => c.name == "Obj_cartel" || c.name == "Obj_papelera" || c.GetComponent<Puerta15>();

    // ¿Hay superficie a la altura del borde en este punto?
    static bool Pisa(Transform propio, Vector3 punto, float cima)
    {
        punto.y = cima + .3f;
        return Rayo(propio, punto, Vector3.down, .6f, out var h) && Mathf.Abs(h.point.y - cima) <= .05f && !Prohibido(h.collider);
    }

    public static bool Buscar(Transform jugador, Vector3 pies, Vector3 mira, out Borde borde, out string motivo)
    {
        borde = default; motivo = "nada delante";
        var derechaMira = Vector3.Cross(Vector3.up, mira);
        RaycastHit cara = default; float cerca = Alcance; bool hay = false;
        foreach (var alto in Rayos)
            for (int k = -1; k <= 1; k++)
                if (Rayo(jugador, pies + Vector3.up * alto + derechaMira * (.12f * k), mira, cerca, out var h) && Mathf.Abs(h.normal.y) < .35f)
                { cara = h; cerca = h.distance; hay = true; }
        if (!hay) return false;
        if (Prohibido(cara.collider)) { motivo = "no se puede subir a " + cara.collider.name; return false; }
        // La silla, solo por delante: por los lados la pierna atravesaría el reposabrazos.
        if (cara.collider.name == "Obj_silla" && Vector3.Dot(mira, cara.collider.transform.forward) < .7f)
        { motivo = "la silla solo por delante"; return false; }
        var n = new Vector3(cara.normal.x, 0, cara.normal.z).normalized;
        var frente = -n;
        if (Vector3.Dot(frente, mira) < .5f) { motivo = "cara muy de lado"; return false; }
        float distancia = Vector3.Dot(pies - cara.point, n);
        if (distancia > Alcance) { motivo = "lejos"; return false; }
        var derecha = Vector3.Cross(Vector3.up, frente);
        var enCara = pies + frente * distancia;

        motivo = "no hay sitio";
        foreach (var lado in Lados)
        {
            var c = enCara + derecha * lado; c.y = pies.y;
            var sonda = c + frente * .06f; sonda.y = pies.y + 1.5f;
            if (Ocupado(jugador, sonda, sonda, .01f)) { motivo = "demasiado alto"; continue; }
            if (!Rayo(jugador, sonda, Vector3.down, 1.5f, out var tapa) || Prohibido(tapa.collider)) continue;
            float cima = tapa.point.y, alto = cima - pies.y;
            if (alto < AlturaMin || alto > AlturaMax) { motivo = "altura " + alto.ToString("0.00"); continue; }
            int tipo = alto < .60f ? Movimientos.Escalon : alto < 1.0f ? Movimientos.Mesa : Movimientos.Alto;
            if (tipo != Movimientos.Escalon &&
                !(Pisa(jugador, c + frente * .09f - derecha * .26f, cima) && Pisa(jugador, c + frente * .09f + derecha * .26f, cima)))
            { motivo = "sin apoyo para las manos"; continue; }
            // Fondo mínimo: en un canto fino no se queda nadie de pie.
            if (!Pisa(jugador, c + frente * .18f, cima)) { motivo = "poco fondo"; continue; }
            // Nada en medio al pasar por encima del borde.
            var paso = c + frente * .02f; paso.y = cima;
            if (Ocupado(jugador, paso + Vector3.up * .5f, paso + Vector3.up * .85f, .18f)) { motivo = "hay algo encima del borde"; continue; }
            if (alto + 1.15f > 1.75f && Ocupado(jugador, pies + Vector3.up * 1.7f, pies + Vector3.up * (alto + 1.15f), .18f))
            { motivo = "techo bajo"; continue; }
            float nominal = Aterrizaje[tipo];
            foreach (var radio in Holguras)
            for (int i = -1; i < Fondos.Length; i++)
            {
                float L = i < 0 ? nominal : Fondos[i];
                if (L > nominal) continue;
                bool apoyo = true;
                for (int p = -1; p <= 1 && apoyo; p += 2)
                    apoyo = Pisa(jugador, c + frente * (L - .08f) + derecha * (.15f * p), cima) &&
                            Pisa(jugador, c + frente * (L + .08f) + derecha * (.15f * p), cima);
                if (!apoyo) { motivo = "sin sitio para los pies"; continue; }
                var centro = c + frente * (L + .04f); centro.y = cima;
                var bajo = centro + Vector3.up * (radio + .06f);
                bool dePie = !Ocupado(jugador, bajo, centro + Vector3.up * 1.55f, radio);
                if (!dePie && Ocupado(jugador, bajo, centro + Vector3.up * .93f, radio)) { motivo = "no cabe el cuerpo"; continue; }
                borde = new Borde { tipo = tipo, h = alto, distancia = distancia, L = L, cara = c, frente = frente, agachado = !dePie };
                motivo = "";
                return true;
            }
        }
        return false;
    }

    // Las cajas de colisión de algunos objetos sueltos llegan hasta su punto más alto. Para subirse a
    // ellos se ajustan a lo que se ve (medidas tomadas de sus mallas, en unidades del objeto).
    public static void AjustarObjetos()
    {
        foreach (var caja in Object.FindObjectsByType<BoxCollider>(FindObjectsInactive.Include, FindObjectsSortMode.None))
        {
            switch (caja.name)
            {
                case "Obj_silla":
                    Poner(caja, new Vector3(0, .228f, -.04f), new Vector3(.5f, .456f, .5f));              // asiento
                    Anadir(caja, new Vector3(0, .66f, .265f), new Vector3(.5f, .44f, .11f));              // respaldo
                    // Sin reposabrazos: la cápsula no cabe entre ellos y empujaría al jugador al subir.
                    break;
                case "Obj_caja":
                    Poner(caja, new Vector3(-.25f, .34f, 0), new Vector3(.4f, .68f, .56f));               // pila alta
                    Anadir(caja, new Vector3(.24f, .16f, -.02f), new Vector3(.4f, .32f, .5f));            // pila baja
                    break;
                case "Obj_maleta":
                    Poner(caja, new Vector3(0, .267f, 0), new Vector3(caja.size.x, .534f, caja.size.z));
                    break;
            }
        }
    }

    static void Poner(BoxCollider c, Vector3 centro, Vector3 medida) { c.center = centro; c.size = medida; }
    static void Anadir(BoxCollider c, Vector3 centro, Vector3 medida) => Poner(c.gameObject.AddComponent<BoxCollider>(), centro, medida);
}
