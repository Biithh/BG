"""Une la base (Sala 0) con el mapa de la Revisión 22 del compañero y decide lámparas, objetos y humedad.

    py -B Blender/Mapa22/plano.py      (desde la raíz de BG)

No modifica nada de Blender/Revision20: solo lo lee. Escribe plano.json, cerca.png (cercanía a las
piscinas, para el suelo mojado) y plano.png (vista en planta) en Blender/Mapa22.
Coordenadas de Blender del mapa: x este, y norte, z arriba. En Unity son (x, z, y).
"""
import json, math, os, random, sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
REV = AQUI.parent / 'Revision20'
sys.path.insert(0, str(REV))
os.chdir(REV)                                   # mapa.py lee sus json con rutas relativas
import mapa
os.chdir(AQUI)
V = mapa.V.construir()
ALTO, ANCHO_X, ANCHO_Y = mapa.ALTO, 220, 200

# ------------------------------------------------------------ la base
# La puerta de la Sala 0 da a la cara sur de la habitación de entrada del compañero (muro de 0,6 m).
BASE_X, PUERTA_Y = 94.0, 69.4
CAJA_BASE = (BASE_X - 7.3, PUERTA_Y - 16.0, BASE_X + 7.3, PUERTA_Y - .1)          # interior de la sala
BLOQUE = (BASE_X - 7.5, PUERTA_Y - 16.2, BASE_X + 7.5, PUERTA_Y)                   # macizo que la rodea
ZONA_A = (BASE_X - 10, PUERTA_Y - 18, BASE_X + 10, PUERTA_Y + 1)                   # trozo que se rehace
PASO = (BASE_X - 1.15, PUERTA_Y - 1.0, BASE_X + 1.15, 70.0, 0.0, 2.55)


def abrir_base(V):
    V.solido(BLOQUE[0], BLOQUE[1], 0, BLOQUE[2], BLOQUE[3], ALTO)
    V.aire('Entrada@ENTRADA' if 'Entrada@ENTRADA' in V.id else 'Entrada', PASO[0], PASO[1], PASO[4], PASO[2], PASO[3], PASO[5], True)
    return V.construir()


def dentro(x, y, caja, margen=0.):
    return caja[0] - margen < x < caja[2] + margen and caja[1] - margen < y < caja[3] + margen


# ------------------------------------------------------------ consultas al volumen
def hay_aire(x, y, z):
    return bool(np.all(V.en(x, y, z) > 0))


def suelo_bajo(x, y, z):
    """Cota del suelo que hay debajo del punto (x, y, z)."""
    zs = np.arange(z - .05, -4.0, -.05)
    ocupado = V.en(np.full_like(zs, x), np.full_like(zs, y), zs) == 0
    return round(float(zs[np.argmax(ocupado)]) + .025, 2) if ocupado.any() else 0.0


def cabe_panel(x, y, z, mx, my):
    xs, ys = np.meshgrid(np.linspace(x - mx, x + mx, 5), np.linspace(y - my, y + my, 5))
    return bool(np.all(V.en(xs, ys, np.full_like(xs, z - .15)) > 0) and np.all(V.en(xs, ys, np.full_like(xs, z + .05)) == 0))


# ------------------------------------------------------------ lámparas
def lamparas(rng):
    fuente = json.loads((REV / 'layout.json').read_text(encoding='utf-8'))['lights']
    salida, fuera = [], 0

    def poner(x, y, z, encendida, del_mar, largo_en_y):
        r = rng.random()
        suelo = suelo_bajo(x, y, z - .2)
        rompible = del_mar and abs(suelo) < .06 and z - suelo <= 3.6
        if not encendida:
            estado = 'rota' if rompible and r < .06 else 'apagada'
        elif del_mar:
            estado = ('rota' if rompible and r < .025 else 'parpadea' if r < .18 else
                      'parcial' if r < .36 else 'apagada' if r < .42 else 'encendida')
        else:                                       # los sitios conservan su luz: solo parpadeos y tubos fundidos
            estado = 'parpadea' if r < .12 else 'parcial' if r < .28 else 'encendida'
        if cabe_panel(x, y, z, .64, .64):
            estrecha, giro = False, rng.randrange(4)
        else:                                       # panel estrecho siguiendo su luminaria de 1 x 0,5
            estrecha, giro = True, 0 if largo_en_y else 1
        l = dict(x=round(x, 3), y=round(y, 3), z=round(z, 3), estado=estado, giro=giro, estrecha=estrecha, suelo=suelo, sala=0 if largo_en_y else 1)
        if estado == 'rota' and rng.random() < .4:
            l['chispa'] = True
        salida.append(l)

    for L in fuente:
        x, y, z = L['x'], L['y'], L['z']
        if dentro(x, y, BLOQUE, .7):
            fuera += 1
            continue
        poner(x, y, z, L['on'], L.get('mar', False), L['rot'])
    for x0, y0, x1, y1, z, w in mapa.CLARABOYAS:    # las claraboyas pasan a ser paneles como los nuestros
        nx, ny = max(1, round((x1 - x0) / 1.7)), max(1, round((y1 - y0) / 1.7))
        for i in range(nx):
            for j in range(ny):
                poner(x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny, z, True, False, (y1 - y0) >= (x1 - x0))
    return salida, fuera


# ------------------------------------------------------------ cercanía a las piscinas
P_CERCA, LEJOS, JUNTO = .5, 30.0, 6.0


def cercania():
    """1 junto al agua, 0 a más de 30 m andando. La distancia rodea los muros."""
    xs, ys = np.arange(0, ANCHO_X, P_CERCA) + P_CERCA / 2, np.arange(0, ANCHO_Y, P_CERCA) + P_CERCA / 2
    X, Y = np.meshgrid(xs, ys)
    paso = np.zeros(X.shape, bool)
    for z in (.3, -.45, -1.4, 2.7):
        paso |= V.en(X, Y, np.full_like(X, z)) > 0
    agua = np.zeros(X.shape, bool)
    for x0, y0, x1, y1, *_ in mapa.AGUA:
        agua |= (X > x0 - .3) & (X < x1 + .3) & (Y > y0 - .3) & (Y < y1 + .3)
    dist = np.where(agua, 0.0, np.inf)
    for _ in range(int(LEJOS / P_CERCA) + 4):
        nuevo = dist.copy()
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            coste = P_CERCA * (1.4142 if di and dj else 1)
            nuevo = np.minimum(nuevo, np.roll(dist, (dj, di), (0, 1)) + coste)
        dist = np.where(paso | agua, nuevo, np.inf)
    # los muros toman el valor de su vecino para que el borde del suelo no quede seco
    relleno = np.where(np.isfinite(dist), dist, 1e6)
    for _ in range(2):
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            relleno = np.minimum(relleno, np.where(paso, relleno, np.roll(relleno, (dj, di), (0, 1)) + P_CERCA))
    t = np.clip((LEJOS - relleno) / (LEJOS - JUNTO), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------ objetos, como en el mapa anterior
# tipo: (cuántos sitios, radio libre que necesita)
SITIOS = dict(sillas=(2, 2.6), silla=(6, .9), tele=(3, 1.6), sofas=(2, 2.4), estanterias=(3, 2.2), cama=(2, 1.8),
              cajas=(5, 1.0), maleta=(4, .7), papelera=(5, .6), cartel=(5, .7), telefono=(2, .8), ruedas=(2, 1.0), escalera=(2, 1.0))


def libre(x, y, radio):
    a = np.linspace(0, 2 * math.pi, 16, endpoint=False)
    xs = np.concatenate([[x], x + np.cos(a) * radio, x + np.cos(a) * radio * .5])
    ys = np.concatenate([[y], y + np.sin(a) * radio, y + np.sin(a) * radio * .5])
    return all(np.all(V.en(xs, ys, np.full_like(xs, z)) > 0) for z in (.15, 1.0, 2.0)) and np.all(V.en(xs, ys, np.full_like(xs, -.05)) == 0)


def zona_de(x, y):
    k = int(V.en(x, y, 1.0))
    return V.zonas[k - 1]['n'] if k else ''


def objetos(rng, mojado):
    puestos, salida = [], []
    pedidos = [t for t, (n, _) in SITIOS.items() for _ in range(n)]
    pedidos.sort(key=lambda t: -SITIOS[t][1])
    for t in pedidos:
        radio = SITIOS[t][1]
        mejor = None
        for _ in range(4000):
            x, y = rng.uniform(3, ANCHO_X - 3), rng.uniform(3, ANCHO_Y - 3)
            if not zona_de(x, y).startswith('Mar') or dentro(x, y, BLOQUE, 4) or not libre(x, y, radio + .25):
                continue
            m = mojado[int(y / P_CERCA), int(x / P_CERCA)]
            if t == 'cartel' and m < .35:           # los carteles de suelo mojado, donde hay agua
                continue
            if t in ('sofas', 'cama', 'tele') and m > .5:
                continue
            d = min((math.hypot(x - a, y - b) for a, b in puestos), default=99)
            minimo = 9 if t == 'cartel' else 17
            if d >= minimo:
                mejor = (x, y)
                break
            if mejor is None and d >= minimo * .6:
                mejor = (x, y)
        if mejor:
            puestos.append(mejor)
            salida.append(dict(tipo=t, x=round(mejor[0], 2), y=round(mejor[1], 2), giro=round(rng.uniform(0, 2 * math.pi), 2)))
    return salida


# ------------------------------------------------------------ comprobación y dibujo
def comprobar():
    cols = [[x, y, (a + b) / 2, 2 * r, 2 * r, b - a] for x, y, a, b, r in mapa.COLUMNAS]
    coll = json.loads((REV / 'layout.json').read_text(encoding='utf-8'))['colliders']
    hojas = [(c - 1.04, p - 1.6, c - .24, p + 1.6) if e == 'y' else (p - 1.6, c - 1.04, p + 1.6, c - .24) for e, c, p, z, h in mapa.PUERTAS if h]
    fallos = {}
    for nombre, inicio in (('entrada', (BASE_X, 70.6, 0)), ('su inicio', mapa.SPAWN)):
        _, ruta = V.alcance(inicio, coll + cols, caros=hojas)
        fallos[nombre] = [n for n, p in mapa.DESTINOS.items() if ruta(p) is None]
    return fallos


def dibujar(L, O, mojado):
    from PIL import Image, ImageDraw       # fuera de Blender
    E = 6
    xs = (np.arange(ANCHO_X * E) + .5) / E
    ys = ANCHO_Y - (np.arange(ANCHO_Y * E) + .5) / E
    X, Y = np.meshgrid(xs, ys)
    aire = (V.en(X, Y, np.full_like(X, .3)) > 0) | (V.en(X, Y, np.full_like(X, -.45)) > 0)
    img = np.zeros(X.shape + (3,), np.uint8)
    img[:] = (22, 20, 14)
    img[aire] = (128, 112, 56)
    m = mojado[np.clip((Y / P_CERCA).astype(int), 0, mojado.shape[0] - 1), np.clip((X / P_CERCA).astype(int), 0, mojado.shape[1] - 1)]
    img = np.where((aire & (m > 0))[..., None], (img * (1 - .65 * m[..., None]) + np.array((60, 110, 150)) * .65 * m[..., None]).astype(np.uint8), img)
    for x0, y0, x1, y1, *_ in mapa.AGUA:
        img[(X > x0) & (X < x1) & (Y > y0) & (Y < y1)] = (40, 185, 225)
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    P = lambda x, y: (x * E, (ANCHO_Y - y) * E)
    color = dict(encendida=(255, 240, 180), parcial=(215, 195, 130), parpadea=(255, 140, 40), apagada=(70, 62, 40), rota=(235, 50, 50))
    for l in L:
        px, py = P(l['x'], l['y'])
        r = 4 if l['estado'] in ('rota', 'parpadea') else 2
        d.rectangle([px - r, py - r, px + r, py + r], fill=color[l['estado']])
    for o in O:
        px, py = P(o['x'], o['y'])
        d.ellipse([px - 7, py - 7, px + 7, py + 7], outline=(120, 255, 120), width=2)
        d.text((px + 9, py - 6), o['tipo'], fill=(170, 255, 170))
    b = CAJA_BASE
    d.rectangle([*P(b[0], b[3]), *P(b[2], b[1])], fill=(205, 205, 215), outline=(255, 255, 255), width=3)
    d.text((P(BASE_X, PUERTA_Y - 8)[0] - 24, P(BASE_X, PUERTA_Y - 8)[1]), 'TU BASE', fill=(0, 0, 0))
    im.save(AQUI / 'plano.png')


# ------------------------------------------------------------ puntos de vista para aprobar
def vistas(L, O, mojado):
    r = {}
    def ver(n, ojo, mira):
        r[n] = dict(ojo=[round(v, 2) for v in ojo], mira=[round(v, 2) for v in mira])
    ver('1_saliendo_de_tu_base', (BASE_X, PUERTA_Y - 3.6, 1.61), (BASE_X - .4, PUERTA_Y + 6, 1.35))
    ver('2_su_entrada_hacia_tu_base', (BASE_X + 2.2, 77.5, 1.61), (BASE_X - .4, PUERTA_Y, 1.15))
    rotas = [l for l in L if l['estado'] == 'rota' and math.hypot(l['x'] - BASE_X, l['y'] - PUERTA_Y) < 70]
    rng = random.Random(5)
    for l in sorted(rotas, key=lambda l: math.hypot(l['x'] - BASE_X, l['y'] - PUERTA_Y)):
        ojos = [(l['x'] + math.cos(a) * 2.4, l['y'] + math.sin(a) * 2.4) for a in np.linspace(0, 6.28, 24, endpoint=False)]
        ojos = [o for o in ojos if all(hay_aire(o[0] + (l['x'] - o[0]) * t, o[1] + (l['y'] - o[1]) * t, 1.2) for t in np.linspace(0, 1, 30)) and libre(*o, .3)]
        if ojos:
            ver('3_lampara_rota', (*ojos[rng.randrange(len(ojos))], 1.55), (l['x'], l['y'], .55))
            break
    for tipo, nombre in (('sillas', '4_objetos_sillas'), ('sofas', '5_objetos_sofas')):
        for o in sorted((o for o in O if o['tipo'] == tipo), key=lambda o: math.hypot(o['x'] - BASE_X, o['y'] - PUERTA_Y)):
            for d in (4.6, 3.8, 3.0):
                for a in np.linspace(0, 6.28, 24, endpoint=False):
                    q = (o['x'] + math.cos(a) * d, o['y'] + math.sin(a) * d)
                    if nombre not in r and all(hay_aire(q[0] + (o['x'] - q[0]) * t, q[1] + (o['y'] - q[1]) * t, .6) for t in np.linspace(0, 1, 40)) and libre(*q, .35):
                        ver(nombre, (*q, 1.61), (o['x'], o['y'], .55))
    # acercándose a las piscinas por el camino real
    cols = [[x, y, (a + b) / 2, 2 * rr, 2 * rr, b - a] for x, y, a, b, rr in mapa.COLUMNAS]
    coll = json.loads((REV / 'layout.json').read_text(encoding='utf-8'))['colliders']
    hojas = [(c - 1.04, p - 1.6, c - .24, p + 1.6) if e == 'y' else (p - 1.6, c - 1.04, p + 1.6, c - .24) for e, c, p, z, h in mapa.PUERTAS if h]
    _, ruta = V.alcance((BASE_X, 70.6, 0), coll + cols, caros=hojas)
    camino = ruta(mapa.DESTINOS['Columnas'])

    def fondo(x, y, a):
        for d in np.arange(.2, 16, .2):
            if V.en(x + math.cos(a) * d, y + math.sin(a) * d, 1.2) == 0:
                return float(d)
        return 16.0

    for umbral, nombre in ((.3, '6_piscinas_lejos'), (.65, '7_piscinas_mas_cerca'), (.97, '8_piscinas_al_lado')):
        desde = next(k for k, (x, y, z) in enumerate(camino) if mojado[int(y / P_CERCA), int(x / P_CERCA)] >= umbral and abs(z) < .2)
        mejor = None                                    # el punto de ese tramo con más fondo por delante
        for x, y, z in camino[desde:desde + 30]:
            if abs(z) > .2 or not libre(x, y, .45):
                continue
            for a in np.linspace(0, 2 * math.pi, 48, endpoint=False):
                v = fondo(x, y, a) + .4 * min(fondo(x, y, a - .2), fondo(x, y, a + .2))
                if mejor is None or v > mejor[0]:
                    mejor = (v, x, y, z, a)
        _, x, y, z, a = mejor
        ver(nombre, (x, y, z + 1.61), (x + math.cos(a) * 5, y + math.sin(a) * 5, z + .45))
    for propia, suya in (('9_piscinas', 'Columnas'), ('10_su_gran_sala', 'Hondo'), ('11_su_casa', 'Salon'), ('12_pozo', 'Pozo')):
        p, t = mapa.VISTAS[suya]
        ver(propia, p, t)
    return r


def main():
    global V
    rng = random.Random(22)
    V = abrir_base(mapa.V)
    L, fuera = lamparas(rng)
    mojado = cercania()
    O = objetos(rng, mojado)
    from PIL import Image
    Image.fromarray((np.flipud(mojado) * 255).round().astype(np.uint8)).save(AQUI / 'cerca.png')
    dibujar(L, O, mojado)
    fallos = comprobar()
    from collections import Counter
    print('lámparas', len(L), dict(Counter(l['estado'] for l in L)), 'estrechas', sum(l['estrecha'] for l in L), 'quitadas por la base', fuera)
    print('objetos', len(O), dict(Counter(o['tipo'] for o in O)))
    print('mojado en la base', float(mojado[int((PUERTA_Y - 5) / P_CERCA), int(BASE_X / P_CERCA)]), 'm2 con humedad', int((mojado > .02).sum() * P_CERCA ** 2))
    print('destinos sin camino', fallos)
    json.dump(dict(base=dict(x=BASE_X, puerta_y=PUERTA_Y, caja=CAJA_BASE, bloque=BLOQUE, zona=ZONA_A, paso=PASO),
                   lamparas=L, objetos=O, vistas=vistas(L, O, mojado)), open(AQUI / 'plano.json', 'w'))


if __name__ == '__main__':
    main()
