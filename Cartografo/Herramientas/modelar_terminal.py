"""El punto de entrega de la Sala 0: la máquina con persiana, la mesa con el ordenador y sus dos lámparas.

Lo llama modelar_arreglos.py. Se modela mirando a la pared de los científicos: `u` va hacia la derecha de quien la
mira, `y` hacia arriba y `w` sale de la pared. `datos()` es lo que lee Tienda.cpp (Content/Datos/juego.json).
"""
import numpy as np

PARED = -39.7                       # z de la pared
XM, XD = 39.9, 37.35                # centro de la máquina y de la mesa
ANCHO, FRENTE = 2.2, .95            # la máquina
U0, U1, Y0, Y1 = -.72, .42, .98, 1.72          # hueco de la persiana
LAMAS, W_LAMA = 11, .895
ALTO_LAMA = (Y1 - Y0) / LAMAS
SW, SH, SY, SWZ = .345, .259, 1.165, .50       # pantalla: ancho, alto, altura del centro y distancia a la pared
UP = (U0 + U1) / 2                  # por donde sale el paquete
PAQUETE = (.40, .24, .30)


def a(c, u, y, w):
    return np.array([c - u, y, PARED + w], float)


def datos():
    p = lambda v: [round(float(x), 5) for x in v]
    return dict(origen=p(a(XD, -SW / 2, SY - SH / 2, SWZ)), ejeU=[-SW, 0, 0], ejeV=[0, SH, 0], normal=[0, 0, 1],
                codo=[Y1 + .03, .06],
                paqueteDentro=p(a(XM, UP, Y0 + .012 + PAQUETE[1] / 2, .42)), paqueteFuera=p(a(XM, UP, Y0 + .012 + PAQUETE[1] / 2, 1.08)),
                maquina=p(a(XM, UP, 1.4, FRENTE)), saldo=500,
                articulos=[dict(clave='linterna', nombre='Linterna', precio=45, texto='Linterna de mano con pilas. Artículo de prueba.')])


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


def terminal(bpy, Pieza, mat, imagen, luz, ruido):
    r = np.random.default_rng(77)
    n = 1024
    def nube(celdas, semilla, oct=6, cae=.55):
        f = sum(ruido(n, celdas * 2 ** i, semilla + i) * cae ** i for i in range(oct))
        return (f - f.min()) / (f.max() - f.min())
    paso = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1)

    # ---------------------------------------------------------------- texturas
    def chapa(base, oxido, semilla, cuanto=.62, rayas=170, claro=1.6):
        t = np.ones((n, n, 3)) * np.array(base) * (.72 + .56 * nube(4, semilla))[..., None]
        t *= (.93 + .14 * r.random((n, n)))[..., None]
        for _ in range(rayas):                                  # arañazos
            x, y, g, l = r.uniform(0, n), r.uniform(0, n), r.normal(0, .5) + (np.pi / 2 if r.random() < .35 else 0), r.uniform(15, 150)
            k = np.arange(int(l))
            t[(y + k * np.sin(g)).astype(int) % n, (x + k * np.cos(g)).astype(int) % n] *= r.uniform(1.1, claro)
        o = paso(nube(5, semilla + 20, 8, .68), cuanto, cuanto + .13)
        chorro = paso(np.repeat(nube(24, semilla + 40)[:1], n, 0) * .55 + nube(3, semilla + 50) * .6, .72, .95) * .55
        o = np.maximum(o, chorro)[..., None]
        return t * (1 - o) + np.array(oxido) * (.55 + .9 * nube(30, semilla + 60, 4))[..., None] * o

    acero = imagen('T_Term_Acero', chapa((.27, .285, .29), (.30, .19, .12), 900))
    lama = imagen('T_Term_Lama', chapa((.46, .47, .47), (.33, .24, .17), 930, .74, 260, 1.3))
    mesa = imagen('T_Term_Mesa', chapa((.47, .48, .43), (.33, .24, .17), 960, .70, 120, 1.35))
    pl = np.ones((n, n, 3)) * (.72, .68, .56) * (.86 + .2 * nube(3, 990))[..., None]
    pl *= (1 - .22 * paso(nube(9, 995, 8, .7), .6, .8))[..., None] * (.97 + .06 * r.random((n, n)))[..., None]
    plastico = imagen('T_Term_Plastico', pl)
    y, x = np.mgrid[0:256, 0:1024]
    f = np.where(((x + y) % 256 < 128)[..., None], (.80, .56, .07), (.045, .045, .045)) * (.8 + .3 * nube(8, 1010)[:256])[..., None]
    gasto = paso(nube(16, 1020, 7, .7)[:256], .60, .70)[..., None]
    franjas = imagen('T_Term_Franjas', f * (1 - gasto) + np.array((.17, .16, .15)) * gasto)

    BLANCO, AMBAR, GRIS = (.80, .80, .76), (1, .62, .16), (.13, .14, .145)
    def placa(w, h, fondo=GRIS, semilla=1):
        return np.ones((h, w, 3)) * np.array(fondo) * (.8 + .4 * nube(5, 1100 + semilla)[:h, :w])[..., None]
    def desgaste(t, semilla, k=.68):
        h, w = t.shape[:2]
        g = paso(nube(12, 1200 + semilla, 8, .72)[:h, :w], k, k + .08)[..., None]
        return t * (1 - g) + np.array((.2, .15, .11)) * g
    t = placa(1024, 640)
    def linea(p, q, ancho, col):
        yy, xx = np.mgrid[0:t.shape[0], 0:t.shape[1]]
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        s = np.clip(((xx - p[0]) * d[0] + (yy - p[1]) * d[1]) / (d @ d), 0, 1)
        k = np.clip(ancho / 2 + .5 - np.hypot(xx - p[0] - s * d[0], yy - p[1] - s * d[1]), 0, 1)[..., None]
        t[:] = t * (1 - k) + np.array(col) * k
    tri = [(205, 95), (85, 330), (325, 330)]
    for i in range(3):
        linea(tri[i], tri[(i + 1) % 3], 16, BLANCO)
    es = [(205 + (46 if i % 2 == 0 else 19) * np.sin(i * np.pi / 5), 258 - (46 if i % 2 == 0 else 19) * np.cos(i * np.pi / 5)) for i in range(10)]
    for i in range(10):
        linea(es[i], es[(i + 1) % 10], 5, BLANCO)
        linea((205, 258), es[i], 20, BLANCO)
    rotular(bpy, t, 'IIEA', 375, 185, 230, BLANCO, 'LEFT')
    rotular(bpy, t, 'SECTOR SUMINISTROS', 380, 318, 50, BLANCO, 'LEFT')
    linea((85, 392), (940, 392), 5, BLANCO)
    rotular(bpy, t, 'PROYECTO UMBRAL', 512, 460, 86, BLANCO)
    rotular(bpy, t, 'PUNTO DE ENTREGA', 512, 556, 86, BLANCO)
    cartel = imagen('T_Term_Cartel', desgaste(t, 1))
    t = placa(1024, 224, (.03, .03, .03), 2)
    for p, q in (((14, 14), (1010, 14)), ((14, 210), (1010, 210)), ((14, 14), (14, 210)), ((1010, 14), (1010, 210))):
        linea(p, q, 6, (.55, .30, .06))
    rotular(bpy, t, 'ENTREGA / DISPENSADOR', 512, 112, 74, AMBAR)
    rotulo = imagen('T_Term_Rotulo', t)
    t = placa(512, 400, (.22, .23, .235), 3)
    for i, s in enumerate(('ZONA DE', 'ENTREGA', 'DE PEDIDOS')):
        rotular(bpy, t, s, 256, 105 + i * 95, 66, BLANCO)
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        c = np.array((256 - sx * 235, 200 - sy * 180))
        linea(c, c + (sx * 60, 0), 8, BLANCO)
        linea(c, c + (0, sy * 60), 8, BLANCO)
    zona = imagen('T_Term_Zona', desgaste(t, 3, .72))
    t = np.ones((256, 384, 3)) * (.02, .012, .004)
    rotular(bpy, t, 'SUMINISTROS', 192, 52, 44, AMBAR, fuente='consolab.ttf')
    linea((24, 86), (360, 86), 3, AMBAR)
    rotular(bpy, t, 'ENTREGAS', 192, 130, 38, AMBAR, fuente='consola.ttf')
    rotular(bpy, t, 'PIDA EN EL PC', 192, 190, 34, AMBAR, fuente='consola.ttf')
    mini = imagen('T_Term_Mini', t)
    t = np.ones((n, n, 3)) * (.60, .44, .29) * (.86 + .22 * nube(6, 1300))[..., None] * (.95 + .1 * r.random((n, n)))[..., None]
    t *= (.97 + .03 * np.sin(np.arange(n) * 2 * np.pi / 16))[:, None, None]
    carton = imagen('T_Term_Carton', t)
    t = np.ones((300, 420, 3)) * (.86, .85, .80)
    rotular(bpy, t, 'IIEA', 24, 50, 72, (.07, .07, .07), 'LEFT')
    rotular(bpy, t, 'SUMINISTROS', 190, 52, 34, (.07, .07, .07), 'LEFT')
    linea((20, 95), (400, 95), 4, (.07, .07, .07))
    rotular(bpy, t, 'SALA 0 / PEDIDO', 24, 128, 36, (.07, .07, .07), 'LEFT', 'consola.ttf')
    xx = 24
    while xx < 390:
        w = int(r.integers(2, 9))
        t[165:275, xx:xx + w] = .07
        xx += w + int(r.integers(3, 9))
    etiqueta = imagen('T_Term_Etiqueta', t)

    # ---------------------------------------------------------------- materiales
    for k, tex, rug, me, uv in (('acero', acero, .48, .45, .55), ('lama', lama, .42, .55, .9), ('mesa', mesa, .5, .15, .6), ('plastico', plastico, .55, 0., 1.6),
                                ('carton', carton, .9, 0., 2.)):
        mat('term_' + k, (1, 1, 1), rug, me, tex=tex, uv=uv)
    mat('term_viejo', (.62, .60, .55), .55, tex=plastico, uv=1.6)
    mat('term_oscuro', (.45, .45, .46), .5, .4, tex=acero, uv=.9)
    mat('term_franjas', (1, 1, 1), .6, tex=franjas)
    for k, tex, luzp in (('cartel', cartel, 0), ('rotulo', rotulo, 1.2), ('zona', zona, 0), ('mini', mini, 2.2), ('etiqueta', etiqueta, 0)):
        mat('term_' + k, (1, 1, 1), .55, tex=tex, brillo_tex=luzp)
    for k, c, rug, me in (('negro', (.012, .012, .013), .6, 0), ('goma', (.02, .02, .021), .8, 0), ('cromo', (.50, .50, .49), .28, 1.), ('tubo', (.13, .10, .085), .5, .6),
                          ('amarillo', (.62, .38, .03), .6, 0), ('pintura', (.50, .33, .05), .8, 0), ('vinilo', (.022, .021, .020), .42, 0), ('cinta', (.33, .22, .10), .3, 0),
                          ('esmalte', (.05, .055, .05), .4, .2), ('dentro', (.62, .60, .54), .5, 0), ('interruptor', (.35, .03, .02), .4, 0), ('pantalla', (.01, .008, .004), .2, 0),
                          ('led0', (.05, .006, .005), .3, 0), ('led1', (.05, .028, .005), .3, 0), ('led2', (.005, .04, .008), .3, 0)):
        mat('term_' + k, c, rug, me)
    mat('term_bombilla', (1, .85, .6), .3, emite=(26, 19, 10))
    for i, e in enumerate(((14, .4, .25), (8, 4, .3), (.4, 8, 1.2))):
        mat('term_luz%d' % i, tuple(np.array(e) / 12), .3, emite=e)
    mat('term_piloto', (.02, .4, .06), .4, emite=(.3, 4, .6))

    # ---------------------------------------------------------------- ayudas en (u, y, w)
    class En:
        def __init__(s, pieza, c):
            s.p, s.c = pieza, c
        def caja(s, c, t, m, bisel=0, giro=0):
            s.p.caja(a(s.c, *c), t, 'term_' + m, giro=giro, bisel=bisel)
        def tubo(s, p, q, r0, m, **k):
            s.p.tubo(a(s.c, *p), a(s.c, *q), r0, 'term_' + m, **k)
        def panel(s, c, w, h, m, u=1.):
            s.p.panel(a(s.c, *c), (0, 0, 1), w, h, 'term_' + m, u)
        def cara(s, ps, m):                                      # en contra del reloj, vista desde fuera
            s.p.caras([a(s.c, *q) for q in ps], [list(range(len(ps)))], 'term_' + m)
        def prisma(s, perfil, u0, u1, m):
            """Perfil (w, y) en contra del reloj visto desde la derecha, con la pared a la izquierda... y dos tapas."""
            k = len(perfil)
            v = [a(s.c, u, y, w) for u in (u0, u1) for w, y in perfil]
            c = np.mean(v, 0)
            for f in [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)] + [list(range(k)), list(range(k, 2 * k))]:
                q = np.array([v[i] for i in f])
                nn = np.cross(q[1] - q[0], q[2] - q[0])
                # En los ejes del juego (mano izquierda) la cara que mira fuera gira al revés.
                s.p.caras(v, [f if nn @ (q.mean(0) - c) < 0 else f[::-1]], 'term_' + m)
        def codos(s, ps, r0, m, radio=.07, n=12):
            """Tubería por los puntos `ps`, con las esquinas redondeadas."""
            ps = [np.array(q, float) for q in ps]
            fin = [ps[0]]
            for p, q, z in zip(ps, ps[1:], ps[2:]):
                d1, d2 = (p - q) / np.linalg.norm(p - q), (z - q) / np.linalg.norm(z - q)
                k = min(radio, np.linalg.norm(p - q) * .49, np.linalg.norm(z - q) * .49)
                A, B = q + d1 * k, q + d2 * k
                fin += [(1 - t) ** 2 * A + 2 * t * (1 - t) * q + t * t * B for t in np.linspace(0, 1, 7)]
            fin.append(ps[-1])
            for p, q in zip(fin, fin[1:]):
                s.tubo(p, q, r0, m, n=n, tapas=False)
        def tornillos(s, ps, r0=.011):
            for u, y, w in ps:
                s.tubo((u, y, w - .002), (u, y, w + .007), r0, 'oscuro', r1=r0 * .7, n=8)
        def aviso(s, u, y, w, t, rayo=True):
            """Triángulo amarillo de peligro."""
            for k, m, d in ((1, 'negro', 0), (.9, 'amarillo', .001), (.68, 'negro', .002), (.60, 'amarillo', .003)):
                s.cara([(u - t * .5 * k, y - t * .29 * k, w + d), (u + t * .5 * k, y - t * .29 * k, w + d), (u, y + t * .577 * k, w + d)], m)
            z = w + .004
            if rayo:
                s.cara([(u + t * .03, y + t * .20, z), (u - t * .09, y, z), (u + t * .00, y + t * .02, z)], 'negro')
                s.cara([(u + t * .09, y + t * .04, z), (u - t * .00, y + t * .02, z), (u - t * .03, y - t * .17, z)], 'negro')
                s.cara([(u - t * .05, y + t * .01, z), (u + t * .05, y + t * .035, z), (u + t * .02, y + t * .06, z)], 'negro')
            else:
                s.caja((u, y + t * .06, z), (t * .06, t * .2, .001), 'negro')
                s.caja((u, y - t * .11, z), (t * .06, t * .05, .001), 'negro')

    # ================================================================ la máquina
    m = En(Pieza('TermMaquina', a(XM, 0, 0, .5), choca=True), XM)
    H, F = ANCHO / 2, FRENTE
    TOPE, ALTA = 1.98, 2.34                                     # donde empieza la visera y lo más alto
    # Costados: chapa con el corte inclinado de arriba. El hueco del paquete queda hueco de verdad.
    perfil = [(.02, 0), (F, 0), (F, TOPE), (.62, ALTA), (.02, ALTA)]
    m.prisma(perfil, -H, U0, 'acero')
    m.prisma(perfil, U1, H, 'acero')
    m.prisma([(.02, 0), (F - .05, 0), (F - .05, Y0 - .02), (.02, Y0 - .02)], U0, U1, 'acero')
    m.prisma([(.02, 1.90), (F, 1.90), (F, TOPE), (.62, ALTA), (.02, ALTA)], U0, U1, 'acero')
    m.caja((UP, 1.4, .06), (U1 - U0, 1.0, .05), 'oscuro')
    # Chapas del frente, con la junta entre ellas a la vista.
    for u0, u1, y0, y1 in ((-H, U0 - .03, .10, .93), (-H, U0 - .03, .95, TOPE), (U1 + .03, H, .10, .93), (U1 + .03, H, .95, TOPE), (U0 - .01, U1 + .01, 1.905, TOPE)):
        m.caja(((u0 + u1) / 2, (y0 + y1) / 2, F + .006), (u1 - u0 - .012, y1 - y0 - .012, .014), 'acero', bisel=.004)
        for u in np.linspace(u0 + .035, u1 - .035, max(2, round((u1 - u0) / .3) + 1)):
            m.tornillos([(u, y0 + .035, F + .013), (u, y1 - .035, F + .013)])
        for yy in np.linspace(y0 + .035, y1 - .035, max(2, round((y1 - y0) / .28) + 1))[1:-1]:
            m.tornillos([(u0 + .035, yy, F + .013), (u1 - .035, yy, F + .013)])
    m.caja((0, .05, F / 2 + .02), (ANCHO + .05, .10, F + .03), 'oscuro', bisel=.012)           # zócalo
    for s in (-1, 1):                                                                         # cantos
        m.caja((s * (H - .005), .98, F + .012), (.045, 1.96, .03), 'oscuro', bisel=.006)
    # La visera: tres chapas inclinadas y su nervio.
    d = np.array([.62 - F, ALTA - TOPE])                       # (w, y) de la pendiente
    nv = np.array([ALTA - TOPE, F - .62]) / np.linalg.norm(d)
    for u0, u1 in ((-H, U0), (U0, U1), (U1, H)):
        q = [np.array([F, TOPE]) + d * k + nv * .006 for k in (.03, .97)]
        m.cara([(u0 + .008, q[0][1], q[0][0]), (u1 - .008, q[0][1], q[0][0]), (u1 - .008, q[1][1], q[1][0]), (u0 + .008, q[1][1], q[1][0])], 'acero')
        for u in np.linspace(u0 + .05, u1 - .05, 3):
            for k in (.12, .88):
                b = np.array([F, TOPE]) + d * k
                m.tubo((u, b[1], b[0]), (u, *(b + nv * .014)[::-1]), .011, 'oscuro', r1=.008, n=8)
    # Marco del hueco, guías y cajón de la persiana.
    for u in (U0 - .015, U1 + .015):
        m.caja((u, (Y0 + 1.76) / 2, F - .01), (.05, 1.76 - Y0, .09), 'oscuro', bisel=.006)
    m.caja((UP, 1.812, F + .045), (U1 - U0 + .14, .17, .13), 'lama', bisel=.022)
    m.tornillos([(U0, 1.812, F + .112), (U1, 1.812, F + .112)], .009)
    # Dentro: paredes claras y rodillos.
    for u in (U0 + .012, U1 - .012):
        m.caja((u, 1.42, .45), (.02, .92, .78), 'mesa')
    for w in np.arange(.14, .92, .075):
        m.tubo((U0 + .03, Y0 - .016, w), (U1 - .03, Y0 - .016, w), .024, 'cromo', n=14)
    # Bandeja con sus dos escuadras.
    m.caja((UP, Y0 - .012, F + .17), (U1 - U0 + .10, .022, .40), 'lama', bisel=.004)
    m.caja((UP, Y0 - .005, F + .365), (U1 - U0 + .10, .034, .018), 'oscuro', bisel=.004)
    for u in (U0 - .055, U1 + .055):
        m.prisma([(F, .66), (F + .03, .66), (F + .375, .90), (F + .375, Y0 + .05), (F, Y0 + .09)], u - .009, u + .009, 'acero')
        m.tornillos([(u, .72, F + .02)])
    m.panel((UP, .30, F - .046), U1 - U0 - .02, .15, 'franjas', .9)
    m.panel((UP, .56, F - .047), U1 - U0 - .02, .30, 'oscuro')
    m.aviso(-.92, .47, F + .0145, .16)
    m.aviso(.77, .42, F + .0145, .19)
    m.aviso(-.92, 1.86, F + .0145, .07, False)
    m.caja((UP, 1.945, F + .02), (.56, .115, .022), 'oscuro', bisel=.004)
    m.panel((UP, 1.945, F + .0325), .53, .098, 'rotulo')
    m.panel((.77, .74, F + .015), .30, .235, 'zona')
    # Bisagras y rejillas.
    for u, ys in ((-H + .01, (.22, 1.10, 1.52, 1.80)), (H - .01, (.22, 1.62, 1.86))):
        for yy in ys:
            m.caja((u, yy, F + .026), (.11, .075, .018), 'oscuro', bisel=.004)
            m.tubo((u, yy - .05, F + .04), (u, yy + .05, F + .04), .013, 'cromo', n=10)
    for i in range(7):
        m.caja((.77, .15 + i * .022, F + .018), (.20, .010, .012), 'negro')
    # Mando: teclado numérico, pantallita, ranura y los tres pilotos.
    m.caja((.77, 1.36, F + .035), (.27, .42, .06), 'oscuro', bisel=.014)
    m.caja((.77, 1.475, F + .066), (.215, .15, .012), 'negro', bisel=.004)
    m.panel((.77, 1.475, F + .0735), .19, .125, 'mini')
    for i in range(3):
        for j in range(4):
            m.caja((.685 + i * .034, 1.355 - j * .032, F + .070), (.026, .024, .014), 'viejo', bisel=.003)
    m.caja((.845, 1.31, F + .070), (.075, .13, .016), 'negro', bisel=.004)
    m.caja((.845, 1.325, F + .082), (.045, .008, .012), 'cromo')
    m.caja((.77, 1.66, F + .030), (.24, .10, .035), 'oscuro', bisel=.006)
    for i in range(3):
        u = .77 + (i - 1) * .068
        m.tubo((u, 1.66, F + .046), (u, 1.66, F + .054), .026, 'cromo', n=20)
        m.tubo((u, 1.66, F + .05), (u, 1.66, F + .066), .019, 'led%d' % i, r1=.014, n=18)
        e = En(Pieza('TermPiloto%d' % i, a(XM, u, 1.66, F + .06), etiqueta='piloto%d' % i, sombra=False), XM)
        e.tubo((u, 1.66, F + .05), (u, 1.66, F + .068), .0205, 'luz%d' % i, r1=.0155, n=18)
    # Palanca del costado izquierdo y pistón del derecho.
    m.caja((-.885, 1.33, F + .045), (.13, .50, .07), 'oscuro', bisel=.012)
    m.tubo((-.95, 1.50, F + .10), (-.82, 1.50, F + .10), .042, 'cromo', n=20)
    m.tubo((-.95, 1.20, F + .10), (-.82, 1.20, F + .10), .036, 'oscuro', n=20)
    for u in (-.93, -.84):
        m.tubo((u, 1.50, F + .10), (u, 1.20, F + .11), .013, 'cromo', n=10)
    m.caja((-.885, 1.12, F + .10), (.08, .10, .06), 'oscuro', bisel=.012)
    for yy in (1.88, 1.22):
        m.caja((H + .03, yy, .52 if yy > 1.5 else .66), (.06, .17, .17), 'oscuro', bisel=.012)
        m.tubo((H + .05, yy, .52 if yy > 1.5 else .66), (H + .15, yy, .52 if yy > 1.5 else .66), .038, 'cromo', n=20)
    m.tubo((H + .11, 1.88, .52), (H + .11, 1.55, .59), .024, 'cromo', n=16)
    m.tubo((H + .11, 1.60, .58), (H + .11, 1.22, .66), .040, 'oscuro', n=20)
    m.caja((H + .06, .98, .62), (.12, .07, .46), 'oscuro', bisel=.01)
    for i in range(8):
        m.caja((H + .004, .22 + i * .025, .55), (.012, .011, .30), 'negro')
    for yy in (.12, .9, 1.7):
        m.tornillos([])
    # Las lamas, cada una por su cuenta: Tienda.cpp las sube y las dobla hacia dentro por la guía.
    for i in range(LAMAS):
        yy = Y0 + (i + .5) * ALTO_LAMA
        l = En(Pieza('TermLama%02d' % i, a(XM, UP, yy, W_LAMA), etiqueta='lama'), XM)
        h = ALTO_LAMA
        l.prisma([(W_LAMA - .008, yy - h * .5), (W_LAMA + .004, yy - h * .5), (W_LAMA + .013, yy - h * .30), (W_LAMA + .013, yy + h * .28), (W_LAMA + .004, yy + h * .47), (W_LAMA - .008, yy + h * .47)],
                 U0 + .012, U1 - .012, 'lama')
        if i == 0:
            l.panel((UP, yy, W_LAMA + .0142), U1 - U0 - .03, h * .56, 'franjas', 1.3)
            l.caja((UP, yy + .006, W_LAMA + .022), (.13, .014, .018), 'cromo', bisel=.003)
    # El paquete.
    P = datos()['paqueteDentro']
    c = En(Pieza('TermPaquete', P, etiqueta='paquete'), XM)
    pw, ph, pd = PAQUETE
    yc, wc = P[1], P[2] - PARED
    c.caja((UP, yc, wc), (pw, ph, pd), 'carton', bisel=.004)
    c.caja((UP, yc, wc), (.052, ph + .0016, pd + .0016), 'cinta')
    c.panel((UP - .105, yc + .02, wc + pd / 2 + .001), .14, .10, 'etiqueta')
    c.p.caras([a(XM, UP + du, yc + ph / 2 + .001, wc + dw) for du, dw in ((.04, .10), (.18, .10), (.18, 0), (.04, 0))], [[0, 1, 2, 3]], 'term_etiqueta', uv=((0, 0), (1, 0), (1, 1), (0, 1)))

    # ================================================================ pared: cartel, tuberías, cajas y lámparas
    q = En(Pieza('TermPared', a(XM, 0, 1.5, .1)), XM)
    q.caja((0, 2.86, .025), (1.08, .69, .03), 'oscuro', bisel=.008)
    q.panel((0, 2.86, .0415), 1.05, .656, 'cartel')
    q.tornillos([(s * .505, 2.86 + t * .31, .04) for s in (-1, 1) for t in (-1, 1)], .012)
    for i, dy in enumerate((0, .075)):                         # del cartel a la caja de mando y a la mesa
        q.codos([(.54, 2.70 + dy, .05), (1.32 + dy, 2.70 + dy, .05), (1.32 + dy, 1.62, .05)], .014, 'tubo')
        q.codos([(1.32 + dy, 1.44, .05), (1.32 + dy, .90, .05), (1.52 + dy, .72, .06), (1.86, .72, .06)], .012, 'goma')
        for yy in (2.35, 1.85):
            q.caja((1.32 + dy, yy, .045), (.055, .022, .05), 'oscuro', bisel=.004)
        q.caja((.95, 2.70 + dy, .045), (.022, .055, .05), 'oscuro', bisel=.004)
    q.caja((1.355, 1.53, .06), (.17, .22, .09), 'mesa', bisel=.010)
    q.tubo((1.355, 1.55, .10), (1.355, 1.55, .125), .038, 'oscuro', n=20)
    q.caja((1.355, 1.55, .135), (.018, .066, .02), 'negro', bisel=.004)
    for i, uu in enumerate((-1.24, -1.36)):                    # bajantes a la izquierda
        q.tubo((uu, .50 + i * .1, .09), (uu, 4.6, .09), .042, 'tubo', n=16)
        q.codos([(uu, .55 + i * .1, .09), (uu, .32 + i * .12, .09), (uu + .3, .32 + i * .12, .09)], .042, 'tubo', .10, 16)
        for yy in (.75, 1.9, 3.2):
            q.tubo((uu, yy, .09), (uu, yy + .05, .09), .053, 'oscuro', n=16)
            q.caja((uu, yy + .025, .035), (.05, .04, .07), 'oscuro')
    k = En(q.p, XD)
    k.tubo((1.12, 1.60, .04), (1.12, 2.30, .04), .012, 'tubo', n=10)      # interruptor junto a la mesa
    k.caja((1.12, 1.50, .05), (.13, .20, .07), 'mesa', bisel=.008)
    k.caja((1.12, 1.51, .09), (.045, .07, .02), 'interruptor', bisel=.005)
    LW = 1.45
    for uu in (-1.62, 1.42):                                   # lámparas de brazo
        q.tubo((uu, 3.18, 0), (uu, 3.18, .03), .07, 'esmalte', n=20)
        q.codos([(uu, 3.18, .02), (uu, 3.36, .30), (uu, 3.36, 1.40), (uu, 3.02, LW)], .016, 'esmalte', .16)
        q.tubo((uu, 3.60, .02), (uu, 3.36, .95), .007, 'esmalte', n=8)
        q.tubo((uu, 3.06, LW), (uu, 2.97, LW), .045, 'esmalte', n=20)
        q.tubo((uu, 2.98, LW), (uu, 2.86, LW), .05, 'esmalte', r1=.215, n=36, tapas=False)
        q.tubo((uu, 2.862, LW), (uu, 2.976, LW), .210, 'dentro', r1=.046, n=36, tapas=False)
        q.tubo((uu, 2.95, LW), (uu, 2.87, LW), .026, 'bombilla', r1=.038, n=20)
        q.tubo((uu, 2.87, LW), (uu, 2.835, LW), .038, 'bombilla', r1=.012, n=20)
        for g in range(6):                                     # jaula
            cs = np.array((np.cos(g * np.pi / 3), np.sin(g * np.pi / 3)))
            q.codos([(uu + cs[0] * .06, 2.93, LW + cs[1] * .06), (uu + cs[0] * .068, 2.84, LW + cs[1] * .068), (uu, 2.795, LW)], .0035, 'cromo', .04, 6)
        luz('Terminal', a(XM, uu, 2.80, LW), 3000 if uu > 0 else 2300, (1, .80, .54), 8, foco=142)
    luz('TerminalRelleno', a(XM, 1.0, 3.3, 2.7), 420, (1, .82, .60), 6, tam=(2.4, .5), sombra=False, mira=(-30, 180))
    luz('TerminalDentro', a(XM, UP, 1.66, .40), 55, (1, .78, .45), 1.6)
    luz('TerminalPantalla', a(XD, 0, SY, SWZ + .10), 26, (1, .62, .2), 1.8, tam=(.3, .22), sombra=False, mira=(-20, 0))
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
    t.caja((0, .742, .42), (1.70, .036, .80), 'mesa', bisel=.012)
    t.caja((0, .69, .42), (1.62, .07, .72), 'mesa')
    t.caja((.53, .37, .42), (.52, .58, .70), 'mesa', bisel=.006)                              # cajonera
    for i, (yy, h) in enumerate(((.595, .10), (.44, .19), (.215, .235))):
        t.caja((.53, yy, .775), (.48, h, .02), 'mesa', bisel=.005)
        t.caja((.53, yy + .01, .805), (.15, .014, .012), 'cromo', bisel=.003)
        for uu in (.465, .595):
            t.caja((uu, yy + .01, .793), (.012, .012, .03), 'cromo')
    t.caja((-.20, .655, .775), (.90, .055, .02), 'mesa', bisel=.004)
    for uu in (-.79, .30, .76):
        for w in (.10, .74):
            t.caja((uu, .34, w), (.045, .68, .045), 'mesa', bisel=.004)
    t.caja((-.79, .38, .42), (.02, .56, .62), 'mesa')
    t.caja((-.25, .42, .09), (1.05, .50, .015), 'mesa')
    # Ordenador: caja, monitor, teclado, ratón y taza.
    T = .760
    t.caja((0, T + .070, .30), (.48, .125, .42), 'viejo', bisel=.007)
    t.caja((0, T + .070, .512), (.468, .110, .012), 'viejo', bisel=.004)
    for i in range(11):
        t.caja((-.215 + i * .017, T + .072, .519), (.007, .075, .004), 'negro')
    for yy in (.098, .055):
        t.caja((.125, T + yy, .519), (.155, .034, .006), 'viejo', bisel=.002)
        t.caja((.125, T + yy + .003, .5235), (.125, .005, .004), 'negro')
        t.caja((.175, T + yy - .010, .5245), (.018, .009, .006), 'viejo')
    t.caja((.222, T + .10, .519), (.012, .012, .006), 'piloto')
    t.tubo((0, T + .132, .30), (0, T + .150, .30), .155, 'viejo', r1=.13, n=36)
    t.tubo((0, T + .150, .30), (0, T + .182, .30), .10, 'viejo', r1=.12, n=36)
    # Monitor de tubo: anillos redondeados desde la espalda hasta el hueco de la pantalla.
    def anillo(w, cy, hw, hh, rr, k=7):
        o = []
        for sx, sy, g0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for g in np.radians(np.linspace(g0, g0 + 90, k)):
                o.append((sx * (hw - rr) + rr * np.cos(g), cy + sy * (hh - rr) + rr * np.sin(g), w))
        return o
    an = [anillo(.055, SY - .005, .125, .110, .03), anillo(.065, SY - .005, .135, .120, .03), anillo(.20, SY - .005, .165, .150, .03), anillo(.33, SY - .010, .222, .190, .02), anillo(.345, SY - .010, .232, .200, .02),
          anillo(.505, SY - .010, .236, .204, .018), anillo(.522, SY - .010, .228, .196, .014), anillo(.522, SY, SW / 2 + .017, SH / 2 + .017, .024), anillo(SWZ + .002, SY, SW / 2 + .001, SH / 2 + .001, .016), anillo(SWZ - .004, SY, SW / 2 - .004, SH / 2 - .004, .012)]
    k = len(an[0])
    v = [a(XD, *p) for x in an for p in x]
    t.p.caras(v, [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(len(an) - 1) for j in range(k)], 'term_plastico')
    t.p.caras(v, [list(range(k))[::-1]], 'term_plastico')
    t.p.caras(v[-k:], [list(range(k))], 'term_negro')
    t.caja((.19, SY - .182, .523), (.012, .006, .006), 'piloto')
    t.caja((.15, SY - .182, .523), (.030, .010, .006), 'viejo', bisel=.002)
    for i in range(9):
        for s_ in (-1, 1):
            t.caja((s_ * .176, SY - .06 + i * .016, .235), (.014, .006, .10), 'negro')
    pan = En(Pieza('TermPantalla', a(XD, 0, SY, SWZ), etiqueta='terminal', sombra=False), XD)
    pan.panel((0, SY, SWZ), SW, SH, 'pantalla')
    # Teclado, algo levantado por detrás.
    kw, kc = .47, .665
    alza = lambda w: T + .020 + (kc + .085 - w) * .10
    t.p.caras([a(XD, *p) for p in ((-kw / 2, T, kc + .09), (kw / 2, T, kc + .09), (kw / 2, T, kc - .09), (-kw / 2, T, kc - .09),
                                   (-kw / 2, alza(kc + .09), kc + .09), (kw / 2, alza(kc + .09), kc + .09), (kw / 2, alza(kc - .09), kc - .09), (-kw / 2, alza(kc - .09), kc - .09))],
              [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]], 'term_viejo')
    for j in range(6):
        w = kc - .070 + j * .0265 + (0 if j == 0 else .008)
        i, uu = 0, -.222
        while uu < .222:
            an_ = .0178
            if j == 5 and abs(uu + .10) < .010:
                an_ = .125                                                # barra espaciadora
            elif uu > .075 and uu < .092:
                uu += .012
                continue
            t.caja((uu + an_ / 2, alza(w) + .005, w), (an_ - .0022, .011, .0165), 'viejo' if (i + j) % 7 in (0, 5) else 'plastico', bisel=.0018)
            uu += an_ + .0008
            i += 1
    t.caja((.48, T + .002, .62), (.23, .004, .19), 'goma', bisel=.0015)
    t.caja((.48, T + .018, .62), (.060, .030, .10), 'plastico', bisel=.012)
    t.codos([(.48, T + .016, .575), (.47, T + .006, .45), (.36, T + .006, .30), (.25, T + .03, .16)], .0028, 'goma', .06, 8)
    t.codos([(.05, T + .03, kc - .09), (.10, T + .008, kc - .115), (.27, T + .006, .50), (.29, T + .02, .14)], .003, 'goma', .06, 8)
    t.tubo((.70, T, .55), (.70, T + .095, .55), .040, 'lama', n=28, tapas=False)
    t.tubo((.70, T + .095, .55), (.70, T + .004, .55), .037, 'lama', n=28, tapas=False)
    t.tubo((.70, T + .001, .55), (.70, T + .070, .55), .037, 'negro', n=28)
    t.codos([(.738, T + .078, .55), (.772, T + .078, .55), (.772, T + .022, .55), (.738, T + .022, .55)], .005, 'lama', .02, 8)

    # ================================================================ la silla, apartada de la mesa
    pieza = Pieza('TermSilla', a(XD, -.42, 0, 1.22), choca=True)
    z = En(pieza, 0)
    base = len(pieza.v)
    for s_ in (-1, 1):
        z.codos([(s_ * .20, 0, .20), (s_ * .20, .43, .17), (s_ * .20, .44, -.18), (s_ * .20, 0, -.21)], .012, 'cromo', .05)
        z.codos([(s_ * .185, .44, .15), (s_ * .185, .62, .20), (s_ * .175, .90, .26)], .012, 'cromo', .05)
    z.codos([(-.175, .89, .258), (-.165, .925, .268), (.165, .925, .268), (.175, .89, .258)], .012, 'cromo', .03)
    z.tubo((-.20, .20, .19), (.20, .20, .19), .009, 'cromo', n=10)
    z.caja((0, .468, -.01), (.42, .055, .41), 'vinilo', bisel=.022)
    # En su sitio el respaldo queda hacia el jugador; aquí `w` crece hacia el respaldo.
    m0 = len(pieza.v)
    z.caja((0, 0, 0), (.36, .24, .035), 'vinilo', bisel=.015)
    g = np.radians(-13)
    v = np.array(pieza.v[m0:]) - a(0, 0, 0, 0)
    v = np.c_[v[:, 0], v[:, 1] * np.cos(g) - v[:, 2] * np.sin(g) * -1, v[:, 2] * np.cos(g) - v[:, 1] * np.sin(g)]
    pieza.v[m0:] = [tuple(x) for x in v + a(0, 0, .765, .222)]
    g = np.radians(-24)
    v = np.array(pieza.v[base:]) - a(0, 0, 0, 0)
    v = np.c_[v[:, 0] * np.cos(g) + v[:, 2] * np.sin(g), v[:, 1], -v[:, 0] * np.sin(g) + v[:, 2] * np.cos(g)]
    pieza.v[base:] = [tuple(x) for x in v + a(XD, -.42, 0, 1.22)]
