"""Texturas 4K de las puertas ultrarrealistas. Las dos a la vez:
  blender -b --factory-startup -P texturas.py -- nogal
  blender -b --factory-startup -P texturas.py -- moho
"""
import bpy as b, math, sys, random, numpy as np
from pathlib import Path

D = Path(__file__).parent
TEX = D / 'Texturas'; TEX.mkdir(exist_ok=True)
FUENTES = D.parents[1] / 'Recursos/PolyHaven/Texturas'

# ====================================================================== texturas
# Mismas rejillas de ruido (semilla 411) que puertas.py: las manchas caen en el mismo sitio.
N0, W0 = 1536, 928                       # resolución original
N, W = 4096, 2464                        # resolución nueva (~1,9 px/mm)
rng = np.random.default_rng(411)


def rejilla(k, stretch=1, gen=None):
    return (gen or rng).standard_normal((k + 2, int(k * .61 * stretch) + 3)).astype(np.float32), k, stretch


def evalua(r, x, y):
    a, k, stretch = r
    u = x * k * .61 * stretch; v = y * k
    i = u.astype(np.int32); j = v.astype(np.int32); u = u - i; v = v - j
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    i = np.clip(i, 0, a.shape[1] - 2); j = np.clip(j, 0, a.shape[0] - 2)
    return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v


def sat(v): return np.clip(v, 0, 1)
def suave(a_, b_, v):
    t = sat((v - a_) / (b_ - a_)); return t * t * (3 - 2 * t)
def mezcla(c, color, m): return c + (np.asarray(color, np.float32) - c) * m[:, :, None]


y = (np.arange(N, dtype=np.float32)[:, None] / N) * np.ones((1, W), np.float32)      # 0 abajo
x = (np.arange(W, dtype=np.float32)[None, :] / W) * np.ones((N, 1), np.float32)      # 0 lado de la manilla
XM, ZM = x * 1.28, y * 2.112                                                          # metros

ra, rq, rf, rg = rejilla(6), rejilla(21), rejilla(77), rejilla(320)
h0 = rng.standard_normal((N0, W0)).astype(np.float32)                                 # el grano fino original
rm = rejilla(9, 14)


def ampliar(a):
    fy = np.linspace(0, a.shape[0] - 1.001, N, dtype=np.float32); fx = np.linspace(0, a.shape[1] - 1.001, W, dtype=np.float32)
    j = fy.astype(np.int32); i = fx.astype(np.int32); v = (fy - j)[:, None]; u = (fx - i)[None, :]
    return (a[j][:, i] * (1 - u) + a[j][:, i + 1] * u) * (1 - v) + (a[j + 1][:, i] * (1 - u) + a[j + 1][:, i + 1] * u) * v


h = ampliar(h0)
A, Q, F, G = (evalua(r, x, y) for r in (ra, rq, rf, rg))
stain = .16 * A + .17 * Q + .12 * F + .13 * G + .09 * h

fino = np.random.default_rng(92)


def ruido(k, estira=1.0): return evalua(rejilla(k, estira, fino), x, y)


n40, n160, n600, n1400 = ruido(40), ruido(160), ruido(600), ruido(1400)


def carga(nombre, gris=False):
    im = b.data.images.load(str(FUENTES / nombre))
    w, hh = im.size
    px = np.empty(w * hh * 4, np.float32); im.pixels.foreach_get(px)
    px = px.reshape(hh, w, 4)[:, :, :3]
    b.data.images.remove(im)
    if gris: px = px.mean(2)
    fy = np.linspace(0, px.shape[0] - 1.001, N, dtype=np.float32); fx = np.linspace(0, px.shape[1] - 1.001, W, dtype=np.float32)
    j = fy.astype(np.int32); i = fx.astype(np.int32)
    v = (fy - j)[:, None]; u = (fx - i)[None, :]
    if px.ndim == 3: v = v[:, :, None]; u = u[:, :, None]
    return (px[j][:, i] * (1 - u) + px[j][:, i + 1] * u) * (1 - v) + (px[j + 1][:, i] * (1 - u) + px[j + 1][:, i + 1] * u) * v


veta = carga('oak_veneer_01_diff.jpg', True); veta /= veta.mean()
veta_r = carga('oak_veneer_01_rough.jpg', True); veta_r -= veta_r.mean()
veta_fina = carga('fine_grained_wood_diff.jpg', True); veta_fina /= veta_fina.mean()

# Poros de la chapa: trazos verticales cortos, lo que de cerca delata que es madera.
poros = sat((ruido(900, 3.4) * .8 + ruido(2000, 2.0) * .35 - 1.05) * 1.6) * sat(.75 + .5 * ruido(30, 3))

# Distancia al canto en metros.
canto = np.minimum(np.minimum(XM, 1.28 - XM), np.minimum(ZM, 2.112 - ZM))


def lineas(n, zona, largo, grosor, gen):
    """Arañazos: segmentos finos dibujados en una máscara. zona devuelve (x_m, z_m)."""
    m = np.zeros((N, W), np.float32)
    for _ in range(n):
        cx, cz = zona(gen); ang = gen.uniform(0, math.pi); L = gen.uniform(*largo); fuerza = gen.uniform(.25, 1)
        pasos = int(L * 2600) + 2
        t = np.linspace(-.5, .5, pasos)
        curva = gen.uniform(-.25, .25)
        px = (cx + L * (t * math.cos(ang) - curva * t * t * math.sin(ang))) / 1.28 * W
        pz = (cz + L * (t * math.sin(ang) + curva * t * t * math.cos(ang))) / 2.112 * N
        val = (fuerza * (1 - (2 * t) ** 4)).astype(np.float32)
        for dx in range(grosor):
            i = np.clip(px.astype(int) + dx, 0, W - 1); j = np.clip(pz.astype(int), 0, N - 1)
            np.maximum.at(m, (j, i), val)
    return m


gen = random.Random(31)
ar_llave = lineas(150, lambda g: (g.gauss(.12, .06), g.gauss(.99, .11)), (.004, .035), 1, gen)
ar_bajo = lineas(230, lambda g: (g.uniform(.02, 1.26), abs(g.gauss(0, .13)) + .015), (.008, .09), 2, gen)
ar_todo = lineas(160, lambda g: (g.uniform(0, 1.28), g.uniform(0, 2.11)), (.01, .11), 1, gen)


def mancha(cx, cz, rx, rz):
    return np.exp(-(((XM - cx) / rx) ** 2 + ((ZM - cz) / rz) ** 2))


def huellas(gen):
    """Dedos en el barniz alrededor de la manilla y donde se empuja."""
    m = np.zeros((N, W), np.float32)
    for cx, cz, n_, disp in [(.17, 1.13, 26, .07), (.11, 1.22, 14, .06), (.24, 1.38, 18, .09)]:
        for _ in range(n_):
            px, pz = gen.gauss(cx, disp), gen.gauss(cz, disp)
            r = int(.02 * W / 1.28)
            i, j = int(px / 1.28 * W), int(pz / 2.112 * N)
            if not (r * 2 < i < W - r * 2 and r * 2 < j < N - r * 2): continue
            yy, xx = np.mgrid[-r * 2:r * 2, -r:r].astype(np.float32)
            d = np.sqrt((xx / (r * .62)) ** 2 + (yy / (r * 1.0)) ** 2)
            rota = n600[j - r * 2:j + r * 2, i - r:i + r]
            crestas = .82 + .18 * np.sin((xx * .8 + yy * .55) * .75 + d * 5 + rota * 2.5)
            w_ = m[j - r * 2:j + r * 2, i - r:i + r]
            np.maximum(w_, (sat((1.05 - d + .25 * rota) * 1.3) * crestas * sat(.6 + .6 * rota) * gen.uniform(.25, .8)).astype(np.float32), out=w_)
    return m


dedos = huellas(gen)


def guarda(nombre, px, datos=False):
    if px.ndim == 2: px = np.repeat(px[:, :, None], 3, 2)
    img = b.data.images.new(nombre, W, N, alpha=True, is_data=datos)
    img.pixels.foreach_set(np.dstack((sat(px), np.ones((N, W), np.float32))).astype(np.float32).ravel())
    img.filepath_raw = str(TEX / (nombre + '.png')); img.file_format = 'PNG'; img.save()
    return img


def normales(alto):
    """Mapa normal (OpenGL) a partir de una altura en metros."""
    dz, dx = np.gradient(alto)
    nx = -dx / (1.28 / W); nz = -dz / (2.112 / N)
    l = np.sqrt(nx * nx + nz * nz + 1)
    return np.dstack((nx / l * .5 + .5, nz / l * .5 + .5, 1 / l * .5 + .5))


def piel(moho):
    base = np.array([.158, .098, .053] if moho else [.164, .077, .029], np.float32)
    v = (veta ** (1.25 if moho else 1.55)) * (veta_fina ** .6) * (1 + .012 * h + .018 * n600 + .05 * F + .036 * Q)
    c = base * v[:, :, None]
    c = c * (1 - .38 * sat(1 - canto / (.018 * 1.28)))[:, :, None]
    c = c * (1 - .42 * poros)[:, :, None]
    alto = -.00009 * poros + .00005 * (veta - 1) + .000018 * n1400 + .00022 * ruido(9) + .00006 * n40
    capa_r = .20 + .035 * sat(ruido(14) * .5 + .4) + .025 * n160 + .12 * veta_r   # barniz
    base_r = .50 + .5 * veta_r + .2 * poros
    barniz = np.ones((N, W), np.float32)

    # Uso: dedos, arañazos de llave, patadas abajo y polvo arriba.
    capa_r = capa_r + .16 * dedos
    roce = sat(ar_llave + ar_todo * .55)
    c = mezcla(c, base * 2.3, roce * .45); capa_r = capa_r + .3 * roce; alto = alto - .00006 * roce
    bajo = sat(ar_bajo * .9 + suave(.55, 1.5, ruido(55) * .6 + n160 * .5 + 1.5 * np.exp(-ZM / .11) - .6) * .75)
    bajo = bajo * sat(1 - (ZM - .08) / .3)
    c = mezcla(c, [.235, .16, .095], bajo * .55); capa_r = capa_r + .35 * bajo; barniz = barniz * (1 - .7 * bajo); alto = alto - .00012 * bajo
    gastado = sat((1 - canto / .006)) * sat(.55 + .7 * n40 + 1.3 * mancha(0, 1.05, .05, .3) + .9 * np.exp(-ZM / .15))
    c = mezcla(c, [.30, .19, .10], gastado * .6 * sat(.6 + n600)); barniz = barniz * (1 - .8 * gastado)
    polvo = suave(1.94, 2.11, ZM) * sat(.65 + .22 * n40 + .12 * n600)
    c = mezcla(c, [.21, .185, .15], polvo * .10); capa_r = capa_r + .09 * polvo

    if not moho:
        c = c * (1 - .34 * sat((.18 - y + stain * .13) * 5))[:, :, None]
    else:
        yy_, xx_ = y, x
        edge = np.minimum(np.minimum(xx_, 1 - xx_) * .61, np.minimum(yy_, 1 - yy_))
        m = (.85 * np.exp(-y * 4.8) + .53 * np.exp(-edge * 18) + .36 * np.exp(-((x - .14) ** 2 + (y - .8) ** 2) * 14)
             + stain + .09 * evalua(rm, x, y))
        quiebro = .11 * ruido(110) + .07 * ruido(330) + .035 * n1400               # contorno fractal
        mq = m + quiebro
        # Agua: la chapa oscurecida, chorretones y la línea de marea que deja al secarse.
        mojado = suave(.15, .75, m + .10 * ruido(25))
        c = c * (1 - .17 * mojado)[:, :, None]
        chorro = sat((evalua(rejilla(3, 40, fino), x, y * .7 + .02 * n40) - .75) * 1.3) * suave(.02, .55, y) * sat(1.25 - y * .7)
        c = c * (1 - .22 * chorro)[:, :, None]
        orilla = .20 + .045 * ruido(12) + .018 * ruido(48) + .006 * n600
        marea = np.exp(-((y - orilla) / .0028) ** 2) + .6 * np.exp(-((y - orilla * .72) / .0035) ** 2) * sat(.5 + n40)
        c = c * (1 - .20 * suave(.0, .012, orilla - y))[:, :, None]
        c = mezcla(c, [.27, .19, .09], sat(marea) * .8)
        # Las cuatro capas de moho de siempre, con borde irregular y moteado.
        cubre = np.zeros((N, W), np.float32)
        for t, col in [(.29, [.112, .118, .052]), (.48, [.058, .078, .033]), (.69, [.020, .036, .014]), (.87, [.006, .011, .006])]:
            mask = sat((mq - t) * 4.2) * sat(.72 + .5 * n600 + .25 * n1400)
            c = mezcla(c, col, mask * .80)
            cubre = np.maximum(cubre, mask * suave(t, t + .5, mq + .2))

        # Colonias: en el mismo sitio que las motas de antes, pero crecidas como moho.
        col_a = np.zeros((N, W), np.float32)      # núcleo oscuro
        halo = np.zeros((N, W), np.float32)       # cerco verdoso
        pelusa = np.zeros((N, W), np.float32)     # borde claro aterciopelado
        borde = ruido(230) * .6 + ruido(700) * .4
        sat_gen = random.Random(5)
        esc = N / N0

        def colonia(ci, cj, R, fuerza, anillo):
            M = int(R * 2.6) + 3
            i0, i1 = max(ci - M, 0), min(ci + M, N); j0, j1 = max(cj - M, 0), min(cj + M, W)
            if i1 - i0 < 3 or j1 - j0 < 3: return
            yy, xx = np.mgrid[i0 - ci:i1 - ci, j0 - cj:j1 - cj].astype(np.float32)
            d = np.sqrt(xx * xx + yy * yy) / R * (1 + .34 * borde[i0:i1, j0:j1] + .12 * n1400[i0:i1, j0:j1])
            nucleo = sat((1.02 - d) * 2.2) * fuerza
            np.maximum(col_a[i0:i1, j0:j1], nucleo, out=col_a[i0:i1, j0:j1])
            np.maximum(halo[i0:i1, j0:j1], (np.exp(-((d - 1.25) / .55) ** 2) * fuerza).astype(np.float32), out=halo[i0:i1, j0:j1])
            if anillo:
                np.maximum(pelusa[i0:i1, j0:j1], (np.exp(-((d - .86) / .17) ** 2) * fuerza).astype(np.float32), out=pelusa[i0:i1, j0:j1])

        for _ in range(1650):
            i, j = rng.integers(10, N0 - 10), rng.integers(10, W0 - 10)
            if m[int(i * esc), int(j * W / W0)] < .18: continue
            r = rng.integers(1, 8)
            ci, cj = int(i * esc), int(j * W / W0)
            R = float(r) * esc * .92
            colonia(ci, cj, R, sat_gen.uniform(.6, 1), r >= 4 and sat_gen.random() < .7)
            for _ in range(int(r) * 4):               # esporas alrededor
                ang = sat_gen.uniform(0, 6.283); dist = R * (1.15 + abs(sat_gen.gauss(0, .9)))
                colonia(ci + int(dist * math.sin(ang)), cj + int(dist * math.cos(ang)), sat_gen.uniform(1.3, 3.4), sat_gen.uniform(.35, .95), False)

        c = mezcla(c, [.052, .066, .026], halo * .46 * sat(.7 + .5 * n600))
        c = mezcla(c, [.010, .015, .009], col_a * (.86 + .14 * sat(n1400)))
        c = mezcla(c, [.20, .235, .145], sat(pelusa * (.45 + .75 * n600 + .4 * n1400)) * .62)
        vello = sat(col_a + pelusa * .7 + cubre * .8)
        alto = alto + .00045 * col_a * (.6 + .5 * n1400) + .00025 * pelusa + .00018 * cubre * (n600 + .6 * n1400)
        # Barniz levantado y chapa desprendida abajo.
        ampolla = sat((ruido(75, 1.3) * .8 + ruido(200) * .25 - .55) * 2.2) * sat(1.15 - y / .33)
        alto = alto + .0011 * ampolla
        quita = ruido(34, 1.6) * .55 + ruido(120, 2.4) * .3 + ruido(420, 3) * .14 + 2.3 * np.exp(-ZM / .075) - 1.35
        pelado = suave(.0, .10, quita)
        labio = suave(-.16, .0, quita) * (1 - pelado)
        fibra = .5 + .5 * evalua(rejilla(160, 9, fino), x, y)
        c = mezcla(c, [.42, .32, .19], pelado * sat(.6 + .4 * fibra))
        c = mezcla(c, [.10, .065, .034], pelado * sat(n160 * .9))
        c = mezcla(c, [.035, .025, .014], labio * .75)
        alto = alto - .0014 * pelado + .0007 * labio + .00025 * pelado * fibra
        barniz = barniz * (1 - sat(vello * .95 + pelado))
        base_r = base_r + .36 * vello + .3 * pelado - .08 * mojado * (1 - vello)
        capa_r = capa_r + .22 * cubre + .06 * mojado

    nombre = 'Moho' if moho else 'Nogal'
    return (guarda(nombre + '_color', c), guarda(nombre + '_normal', normales(alto), True),
            guarda(nombre + '_rugoso', sat(base_r), True), guarda(nombre + '_barniz', sat(barniz), True),
            guarda(nombre + '_barniz_rugoso', np.clip(capa_r, .06, .75), True))


piel(sys.argv[-1] == 'moho')
print('TEXTURAS', sys.argv[-1], flush=True)

