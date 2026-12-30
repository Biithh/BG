"""Sillas y lámparas rotas de la tercera ronda. Lo usa modelar_arreglos.py, que le presta Pieza, mat y RAIZ.

Las sillas miran a +z, con el origen en el suelo. Las lámparas rotas salen de Fuente/ue/rotas.json (preparar_arreglos.py).
"""
import json
import numpy as np


def orden(v, caras, hacia):
    """Gira cada cara para que su derecho mire hacia donde se pide (función del centro de la cara)."""
    r = []
    for c in caras:
        p = np.array([v[i] for i in c])[:, [0, 2, 1]]
        n = sum(np.cross(p[i] - p[0], p[(i + 1) % len(c)] - p[0]) for i in range(1, len(c)))
        d = np.asarray(hacia(np.mean([v[i] for i in c], 0)), float)[[0, 2, 1]]
        r.append(list(c) if n @ d >= 0 else list(c)[::-1])
    return r


def redondo(p, r=.04, n=5):
    """Esquinas suaves en una línea quebrada."""
    p = [np.array(q, float) for q in p]
    s = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, w = a - b, c - b
        k = min(r, np.linalg.norm(u) * .45, np.linalg.norm(w) * .45)
        a, c = b + u / np.linalg.norm(u) * k, b + w / np.linalg.norm(w) * k
        s += [(1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for t in np.linspace(0, 1, n)]
    return s + [p[-1]]


def curva(p, n=8):
    """Catmull-Rom por los puntos dados."""
    p = np.array(p, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    s = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            s.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return s + [p[-1]]


def barra(z, puntos, r, m, lados=10):
    p = np.array(puntos, float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-5]]
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.cross(t[0], (0, 1, 0) if abs(t[0][1]) < .9 else (1, 0, 0))
    v, g = [], np.linspace(0, 2 * np.pi, lados, endpoint=False)
    for q, d in zip(p, t):
        u = u - d * (u @ d)
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        v += list(q + r * (np.cos(g)[:, None] * u + np.sin(g)[:, None] * w))
    n = len(p)
    caras = [[i * lados + k, i * lados + (k + 1) % lados, (i + 1) * lados + (k + 1) % lados, (i + 1) * lados + k] for i in range(n - 1) for k in range(lados)]
    eje = lambda c: c - p[np.linalg.norm(p - c, axis=1).argsort()[:2]].mean(0)
    # El eje más cercano puede quedar delante o detrás: solo cuenta lo que se separa de él.
    def fuera(c):
        i = np.linalg.norm(p - c, axis=1).argmin()
        d = c - p[i]
        return d - t[i] * (d @ t[i])
    z.caras(v, orden(v, caras, fuera), m, suave=True)
    for k, s in ((0, -1), (n - 1, 1)):
        z.caras(v, orden(v, [list(range(k * lados, (k + 1) * lados))], lambda c, k=k, s=s: t[k] * s), m)


def lamina(z, perfil, ancho, grueso, m, comba=0., esquina=.16, mullido=False, n=22):
    """Asiento o respaldo: un perfil (y, z) extendido a lo ancho. `comba`: cuánto se hunde el centro; `mullido`: cojín."""
    q = np.array(curva([(0, *a) for a in perfil], 6))
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    s = (1 - np.cos(np.linspace(0, np.pi, n + 1))) / 2                 # más fino en los bordes, donde redondea
    q = np.array([np.interp(s * l[-1], l, q[:, e]) for e in range(3)]).T
    t = np.gradient(q, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    nor = np.cross(t, (1, 0, 0))
    u = np.sin(np.linspace(-1, 1, n + 1) * np.pi / 2)
    b = np.minimum(s, 1 - s) * l[-1]                                    # las cuatro esquinas, redondas
    e = esquina * ancho
    w = np.where(b < e, 1 - (e - np.sqrt(np.maximum(0, e * e - (e - np.minimum(b, e)) ** 2))) * 2 / ancho, 1)
    capas = []
    for lado in (-1, 1):
        g = grueso / 2 * np.ones((n + 1, n + 1))
        if mullido:
            g *= np.sqrt(np.clip((1 - np.abs(u)[None] ** 7) * (1 - np.abs(2 * s - 1)[:, None] ** 7), 0, 1)) * (.84 + .16 * (1 - u[None] ** 2) * (1 - (2 * s - 1)[:, None] ** 2))
        p = q[:, None] + np.stack([u[None] * w[:, None] * ancho / 2, 0 * u[None] * w[:, None], 0 * u[None] * w[:, None]], -1)
        p = p + nor[:, None] * (lado * g - comba * (1 - u[None] ** 2))[..., None]
        capas.append(p.reshape(-1, 3))
    k = n + 1
    rej = [[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(n) for j in range(n)]
    nn = np.repeat(nor, k, 0)
    for lado, p in zip((-1, 1), capas):
        def hacia(c, p=p, lado=lado):
            return nn[np.linalg.norm(p - c, axis=1).argmin()] * lado
        z.caras(p, orden(p, rej, hacia), m, suave=True)
    if not mullido:
        borde = [j for j in range(n)] + [i * k + n for i in range(n)] + [n * k + j for j in range(n, 0, -1)] + [i * k for i in range(n, 0, -1)]
        v = np.vstack([capas[0][borde], capas[1][borde]])
        o = len(borde)
        c0 = v.mean(0)
        z.caras(v, orden(v, [[i, (i + 1) % o, o + (i + 1) % o, o + i] for i in range(o)], lambda c: c - c0), m)


def sillas(Pieza, mat):
    mat('sil_madera', (.95, .80, .60), .42, tex='T_140_oak_veneer_01_diff_D', uv=1.6)
    mat('sil_tubo', (.10, .13, .12), .42, .5)
    mat('sil_cromo', (.62, .62, .60), .24, 1.)
    mat('sil_goma', (.03, .03, .03), .8)
    mat('sil_tela', (.30, .33, .36), .95, tex='T_159_poly_wool_herringbone_diff_D', uv=3.)
    mat('sil_gris', (.33, .34, .32), .48, .4)
    mat('sil_vino', (.50, .16, .13), .95, tex='T_162_ribbed_corduroy_diff_D', uv=2.)
    mat('sil_plastico', (.045, .045, .05), .5)
    hechas = {}
    def silla(n):
        p = hechas[n] = Pieza('Mueble_' + n, (0, 0, 0))
        p.d['molde'] = True
        return p
    # De colegio: tubo y contrachapado curvado.
    p = silla('escolar')
    for s in (-1, 1):
        barra(p, redondo([(s * .19, .012, .205), (s * .165, .425, .165), (s * .165, .425, -.13), (s * .165, .785, -.215)], .05), .0105, 'sil_tubo')
        barra(p, redondo([(s * .19, .012, -.225), (s * .165, .418, -.09), (s * .165, .418, .10)], .05), .0105, 'sil_tubo')
        for z in (.205, -.225):
            p.tubo((s * .19, 0, z), (s * .19, .03, z), .0145, 'sil_goma')
    for z in (-.08, .13):
        barra(p, [(-.165, .418, z), (.165, .418, z)], .009, 'sil_tubo')
    lamina(p, [(.449, -.17), (.440, -.05), (.442, .10), (.434, .185), (.412, .215)], .38, .011, 'sil_madera', comba=.008)
    lamina(p, [(.62, -.163), (.70, -.184), (.79, -.200)], .38, .011, 'sil_madera', comba=-.022, esquina=.16)
    # De sala de espera: tapizada, con el armazón cromado.
    p = silla('sala')
    for s in (-1, 1):
        barra(p, redondo([(s * .235, .01, .235), (s * .235, .43, .21), (s * .235, .43, -.20), (s * .235, .80, -.262)], .05), .012, 'sil_cromo')
        barra(p, redondo([(s * .235, .01, -.255), (s * .235, .41, -.12), (s * .235, .41, .05)], .05), .012, 'sil_cromo')
        for z in (.235, -.255):
            p.tubo((s * .235, 0, z), (s * .235, .025, z), .016, 'sil_goma')
    for z in (-.12, .15):
        barra(p, [(-.235, .415, z), (.235, .415, z)], .010, 'sil_cromo')
    lamina(p, [(.462, -.215), (.455, 0), (.462, .19), (.440, .245)], .47, .075, 'sil_tela', mullido=True)
    lamina(p, [(.53, -.195), (.67, -.215), (.82, -.243)], .44, .055, 'sil_tela', comba=-.018, mullido=True)
    # Plegable de chapa.
    p = silla('plegable')
    for s in (-1, 1):
        barra(p, redondo([(s * .205, .012, .235), (s * .205, .42, -.005), (s * .20, .775, -.205)], .1), .011, 'sil_gris')
        barra(p, [(s * .18, .012, -.235), (s * .18, .425, .10)], .011, 'sil_gris')
        p.tubo((s * .205, 0, .237), (s * .205, .03, .228), .015, 'sil_goma')
        p.tubo((s * .18, 0, -.237), (s * .18, .03, -.222), .015, 'sil_goma')
        p.tubo((s * .172, .30, .066), (s * .215, .30, .066), .009, 'sil_cromo')
    barra(p, redondo([(-.20, .755, -.196), (-.19, .78, -.21), (.19, .78, -.21), (.20, .755, -.196)], .02), .011, 'sil_gris')
    barra(p, [(-.18, .13, -.142), (.18, .13, -.142)], .008, 'sil_gris')
    barra(p, [(-.205, .12, .171), (.205, .12, .171)], .008, 'sil_gris')
    lamina(p, [(.436, -.17), (.440, 0), (.445, .16), (.432, .205)], .37, .012, 'sil_gris', comba=.012)
    lamina(p, [(.57, -.092), (.66, -.142), (.745, -.188)], .39, .009, 'sil_gris', comba=-.02, esquina=.1)
    # De oficina, con ruedas.
    p = silla('oficina')
    for i in range(5):
        a = np.radians(72 * i + 18)
        d = np.array([np.sin(a), 0, np.cos(a)])
        barra(p, [d * .02 + (0, .115, 0), d * .16 + (0, .098, 0), d * .275 + (0, .075, 0)], .019, 'sil_plastico')
        l = np.cross(d, (0, 1, 0))
        for s in (-1, 1):
            p.tubo(d * .275 + l * s * .008 + (0, .029, 0), d * .275 + l * s * .026 + (0, .029, 0), .028, 'sil_plastico', n=16)
        p.tubo(d * .275 + (0, .045, 0), d * .275 + (0, .08, 0), .008, 'sil_cromo')
    p.tubo((0, .09, 0), (0, .26, 0), .029, 'sil_plastico', n=20)
    p.tubo((0, .25, 0), (0, .425, 0), .016, 'sil_cromo', n=16)
    p.caja((0, .43, -.01), (.20, .03, .24), 'sil_plastico', bisel=.008)
    lamina(p, [(.492, -.22), (.482, 0), (.488, .19), (.462, .25)], .48, .085, 'sil_vino', mullido=True)
    barra(p, redondo([(0, .43, -.10), (0, .43, -.285), (0, .82, -.285)], .06), .015, 'sil_plastico')
    lamina(p, [(.60, -.235), (.76, -.232), (.965, -.268)], .42, .07, 'sil_vino', comba=-.02, mullido=True)
    for s in (-1, 1):
        barra(p, redondo([(s * .10, .43, 0), (s * .275, .43, 0), (s * .275, .665, .02)], .05), .012, 'sil_plastico')
        p.caja((s * .275, .68, .0), (.055, .03, .24), 'sil_plastico', bisel=.012)
    return hechas


# ------------------------------------------------------------------ lámparas rotas
RADIO = .0127


def rotas(Pieza, mat, ruta):
    mat('rot_tubo', (.86, .88, .85), .22)
    mat('rot_cristal', (.80, .84, .82), .12)
    mat('rot_punta', (.55, .55, .52), .3, 1.)
    mat('rot_marco', (.72, .70, .60), .45)
    mat('rot_hueco', (.035, .032, .028), .95)
    mat('rot_viga', (.16, .15, .14), .6, .6)
    mat('rot_negro', (.02, .02, .02), .5)
    mat('rot_azul', (.02, .07, .22), .45)
    mat('rot_marron', (.16, .06, .025), .45)
    mat('rot_tierra', (.30, .33, .03), .45)
    mat('rot_loseta', (.62, .60, .51), .95)
    hechas = []
    for o in json.loads(ruta.read_text(encoding='utf8')):
        r = np.random.default_rng(o['semilla'])
        x, y, z = o['p']
        clase = o['clase']
        if o['n'] == 1:                                    # a la segunda solo le faltan los tubos: el suelo está limpio
            continue
        p = Pieza('Rota%02d' % o['n'], (x, 0, z))
        hechas.append(p)

        def añicos(cx, cz, n, radio, alargado=1., giro=0., tam=.03, monton=0.):
            """Cristales curvos de tubo, casi todos cerca del golpe."""
            c, s = np.cos(giro), np.sin(giro)
            for _ in range(n):
                d, a = radio * r.random() ** 1.6, r.uniform(0, 2 * np.pi)
                u, w = d * np.cos(a) * alargado, d * np.sin(a)
                px, pz = cx + c * u - s * w, cz + s * u + c * w
                h = .002 + monton * max(0, 1 - d / radio) * r.random()
                t = tam * r.uniform(.25, 1.) ** 1.3
                g = r.uniform(0, 2 * np.pi)
                k = r.integers(3, 6)
                b = g + np.sort(r.uniform(0, 2 * np.pi, k))
                v = np.array([(px + t * np.cos(q) * r.uniform(.4, 1), h + r.uniform(0, t * .3), pz + t * np.sin(q) * .55) for q in b])
                v = np.vstack([v, v - (0, .0012, 0)])
                p.caras(v, orden(v, [list(range(k))], lambda _: (0, 1, 0)) + orden(v, [list(range(k, 2 * k))], lambda _: (0, -1, 0)),
                        'rot_cristal' if r.random() < .45 else 'rot_tubo')

        def tubo(a, b, enteros=(True, True)):
            """Un tubo o un trozo: con casquillo donde está entero y un borde roto donde no."""
            a, b = np.array(a, float), np.array(b, float)
            d = (b - a) / np.linalg.norm(b - a)
            for q, s, e in ((a, 1, enteros[0]), (b, -1, enteros[1])):
                if e:
                    p.tubo(q, q + d * s * .028, RADIO * 1.04, 'rot_punta', n=14)
                    l = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0))
                    for m in (-1, 1):
                        p.tubo(q + l * m * .006, q - d * s * .008 + l * m * .006, .0014, 'rot_punta', n=6)
                else:
                    u = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0))
                    u /= np.linalg.norm(u)
                    w = np.cross(d, u)
                    g = np.linspace(0, 2 * np.pi, 14, endpoint=False)
                    aro = RADIO * (np.cos(g)[:, None] * u + np.sin(g)[:, None] * w)
                    pico = r.uniform(0, .035, 14)[:, None] * -d * s
                    v = np.vstack([q + aro, q + aro + pico])
                    f = [[i, (i + 1) % 14, 14 + (i + 1) % 14, 14 + i] for i in range(14)]
                    p.caras(v, orden(v, f, lambda c, q=q: c - q - d * ((c - q) @ d)), 'rot_tubo')
                    p.caras(v, orden(v, f, lambda c, q=q: -(c - q - d * ((c - q) @ d))), 'rot_negro')
            p.tubo(a, b, RADIO, 'rot_tubo', n=14, tapas=False)

        def tendido(cx, cz, largo, giro, partido=0.):
            """Un tubo en el suelo; `partido`: a qué altura se rompió."""
            d = np.array([np.cos(giro), 0, np.sin(giro)])
            c = np.array([cx, RADIO, cz])
            if not partido:
                return tubo(c - d * largo / 2, c + d * largo / 2)
            m = c - d * largo / 2 + d * largo * partido
            tubo(c - d * largo / 2, m - d * .02, (True, False))
            g2 = giro + r.uniform(.15, .5) * r.choice([-1, 1])
            e = np.array([np.cos(g2), 0, np.sin(g2)])
            m = m + e * .05
            tubo(m, m + e * largo * (1 - partido), (False, True))
            añicos(m[0], m[2], 16, .14, tam=.018)

        def cable(desde, hasta, holgura, m, pelado=True):
            a, b = np.array(desde, float), np.array(hasta, float)
            q = [a + (b - a) * t + (r.uniform(-.03, .03) * (0 < t < 1), -holgura * 4 * t * (1 - t), r.uniform(-.03, .03) * (0 < t < 1)) for t in np.linspace(0, 1, 5)]
            c = curva(q)
            barra(p, c, .0042, m, 8)
            if pelado:
                d = c[-1] - c[-2]
                p.tubo(c[-1], c[-1] + d / np.linalg.norm(d) * .018, .0018, 'rot_punta', n=6)

        def hueco():
            """La abertura del techo (la recorta ordenar_mapa.py): cajón oscuro, perfil y un par de vigas."""
            m, h = .58, .42
            for c, n, w in (((x - m, y + h / 2, z), (1, 0, 0), 2 * m), ((x + m, y + h / 2, z), (-1, 0, 0), 2 * m),
                            ((x, y + h / 2, z - m), (0, 0, 1), 2 * m), ((x, y + h / 2, z + m), (0, 0, -1), 2 * m)):
                n = np.array(n, float)
                d = np.cross((0, 1., 0), n) * w / 2
                v = np.array([c - d - (0, h / 2, 0), c + d - (0, h / 2, 0), c + d + (0, h / 2, 0), c - d + (0, h / 2, 0)])
                p.caras(v, orden(v, [[0, 1, 2, 3]], lambda _: n), 'rot_hueco')
            v = np.array([(x - m, y + h, z - m), (x + m, y + h, z - m), (x + m, y + h, z + m), (x - m, y + h, z + m)])
            p.caras(v, orden(v, [[0, 1, 2, 3]], lambda _: (0, -1, 0)), 'rot_hueco')
            for s in (-1, 1):
                p.caja((x + s * .592, y - .006, z), (.03, .014, 1.214), 'rot_marco')
                p.caja((x, y - .006, z + s * .592), (1.214, .014, .03), 'rot_marco')
            k = r.uniform(-.2, .2)
            if r.random() < .5:
                p.caja((x + k, y + .25, z), (.05, .07, 1.16), 'rot_viga')
            else:
                p.caja((x, y + .25, z + k), (1.16, .07, .05), 'rot_viga')
            p.tubo((x - k, y + .17, z - .57), (x - k * .3, y + .19, z + .57), .012, 'rot_negro')

        colores = ['rot_negro', 'rot_azul', 'rot_marron', 'rot_tierra']
        if clase == 'cuelga':
            hueco()
            g, s = np.radians(o['grados']), o['lado']
            baja = 1.26 * np.sin(g) + .03
            corre = .63 - 1.26 * np.cos(g)
            def en(a, h, l):                               # a lo largo del lado que cae, altura, de través
                return (x + s * a, h, z + l) if o['eje'] == 0 else (x + l, h, z - s * a)
            for l, m in ((-.22, 'rot_negro'), (.16, 'rot_tierra' if o['n'] else 'rot_azul')):
                cable(en(-.4, y + .22, l), en(corre + .06, y - baja + .02, l * .8), .16, m, False)
            q = en(corre, 0, 0)
            if o['grados'] > 45:
                tendido(q[0] + .1, q[2] - .3, 1.09, r.uniform(0, 3), .38)
                añicos(q[0], q[2], 60, .7)
            elif o['grados'] > 30:
                añicos(q[0], q[2], 90, .45, 2.2, r.uniform(0, 3), .024)
            else:
                añicos(q[0], q[2], 34, .5, tam=.04)
        elif clase == 'suelo':
            hueco()
            cx, cz = o['cae']
            cable((x + .1, y + .25, z - .3), (x + .18, y - 1.15, z - .26), .0, 'rot_negro')
            if o['boca']:
                cable((x - .3, y + .2, z + .2), (x - .27, y - .45, z + .27), .0, 'rot_marron')
                añicos(cx, cz, 70, .95, tam=.035)
                a = np.radians(o['giro'])
                tendido(cx + .95 * np.cos(a + 1.2), cz + .95 * np.sin(a + 1.2), .8, a + 2.6, .55)
            else:
                # Cayó boca abajo: el cristal quedó debajo y solo asoma por un lado. Arrastró una placa del techo.
                añicos(cx + .72, cz + .2, 44, .35, 1.6, 1.2, .02)
                cable((cx - .3, .075, cz + .1), (cx - 1.0, .006, cz + .45), -.012, 'rot_azul')
                p.caja((cx - .95, .012, cz - .55), (.49, .018, .49), 'rot_loseta', 33)
                p.caja((cx - .62, .028, cz - .86), (.27, .018, .34), 'rot_loseta', -12)
        elif clase == 'tubo_suelto':
            if o['n'] == 3:
                tendido(x + .25, z - .1, 1.09, .5)
            else:
                tendido(x - .3, z + .2, 1.09, 2.1, .7)
                tendido(x + .35, z - .35, 1.09, 1.7)
        elif clase == 'tubo_colgando':
            a = np.array([x + .52, y - .075, z + .14])
            tubo(a, a + np.array([-.20, -1.06, .05]))
            cable(a + (0, .03, .015), a + (-.02, -.12, .05), .0, 'rot_azul')
        elif clase == 'cables':
            hueco()
            largo = o['n'] == 4
            for i in range(3 if largo else 5):
                a = (x + r.uniform(-.4, .4), y + .24, z + r.uniform(-.4, .4))
                if largo and i == 0:                       # uno llega al suelo y se enrosca
                    q = [a, (a[0] + .03, y - 1, a[2]), (a[0] - .02, 1.2, a[2] + .03), (a[0] + .02, .25, a[2] + .02)]
                    q += [(a[0] + .1 + .2 * t / 9 + (.13 + .02 * t) * np.cos(t * .9), .006 + .006 * (t // 7), a[2] + (.13 + .02 * t) * np.sin(t * .9)) for t in range(14)]
                    barra(p, curva(q, 5), .006, 'rot_negro', 8)
                else:
                    h = r.uniform(.35, .8) if largo else r.uniform(.5, 1.9)
                    cable(a, (a[0] + r.uniform(-.12, .12), y - h, a[2] + r.uniform(-.12, .12)), .0, colores[(i + o['n']) % 4])
            if not largo:
                p.caja((x + .5, .012, z + .3), (.49, .018, .49), 'rot_loseta', 18)
                añicos(x, z, 8, .5, tam=.02)
        elif clase == 'barrida':
            mx, mz = o['monton']
            d = np.array([mx - x, mz - z])
            alo = np.arctan2(d[0], -d[1])                  # el montón se alarga contra la pared
            añicos(mx, mz, 150, .24, 1.9, alo, .034, .05)
            u = np.array([np.cos(alo), np.sin(alo)])
            n = d / np.linalg.norm(d)
            for k, (h, t) in enumerate(((.62, -.45), (.40, -.38))):
                b = np.array([mx, mz]) + u * t
                e = b + n * .22 + u * (.05 - .12 * k)
                tubo((b[0] - n[0] * .1, RADIO, b[1] - n[1] * .1), (e[0], h, e[1]), (True, False))
        elif clase == 'parpadea':
            añicos(x + .3, z - .2, 22, .3, tam=.02)
        elif clase == 'sin_tubos':
            tubo((x - .5, RADIO, z + .4), (x - .22, RADIO, z + .33), (True, False))
            añicos(x - .15, z + .3, 6, .15, tam=.015)
    return hechas
