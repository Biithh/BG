"""El punto de entrega de la Sala 0: la máquina con persiana y su carril, la mesa con el ordenador y las lámparas.

Lo llama modelar_arreglos.py. Se modela mirando a la pared de los científicos: `u` va hacia la derecha de quien la
mira, `y` hacia arriba y `w` sale de la pared (en negativo, el túnel de detrás). Los acabados se pintan y se hornean
en horno.py. `datos()` es lo que lee Tienda.cpp (Content/Datos/juego.json).
"""
import hashlib
import json
from pathlib import Path
import numpy as np

PARED = -39.7                       # z de la pared
XM, XD = 39.9, 37.35                # centro de la máquina y de la mesa
ANCHO, FRENTE = 2.2, .95            # la máquina
U0, U1, Y0, Y1 = -.72, .42, .98, 1.72          # hueco de la persiana
ALTO_LAMA = (Y1 - Y0) / 11
LAMAS, W_LAMA = 13, .895                       # las dos de más quedan siempre detrás del cajón: no se ve el interior
FONDO = -2.15                                  # hasta aquí llega el túnel, detrás de la pared
BLOQUE = dict(x0=38.5, x1=41.0, z0=-41.95, z1=-40.2)      # el bulto que hace ese túnel en el Nivel 0
SW, SH, SY, SWZ = .345, .259, 1.185, .545      # pantalla: ancho, alto, altura del centro y distancia a la pared
UP = (U0 + U1) / 2                             # por donde sale el paquete
PAQUETE = (.40, .24, .30)
RODILLO, PASO = .024, .075


def a(c, u, y, w):
    return np.array([c - u, y, PARED + w], float)


def datos():
    p = lambda v: [round(float(x), 5) for x in v]
    y = Y0 + .009 + PAQUETE[1] / 2
    return dict(origen=p(a(XD, -SW / 2, SY - SH / 2, SWZ + .004)), ejeU=[-SW, 0, 0], ejeV=[0, SH, 0], normal=[0, 0, 1],
                codo=[Y0 + (LAMAS - .5) * ALTO_LAMA + .004, .055], recorrido=round(Y1 - Y0 + .035, 4),
                paqueteDentro=p(a(XM, UP, y, FONDO + .35)), paqueteFuera=p(a(XM, UP, y, 1.10)),
                maquina=p(a(XM, UP, 1.4, FRENTE)), saldo=500,
                articulos=[dict(clave='linterna', nombre='Linterna', precio=45, ref='SUM-0001', imagen='T_Esc_Linterna',
                                texto='Linterna de mano de cuerpo metálico. Ilumina las zonas sin luz. Funciona con dos pilas, incluidas.',
                                ficha=['Peso: 320 g', 'Alcance: 25 m', 'Uso: personal autorizado'])])


def rotular(bpy, img, t, x, y, tam, col, al='CENTER', fuente='arialbd.ttf'):
    """Escribe sobre `img` (alto × ancho × 3) con una letra de Windows; `y` es el centro de la línea."""
    c = bpy.data.curves.new('t', 'FONT')
    c.font = bpy.data.fonts.load('C:/Windows/Fonts/' + fuente, check_existing=True)
    c.body, c.align_x, c.align_y, c.size = t, al, 'CENTER', tam
    o = bpy.data.objects.new('t', c)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.update()
    m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    m.calc_loop_triangles()
    p = np.array([(v.co.x + x, y - v.co.y) for v in m.vertices])
    h, w = img.shape[:2]
    cubre = np.zeros((h, w))
    for tr in m.loop_triangles:
        q = p[list(tr.vertices)]
        lo = np.maximum(np.floor(q.min(0)).astype(int), 0)
        hi = np.minimum(np.ceil(q.max(0)).astype(int) + 1, (w, h))
        if (hi <= lo).any():
            continue
        for dx, dy in ((.25, .25), (.75, .25), (.25, .75), (.75, .75)):           # cuatro muestras por píxel
            yy, xx = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]] + np.array([dy, dx])[:, None, None]
            e = [(q[(i + 1) % 3][0] - q[i][0]) * (yy - q[i][1]) - (q[(i + 1) % 3][1] - q[i][1]) * (xx - q[i][0]) for i in range(3)]
            cubre[lo[1]:hi[1], lo[0]:hi[0]] += .25 * (np.all([k >= 0 for k in e], 0) | np.all([k <= 0 for k in e], 0))
    bpy.data.objects.remove(o)
    k = np.clip(cubre, 0, 1)[..., None]
    img[:] = img * (1 - k) + np.array(col) * k



def terminal(bpy, Pieza, mat, imagen, luz, ruido, defs):
    import horno
    H_ = horno.acabados
    r = np.random.default_rng(77)

    # ---------------------------------------------------------------- dibujos (máscaras blancas sobre negro)
    marca = horno.CACHE / 'dibujos.json'
    horno.CACHE.mkdir(parents=True, exist_ok=True)
    hechos = json.loads(marca.read_text()) if marca.exists() else {}
    def dibujo(nombre, w, h, version, pintar, fondo=(0, 0, 0)):
        f = horno.TEX / (nombre + '.png')
        if hechos.get(nombre) == version and f.exists():
            im = bpy.data.images.load(str(f))
            im.name = nombre                                   # es el que busca arreglos.py
            return im
        t = np.ones((h, w, 3)) * np.array(fondo, float)
        pintar(t)
        im = imagen(nombre, t)
        hechos[nombre] = version
        marca.write_text(json.dumps(hechos))
        return im
    def linea(t, p, q, ancho, col=(1, 1, 1)):
        yy, xx = np.mgrid[0:t.shape[0], 0:t.shape[1]]
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        s = np.clip(((xx - p[0]) * d[0] + (yy - p[1]) * d[1]) / (d @ d), 0, 1)
        k = np.clip(ancho / 2 + .5 - np.hypot(xx - p[0] - s * d[0], yy - p[1] - s * d[1]), 0, 1)[..., None]
        t[:] = t * (1 - k) + np.array(col) * k
    def marco(t, x0, y0, x1, y1, g, col=(1, 1, 1)):
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            linea(t, p, q, g, col)
    def R(t, s, x, y, tam, al='CENTER', col=(1, 1, 1), fuente='arialbd.ttf'):
        rotular(bpy, t, s, x, y, tam, col, al, fuente)
    def logo(t, cx, cy, k, col=(1, 1, 1)):
        """Triángulo con estrella; `k`: alto en píxeles."""
        tri = [(cx, cy - k * .55), (cx - k * .56, cy + k * .45), (cx + k * .56, cy + k * .45)]
        for i in range(3):
            linea(t, tri[i], tri[(i + 1) % 3], k * .075, col)
        es = [(cx + k * (.21 if i % 2 == 0 else .088) * np.sin(i * np.pi / 5), cy + k * .13 - k * (.21 if i % 2 == 0 else .088) * np.cos(i * np.pi / 5)) for i in range(10)]
        for i in range(10):
            linea(t, es[i], es[(i + 1) % 10], k * .022, col)
            linea(t, (cx, cy + k * .13), es[i], k * .085, col)
    def _cartel(t):
        logo(t, 205, 215, 235)
        R(t, 'IIEA', 375, 185, 230, 'LEFT')
        R(t, 'SECTOR SUMINISTROS', 380, 318, 50, 'LEFT')
        linea(t, (85, 392), (940, 392), 5)
        R(t, 'PROYECTO UMBRAL', 512, 460, 86)
        R(t, 'PUNTO DE ENTREGA', 512, 556, 86)
        marco(t, 22, 22, 1002, 618, 5)
    cartel = dibujo('T_Term_Cartel', 1024, 640, 3, _cartel)
    def _zona(t):
        for i, s in enumerate(('ZONA DE', 'ENTREGA', 'DE PEDIDOS')):
            R(t, s, 256, 105 + i * 95, 66)
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            c = np.array((256 - sx * 235, 200 - sy * 180))
            linea(t, c, c + (sx * 60, 0), 8)
            linea(t, c, c + (0, sy * 60), 8)
    zona = dibujo('T_Term_Zona', 512, 400, 3, _zona)
    def _aviso(t):
        """Pegatina: triángulo con el rayo (amarillo) y su letrero."""
        n = 512
        yy, xx = np.mgrid[0:n, 0:n] + .5
        def tri(k):
            y0, y1 = 256 - 190 * k, 256 + 150 * k
            return (yy > y0) & (yy < y1) & (np.abs(xx - 256) < (yy - y0) / (y1 - y0) * 205 * k)
        t[tri(1.18)] = (.02, .02, .02)
        t[tri(1.0)] = (.86, .56, .04)
        t[tri(.80)] = (.02, .02, .02)
        t[tri(.70)] = (.86, .56, .04)
        for q in (((285, 175), (215, 290), (262, 285)), ((297, 262), (232, 385), (250, 270)), ((250, 262), (297, 262), (262, 292))):
            q = np.array(q, float)
            e = [(q[(i + 1) % 3][0] - q[i][0]) * (yy - q[i][1]) - (q[(i + 1) % 3][1] - q[i][1]) * (xx - q[i][0]) for i in range(3)]
            t[np.all([k >= 0 for k in e], 0) | np.all([k <= 0 for k in e], 0)] = (.02, .02, .02)
    aviso = dibujo('T_Term_Aviso', 512, 512, 2, _aviso, (.02, .02, .02))
    PX = 2200
    MU, MY, MW, MH = .77, 1.40, .31, .58                        # la caja de mando
    def _mando(t):
        q = lambda u, y: ((u - MU + MW / 2) * PX, (MY + MH / 2 - y) * PX)
        for i, s in enumerate(('CERRADA', 'EN MARCHA', 'RECOGER')):
            R(t, s, *q(MU + (i - 1) * .086, 1.588), 23)
        marco(t, *q(MU - .135, 1.672), *q(MU + .135, 1.575), 3)
        R(t, 'CÓDIGO DE PEDIDO', *q(MU - .066, 1.452), 24)
        R(t, 'MARCHA', *q(MU + .092, 1.452), 24)
        R(t, 'LLAVE', *q(MU + .092, 1.350), 24)
        R(t, 'PARO DE EMERGENCIA', *q(MU + .070, 1.163), 24)
        R(t, 'TARJETA', *q(MU - .088, 1.163), 24)
        linea(t, q(MU - .135, 1.292), q(MU + .135, 1.292), 3)
        linea(t, q(MU + .036, 1.462), q(MU + .036, 1.30), 3)
    mando = dibujo('T_Term_Mando', int(MW * PX), int(MH * PX), 4, _mando)
    DIG = '123456789*0#'
    def _digitos(t):
        for i, d in enumerate(DIG):
            R(t, d, 32 + 64 * i, 32 if d != '*' else 42, 46)
    digitos = dibujo('T_Term_Digitos', 768, 64, 2, _digitos)
    def _rotulo(t):
        marco(t, 14, 14, 1010, 210, 6, (.55, .30, .06))
        R(t, 'ENTREGA / DISPENSADOR', 512, 112, 74, col=(1, .62, .16))
    rotulo = dibujo('T_Term_Rotulo', 1024, 224, 3, _rotulo, (.03, .03, .03))
    def _mini(t):
        c = (1, .62, .16)
        R(t, 'SUMINISTROS', 192, 34, 40, col=c, fuente='consolab.ttf')
        linea(t, (24, 62), (360, 62), 3, c)
        R(t, 'PIDA EN EL PC', 192, 104, 38, col=c, fuente='consola.ttf')
    mini = dibujo('T_Term_Mini', 384, 144, 3, _mini, (.02, .012, .004))
    def _etiqueta(t):
        n = (.07, .07, .07)
        R(t, 'IIEA', 24, 50, 72, 'LEFT', n)
        R(t, 'SUMINISTROS', 190, 52, 30, 'LEFT', n)
        linea(t, (20, 95), (400, 95), 4, n)
        R(t, 'SALA 0 / PEDIDO', 24, 128, 36, 'LEFT', n, 'consola.ttf')
        g, xx = np.random.default_rng(3), 24
        while xx < 390:
            w = int(g.integers(2, 9))
            t[165:275, xx:xx + w] = .07
            xx += w + int(g.integers(3, 9))
    etiqueta = dibujo('T_Term_Etiqueta', 420, 300, 3, _etiqueta, (.86, .85, .80))
    # Teclas: una casilla de 64 px por letrero.
    FILAS = [[('Esc', 1), (None, 1)] + [('F%d' % i, 1) for i in (1, 2, 3, 4)] + [(None, .5)] + [('F%d' % i, 1) for i in (5, 6, 7, 8)] + [(None, .5)] + [('F%d' % i, 1) for i in (9, 10, 11, 12)],
             [(x, 1) for x in 'º1234567890\'¡'] + [('Borrar', 2)],
             [('Tab', 1.5)] + [(x, 1) for x in 'QWERTYUIOP`+'] + [('Intro', 1.5)],
             [('Bloq', 1.75)] + [(x, 1) for x in 'ASDFGHJKLÑ´'] + [('Ç', 2.25)],
             [('Mayús', 2.25)] + [(x, 1) for x in 'ZXCVBNM,.-'] + [('Mayús', 2.75)],
             [('Ctrl', 1.5), (None, .5), ('Alt', 1.5), (' ', 7), ('AltGr', 1.5), (None, 1.5), ('Ctrl', 1.5)]]
    NUM = ['', 'N/*-', '789+', '456+', '123=', '00.=']
    letreros = sorted({x for f in FILAS for x, _ in f if x and x != ' '} | set('N/*-789+456123=0.'))
    def _teclas(t):
        for i, s in enumerate(letreros):
            x, y = i % 16 * 64, i // 16 * 64
            if len(s) == 1:
                R(t, s, x + 22, y + 24, 38, fuente='arial.ttf')
            else:
                R(t, s, x + 32, y + 26, 17 if len(s) > 3 else 22, fuente='arial.ttf')
    teclas = dibujo('T_Term_Teclas', 1024, 512, 3, _teclas)
    def _placa(t):
        logo(t, 60, 62, 84)
        R(t, 'IIEA', 118, 64, 92, 'LEFT')
        R(t, 'UMBRAL 286', 330, 66, 44, 'LEFT')
    placa = dibujo('T_Term_Placa', 640, 128, 3, _placa)

    # ---------------------------------------------------------------- acabados
    P, L, C, G, K = horno.pintura, horno.plastico, horno.cromado, horno.goma, horno.carton
    ACERO, OSC = (.075, .088, .092), (.030, .033, .035)
    H_.update({
        'acero': (P, dict(c=ACERO)), 'osc': (P, dict(c=OSC, oxido=.7)), 'zona': (P, dict(c=ACERO, marca=zona)),
        'franjas': (P, dict(c=(.4, .2, .01), franjas=.10, oxido=.5, desgaste=1.2)), 'lama': (P, dict(c=(.30, .305, .30), metal=.35, rug=.42, oxido=.45, desgaste=.5, piel=.4)),
        'amarillo': (P, dict(c=(.48, .26, .012), oxido=.4)), 'mando': (P, dict(c=(.155, .165, .16), oxido=.25, desgaste=.8)),
        'mando_t': (P, dict(c=(.155, .165, .16), oxido=.25, desgaste=.8, marca=mando, tinta=(.75, .74, .69))),
        'cartel': (P, dict(c=(.022, .025, .026), marca=cartel, oxido=.5, desgaste=.7)), 'gris': (P, dict(c=(.21, .23, .205), oxido=.55, desgaste=.8)),
        'claro': (P, dict(c=(.36, .35, .30), oxido=.6, desgaste=.6)), 'mesa': (P, dict(c=(.20, .215, .175), oxido=.75, desgaste=.9, rug=.42)), 'tubo': (P, dict(c=(.085, .075, .065), oxido=.9)),
        'esmalte': (P, dict(c=(.022, .035, .028), rug=.28, oxido=.4)), 'blanco': (P, dict(c=(.62, .60, .54), rug=.34, oxido=.2, desgaste=.3)),
        'cromo': (C, {}), 'inox': (C, dict(c=(.40, .40, .385), rug=.30, picado=.5)), 'tecla_m': (C, dict(c=(.46, .455, .44), rug=.26, picado=.3)), 'digito': (C, dict(c=(.46, .455, .44), rug=.26, picado=.3, marca=digitos)),
        'goma': (G, {}), 'rojo': (L, dict(c=(.36, .012, .008), amarillo=0, rug=.30, sucio=.8, grano=.3)), 'verde': (L, dict(c=(.010, .16, .035), amarillo=0, rug=.30, sucio=.8, grano=.3)),
        'negro': (L, dict(c=(.020, .020, .021), amarillo=0, rug=.42, sucio=.6)),
        'abs': (L, dict(c=(.56, .52, .42))), 'abs2': (L, dict(c=(.36, .335, .275), amarillo=.6)), 'tecla': (L, dict(c=(.60, .56, .46), rug=.42, canto=.0012)), 'tecla2': (L, dict(c=(.34, .32, .27), rug=.42, canto=.0012)),
        'letra': (L, dict(c=(.60, .56, .46), rug=.42, letras=teclas)), 'letra2': (L, dict(c=(.34, .32, .27), rug=.42, letras=teclas)), 'placa': (P, dict(c=(.05, .052, .055), marca=placa, oxido=0, desgaste=.4, metal=.6, tinta=(.7, .69, .64))),
        'carton': (K, {}), 'cinta': (K, dict(cinta=True)), 'etiqueta': (K, dict(etiqueta=etiqueta)), 'vinilo': (L, dict(c=(.028, .024, .022), amarillo=0, rug=.40, grano=3.)),
        'aviso': (P, dict(c=(.02, .02, .02), marca=None, oxido=.3)),
    })
    def pegatina(n, c, imagen_, **k):
        """Lámina de color pegada encima (los avisos)."""
        v = horno.pintura(n, c, **k)
        fino = n.suma(n.por(n.ruido(11, 6, .6), .55), n.por(n.ruido(85, 5, .6), .45))
        return (n.mezcla(n.paso(fino, .60, .64), n.mezcla(1., n.imagen(imagen_), (.80, .78, .74), 'MULTIPLY'), v[0]), *v[1:])
    H_['aviso'] = (pegatina, dict(c=ACERO, imagen_=aviso, oxido=.6))

    # Lo que no se hornea: luces, cristales y la tinta del suelo.
    mat('term_pintura', (.50, .33, .05), .8)
    mat('term_rotulo', (1, 1, 1), .45, tex=rotulo, brillo_tex=1.4)
    mat('term_mini', (1, 1, 1), .3, tex=mini, brillo_tex=2.2)
    for k, c, rug in (('nada', (0, 0, 0), 1.), ('pantalla', (.01, .008, .004), .2), ('led0', (.07, .006, .005), .12), ('led1', (.08, .038, .005), .12), ('led2', (.005, .055, .010), .12)):
        mat('term_' + k, c, rug)
    mat('term_bombilla', (1, .85, .6), .3, emite=(26, 19, 10))
    for i, e in enumerate(((14, .4, .25), (9, 4.4, .3), (.4, 9, 1.3))):
        mat('term_luz%d' % i, tuple(np.array(e) / 14), .3, emite=e)
    mat('term_piloto', (.02, .4, .06), .4, emite=(.3, 4, .6))
    mat('term_piloto_a', (.4, .2, .02), .4, emite=(4, 1.8, .2))
    mat('papel', (1, 1, 1), .65)

    # ---------------------------------------------------------------- ayudas en (u, y, w)
    SUELTOS = {n[5:] for n in ('term_pintura', 'term_rotulo', 'term_mini', 'term_nada', 'term_pantalla', 'term_led0', 'term_led1', 'term_led2', 'term_bombilla', 'term_luz0', 'term_luz1', 'term_luz2', 'term_piloto', 'term_piloto_a')}
    T_ = lambda m: 'term_' + m if m in SUELTOS else m
    class En:
        def __init__(s, pieza, c):
            s.p, s.c = pieza, c
        def caja(s, c, t, m, bisel=0, giro=0):
            s.p.caja(a(s.c, *c), t, T_(m), giro=giro, bisel=bisel)
        def tubo(s, p, q, r0, m, **k):
            s.p.tubo(a(s.c, *p), a(s.c, *q), r0, T_(m), **k)
        def panel(s, c, w, h, m, u=1.):
            s.p.panel(a(s.c, *c), (0, 0, 1), w, h, T_(m), u)
        def solido(s, v, caras, m, suave=False):
            """Caras de un cuerpo convexo, dadas en cualquier sentido."""
            v = [a(s.c, *q) for q in v]
            c = np.mean(v, 0)
            for f in caras:
                q = np.array([v[i] for i in f])
                n = sum(np.cross(q[i] - q[0], q[i + 1] - q[0]) for i in range(1, len(q) - 1))
                s.p.caras(v, [f if n @ (q.mean(0) - c) < 0 else f[::-1]], T_(m), suave=suave)
        def prisma(s, perfil, u0, u1, m):
            """Perfil (w, y) alargado de u0 a u1."""
            k = len(perfil)
            s.solido([(u, y, w) for u in (u0, u1) for w, y in perfil],
                     [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)] + [list(range(k)), list(range(k, 2 * k))], m)
        def barrido(s, ps, r0, m, n=12):
            """Tubo de una pieza por los puntos dados."""
            ps = np.array([a(s.c, *q) for q in ps])
            d = np.gradient(ps, axis=0)
            d /= np.linalg.norm(d, axis=1)[:, None]
            u = np.cross(d[0], (0, 1, 0) if abs(d[0][1]) < .9 else (1, 0, 0))
            g = np.linspace(0, 2 * np.pi, n, endpoint=False)
            v = []
            for p, e in zip(ps, d):
                u = u - e * (u @ e)
                u /= np.linalg.norm(u)
                v.append(p + r0 * (np.cos(g)[:, None] * u + np.sin(g)[:, None] * np.cross(e, u)))
            k = len(ps)
            s.p.caras(np.concatenate(v), [[i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n] for i in range(k - 1) for j in range(n)] + [list(range(n)), list(range(k * n - 1, (k - 1) * n - 1, -1))], T_(m), suave=True)
        def codos(s, ps, r0, m, radio=.07, n=12):
            ps = [np.array(q, float) for q in ps]
            fin = [ps[0]]
            for p, q, z in zip(ps, ps[1:], ps[2:]):
                d1, d2 = (p - q) / np.linalg.norm(p - q), (z - q) / np.linalg.norm(z - q)
                k = min(radio, np.linalg.norm(p - q) * .49, np.linalg.norm(z - q) * .49)
                A, B = q + d1 * k, q + d2 * k
                fin += [(1 - t) ** 2 * A + 2 * t * (1 - t) * q + t * t * B for t in np.linspace(0, 1, 9)]
            s.barrido(fin + [ps[-1]], r0, m, n)
        def cable(s, ps, r0, m, n=10):
            """Cable flojo: curva que pasa por todos los puntos."""
            ps = np.array([2 * np.array(ps[0]) - ps[1], *ps, 2 * np.array(ps[-1]) - ps[-2]], float)
            fin = []
            for i in range(1, len(ps) - 2):
                p0, p1, p2, p3 = ps[i - 1:i + 3]
                for t in np.linspace(0, 1, 9)[:-1]:
                    fin.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
            s.barrido(fin + [ps[-2]], r0, m, n)
        def torno(s, u, y, w, perfil, m, n=28, tapa=None):
            """Pieza redonda que sale hacia el jugador; perfil de (radio, avance) desde la base."""
            for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
                if abs(z1 - z0) < 1e-6:
                    z1 += 1e-5
                s.tubo((u, y, w + z0), (u, y, w + z1), max(r0, 1e-4), m, r1=max(r1, 1e-4), n=n, tapas=False)
            if perfil[-1][0] > .0005:
                r1, z1 = perfil[-1]
                s.p.caras([a(s.c, u + r1 * np.cos(g), y + r1 * np.sin(g), w + z1) for g in np.linspace(0, 2 * np.pi, n, endpoint=False)], [list(range(n))], T_(tapa[0] if tapa else m),
                          uv=None if tapa is None else [(tapa[1] + tapa[2] * np.cos(g), .5 + tapa[3] * np.sin(g)) for g in np.linspace(0, 2 * np.pi, n, endpoint=False)])
        def tornillos(s, ps, k=1.):
            for u, y, w in ps:
                s.torno(u, y, w, ((.0125 * k, 0), (.0125 * k, .002), (.0085 * k, .0022)), 'osc', 16)
                s.torno(u, y, w + .002, ((.0088 * k, 0), (.0088 * k, .0052), (.0072 * k, .0068)), 'inox', 6)
    CUPULA = lambda r0, h: [(r0 * np.cos(t), h * np.sin(t)) for t in np.linspace(0, np.pi / 2, 7)]

    # ================================================================ el cuerpo de la máquina
    m = En(Pieza('TermMaquina', a(XM, 0, 0, .5), choca=True), XM)
    f = En(Pieza('TermFrente', a(XM, 0, 1.2, FRENTE), choca=True), XM)
    H, F = ANCHO / 2, FRENTE
    TOPE, ALTA = 1.98, 2.34
    perfil = [(.02, 0), (F - .004, 0), (F - .004, TOPE), (.62, ALTA), (.02, ALTA)]
    m.prisma(perfil, -H, U0 - .012, 'acero')
    m.prisma(perfil, U1 + .012, H, 'acero')
    m.prisma([(.02, 0), (F - .05, 0), (F - .05, Y0 - .06), (.02, Y0 - .06)], U0, U1, 'osc')
    m.prisma([(.02, 1.955), (F - .004, 1.955), (F - .004, TOPE), (.62, ALTA), (.02, ALTA)], U0 - .012, U1 + .012, 'acero')
    m.caja((0, .05, F / 2 + .02), (ANCHO + .05, .10, F + .03), 'osc', bisel=.012)
    m.caja((0, .115, F / 2 + .012), (ANCHO + .02, .03, F + .012), 'osc', bisel=.006)
    d = np.array([.62 - F, ALTA - TOPE])
    nv = np.array([ALTA - TOPE, F - .62]) / np.linalg.norm(d)
    for u0, u1 in ((-H, U0), (U0, U1), (U1, H)):                                  # las tres chapas de la visera
        q = [np.array([F, TOPE]) + d * k + nv * z for k, z in ((.03, .012), (.97, .012), (.97, 0), (.03, 0))]
        m.prisma([tuple(x) for x in q], u0 + .010, u1 - .010, 'acero')
        for u in np.linspace(u0 + .06, u1 - .06, 4):
            for k in (.12, .88):
                b = np.array([F, TOPE]) + d * k
                for r0, r1, z0, z1, mm, nn in ((.0125, .0125, .011, .0145, 'osc', 16), (.0088, .0072, .0145, .0205, 'inox', 6)):
                    p, q_ = b + nv * z0, b + nv * z1
                    m.tubo((u, p[1], p[0]), (u, q_[1], q_[0]), r0, mm, r1=r1, n=nn)
    for u in (-.75, .75):                                                         # cáncamos para izarla
        m.tubo((u, ALTA, .32), (u, ALTA + .03, .32), .030, 'osc', r1=.022, n=20)
        m.barrido([(u + .035 * np.cos(t), ALTA + .062 + .035 * np.sin(t), .32) for t in np.linspace(-1.57, 4.71, 22)], .010, 'inox', 10)
    # Costado derecho: pistón, soporte y rejilla.
    for yy, ww in ((1.88, .52), (1.22, .66)):
        m.caja((H + .018, yy, ww), (.036, .19, .19), 'osc', bisel=.008)
        for s_ in (-1, 1):
            m.caja((H + .075, yy, ww + s_ * .034), (.09, .085, .014), 'osc', bisel=.005)
        m.tubo((H + .085, yy, ww - .055), (H + .085, yy, ww + .055), .016, 'inox', n=16)
        m.torno(H + .085, yy, ww + .055, ((.022, 0), (.022, .008), (.016, .011)), 'inox', 6)
    m.tubo((H + .085, 1.88, .52), (H + .085, 1.55, .59), .017, 'cromo', n=20)
    m.tubo((H + .085, 1.62, .575), (H + .085, 1.24, .656), .034, 'osc', n=24)
    m.tubo((H + .085, 1.635, .572), (H + .085, 1.605, .578), .038, 'inox', n=24)
    m.codos([(H + .12, 1.32, .64), (H + .16, 1.30, .64), (H + .16, 1.02, .50), (H, .98, .46)], .010, 'goma', .06)
    for i in range(9):
        m.prisma([(.40, .22 + i * .034), (.70, .22 + i * .034), (.70, .238 + i * .034), (.40, .238 + i * .034)], H - .002, H + .016, 'osc')
    m.caja((H + .004, .365, .55), (.012, .36, .36), 'osc', bisel=.004)

    # ================================================================ el frente
    for u0, u1, y0, y1 in ((-H, U0 - .045, .14, .93), (-H, U0 - .045, .95, TOPE), (U1 + .045, H, .14, .93), (U1 + .045, H, .95, TOPE), (U0 - .025, U1 + .025, 1.915, TOPE), (U0 - .025, U1 + .025, .14, .72)):
        dentro = .05 if y1 == .72 else 0
        f.caja(((u0 + u1) / 2, (y0 + y1) / 2, F + .004 - dentro), (u1 - u0 - .010, y1 - y0 - .010, .020), 'acero', bisel=.0045)
        ps = [(u, yy, F + .014 - dentro) for u in np.linspace(u0 + .035, u1 - .035, max(2, round((u1 - u0) / .3) + 1)) for yy in ((y0 + .035, y1 - .035) if y1 - y0 > .15 else ((y0 + y1) / 2,))]
        if y1 - y0 > .5 and not dentro:
            ps += [(u, yy, F + .014) for u in (u0 + .035, u1 - .035) for yy in np.linspace(y0 + .035, y1 - .035, max(2, round((y1 - y0) / .28) + 1))[1:-1]]
        f.tornillos(ps)
    for s_ in (-1, 1):                                                            # cantoneras
        f.prisma([(F - .06, .13), (F + .022, .13), (F + .022, 1.965), (F - .06, 1.965)], s_ * H - .008 if s_ > 0 else -H - .010, s_ * H + .010 if s_ > 0 else -H + .008, 'osc')
        f.caja((s_ * (H - .018), 1.05, F + .018), (.055, 1.83, .012), 'osc', bisel=.004)
    # Marco: dos perfiles en U con su goma por dentro.
    for u, s_ in ((U0, -1), (U1, 1)):
        f.caja((u + s_ * .022, 1.345, F + .012), (.044, .80, .060), 'osc', bisel=.007)
        f.caja((u + s_ * .002, 1.345, F - .010), (.012, .80, .030), 'goma', bisel=.003)
        f.caja((u + s_ * .006, 1.40, W_LAMA + .026), (.020, .90, .012), 'osc')
        f.caja((u + s_ * .006, 1.40, W_LAMA - .026), (.020, .90, .012), 'osc')
        f.tornillos([(u + s_ * .024, yy, F + .042) for yy in (1.02, 1.24, 1.48, 1.68)], .8)
    # Cajón de la persiana: tapa la parte alta y lleva un cepillo de goma que roza las lamas.
    f.prisma([(F + .012, 1.735), (F + .120, 1.735), (F + .132, 1.750), (F + .132, 1.868), (F + .104, 1.905), (F + .012, 1.905)], U0 - .085, U1 + .085, 'lama')
    for u in (U0 - .089, U1 + .089):
        f.prisma([(F + .010, 1.728), (F + .126, 1.728), (F + .139, 1.746), (F + .139, 1.872), (F + .108, 1.912), (F + .010, 1.912)], u - .008, u + .008, 'osc')
    f.tornillos([(u, 1.81, F + .132) for u in np.linspace(U0 - .04, U1 + .04, 5)], .8)
    f.caja((UP, 1.742, (F + .02 + W_LAMA) / 2), (U1 - U0 + .02, .022, F + .02 - W_LAMA - .030), 'osc')
    f.caja((UP, 1.722, W_LAMA + .021), (U1 - U0, .045, .008), 'goma')
    # Luces y rótulo.
    f.caja((UP, 1.9475, F + .022), (.58, .068, .022), 'osc', bisel=.004)
    l = En(Pieza('TermLuces', a(XM, UP, 1.6, F), sombra=False), XM)
    l.panel((UP, 1.9475, F + .0338), .565, .0585 * 1, 'rotulo')
    # Avisos y letreros.
    f.panel((-.92, .47, F + .0150), .19, .19, 'aviso')
    f.panel((.77, .42, F + .0150), .21, .21, 'aviso')
    f.panel((-.92, 1.84, F + .0150), .10, .10, 'aviso')
    f.panel((.77, .74, F + .0150), .30, .235, 'zona')
    f.caja((UP, .235, F - .032), (U1 - U0 - .04, .14, .012), 'franjas', bisel=.003)
    # Bisagras con su pasador.
    for u, ys in ((-H + .012, (.24, .80, 1.10, 1.86)), (H - .012, (.24, .80, 1.10, 1.86))):
        for yy in ys:
            for k, dy in enumerate((-.036, 0, .036)):
                f.tubo((u, yy + dy - .0165, F + .040), (u, yy + dy + .0165, F + .040), .0125, 'inox', n=18)
            s_ = 1 if u < 0 else -1
            f.caja((u + s_ * .042, yy, F + .024), (.062, .100, .009), 'osc', bisel=.003)
            f.tornillos([(u + s_ * .052, yy + dy, F + .028) for dy in (-.030, .030)], .62)
    # Rejilla de lamas inclinadas.
    f.caja((.77, .215, F + .015), (.25, .135, .010), 'osc', bisel=.003)
    for i in range(6):
        yy = .168 + i * .019
        f.prisma([(F + .018, yy), (F + .030, yy - .004), (F + .031, yy - .001), (F + .019, yy + .013)], .77 - .108, .77 + .108, 'acero')
    # Tirador de palanca, a la izquierda.
    f.caja((-.885, 1.33, F + .020), (.15, .52, .014), 'osc', bisel=.005)
    f.tornillos([(-.885 + s_ * .057, 1.33 + t * .24, F + .027) for s_ in (-1, 1) for t in (-1, 1)], .8)
    for yy in (1.50, 1.17):
        f.torno(-.885, yy, F + .026, ((.034, 0), (.034, .012), (.024, .016), (.024, .050)), 'inox', 24)
    f.codos([(-.885, 1.50, F + .06), (-.885, 1.50, F + .105), (-.885, 1.17, F + .105), (-.885, 1.17, F + .06)], .0145, 'cromo', .035, 18)
    f.tubo((-.885, 1.44, F + .105), (-.885, 1.23, F + .105), .021, 'goma', n=22)
    for k in range(7):
        f.tubo((-.885, 1.25 + k * .028, F + .105), (-.885, 1.258 + k * .028, F + .105), .0232, 'goma', n=22)

    # ---------------------------------------------------------------- la caja de mando, con mandos redondos
    WM = F + .078                                              # su cara
    f.caja((MU, MY, F + .044), (MW + .03, MH + .03, .062), 'osc', bisel=.014)
    f.panel((MU, MY, WM - .0024), MW, MH, 'mando_t')
    f.tornillos([(MU + s_ * (MW / 2 - .014), MY + t * (MH / 2 - .014), WM - .0024) for s_ in (-1, 1) for t in (-1, 1)], .72)
    f.codos([(MU + .10, MY - MH / 2 - .01, F + .045), (MU + .10, 1.02, F + .045), (MU + .10, .985, F)], .013, 'goma', .03)
    f.tubo((MU + .10, MY - MH / 2 - .045, F + .045), (MU + .10, MY - MH / 2 - .008, F + .045), .021, 'inox', n=6)
    WM -= .0024
    for i in range(3):                                         # pilotos: aro cromado y lente abombada
        u = MU + (i - 1) * .086
        f.torno(u, 1.632, WM, ((.033, 0), (.033, .005), (.030, .010), (.0235, .011), (.0225, .004)), 'cromo', 36)
        l.torno(u, 1.632, WM + .003, [(r0, .004 + z) for r0, z in CUPULA(.0222, .013)], 'led%d' % i, 32)
        e = En(Pieza('TermPiloto%d' % i, a(XM, u, 1.632, WM), etiqueta='piloto%d' % i, sombra=False), XM)
        e.torno(u, 1.632, WM + .0035, [(r0, .004 + z) for r0, z in CUPULA(.0224, .0135)], 'luz%d' % i, 32)
    # Pantallita con su marco.
    f.prisma([(WM, 1.478), (WM + .012, 1.484), (WM + .012, 1.490), (WM + .003, 1.492), (WM, 1.492)], MU - .125, MU + .125, 'negro')
    f.prisma([(WM, 1.566), (WM + .003, 1.553), (WM + .012, 1.555), (WM + .012, 1.561)][::-1], MU - .125, MU + .125, 'negro')
    for s_ in (-1, 1):
        f.caja((MU + s_ * .117, 1.522, WM + .006), (.016, .084, .012), 'negro', bisel=.002)
    l.panel((MU, 1.522, WM + .0035), .22, .064, 'mini')
    # Teclado: botones metálicos redondos, algo cóncavos, cada uno en su agujero.
    for i, dg in enumerate(DIG):
        u, yy = MU - .108 + (i % 3) * .042, 1.424 - (i // 3) * .036
        f.torno(u, yy, WM, ((.0172, 0), (.0172, .0022), (.0150, .003), (.0148, .0004)), 'inox', 28)
        f.torno(u, yy, WM, ((.0136, 0), (.0136, .0072), (.0126, .0088)), 'tecla_m', 28, tapa=('digito', (i + .5) / 12, .0126 / .0164 / 12, .0126 / .0164))
    # Marcha (verde), llave, paro (seta roja) y ranura.
    f.torno(MU + .092, 1.408, WM, ((.031, 0), (.031, .006), (.027, .011), (.0215, .012), (.0210, .003)), 'cromo', 36)
    f.torno(MU + .092, 1.408, WM, ((.0200, .002), (.0200, .013), (.0185, .0155), (.010, .0150), (.0001, .0146)), 'verde', 32)
    f.torno(MU + .092, 1.322, WM, ((.021, 0), (.021, .006), (.018, .010), (.0125, .010), (.0120, .007), (.0001, .007)), 'inox', 32)
    f.caja((MU + .092, 1.322, WM + .0072), (.0026, .015, .0012), 'negro')
    f.torno(MU + .070, 1.228, WM, ((.046, 0), (.046, .004), (.043, .007), (.024, .007), (.022, .020)), 'amarillo', 40)
    f.torno(MU + .070, 1.228, WM, ((.019, .018), (.030, .021), (.0335, .026), (.0335, .034), (.0300, .041), (.018, .0455), (.0001, .0465)), 'rojo', 40)
    f.caja((MU - .088, 1.232, WM + .005), (.086, .070, .012), 'negro', bisel=.004)
    f.caja((MU - .088, 1.236, WM + .0113), (.062, .0045, .001), 'osc')
    f.prisma([(WM + .010, 1.222), (WM + .020, 1.222), (WM + .020, 1.228), (WM + .010, 1.232)], MU - .120, MU - .056, 'inox')

    # ================================================================ el carril: del fondo del túnel a la bandeja
    t = En(Pieza('TermCarril', a(XM, UP, 1.3, -.6), choca=True), XM)
    T_carril = t.p
    YR = Y0 - .015                                             # eje de los rodillos
    TECHO = 1.795
    for u, s_ in ((U0, -1), (U1, 1)):                          # paredes del túnel, a paños con costillas
        n = 7
        for i in range(n):
            w0, w1 = FONDO + (F - .10 - FONDO) * i / n, FONDO + (F - .10 - FONDO) * (i + 1) / n
            t.caja((u + s_ * .010, (Y0 - .07 + TECHO) / 2, (w0 + w1) / 2), (.020, TECHO - Y0 + .07, w1 - w0 - .006), 'gris', bisel=.003)
            t.caja((u - s_ * .004, (Y0 - .07 + TECHO) / 2, w1), (.030, TECHO - Y0 + .07, .032), 'osc', bisel=.004)
    for i in range(7):
        w0, w1 = FONDO + (F - .12 - FONDO) * i / 7, FONDO + (F - .12 - FONDO) * (i + 1) / 7
        t.caja((UP, TECHO + .008, (w0 + w1) / 2), (U1 - U0 + .04, .016, w1 - w0 - .004), 'gris', bisel=.003)
        t.caja((UP, TECHO - .008, w1), (U1 - U0, .026, .032), 'osc', bisel=.004)
    t.caja((UP, Y0 - .085, (FONDO + F - .06) / 2), (U1 - U0 + .03, .02, F - .06 - FONDO), 'osc')
    for u in (U0 + .022, U1 - .022):                           # largueros con sus tapas de rodamiento
        t.caja((u, YR - .004, (FONDO + 1.30) / 2), (.036, .062, 1.30 - FONDO), 'osc', bisel=.004)
    w = 1.268
    while w > FONDO + .03:
        t.tubo((U0 + .040, YR, w), (U1 - .040, YR, w), RODILLO, 'cromo', n=22)
        for u in (U0 + .044, U1 - .044):
            t.tubo((u - .004, YR, w), (u + .004, YR, w), RODILLO + .0018, 'goma', n=22)
            t.tubo((u - .012, YR, w), (u + .012, YR, w), .008, 'inox', n=8)
        w -= PASO
    # La parte de fuera: escuadras, faldón y tope.
    for u in (U0 - .004, U1 + .004):
        t.prisma([(F + .035, .70), (F + .062, .70), (1.312, .905), (1.312, Y0 + .040), (1.300, Y0 + .052), (F + .035, Y0 + .052)], u - .006, u + .006, 'acero')
        t.barrido([(u, Y0 + .052, F + .04), (u, Y0 + .052, 1.300), (u, Y0 + .040, 1.312), (u, .905, 1.312)], .009, 'osc', 10)
    t.caja((UP, Y0 - .012, 1.312), (U1 - U0 + .012, .085, .014), 'osc', bisel=.005)
    t.tubo((U0 + .01, Y0 + .034, 1.312), (U1 - .01, Y0 + .034, 1.312), .0125, 'goma', n=16)
    t.caja((UP, Y0 - .070, 1.13), (U1 - U0, .010, .36), 'osc')
    negro = En(Pieza('TermFondo', a(XM, UP, 1.4, FONDO), sombra=False), XM)
    negro.panel((UP, 1.35, FONDO + .01), U1 - U0 + .04, .96, 'nada')
    tapa = En(Pieza('TermTapa', a(XM, UP, 1.4, .8), choca=True, sombra=False, oculta=True), XM)
    tapa.caja((UP, 1.42, .80), (U1 - U0, .80, .10), 'nada')      # nadie se mete por el hueco
    # El bulto del túnel, con el papel del Nivel 0 por fuera.
    b = BLOQUE
    q = Pieza('TermBloque', ((b['x0'] + b['x1']) / 2, 0, (b['z0'] + b['z1']) / 2), choca=True)
    q.caja((b['x1'] - .03, 2.1, (b['z0'] + b['z1']) / 2), (.06, 4.26, b['z1'] - b['z0'] + .02), 'papel')
    q.caja(((b['x0'] + b['x1']) / 2, 2.1, b['z0'] + .03), (b['x1'] - b['x0'], 4.26, .06), 'papel')

    # Las lamas, cada una por su cuenta: Tienda.cpp las sube y las dobla hacia dentro por la guía.
    lamas = []
    for i in range(LAMAS):
        yy, h = Y0 + (i + .5) * ALTO_LAMA, ALTO_LAMA
        e = En(Pieza('TermLama%02d' % i, a(XM, UP, yy, W_LAMA), etiqueta='lama'), XM)
        lamas.append(e.p)
        arco = [(W_LAMA + .002 + .0125 * np.sin(np.pi * k) ** .7, yy - h * .43 + h * .80 * k) for k in np.linspace(0, 1, 9)]
        # Chapa plana de lado a lado, que solapa con las vecinas y se mete en las guías, y la media caña encima.
        e.caja((UP, yy, W_LAMA - .002), (U1 - U0 + .004, h * 1.08, .008), 'lama')
        e.prisma(arco, U0 + .006, U1 - .006, 'lama')
        if i == 0:
            e.caja((UP, yy - .002, W_LAMA + .011), (U1 - U0 - .03, h * .62, .010), 'franjas', bisel=.003)
            e.codos([(UP - .07, yy, W_LAMA + .014), (UP - .07, yy, W_LAMA + .036), (UP + .07, yy, W_LAMA + .036), (UP + .07, yy, W_LAMA + .014)], .006, 'cromo', .015)
            e.caja((UP, yy - h * .5, W_LAMA), (U1 - U0 - .02, .012, .020), 'goma', bisel=.003)

    # ================================================================ el paquete
    D = datos()['paqueteDentro']
    c = En(Pieza('TermPaquete', D, etiqueta='paquete'), XM)
    c_paquete = c.p
    (pw, ph, pd), yc, wc = PAQUETE, D[1], D[2] - PARED
    c.caja((UP, yc, wc), (pw, ph, pd), 'carton', bisel=.004)
    c.caja((UP, yc + ph / 2 + .0006, wc), (.055, .0012, pd + .002), 'cinta')
    for s_ in (-1, 1):
        c.caja((UP, yc + ph / 2 - .035, wc + s_ * (pd / 2 + .0006)), (.055, .072, .0012), 'cinta')
    c.panel((UP - .105, yc + .02, wc + pd / 2 + .0008), .14, .10, 'etiqueta')
    c.p.caras([a(XM, UP + du, yc + ph / 2 + .001, wc + dw) for du, dw in ((.04, .10), (.18, .10), (.18, 0), (.04, 0))], [[0, 1, 2, 3]], 'etiqueta', uv=((0, 0), (1, 0), (1, 1), (0, 1)))

    # ================================================================ pared: cartel, tuberías, enchufe y lámparas
    q = En(Pieza('TermPared', a(XM, 0, 1.5, .1)), XM)
    q.caja((0, 2.86, .022), (1.08, .69, .024), 'osc', bisel=.006)
    q.panel((0, 2.86, .0345), 1.06, .6625, 'cartel')
    q.tornillos([(s_ * .505, 2.86 + t_ * .31, .0345) for s_ in (-1, 1) for t_ in (-1, 1)], 1.1)
    ENCH = XM - XD - .62                                       # el enchufe doble, sobre la mesa
    q.caja((1.355, 1.53, .055), (.17, .22, .09), 'gris', bisel=.012)
    q.tornillos([(1.355 + s_ * .066, 1.53 + t_ * .09, .10) for s_ in (-1, 1) for t_ in (-1, 1)], .6)
    q.torno(1.355, 1.545, .10, ((.044, 0), (.044, .006), (.036, .010), (.030, .010), (.028, .024), (.022, .028)), 'negro', 32)
    q.caja((1.355, 1.545, .134), (.013, .052, .014), 'negro', bisel=.004)
    for i, dy in enumerate((0, .075)):
        uu = 1.32 + dy
        q.codos([(.54, 2.70 + dy, .05), (uu, 2.70 + dy, .05), (uu, 1.62, .05)], .0135, 'tubo', .08, 16)
        yb = 1.045 - i * .05
        q.codos([(uu, 1.44, .05), (uu, yb, .05), (ENCH - .075, yb, .05)], .0135, 'tubo', .08, 16)
        for yy in (2.35, 1.85, 1.24):
            q.caja((uu, yy, .036), (.060, .020, .036), 'inox', bisel=.006)
        for uu_ in (.95, 1.18):
            q.caja((uu_, 2.70 + dy, .036), (.020, .060, .036), 'inox', bisel=.006)
        q.caja((1.62, yb, .036), (.020, .036, .036), 'inox', bisel=.006)
        for p0, p1 in (((uu, 1.64, .05), (uu, 1.615, .05)), ((uu, 1.42, .05), (uu, 1.445, .05)), ((ENCH - .10, yb, .05), (ENCH - .070, yb, .05))):
            q.tubo(p0, p1, .020, 'inox', n=8)
    q.caja((ENCH, 1.02, .040), (.17, .13, .070), 'gris', bisel=.010)
    for s_ in (-1, 1):
        q.torno(ENCH + s_ * .040, 1.025, .075, ((.034, 0), (.034, .004), (.031, .007), (.024, .007), (.0235, .001), (.0001, .001)), 'abs', 32)
    for i, uu in enumerate((-1.24, -1.36)):                    # bajantes a la izquierda
        q.codos([(uu, 4.6, .09), (uu, .32 + i * .12, .09), (uu + .3, .32 + i * .12, .09)], .042, 'tubo', .13, 24)
        for yy in (.75, 1.9, 3.2):
            q.tubo((uu, yy, .09), (uu, yy + .035, .09), .050, 'inox', n=24)
            q.caja((uu, yy + .0175, .030), (.055, .035, .060), 'osc', bisel=.004)
        q.tubo((uu, 2.55, .09), (uu, 2.67, .09), .056, 'osc', n=24)
    LW = 1.45
    for uu in (-1.62, 1.42):                                   # lámparas de brazo
        q.tubo((uu, 3.36, 0), (uu, 3.36, .03), .07, 'esmalte', n=28)
        q.codos([(uu, 3.36, .02), (uu, 3.36, LW), (uu, 3.02, LW)], .016, 'esmalte', .22, 16)
        q.tubo((uu, 3.60, .0), (uu, 3.375, .95), .006, 'inox', n=8)
        q.tubo((uu, 3.60, 0), (uu, 3.60, .02), .025, 'esmalte', n=20)
        for (r0, y0), (r1, y1) in zip(((.045, 3.075), (.050, 2.985), (.085, 2.955), (.215, 2.862)), ((.050, 2.985), (.085, 2.955), (.215, 2.862), (.220, 2.852))):
            q.tubo((uu, y0, LW), (uu, y1, LW), r0, 'esmalte', r1=r1, n=44, tapas=False)
        q.tubo((uu, 2.853, LW), (uu, 2.950, LW), .216, 'blanco', r1=.080, n=44, tapas=False)
        q.tubo((uu, 2.950, LW), (uu, 2.976, LW), .080, 'blanco', r1=.040, n=44, tapas=False)
        l2 = En(Pieza('TermBombilla%d' % (uu > 0), a(XM, uu, 2.9, LW), sombra=False), XM)
        for (r0, y0), (r1, y1) in zip(((.018, 2.955), (.030, 2.92), (.038, 2.89), (.034, 2.862), (.018, 2.846)), ((.030, 2.92), (.038, 2.89), (.034, 2.862), (.018, 2.846), (.001, 2.842))):
            l2.tubo((uu, y0, LW), (uu, y1, LW), r0, 'bombilla', r1=r1, n=24, tapas=False)
        for g in range(6):                                     # jaula
            cs = np.array((np.cos(g * np.pi / 3), np.sin(g * np.pi / 3)))
            q.codos([(uu + cs[0] * .075, 2.955, LW + cs[1] * .075), (uu + cs[0] * .080, 2.83, LW + cs[1] * .080), (uu, 2.785, LW)], .0032, 'inox', .05, 8)
        q.barrido([(uu + .079 * np.cos(g), 2.86, LW + .079 * np.sin(g)) for g in np.linspace(0, 2 * np.pi, 33)], .0032, 'inox', 8)
        luz('Terminal', a(XM, uu, 2.80, LW), 3000 if uu > 0 else 2300, (1, .80, .54), 8, foco=142)
    luz('TerminalRelleno', a(XM, 1.0, 3.3, 2.7), 850, (1, .82, .60), 6, tam=(2.4, .5), sombra=False, mira=(-30, 180))
    luz('TerminalDentro', a(XM, UP, 1.74, .74), 90, (1, .80, .52), 1.9, etiqueta='luz_maquina')
    luz('TerminalPantalla', a(XD, 0, SY, SWZ + .10), 26, (.80, .92, 1), 1.8, tam=(.3, .22), sombra=False, mira=(-20, 0))
    # Marcas en el suelo, gastadas a trozos.
    s = En(Pieza('TermSuelo', a(XM, 0, 0, 1.5), sombra=False), XM)
    def raya(u0, w0, u1, w1):
        l = np.hypot(u1 - u0, w1 - w0)
        t = 0
        while t < l:
            t2 = min(l, t + r.uniform(.25, .8))
            p0, p1 = [np.array([u0, w0]) + (np.array([u1, w1]) - (u0, w0)) * v / l for v in (t, t2)]
            e = np.abs(p1 - p0)
            s.caja(((p0[0] + p1[0]) / 2, .0025, (p0[1] + p1[1]) / 2), (max(e[0], .055), .003, max(e[1], .055)), 'pintura')
            t = t2 + (r.uniform(.02, .07) if r.random() < .5 else 0)
    raya(-1.45, .15, -1.45, 1.75), raya(-1.45, 1.75, 1.35, 1.75), raya(1.35, 1.75, 1.35, 1.0)

    # ================================================================ la mesa
    t = En(Pieza('TermMesa', a(XD, 0, 0, .4), choca=True), XD)
    T_mesa = t.p
    t.caja((0, .742, .46), (1.70, .036, .88), 'mesa', bisel=.010)
    t.caja((0, .69, .46), (1.62, .07, .80), 'mesa', bisel=.004)
    t.caja((.53, .37, .46), (.52, .58, .78), 'mesa', bisel=.006)
    for yy, h in ((.595, .10), (.44, .19), (.215, .235)):
        t.caja((.53, yy, .857), (.485, h, .022), 'mesa', bisel=.005)
        t.codos([(.455, yy + .012, .866), (.455, yy + .012, .892), (.605, yy + .012, .892), (.605, yy + .012, .866)], .0058, 'cromo', .014)
        for uu in (.455, .605):
            t.torno(uu, yy + .012, .868, ((.0115, 0), (.0115, .003), (.007, .005)), 'cromo', 20)
    t.torno(.72, .625, .868, ((.012, 0), (.012, .004), (.009, .006), (.0001, .006)), 'cromo', 24)
    t.caja((-.20, .655, .857), (.90, .055, .022), 'mesa', bisel=.004)
    for uu in (-.79, .30, .76):
        for w in (.10, .82):
            t.caja((uu, .345, w), (.045, .65, .045), 'mesa', bisel=.005)
            t.tubo((uu, 0, w), (uu, .022, w), .024, 'goma', r1=.020, n=20)
    t.caja((-.79, .38, .46), (.018, .56, .68), 'mesa', bisel=.003)
    t.caja((-.25, .42, .09), (1.05, .50, .015), 'mesa', bisel=.003)

    # ================================================================ el ordenador
    T = .760
    o = En(Pieza('TermOrdenador', a(XD, 0, T, .4), choca=True), XD)
    CW, CF, CB, CY = .46, .585, .145, T + .012               # caja: ancho, frente, espalda y base
    for su in (-1, 1):
        for w in (.19, .54):
            o.tubo((su * .19, T, w), (su * .19, CY + .002, w), .014, 'goma', n=18)
    def anillo(w, cy, hw, hh, rr, k=8):
        q = []
        for sx, sy, g0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for g in np.radians(np.linspace(g0, g0 + 90, k)):
                q.append((sx * (hw - rr) + rr * np.cos(g), cy + sy * (hh - rr) + rr * np.sin(g), w))
        return q
    def funda(an, m, tapa=None):
        k = len(an[0])
        v = [a(XD, *p) for x in an for p in x]
        o.p.caras(v, [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(len(an) - 1) for j in range(k)], m, suave=True)
        o.p.caras(v[:k], [list(range(k))[::-1]], m)
        if tapa:
            o.p.caras(v[-k:], [list(range(k))], tapa)
    cy = CY + .070
    funda([anillo(CB, cy, CW / 2 - .003, .067, .004, 3), anillo(CB + .003, cy, CW / 2, .070, .005, 3), anillo(CF - .034, cy, CW / 2, .070, .005, 3)], 'abs2')
    funda([anillo(CF - .034, cy, CW / 2 - .003, .067, .005, 5), anillo(CF - .030, cy, CW / 2 - .003, .067, .005, 5), anillo(CF - .030, cy, CW / 2 + .003, .073, .008, 5), anillo(CF - .005, cy, CW / 2 + .003, .073, .008, 5),
           anillo(CF, cy, CW / 2 - .002, .068, .006, 5)], 'abs', 'abs')
    for i in range(16):                                        # rejilla
        o.caja((-.205 + i * .0125, cy - .006, CF + .0002), (.0056, .072, .0030), 'negro', bisel=.0012)
    for k, yy in enumerate((cy + .028, cy - .024)):            # disqueteras
        o.caja((.075, yy, CF + .001), (.156, .046, .006), 'abs2', bisel=.002)
        o.caja((.075, yy, CF + .0030), (.146, .036, .006), 'negro', bisel=.002)
        o.caja((.075, yy + .003, CF + .0062), (.132, .0034, .0010), 'goma')
        o.torno(.075, yy + .003, CF + .0055, ((.0105, 0), (.0105, .006), (.009, .0075)), 'negro', 20)
        o.caja((.075, yy + .003, CF + .0145), (.0050, .019, .008), 'negro', bisel=.0015)
        o.caja((.019, yy - .010, CF + .0064), (.007, .0036, .0010), 'goma')
    o.torno(.190, cy + .022, CF, ((.0165, 0), (.0165, .002), (.0145, .0026), (.0142, .0002)), 'abs2', 30)
    o.torno(.190, cy + .022, CF, ((.0130, 0), (.0130, .0065), (.0118, .0080), (.0001, .0072)), 'abs', 30)
    luces_pc = En(Pieza('TermPCLuces', a(XD, 0, SY, CF), sombra=False), XD)
    luces_pc.torno(.190, cy - .012, CF, CUPULA(.0034, .003), 'piloto', 14)
    luces_pc.torno(.205, cy - .012, CF, CUPULA(.0034, .003), 'piloto_a', 14)
    o.panel((-.112, cy + .050, CF + .0008), .10, .020, 'placa')
    # Espalda: rejilla del ventilador y conectores.
    o.p.caras([a(XD, u, y, CB - .001) for u, y in ((-.20, cy - .055), (-.20, cy + .055), (.20, cy + .055), (.20, cy - .055))], [[0, 1, 2, 3]], 'gris')
    CON = dict(red=(-.150, cy), video=(-.045, cy - .010), datos=(-.100, cy - .030), tecla=(.120, cy - .020), raton=(.165, cy - .020))
    for u, yy in CON.values():
        o.caja((u, yy, CB - .012), (.030, .022, .026), 'negro', bisel=.004)
        o.tubo((u, yy, CB - .024), (u, yy, CB - .040), .0075, 'goma', r1=.0055, n=14)
    # Peana.
    B = CY + .140
    for (r0, y0), (r1, y1) in zip(((.150, B), (.150, B + .010), (.135, B + .016), (.095, B + .020)), ((.150, B + .010), (.135, B + .016), (.095, B + .020), (.110, B + .040))):
        o.tubo((0, y0, .34), (0, y1, .34), r0, 'abs', r1=r1, n=48, tapas=False)
    # Monitor: embudo, cuerpo con su junta, frente redondeado y hueco de la pantalla.
    c1, hh = SY - .012, .196
    an = [anillo(.098, c1 - .01, .118, .100, .030), anillo(.104, c1 - .01, .126, .108, .032), anillo(.215, c1 - .01, .150, .130, .034), anillo(.235, c1 - .008, .158, .138, .034), anillo(.345, c1, .216, .180, .030),
          anillo(.362, c1, .222, .186, .028), anillo(.458, c1, .228, .191, .026), anillo(.460, c1, .2245, .1875, .024), anillo(.4635, c1, .2245, .1875, .024), anillo(.4655, c1, .232, .1955, .027), anillo(.566, c1, .233, hh, .028),
          anillo(.574, c1, .2305, hh - .0025, .026), anillo(.580, c1, .224, hh - .009, .022), anillo(.5815, c1, .218, hh - .015, .018), anillo(.5815, SY, SW / 2 + .024, SH / 2 + .022, .030), anillo(.5795, SY, SW / 2 + .020, SH / 2 + .018, .028),
          anillo(SWZ + .004, SY, SW / 2 + .001, SH / 2 + .001, .020), anillo(SWZ - .003, SY, SW / 2 - .004, SH / 2 - .004, .016)]
    funda(an, 'abs', 'negro')
    for s_ in (-1, 1):                                         # ranuras de ventilación arriba y a los lados
        for i in range(12):
            o.caja((s_ * .014 + s_ * i * .013, c1 + .1880, .425), (.0055, .004, .056), 'negro', bisel=.0015)
        for i in range(9):
            o.caja((s_ * .2252, c1 - .055 + i * .0135, .425), (.004, .0055, .056), 'negro', bisel=.0015)
    yb = c1 - hh + .0215                                       # franja de abajo: placa, mandos y encendido
    o.panel((-.130, yb, .5822), .115, .023, 'placa')
    for u in (.055, .085, .115):
        o.torno(u, yb, .5815, ((.0105, 0), (.0100, .0055), (.0088, .0068), (.0001, .0066)), 'abs2', 24)
        o.caja((u, yb + .005, .5886), (.0014, .0070, .0008), 'negro')
    o.torno(.178, yb, .5815, ((.0150, 0), (.0150, .0018), (.0132, .0024), (.0130, .0002)), 'abs2', 28)
    o.torno(.178, yb, .5815, ((.0120, 0), (.0120, .0055), (.0108, .0068), (.0001, .0062)), 'abs', 28)
    luces_pc.torno(.152, yb, .5815, CUPULA(.0030, .0028), 'piloto', 14)
    pan = Pieza('TermPantalla', a(XD, 0, SY, SWZ), etiqueta='terminal', sombra=False)
    nx, ny = 24, 18                                            # el cristal, algo abombado
    v, uv = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x_, y_ = i / nx * 2 - 1, j / ny * 2 - 1
            v.append(a(XD, x_ * SW / 2, SY + y_ * SH / 2, SWZ + .009 * (1 - x_ * x_) * (1 - y_ * y_) ** 1.0 + .0005))
            uv.append((i / nx, j / ny))
    pan.caras(v, [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(ny) for i in range(nx)], 'term_pantalla', uv=uv, suave=True)

    # ---------------------------------------------------------------- cables, de conector a conector
    k = En(Pieza('TermCables', a(XD, 0, T, .3)), XD)
    E_, S_ = -.62, T + .0052                                    # enchufe y altura de un cable apoyado
    u, yy = CON['red']
    k.tubo((E_ + .040, 1.025, .078), (E_ + .040, 1.025, .118), .0215, 'goma', r1=.017, n=24)
    k.cable([(E_ + .040, 1.025, .118), (E_ + .045, 1.005, .150), (E_ + .065, .90, .150), (E_ + .11, S_ + .012, .125), (-.42, S_, .095), (-.30, S_, .060), (-.19, T + .03, .052), (u - .004, yy - .004, .078), (u, yy, CB - .038)], .0048, 'goma')
    u, yy = CON['datos']
    k.tubo((E_ - .040, .962, .050), (E_ - .040, .945, .050), .012, 'inox', n=8)
    k.cable([(E_ - .040, .95, .050), (E_ - .040, .87, .055), (E_ - .010, S_ + .012, .075), (E_ + .08, S_, .070), (-.36, S_, .045), (-.20, S_ + .002, .038), (u - .02, T + .02, .050), (u, yy, .080), (u, yy, CB - .038)], .0042, 'abs2')
    u, yy = CON['video']
    k.tubo((.03, c1 - .06, .100), (.03, c1 - .06, .080), .011, 'goma', r1=.008, n=16)
    k.cable([(.03, c1 - .06, .082), (.028, c1 - .072, .058), (.01, c1 - .16, .045), (-.025, yy + .05, .050), (u, yy, .075), (u, yy, CB - .038)], .0052, 'abs2')
    # Teclado y ratón rodean la caja por la derecha.
    KC, KW = .735, .405
    u, yy = CON['tecla']
    k.cable([(.10, T + .018, KC - .086), (.10, T + .012, KC - .100), (.13, S_, KC - .118), (.20, S_, KC - .122), (.262, S_, .56), (.268, S_, .40), (.262, S_, .20), (.235, S_ + .006, .100), (.17, T + .035, .062), (u, yy, .080), (u, yy, CB - .038)], .0036, 'abs2')
    u, yy = CON['raton']
    RU, RW = .50, .665
    k.cable([(RU, T + .016, RW - .052), (RU - .004, T + .008, RW - .080), (.475, S_ - .001, .50), (.40, S_ - .001, .36), (.31, S_ - .001, .24), (.272, S_, .13), (.235, T + .03, .070), (u, yy, .075), (u, yy, CB - .038)], .0030, 'abs2')

    # ---------------------------------------------------------------- teclado
    t = En(Pieza('TermTeclado', a(XD, 0, T, KC)), XD)
    alza = lambda w: T + .017 + (KC + .082 - w) * .11
    bajo = [(KC + .086, T + .003), (KC + .086, T + .012), (KC + .082, alza(KC + .082) - .001), (KC + .078, alza(KC + .078)), (KC - .080, alza(KC - .080)), (KC - .085, alza(KC - .085) - .004), (KC - .085, T + .003)]
    t.prisma(bajo, -KW / 2, KW / 2, 'abs')
    for su in (-1, 1):
        t.prisma([(w, y) for w, y in ((KC + .084, T + .004), (KC + .080, alza(KC + .080) + .0045), (KC - .080, alza(KC - .080) + .0045), (KC - .084, T + .004))], su * KW / 2 - .006, su * KW / 2 + .006, 'abs')
    U_ = .0190
    def tecla(u0, w, ancho, texto, gris):
        """Pirámide truncada de cantos suaves, con su letra."""
        an_, fo = ancho * U_ - .0016, .0172
        cu, base, alt = u0 + ancho * U_ / 2, alza(w) + .0008, .0088
        ap = np.clip(an_ - .0050, .004, None)
        n = 5
        def aro_(hw, hf, rr, y, dw):
            return [(cu + sx * (hw - rr) + rr * np.cos(g), y, w + dw + sy * (hf - rr) + rr * np.sin(g)) for sx, sy, g0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for g in np.radians(np.linspace(g0, g0 + 90, n))]
        an = [aro_(an_ / 2, fo / 2, .0014, base, 0), aro_(an_ / 2 - .0004, fo / 2 - .0004, .0016, base + .002, 0), aro_(ap / 2 + .0006, .0066, .0026, base + alt - .0011, -.0008), aro_(ap / 2, .0060, .0024, base + alt, -.0008)]
        q = 4 * n
        v = [a(XD, *p) for x in an for p in x]
        nombre = 'tecla2' if gris else 'tecla'
        t.p.caras(v, [[i * q + j, (i + 1) * q + j, (i + 1) * q + (j + 1) % q, i * q + (j + 1) % q] for i in range(3) for j in range(q)], nombre, suave=True)
        t.p.caras(v[-q:], [list(range(q))[::-1]], nombre)
        if texto and texto != ' ':
            i = letreros.index(texto)
            h_ = .0054
            c = np.array(a(XD, u0 + .0095 if len(texto) == 1 else cu if ancho < 1.4 else u0 + .0125, base + alt + .00015, w - .0008))
            x0, y1 = (i % 16) / 16, 1 - (i // 16) / 8
            t.p.caras([c + (h_, 0, h_), c + (-h_, 0, h_), c + (-h_, 0, -h_), c + (h_, 0, -h_)], [[0, 1, 2, 3]], 'letra2' if gris else 'letra',
                      uv=((x0 + .004, y1 - .121), (x0 + .058, y1 - .121), (x0 + .058, y1 - .004), (x0 + .004, y1 - .004)))
    izq = -KW / 2 + .012
    for j, fila in enumerate(FILAS):
        w = KC - .064 + j * U_ + (.007 if j else 0)
        x_ = izq
        for s_, an_ in fila:
            if s_:
                tecla(x_, w, an_, s_, len(s_) > 1)
            x_ += an_ * U_
        for i, s_ in enumerate(NUM[j]):
            if (j, i) in ((3, 3), (5, 1), (5, 3)):
                continue
            tecla(izq + 15.35 * U_ + i * U_, w, 2 if (j, i) == (5, 0) else 1, s_, i == 3 or j == 1)
    luces_pc.caja((izq + 16.5 * U_, alza(KC - .064) + .0008, KC - .064), (.004, .001, .003), 'piloto')
    # Alfombrilla, ratón y taza.
    t.caja((RU, T + .0022, RW + .01), (.225, .0042, .19), 'goma', bisel=.0015)
    raton = [(.0285, 0, .004), (.0305, .004, .0045), (.0300, .016, .010), (.0265, .0245, .014), (.018, .0285, .012)]
    def huella(hw, y, rr, z):
        hf = z
        return [(RU + sx * (hw - rr) + rr * np.cos(g), T + .0045 + y, RW + sy * (hf - rr) + rr * np.sin(g)) for sx, sy, g0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for g in np.radians(np.linspace(g0, g0 + 90, 8))]
    an = [huella(.0285, 0, .012, .049), huella(.0305, .004, .014, .051), huella(.0300, .016, .014, .0505), huella(.0275, .0235, .014, .046), huella(.020, .0275, .012, .037), huella(.008, .0288, .006, .022)]
    v = [a(XD, *p) for x in an for p in x]
    q_ = 32
    t.p.caras(v, [[i * q_ + j, (i + 1) * q_ + j, (i + 1) * q_ + (j + 1) % q_, i * q_ + (j + 1) % q_] for i in range(len(an) - 1) for j in range(q_)], 'abs', suave=True)
    t.p.caras(v[-q_:], [list(range(q_))[::-1]], 'abs')
    for su in (-1, 1):                                         # sus dos botones
        t.p.caras(*(lambda b_: ([a(XD, RU + su * x_, T + .0045 + y_, RW + w_) for x_, y_, w_ in b_], [[0, 1, 2, 3, 4, 5]] if su < 0 else [[5, 4, 3, 2, 1, 0]]))(((.0014, .0296, -.012), (.0160, .0292, -.012), (.0200, .0282, -.030), (.0150, .0262, -.0425), (.0090, .0262, -.0440), (.0014, .0268, -.0445))), 'abs2')
    MX, MWZ = .735, .60
    for (r0, y0), (r1, y1) in zip(((.034, 0), (.039, .003), (.040, .008), (.040, .088), (.0408, .091), (.0392, .093), (.0372, .090), (.0368, .010), (.034, .006)), ((.039, .003), (.040, .008), (.040, .088), (.0408, .091), (.0392, .093), (.0372, .090), (.0368, .010), (.034, .006), (.001, .0058))):
        t.tubo((MX, T + y0, MWZ), (MX, T + y1, MWZ), r0, 'esmalte', r1=r1, n=36, tapas=False)
    t.tubo((MX, T + .060, MWZ), (MX, T + .0605, MWZ), .0366, 'negro', n=36)
    t.codos([(MX + .038, T + .076, MWZ), (MX + .070, T + .074, MWZ), (MX + .066, T + .026, MWZ), (MX + .038, T + .022, MWZ)], .0052, 'esmalte', .024, 12)

    # ================================================================ la silla, apartada junto a la pared
    pieza = Pieza('TermSilla', a(XD, 1.55, 0, .42), choca=True)
    z = En(pieza, 0)
    for s_ in (-1, 1):
        z.codos([(s_ * .20, 0, .20), (s_ * .20, .43, .17), (s_ * .20, .44, -.18), (s_ * .20, 0, -.21)], .012, 'cromo', .05, 16)
        z.codos([(s_ * .185, .44, .15), (s_ * .185, .62, .20), (s_ * .175, .90, .26)], .012, 'cromo', .05, 16)
        for w in (.20, -.21):
            z.tubo((s_ * .20, 0, w), (s_ * .20, .03, w), .016, 'goma', n=16)
    z.codos([(-.175, .89, .258), (-.165, .925, .268), (.165, .925, .268), (.175, .89, .258)], .012, 'cromo', .03, 16)
    z.tubo((-.20, .20, .19), (.20, .20, .19), .009, 'cromo', n=14)
    z.caja((0, .468, -.01), (.42, .055, .41), 'vinilo', bisel=.022)
    m0 = len(pieza.v)
    z.caja((0, 0, 0), (.36, .24, .035), 'vinilo', bisel=.015)
    g = np.radians(-13)
    v = np.array(pieza.v[m0:]) - a(0, 0, 0, 0)
    v = np.c_[v[:, 0], v[:, 1] * np.cos(g) + v[:, 2] * np.sin(g), v[:, 2] * np.cos(g) - v[:, 1] * np.sin(g)]
    pieza.v[m0:] = [tuple(x) for x in v + a(0, 0, .765, .222)]
    g = np.radians(180 + 9)                                    # el respaldo contra la pared
    v = np.array(pieza.v) - a(0, 0, 0, 0)
    v = np.c_[v[:, 0] * np.cos(g) + v[:, 2] * np.sin(g), v[:, 1], -v[:, 0] * np.sin(g) + v[:, 2] * np.cos(g)]
    pieza.v[:] = [tuple(x) for x in v + a(XD, 1.55, 0, .42)]

    # ================================================================ al horno
    piezas_ = lambda *n: [e.p if isinstance(e, En) else e for e in n]
    for n, ps, res in (('Maquina', piezas_(m), 4096), ('Frente', piezas_(f), 4096), ('Carril', [T_carril], 2048), ('Lamas', lamas, 2048), ('Paquete', [c_paquete], 1024),
                       ('Pared', piezas_(q), 2048), ('Mesa', [T_mesa], 2048), ('Ordenador', piezas_(o, k), 4096), ('Teclado', [t.p], 2048), ('Silla', [pieza], 1024)):
        horno.hornear(n, ps, res, mat, defs)
