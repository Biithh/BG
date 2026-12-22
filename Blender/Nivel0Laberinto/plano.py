"""Plano del Nivel 0 como laberinto que se cierra sobre sí mismo (150 x 150 m).

Genera plano.json (lo usa escena.py) y Vistas/0_plano.png. Solo necesita Pillow.
    python Blender/Nivel0Laberinto/plano.py
"""
import json, math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
N, C = 75, 2.0                      # 75 celdas de 2 m = 150 m; los bordes se conectan
FILAS, COLUMNAS = (14, 52), (22, 60)  # rectas que cruzan el mapa entero
rng = random.Random(1912)

sala = [[-1] * N for _ in range(N)]
salas = []


def celdas(x0, y0, w, h):
    return [((x0 + a) % N, (y0 + b) % N) for b in range(h) for a in range(w)]


def nueva(tipo, x0, y0, w, h, alto):
    cs = celdas(x0, y0, w, h)
    assert all(sala[i][j] < 0 for i, j in cs), (tipo, x0, y0)
    salas.append(dict(tipo=tipo, x0=x0, y0=y0, w=w, h=h, alto=alto, celdas=cs))
    for i, j in cs:
        sala[i][j] = len(salas) - 1
    return len(salas) - 1


# ------------------------------------------------ salas singulares
# Sala 0: la de siempre (14,7 x 16 m). Aquí solo se reserva su hueco; su puerta da a la recta FILAS[0].
INICIO = nueva('inicio', 26, 5, 8, 9, 2.72)
PUERTA_SALA0 = (60.0, 28.0)                 # centro de la puerta en el plano
ORIGEN = (36.0 - PUERTA_SALA0[0], -23.92 - PUERTA_SALA0[1])   # plano -> Unity (x, z)

# Salas que conservan el contenido del mapa anterior (lo usan las misiones). viejo = celda de origen allí.
PIEZAS = {}


def pieza(nombre, viejo, w, h, x0, y0, alto, suelo='Moqueta', pared='Papel', oscura=False):
    k = nueva('pieza', x0, y0, w, h, alto)
    salas[k].update(nombre=nombre, suelo=suelo, pared=pared, oscura=oscura)
    PIEZAS[nombre] = dict(sala=k, viejo=viejo, celdas=[x0, y0, w, h], alto=alto,
                          delta=[(x0 - viejo[0]) * C, (y0 - viejo[1]) * C])
    return k

LLANURA = nueva('ancha', 30, 22, 22, 15, 2.4)   # 44 x 30 m y techo de 2,4
nueva('ancha', 2, 44, 32, 5, 2.6)           # 64 x 10 m
CATEDRAL = nueva('alta', 40, 56, 9, 13, 15.0)
POZO = nueva('alta', 64, 30, 4, 4, 22.0)
nueva('alta', 8, 6, 4, 4, 19.0)
nueva('alta', 30, 64, 3, 3, 16.0)
nueva('alta', 64, 4, 8, 4, 9.0)
GRIETA = nueva('grieta', 5, 22, 1, 12, 11.0)    # 0,9 m de paso y 11 m de alto
nueva('grieta', 42, 4, 13, 1, 11.0)
nueva('grieta', 68, 57, 1, 11, 13.0)
nueva('grieta', 12, 62, 10, 1, 9.0)

pieza('nave', (14, 10), 12, 10, 24, 54, 4.8)
pieza('sillas', (28, 2), 5, 4, 50, 6, 2.7)
pieza('archivo', (4, 12), 5, 4, 14, 28, 2.7)
pieza('azulejo', (31, 21), 5, 3, 64, 42, 2.6, 'Suelo', 'Azulejo')
pieza('rejilla', (33, 24), 3, 4, 66, 45, 2.5, 'Suelo', 'Azulejo')
pieza('sofas', (20, 4), 5, 4, 36, 7, 2.7)
pieza('almacen', (0, 17), 7, 5, 48, 42, 3.6)
pieza('casa', (26, 12), 4, 4, 14, 18, 2.7, 'Parquet', 'Rayas')
pieza('dormitorio', (9, 2), 4, 4, 66, 16, 2.6, 'Moqueta', 'Lunares', True)
pieza('tele', (5, 0), 4, 4, 6, 66, 2.7, oscura=True)
pieza('radio', (26, 6), 3, 3, 44, 8, 2.7)
pieza('maquina', (16, 20), 3, 3, 62, 20, 2.7)

# ------------------------------------------------ paredes que no se pueden abrir
FIJAS = {}


def nueva_celda(nombre, i, j):
    p = PIEZAS[nombre]
    return (i - p['viejo'][0] + p['celdas'][0]) % N, (j - p['viejo'][1] + p['celdas'][1]) % N


def fija(nombre, i, j, d, tipo='muro'):
    a, b = nueva_celda(nombre, i, j)
    FIJAS[a, b, d] = tipo


for i in range(14, 26):                     # nave: la galería tapa todo el muro norte
    fija('nave', i, 19, 'N')
for j in range(14, 20):                     # y la escalera y la fuente, el oeste
    fija('nave', 13, j, 'E')
for j in range(12, 16):                     # archivo: al este solo se mira por la ventana
    fija('archivo', 8, j, 'E', 'ventana' if j in (13, 14) else 'muro')
fija('maquina', 17, 22, 'N')                # la máquina, el televisor y la rejilla van contra un muro
fija('tele', 6, 3, 'N')
for i in (33, 34, 35):
    fija('rejilla', i, 27, 'N')
ex0, ey0, ew, eh = 26, 5, 8, 9              # Sala 0: hueco cerrado salvo su puerta
for i in range(ex0, ex0 + ew):
    FIJAS[i, ey0 - 1, 'N'] = 'muro'
    FIJAS[i, ey0 + eh - 1, 'N'] = 'muro'
for j in range(ey0, ey0 + eh):
    FIJAS[ex0 - 1, j, 'E'] = 'muro'
    FIJAS[ex0 + ew - 1, j, 'E'] = 'muro'
FIJAS[29, 13, 'N'] = FIJAS[30, 13, 'N'] = 'entrada'

# tramos de las rectas que quedan libres
for eje, valores in (('x', FILAS), ('y', COLUMNAS)):
    for v in valores:
        k = 0
        while k < N:
            i, j = (k, v) if eje == 'x' else (v, k)
            if sala[i][j] >= 0:
                k += 1
                continue
            largo = 1
            tope = rng.randint(3, 7)
            while largo < tope and k + largo < N:
                a, b = (k + largo, v) if eje == 'x' else (v, k + largo)
                if sala[a][b] >= 0:
                    break
                largo += 1
            nueva('recta', i, j, largo if eje == 'x' else 1, 1 if eje == 'x' else largo, 2.7)
            k += largo

# resto: cuartos rectangulares, rellenando en orden para que no queden astillas
for j in range(N):
    for i in range(N):
        if sala[i][j] >= 0:
            continue
        hueco = 1
        while hueco < 12 and i + hueco < N and sala[i + hueco][j] < 0:
            hueco += 1
        w = min(hueco, rng.choice([3, 4, 4, 5, 6, 7]))
        if hueco - w <= 2:
            w = min(hueco, 9)
        quiere, h = rng.choice([3, 4, 4, 5, 6]), 1
        while j + h < N and h < quiere + 2 and all(sala[i + a][j + h] < 0 for a in range(w)):
            h += 1
            if h >= quiere and not all(j + h + 1 < N and sala[i + a][j + h + 1] < 0 for a in range(w)):
                if j + h < N and all(sala[i + a][j + h] < 0 for a in range(w)):
                    h += 1
                break
        r = rng.random()
        alto = 2.3 if r < .12 else 2.7 if r < .76 else 3.6 if r < .91 else 5.5
        nueva('cuarto', i, j, w, h, alto)

# ------------------------------------------------ pasos entre salas
pasos = {}   # (i, j, 'E'|'N') -> 'abierto' | 'puerta' | 'muro'


def vecina(i, j, d):
    return ((i + 1) % N, j) if d == 'E' else (i, (j + 1) % N)


ARISTAS = [(i, j, d) for i in range(N) for j in range(N) for d in 'EN']
for e in ARISTAS:
    a, b = e[:2], vecina(*e)
    pasos[e] = 'abierto' if sala[a[0]][a[1]] == sala[b[0]][b[1]] else 'muro'

padre = list(range(len(salas)))


def raiz(x):
    while padre[x] != x:
        padre[x] = padre[padre[x]]
        x = padre[x]
    return x


BLOQUEA = ('muro', 'ventana')


def unir(a, b):
    ra, rb = raiz(a), raiz(b)
    if ra == rb:
        return False
    padre[ra] = rb
    return True


def ids(e):
    a, b = e[:2], vecina(*e)
    return sala[a[0]][a[1]], sala[b[0]][b[1]]


for e, t in FIJAS.items():
    pasos[e] = t
    if t == 'entrada':
        unir(*ids(e))

rectas = set()
for v in FILAS:
    rectas |= {(i, v, 'E') for i in range(N)}
for v in COLUMNAS:
    rectas |= {(v, j, 'N') for j in range(N)}
for e in rectas:
    if pasos[e] == 'muro':
        pasos[e] = 'abierto'
        unir(*ids(e))

assert not (rectas & set(FIJAS)) or all(FIJAS[e] == 'abierto' for e in rectas & set(FIJAS))
frontera = [e for e in ARISTAS if pasos[e] == 'muro' and e not in FIJAS]
rng.shuffle(frontera)
# las grietas se recorren de punta a punta: primero sus extremos
for g, s in enumerate(salas):
    if s['tipo'] != 'grieta':
        continue
    d = 'E' if s['w'] > 1 else 'N'
    dx, dy = (1, 0) if d == 'E' else (0, 1)
    ini, fin = s['celdas'][0], s['celdas'][-1]
    for e in (((ini[0] - dx) % N, (ini[1] - dy) % N, d), (fin[0], fin[1], d)):
        if pasos[e] == 'muro':
            pasos[e] = 'puerta'
            unir(*ids(e))
for e in frontera:
    a, b = ids(e)
    if salas[a]['tipo'] != 'grieta' and salas[b]['tipo'] != 'grieta' and unir(a, b):
        pasos[e] = 'puerta'
for e in frontera:   # ninguna sala aislada aunque solo toque grietas
    if unir(*ids(e)):
        pasos[e] = 'puerta'
for e in frontera:   # algunos atajos para que no sea un árbol
    a, b = ids(e)
    if pasos[e] == 'muro' and 'grieta' not in (salas[a]['tipo'], salas[b]['tipo']) and rng.random() < .035:
        pasos[e] = 'puerta'


def alcanzables():
    visto, pila = {(0, 0)}, [(0, 0)]
    while pila:
        i, j = pila.pop()
        for d, x, y, e in (('E', 1, 0, (i, j, 'E')), ('O', -1, 0, ((i - 1) % N, j, 'E')),
                           ('N', 0, 1, (i, j, 'N')), ('S', 0, -1, (i, (j - 1) % N, 'N'))):
            v = ((i + x) % N, (j + y) % N)
            if pasos[e] not in BLOQUEA and v not in visto:
                visto.add(v)
                pila.append(v)
    return len(visto)


assert alcanzables() == N * N, 'hay zonas cerradas'

# tabiques dentro de las salas grandes: es lo que las convierte en laberinto
for k, s in enumerate(salas):
    if s['tipo'] in ('grieta', 'recta', 'inicio', 'pieza') or s['w'] * s['h'] < 16:
        continue
    cuantos = {LLANURA: 34, CATEDRAL: 3}.get(k, max(1, s['w'] * s['h'] // 11))
    if s['tipo'] == 'alta' and k != CATEDRAL:
        continue
    for _ in range(cuantos):
        i, j = rng.choice(s['celdas'])
        d = rng.choice('EN')
        tramo = []
        for t in range(rng.randint(2, 4)):
            a, b = (i, (j + t) % N) if d == 'E' else ((i + t) % N, j)
            v = vecina(a, b, d)
            if sala[a][b] != k or sala[v[0]][v[1]] != k or (a, b, d) in rectas:
                break
            if pasos[a, b, d] == 'abierto':
                tramo.append((a, b, d))
        for e in tramo:
            pasos[e] = 'tabique'
        # un tabique nunca deja celdas inalcanzables
        solidos = [e for e in tramo]
        for e in solidos:
            pasos[e] = 'muro'
        if alcanzables() != N * N:
            for e in solidos:
                pasos[e] = 'abierto'

# las rectas se abren a los cuartos de los lados para que no parezcan túneles
for e in ARISTAS:
    a, b = ids(e)
    if pasos[e] == 'muro' and e not in FIJAS and 'recta' in (salas[a]['tipo'], salas[b]['tipo']) and \
            not {'grieta', 'inicio'} & {salas[a]['tipo'], salas[b]['tipo']} and rng.random() < .5:
        pasos[e] = 'abierto'

assert alcanzables() == N * N
assert all(pasos[e] not in BLOQUEA for e in rectas), 'una recta está cortada'

# ------------------------------------------------ lámparas, restos y objetos
def oscuridad(x, y):
    f = lambda a, b, p: math.sin(a * 2 * math.pi / 150 * b + p)
    return max(0., f(x, 2, .7) * f(y, 3, 2.1) + .35 * f(x + y, 4, 4.0))


lamparas = []
for k, s in enumerate(salas):
    if s['tipo'] == 'inicio':
        continue
    puntos = [(i, j) for i, j in s['celdas'] if i % 3 == 1 and j % 3 == 1]
    if s['tipo'] == 'recta':
        puntos = [(i, j) for i, j in s['celdas'] if (i if s['w'] > 1 else j) % 3 == 1]
    if s['tipo'] == 'grieta':
        puntos = s['celdas'][1::3]
    if not puntos:
        puntos = [s['celdas'][len(s['celdas']) // 2]]
    for i, j in puntos:
        x, y = (i + .5) * C, (j + .5) * C
        d = oscuridad(x, y)
        r = rng.random()
        estado = ('rota' if r < .045 else 'apagada' if r < .17 + .5 * d else
                  'parpadea' if r < .31 + .5 * d else 'parcial' if r < .47 + .5 * d else 'encendida')
        if s['tipo'] == 'pieza':      # las salas con contenido se ven; las oscuras siguen a oscuras
            estado = 'apagada' if s['oscura'] else ('encendida' if r < .7 else 'parcial' if r < .85 else 'parpadea')
        if math.dist((x, y), (PUERTA_SALA0[0], PUERTA_SALA0[1] + 1)) < 9:
            estado = 'encendida'
        lamparas.append(dict(x=x, y=y, z=s['alto'], estado=estado, sala=k,
                             estrecha=s['tipo'] == 'grieta', giro=rng.choice([0, 1])))

objetos, usadas = [], set()
tipos = ['silla'] * 8 + ['caja'] * 6 + ['cartel'] * 4 + ['maleta'] * 3 + ['papelera'] * 3
while len(objetos) < len(tipos):
    k = rng.randrange(len(salas))
    s = salas[k]
    if s['tipo'] not in ('cuarto', 'ancha', 'alta'):
        continue
    i, j = rng.choice(s['celdas'])
    if any(min(abs(i - a), N - abs(i - a)) + min(abs(j - b), N - abs(j - b)) < 9 for a, b in usadas):
        continue
    usadas.add((i, j))
    objetos.append(dict(tipo=tipos[len(objetos)], x=(i + .5) * C + rng.uniform(-.4, .4),
                        y=(j + .5) * C + rng.uniform(-.4, .4), giro=rng.uniform(0, 6.283)))


# ------------------------------------------------ puertas con hoja y enchufe de la entrada
def libre_de_piezas(e):
    return not {'inicio', 'pieza', 'grieta'} & {salas[k]['tipo'] for k in ids(e)} and e[1] not in FILAS and e[0] not in COLUMNAS


puertas = []
candidatas = [e for e in ARISTAS if pasos[e] == 'puerta' and libre_de_piezas(e)]
rng.shuffle(candidatas)
candidatas.sort(key=lambda e: math.dist(((e[0] + .5) * C, (e[1] + .5) * C), PUERTA_SALA0) > 30)   # tres o más cerca
for e in candidatas:
    if len(puertas) >= 26:
        break
    if all(min(abs(e[0] - a), N - abs(e[0] - a)) + min(abs(e[1] - b), N - abs(e[1] - b)) >= (5 if len(puertas) < 5 else 8)
           for a, b, _ in puertas):
        puertas.append(e)

enchufe = min(((i, j) for i in range(N) for j in range(14, 20) if pasos[i, j, 'E'] == 'muro'
               and salas[sala[i][j]]['tipo'] not in ('grieta', 'inicio', 'pieza')),
              key=lambda c: math.dist(((c[0] + 1) * C, (c[1] + .5) * C), PUERTA_SALA0))

# ------------------------------------------------ puntos de vista para los renders
def lampara_en(sala_id, x, y, estado):
    l = min((l for l in lamparas if l['sala'] == sala_id), key=lambda l: (l['x'] - x) ** 2 + (l['y'] - y) ** 2)
    l['estado'] = estado
    return l


# un cuarto amplio y de techo bajo para enseñar la lámpara rota y sus restos
ROTO = max((k for k, s in enumerate(salas) if s['tipo'] == 'cuarto' and s['alto'] == 2.7),
           key=lambda k: min(salas[k]['w'], salas[k]['h']) * 100 + len(salas[k]['celdas']))
s = salas[ROTO]
rota = lampara_en(ROTO, (s['x0'] + s['w'] / 2) * C, (s['y0'] + s['h'] / 2) * C, 'rota')
foto = lampara_en(LLANURA, 41 * C, 27 * C, 'parcial')
y_recta = (FILAS[0] + .5) * C
g, p, cat, ll = salas[GRIETA], salas[POZO], salas[CATEDRAL], salas[LLANURA]
def libre(x, y, ang, tope=45.):
    """Metros que se ve en línea recta antes de chocar con un muro, tabique o jamba."""
    d, i, j = 0., int(x // C), int(y // C)
    while d < tope:
        d += .15
        a, b = int((x + math.cos(ang) * d) // C), int((y + math.sin(ang) * d) // C)
        if a != i and pasos[(min(i, a) % N, j % N, 'E')] != 'abierto':
            return d
        if b != j and pasos[(a % N, min(j, b) % N, 'N')] != 'abierto':
            return d
        i, j = a, b
    return tope


def mejor_vista(s):
    opciones = []
    for i, j in s['celdas']:
        x, y = (i + .5) * C, (j + .5) * C
        for k in range(16):
            ang = k * math.pi / 8
            rayos = [libre(x, y, ang + o) for o in (-.6, -.3, 0, .3, .6)]
            opciones.append((sum(min(r, 30) for r in rayos) + 3 * min(rayos), x, y, ang))
    _, x, y, ang = max(opciones)
    return dict(ojo=[x, y, 1.61], mira=[x + math.cos(ang) * 8, y + math.sin(ang) * 8, 1.25])


vistas = {
    '1_recta': dict(ojo=[27 * C, y_recta, 1.61], mira=[40 * C, y_recta + .25, 1.35]),
    '2_sala_ancha': mejor_vista(ll),
    '3_sala_alta': dict(ojo=[(p['x0'] + .35) * C, (p['y0'] + .35) * C, 1.61],
                        mira=[(p['x0'] + 2.4) * C, (p['y0'] + 2.4) * C, 7.5], fov=96),
    '4_grieta': dict(exposicion=.75, ojo=[(g['x0'] + .5) * C, (g['y0'] + .25) * C, 1.61],
                     mira=[(g['x0'] + .5) * C, (g['y0'] + 6) * C, 3.2]),
    '5_catedral': dict(exposicion=-.35, ojo=[(cat['x0'] + .8) * C, (cat['y0'] + .8) * C, 1.61],
                       mira=[(cat['x0'] + 5) * C, (cat['y0'] + 8) * C, 4.0]),
    '8_suelo': dict(ojo=[foto['x'] - 1.55, foto['y'] - 1.0, .55], mira=[foto['x'] - .1, foto['y'] - .1, 0.], fov=55, exposicion=.45,
                    charco=[foto['x'] + .35, foto['y'] + .25]),
    '9_restos': dict(ojo=[rota['x'] - 1.05, rota['y'] - .8, .85], mira=[rota['x'] + .05, rota['y'], .05], fov=55, exposicion=.7),
    '6_lampara': dict(ojo=[foto['x'] + .001, foto['y'] - .12, foto['z'] - 1.05], mira=[foto['x'], foto['y'], foto['z']], exposicion=-.35),
    '7_rota': dict(ojo=[rota['x'] - 2.3, rota['y'] - 1.7, 1.61], mira=[rota['x'], rota['y'], .75]),
}

# la lámpara de la referencia, con sus tubos en vertical y el cable; y luz alrededor de la rota
foto.update(giro=0, cable=True, muerto=2)
for l in lamparas:
    if l is not rota and abs(l['x'] - rota['x']) + abs(l['y'] - rota['y']) <= 13:
        l['estado'] = 'encendida'
rota['chispa'] = True

json.dump(dict(N=N, C=C, filas=FILAS, columnas=COLUMNAS, salas=salas, piezas=PIEZAS, puertas=puertas,
               enchufe=enchufe, origen=ORIGEN, entrada=PUERTA_SALA0,
               pasos=[[i, j, d, t] for (i, j, d), t in pasos.items()],
               lamparas=lamparas, objetos=objetos, vistas=vistas),
          open(AQUI / 'plano.json', 'w'))

# ------------------------------------------------ dibujo del plano
E = 12                      # px por metro... 6 px por metro
M = int(C * 6)              # px por celda
lado = N * M
img = Image.new('RGB', (lado + 420, lado + 40), (24, 22, 20))
d = ImageDraw.Draw(img)
O = 20


def caja(i, j, col):
    d.rectangle([O + i * M, O + (N - 1 - j) * M, O + (i + 1) * M - 1, O + (N - j) * M - 1], fill=col)


col = dict(cuarto=(196, 176, 130), recta=(226, 208, 160), ancha=(176, 190, 128), alta=(120, 160, 190),
           grieta=(176, 130, 176), inicio=(220, 110, 70), pieza=(206, 150, 90))
for s in salas:
    for i, j in s['celdas']:
        caja(i, j, col[s['tipo']])
for (i, j, dr), t in pasos.items():
    if t == 'abierto':
        continue
    if dr == 'E':
        x = O + (i + 1) * M
        a, b = O + (N - 1 - j) * M, O + (N - j) * M
        if t == 'muro':
            d.line([x, a, x, b], fill=(40, 32, 22), width=3)
        else:
            d.line([x, a, x, a + 2], fill=(40, 32, 22), width=3)
            d.line([x, b - 2, x, b], fill=(40, 32, 22), width=3)
    else:
        y = O + (N - 1 - j) * M
        a, b = O + i * M, O + (i + 1) * M
        if t == 'muro':
            d.line([a, y, b, y], fill=(40, 32, 22), width=3)
        else:
            d.line([a, y, a + 2, y], fill=(40, 32, 22), width=3)
            d.line([b - 2, y, b, y], fill=(40, 32, 22), width=3)
punto = dict(encendida=(255, 250, 215), parcial=(255, 215, 120), parpadea=(255, 150, 40),
             apagada=(70, 66, 60), rota=(225, 40, 30))
for l in lamparas:
    x, y = O + l['x'] * 6, O + lado - l['y'] * 6
    d.rectangle([x - 3, y - 3, x + 3, y + 3], fill=punto[l['estado']])
for o in objetos:
    x, y = O + o['x'] * 6, O + lado - o['y'] * 6
    d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(20, 90, 60), width=2)

try:
    f = ImageFont.truetype('arial.ttf', 17)
    ft = ImageFont.truetype('arialbd.ttf', 22)
except OSError:
    f = ft = ImageFont.load_default()
x, y = lado + 45, 30
d.text((x, y), 'NIVEL 0 · laberinto', font=ft, fill=(240, 230, 200))
d.text((x, y + 30), '150 x 150 m · los bordes se conectan', font=f, fill=(200, 190, 170))
y += 80
for nombre, c in (('Sala 0 (inicio)', col['inicio']), ('Cuartos', col['cuarto']), ('Pasillos rectos', col['recta']),
                  ('Salas anchísimas', col['ancha']), ('Salas altísimas', col['alta']),
                  ('Grietas estrechas', col['grieta']), ('Salas de las misiones', col['pieza'])):
    d.rectangle([x, y, x + 20, y + 16], fill=c)
    d.text((x + 32, y - 2), nombre, font=f, fill=(230, 222, 205))
    y += 28
y += 20
cuenta = {e: sum(l['estado'] == e for l in lamparas) for e in punto}
for nombre, e in (('Encendida', 'encendida'), ('Con un tubo muerto', 'parcial'), ('Parpadea', 'parpadea'),
                  ('Apagada', 'apagada'), ('Rota (cristales y cables)', 'rota')):
    d.rectangle([x + 5, y + 3, x + 15, y + 13], fill=punto[e])
    d.text((x + 32, y - 2), f'{nombre}: {cuenta[e]}', font=f, fill=(230, 222, 205))
    y += 28
y += 20
d.ellipse([x + 4, y + 2, x + 16, y + 14], outline=(90, 200, 140), width=2)
d.text((x + 32, y - 2), f'Objetos sueltos: {len(objetos)}', font=f, fill=(230, 222, 205))
for v in FILAS:
    yy = O + (N - v - .5) * M
    d.text((2, yy - 9), '►', font=f, fill=(255, 220, 120))
for v in COLUMNAS:
    xx = O + (v + .5) * M
    d.text((xx - 7, 1), '▼', font=f, fill=(255, 220, 120))
(AQUI / 'Vistas').mkdir(exist_ok=True)
img.save(AQUI / 'Vistas' / '0_plano.png')
print('salas', len(salas), 'lámparas', len(lamparas), cuenta, 'celdas alcanzables', alcanzables(), 'de', N * N)
